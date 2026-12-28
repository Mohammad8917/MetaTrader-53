"""Read-only screenshot capture for a visible MetaTrader 5 chart on Windows."""

from __future__ import annotations

import ctypes
import math
import ntpath
import struct
import sys
import time
import zlib
from dataclasses import dataclass
from datetime import UTC, datetime
from threading import Lock
from typing import TYPE_CHECKING, Protocol, cast

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from pathlib import Path
    from types import TracebackType

from metatrader.adapters.windows.window_occlusion import WindowOcclusionProbe
from metatrader.application.ports.chart_interaction import ChartCapture, ScreenRect

_MAIN_WINDOW_CLASS = "MetaQuotes::MetaTrader::5.00"
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_CAPTURE_LOCK = Lock()


def _is_per_monitor_v2_dpi_aware() -> bool:
    if sys.platform != "win32":
        return False

    try:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        get_context = user32.GetThreadDpiAwarenessContext
        get_context.argtypes = []
        get_context.restype = ctypes.c_void_p
        are_equal = user32.AreDpiAwarenessContextsEqual
        are_equal.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        are_equal.restype = ctypes.c_bool
        return bool(are_equal(get_context(), ctypes.c_void_p(-4)))
    except (AttributeError, OSError):
        return False


class ChartCaptureError(RuntimeError):
    """Raised when a valid chart capture cannot be produced."""


def _validate_png_image(image_png: bytes, expected_width: int, expected_height: int) -> bool:
    if not image_png.startswith(_PNG_SIGNATURE) or len(image_png) < 33:
        return False
    if struct.unpack_from(">I", image_png, 8)[0] != 13 or image_png[12:16] != b"IHDR":
        return False

    width, height = struct.unpack_from(">II", image_png, 16)
    if (
        width != expected_width
        or height != expected_height
        or image_png[24:29] != b"\x08\x02\x00\x00\x00"
    ):
        return False

    offset = 8
    idat_seen = False
    idat_closed = False
    iend_seen = False
    while offset < len(image_png):
        if len(image_png) - offset < 12:
            return False
        chunk_length = struct.unpack_from(">I", image_png, offset)[0]
        chunk_type = image_png[offset + 4 : offset + 8]
        data_end = offset + 8 + chunk_length
        chunk_end = data_end + 4
        if chunk_end > len(image_png):
            return False
        stored_crc = struct.unpack_from(">I", image_png, data_end)[0]
        actual_crc = zlib.crc32(image_png[offset + 4 : data_end]) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            return False

        if chunk_type == b"IHDR" and offset != 8:
            return False

        if chunk_type == b"IDAT":
            if idat_closed:
                return False
            idat_seen = True
        elif idat_seen and chunk_type != b"IEND":
            idat_closed = True

        if chunk_type == b"IEND":
            if chunk_length != 0 or not idat_seen or chunk_end != len(image_png):
                return False
            iend_seen = True
            break

        offset = chunk_end

    if not iend_seen:
        return False

    try:
        import cv2
        import numpy as np
    except ImportError as exc:
        raise ChartCaptureError(
            "PNG validation requires the locked OpenCV and NumPy desktop dependencies"
        ) from exc

    try:
        decoded = cv2.imdecode(
            np.frombuffer(image_png, dtype=np.uint8),
            cv2.IMREAD_UNCHANGED,
        )
    except cv2.error:
        return False
    if decoded is None or decoded.size == 0:
        return False
    return (
        decoded.ndim == 3
        and decoded.shape[2] == 3
        and decoded.shape[1] == expected_width
        and decoded.shape[0] == expected_height
    )


@dataclass(frozen=True, slots=True)
class _ChartIdentity:
    symbol: str
    timeframe: str


class _FileTime(ctypes.Structure):
    _fields_ = [
        ("low_date_time", ctypes.c_uint32),
        ("high_date_time", ctypes.c_uint32),
    ]


@dataclass(frozen=True, slots=True)
class _TerminalWindow:
    process_id: int
    handle: int
    creation_time: int


def _enumerate_terminal_windows(terminal_path: Path) -> list[_TerminalWindow]:
    """Find MT5 main-window processes by exact executable path, never substring."""
    if sys.platform != "win32":
        raise OSError("MetaTrader terminal discovery is available only on Windows")

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    callback_type = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_ssize_t)

    enum_windows = user32.EnumWindows
    enum_windows.argtypes = [callback_type, ctypes.c_ssize_t]
    enum_windows.restype = ctypes.c_int
    get_class_name = user32.GetClassNameW
    get_class_name.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    get_class_name.restype = ctypes.c_int
    get_window_thread_process_id = user32.GetWindowThreadProcessId
    get_window_thread_process_id.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_ulong),
    ]
    get_window_thread_process_id.restype = ctypes.c_ulong

    open_process = kernel32.OpenProcess
    open_process.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
    open_process.restype = ctypes.c_void_p
    query_image_path = kernel32.QueryFullProcessImageNameW
    query_image_path.argtypes = [
        ctypes.c_void_p,
        ctypes.c_ulong,
        ctypes.c_wchar_p,
        ctypes.POINTER(ctypes.c_ulong),
    ]
    query_image_path.restype = ctypes.c_int
    get_process_times = kernel32.GetProcessTimes
    get_process_times.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(_FileTime),
        ctypes.POINTER(_FileTime),
        ctypes.POINTER(_FileTime),
        ctypes.POINTER(_FileTime),
    ]
    get_process_times.restype = ctypes.c_int
    close_handle = kernel32.CloseHandle
    close_handle.argtypes = [ctypes.c_void_p]
    close_handle.restype = ctypes.c_int

    expected_path = ntpath.normcase(ntpath.normpath(ntpath.abspath(str(terminal_path))))
    matches: list[_TerminalWindow] = []
    failures: list[str] = []

    def inspect_window(raw_handle: int, _parameter: int) -> bool:
        handle = int(raw_handle or 0)
        if handle == 0:
            return True

        class_name = ctypes.create_unicode_buffer(256)
        if get_class_name(ctypes.c_void_p(handle), class_name, len(class_name)) == 0:
            return True
        if class_name.value != _MAIN_WINDOW_CLASS:
            return True

        process_id = ctypes.c_ulong()
        thread_id = get_window_thread_process_id(ctypes.c_void_p(handle), ctypes.byref(process_id))
        if thread_id == 0 or process_id.value == 0:
            failures.append("Could not identify the process owning an MT5 main window")
            return False

        process_handle = open_process(_PROCESS_QUERY_LIMITED_INFORMATION, False, process_id.value)
        if not process_handle:
            failures.append(f"Could not inspect MT5 process {process_id.value}")
            return False

        try:
            image_path = ctypes.create_unicode_buffer(32768)
            path_length = ctypes.c_ulong(len(image_path))
            if not query_image_path(process_handle, 0, image_path, ctypes.byref(path_length)):
                failures.append(
                    f"Could not read executable path for MT5 process {process_id.value}"
                )
                return False
            actual_path = ntpath.normcase(ntpath.normpath(image_path.value))
            if actual_path == expected_path:
                creation_time = _FileTime()
                exit_time = _FileTime()
                kernel_time = _FileTime()
                user_time = _FileTime()
                if not get_process_times(
                    process_handle,
                    ctypes.byref(creation_time),
                    ctypes.byref(exit_time),
                    ctypes.byref(kernel_time),
                    ctypes.byref(user_time),
                ):
                    failures.append(
                        f"Could not read creation time for MT5 process {process_id.value}"
                    )
                    return False
                creation_ticks = (
                    creation_time.high_date_time << 32
                ) | creation_time.low_date_time
                if creation_ticks == 0:
                    failures.append(
                        f"Invalid creation time for MT5 process {process_id.value}"
                    )
                    return False
                matches.append(_TerminalWindow(process_id.value, handle, creation_ticks))
        finally:
            if not close_handle(process_handle):
                failures.append(
                    f"Could not close process handle for MT5 process {process_id.value}"
                )
        return True

    callback = callback_type(inspect_window)
    enumerated = bool(enum_windows(callback, 0))
    if failures:
        raise OSError("; ".join(failures))
    if not enumerated:
        error_code = ctypes.get_last_error()
        raise OSError(error_code, "EnumWindows failed during MetaTrader discovery")
    return sorted(matches, key=lambda item: (item.process_id, item.handle))


class _Rectangle(Protocol):
    left: int
    top: int
    right: int
    bottom: int


class _ElementInfo(Protocol):
    control_type: str
    name: str


class _Window(Protocol):
    element_info: _ElementInfo
    handle: int

    def class_name(self) -> str: ...

    def descendants(self) -> list[_Window]: ...

    def has_focus(self) -> bool: ...

    def is_visible(self) -> bool: ...

    def is_minimized(self) -> bool: ...

    def rectangle(self) -> _Rectangle: ...


class _Application(Protocol):
    process: int

    def connect(self, *, pid: int, timeout: float) -> None: ...

    def windows(self) -> list[_Window]: ...


class _ApplicationFactory(Protocol):
    def __call__(self, *, backend: str) -> _Application: ...


class _TerminalWindowEnumerator(Protocol):
    def __call__(self, terminal_path: Path) -> list[_TerminalWindow]: ...


class _Size(Protocol):
    width: int
    height: int


# MSS 10.2.0 accepts a PIL-style (left, top, right, bottom) tuple.
_Region = tuple[int, int, int, int]


class _RegionFactory(Protocol):
    def __call__(self, *, left: int, top: int, width: int, height: int) -> _Region: ...


class _Screenshot(Protocol):
    rgb: bytes
    size: _Size


class _Screen(Protocol):
    monitors: list[Mapping[str, int]]

    def __enter__(self) -> _Screen: ...

    def __exit__(
        self,
        exception_type: type[BaseException] | None,
        exception: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None: ...

    def grab(self, region: _Region) -> _Screenshot: ...


class _ScreenFactory(Protocol):
    def __call__(self) -> _Screen: ...


class _PngEncoder(Protocol):
    def __call__(self, rgb: bytes, size: _Size) -> bytes: ...


class WindowsChartCaptureAdapter:
    """Capture the Workspace only when it contains one identifiable MT5 chart.

    The selected chart identity is attached to Workspace pixels only after
    uniqueness and pre/post-capture identity/geometry checks succeed.
    """

    def __init__(
        self,
        terminal_path: Path,
        *,
        timeout_seconds: float = 5.0,
        application_factory: _ApplicationFactory | None = None,
        terminal_window_enumerator: _TerminalWindowEnumerator | None = None,
        screen_factory: _ScreenFactory | None = None,
        png_encoder: _PngEncoder | None = None,
        region_factory: _RegionFactory | None = None,
        dpi_awareness_probe: Callable[[], bool] | None = None,
        occlusion_probe: Callable[[int, ScreenRect], bool] | None = None,
    ) -> None:
        if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be finite and positive")
        self._terminal_path = terminal_path
        self._terminal_window_enumerator = (
            terminal_window_enumerator
            if terminal_window_enumerator is not None
            else _enumerate_terminal_windows
        )
        self._timeout_seconds = timeout_seconds
        self._dpi_awareness_probe = (
            dpi_awareness_probe if dpi_awareness_probe is not None else _is_per_monitor_v2_dpi_aware
        )
        self._occlusion_probe = (
            occlusion_probe if occlusion_probe is not None else WindowOcclusionProbe()
        )

        if (
            application_factory is None
            or screen_factory is None
            or png_encoder is None
            or region_factory is None
        ):
            try:
                from mss import MSS
                from mss.tools import to_png
                from pywinauto import Application  # type: ignore[import-untyped]
            except ImportError as exc:
                raise ChartCaptureError(
                    "Windows chart capture requires the optional desktop dependencies"
                ) from exc

            if application_factory is None:
                application_factory = cast("_ApplicationFactory", Application)
            if screen_factory is None:
                screen_factory = cast("_ScreenFactory", MSS)
            if png_encoder is None:
                png_encoder = cast("_PngEncoder", to_png)
            if region_factory is None:
                region_factory = cast(
                    "_RegionFactory",
                    lambda *, left, top, width, height: (
                        left,
                        top,
                        left + width,
                        top + height,
                    ),
                )
        self._application_factory = application_factory
        self._screen_factory = screen_factory
        self._png_encoder = png_encoder
        self._region_factory = region_factory

    def capture_chart(self) -> ChartCapture:
        """Serialize one read-only capture transaction across adapter instances."""
        if not _CAPTURE_LOCK.acquire(blocking=False):
            raise ChartCaptureError("Another chart capture transaction is already in progress")
        try:
            return self._capture_chart_locked()
        finally:
            _CAPTURE_LOCK.release()

    def _capture_chart_locked(self) -> ChartCapture:
        """Capture a visible chart without starting or changing the terminal."""
        if not self._dpi_awareness_probe():
            raise ChartCaptureError(
                "Chart capture requires Per-Monitor V2 DPI awareness in the calling thread"
            )
        if not self._terminal_path.is_file():
            raise ChartCaptureError(
                f"MetaTrader terminal executable does not exist: {self._terminal_path}"
            )

        try:
            terminal_window = self._wait_for_terminal_window()

            application = self._application_factory(backend="uia")
            application.connect(pid=terminal_window.process_id, timeout=self._timeout_seconds)
            if application.process != terminal_window.process_id:
                raise ChartCaptureError("UI Automation connected to an unexpected process")
            main_window = self._wait_for_main_window(application)
            if main_window.handle != terminal_window.handle:
                raise ChartCaptureError(
                    "The connected process main window changed during discovery"
                )
            chart_window, identity = self._find_active_chart(main_window)
            workspace = self._find_chart_workspace(main_window)
            rectangle = workspace.rectangle()
            viewport = ScreenRect(
                left=rectangle.left,
                top=rectangle.top,
                width=rectangle.right - rectangle.left,
                height=rectangle.bottom - rectangle.top,
            )

            if self._terminal_window_enumerator(self._terminal_path) != [terminal_window]:
                raise ChartCaptureError(
                    "MetaTrader process or main-window identity changed before capture"
                )

            with self._screen_factory() as screen:
                self._validate_viewport_on_single_monitor(viewport, screen.monitors)
                self._require_main_window_visible(main_window)
                if self._has_visible_child_overlay(main_window, chart_window, viewport):
                    raise ChartCaptureError("A visible child popup overlaps the chart workspace")
                if not self._occlusion_probe(main_window.handle, viewport):
                    raise ChartCaptureError(
                        "Workspace is occluded or its window z-order cannot be verified"
                    )
                region = self._region_factory(
                    left=viewport.left,
                    top=viewport.top,
                    width=viewport.width,
                    height=viewport.height,
                )
                screenshot = screen.grab(region)
                captured_at = datetime.now(UTC)
                if (
                    screenshot.size.width != viewport.width
                    or screenshot.size.height != viewport.height
                ):
                    raise ChartCaptureError(
                        "MSS returned image dimensions different from the requested chart region"
                    )
                image_png = self._png_encoder(screenshot.rgb, screenshot.size)

            # Workspace pixels are not chart-child pixels; revalidate provenance before return.
            if (
                application.process != terminal_window.process_id
                or self._terminal_window_enumerator(self._terminal_path) != [terminal_window]
            ):
                raise ChartCaptureError(
                    "MetaTrader process or main-window identity changed during capture"
                )
            self._require_main_window_visible(main_window)
            _, current_identity = self._find_active_chart(main_window)
            current_rectangle = self._find_chart_workspace(main_window).rectangle()
            if current_identity != identity:
                raise ChartCaptureError(
                    "Chart identity changed during capture; discarding the image"
                )
            if (
                current_rectangle.left != rectangle.left
                or current_rectangle.top != rectangle.top
                or current_rectangle.right != rectangle.right
                or current_rectangle.bottom != rectangle.bottom
            ):
                raise ChartCaptureError(
                    "Chart workspace geometry changed during capture; discarding the image"
                )
            if self._has_visible_child_overlay(main_window, chart_window, viewport):
                raise ChartCaptureError(
                    "A child popup appeared over the chart workspace during capture"
                )
            if not self._occlusion_probe(main_window.handle, viewport):
                raise ChartCaptureError(
                    "Workspace became occluded during capture; discarding the image"
                )
            if not _validate_png_image(image_png, viewport.width, viewport.height):
                raise ChartCaptureError(
                    "Captured image is not a valid RGB PNG with matching dimensions"
                )

            return ChartCapture(
                image_png=image_png,
                captured_at=captured_at,
                symbol=identity.symbol,
                timeframe=identity.timeframe,
                viewport=viewport,
                capture_scope="workspace",
            )
        except ChartCaptureError:
            raise
        except Exception as exc:
            raise ChartCaptureError("Unable to capture the active MetaTrader chart") from exc

    @staticmethod
    def _require_main_window_visible(main_window: _Window) -> None:
        if not main_window.is_visible() or main_window.is_minimized():
            raise ChartCaptureError("MetaTrader main window is no longer visible and restored")

    @staticmethod
    def _has_visible_child_overlay(
        main_window: _Window,
        chart_window: _Window,
        viewport: ScreenRect,
    ) -> bool:
        overlay_types = {"Dialog", "Menu", "ToolTip", "Window"}
        viewport_right = viewport.left + viewport.width
        viewport_bottom = viewport.top + viewport.height
        for control in main_window.descendants():
            if control.handle == chart_window.handle:
                continue
            if control.element_info.control_type not in overlay_types or not control.is_visible():
                continue
            rectangle = control.rectangle()
            if rectangle.right <= rectangle.left or rectangle.bottom <= rectangle.top:
                return True
            if (
                rectangle.left < viewport_right
                and rectangle.right > viewport.left
                and rectangle.top < viewport_bottom
                and rectangle.bottom > viewport.top
            ):
                return True
        return False

    @staticmethod
    def _validate_viewport_on_single_monitor(
        viewport: ScreenRect, monitors: list[Mapping[str, int]]
    ) -> None:
        if len(monitors) < 2:
            raise ChartCaptureError("MSS did not report individual physical monitor bounds")

        matches = 0
        for monitor in monitors[1:]:
            monitor_rect = ScreenRect(
                left=monitor["left"],
                top=monitor["top"],
                width=monitor["width"],
                height=monitor["height"],
            )
            if (
                viewport.left >= monitor_rect.left
                and viewport.top >= monitor_rect.top
                and viewport.left + viewport.width <= monitor_rect.left + monitor_rect.width
                and viewport.top + viewport.height <= monitor_rect.top + monitor_rect.height
            ):
                matches += 1

        if matches != 1:
            raise ChartCaptureError(
                "Workspace rectangle must be fully contained in exactly one physical monitor"
            )

    def _wait_for_terminal_window(self) -> _TerminalWindow:
        deadline = time.monotonic() + self._timeout_seconds
        while True:
            matches = self._terminal_window_enumerator(self._terminal_path)
            if len(matches) == 1:
                return matches[0]
            if len(matches) > 1:
                raise ChartCaptureError(
                    "Expected exactly one MT5 main window for the configured executable; "
                    f"found {len(matches)}"
                )
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ChartCaptureError(
                    "Timed out waiting for an MT5 main window matching the configured executable"
                )
            time.sleep(min(0.1, remaining))

    def _wait_for_main_window(self, application: _Application) -> _Window:
        deadline = time.monotonic() + self._timeout_seconds
        while True:
            matches = [
                window
                for window in application.windows()
                if window.class_name() == _MAIN_WINDOW_CLASS and window.is_visible()
            ]
            if len(matches) == 1:
                if matches[0].is_minimized():
                    raise ChartCaptureError("MetaTrader main window is minimized")
                return matches[0]
            if len(matches) > 1:
                raise ChartCaptureError(
                    f"Expected exactly one visible MetaTrader main window; found {len(matches)}"
                )
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ChartCaptureError("Timed out waiting for the visible MetaTrader main window")
            time.sleep(min(0.1, remaining))

    @staticmethod
    def _find_chart_workspace(main_window: _Window) -> _Window:
        matches = [
            control
            for control in main_window.descendants()
            if control.element_info.control_type == "Pane"
            and control.element_info.name.strip() == "Workspace"
            and control.is_visible()
        ]
        if len(matches) != 1:
            raise ChartCaptureError(
                f"Expected exactly one visible MetaTrader chart workspace; found {len(matches)}"
            )
        return matches[0]

    @classmethod
    def _find_active_chart(cls, main_window: _Window) -> tuple[_Window, _ChartIdentity]:
        matches: list[tuple[_Window, _ChartIdentity]] = []
        for control in main_window.descendants():
            if control.element_info.control_type != "Window" or not control.is_visible():
                continue
            try:
                identity = cls._parse_chart_identity(control.element_info.name)
            except ChartCaptureError:
                continue
            matches.append((control, identity))

        if not matches:
            raise ChartCaptureError("No visible chart window with a readable identity was found")
        if len(matches) != 1:
            raise ChartCaptureError(
                "Workspace capture requires exactly one visible chart identity; "
                f"found {len(matches)}"
            )
        return matches[0]

    @staticmethod
    def _parse_chart_identity(title: str) -> _ChartIdentity:
        normalized = title.strip()
        if normalized.startswith("[") and normalized.endswith("]"):
            normalized = normalized[1:-1].strip()
        if "," not in normalized:
            raise ChartCaptureError("Chart title does not contain symbol and timeframe")
        symbol, timeframe = normalized.rsplit(",", maxsplit=1)
        symbol = symbol.strip()
        timeframe = timeframe.strip()
        if not symbol or not timeframe:
            raise ChartCaptureError("Chart title contains an empty symbol or timeframe")
        return _ChartIdentity(symbol=symbol, timeframe=timeframe)
