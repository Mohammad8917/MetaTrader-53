"""Read-only screenshot capture for a visible MetaTrader 5 chart on Windows."""

from __future__ import annotations

import math
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Protocol, cast

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from pathlib import Path
    from types import TracebackType

from metatrader.application.ports.chart_interaction import ChartCapture, ScreenRect

_MAIN_WINDOW_CLASS = "MetaQuotes::MetaTrader::5.00"
_SW_SHOWMAXIMIZED = 3
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class ChartCaptureError(RuntimeError):
    """Raised when a trustworthy chart screenshot cannot be produced."""


@dataclass(frozen=True, slots=True)
class _ChartIdentity:
    symbol: str
    timeframe: str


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

    def rectangle(self) -> _Rectangle: ...


class _Application(Protocol):
    def connect(self, *, path: str, timeout: float) -> None: ...

    def start(self, cmd_line: str, timeout: float) -> _Application: ...

    def windows(self) -> list[_Window]: ...


_WindowPlacement = tuple[int, int, tuple[int, int], tuple[int, int], tuple[int, int, int, int]]


class _WindowPlacementApi(Protocol):
    def is_window_visible(self, handle: int) -> bool: ...

    def get_window_placement(self, handle: int) -> _WindowPlacement: ...

    def set_window_placement(self, handle: int, placement: _WindowPlacement) -> None: ...


@dataclass(frozen=True, slots=True)
class _PyWin32WindowPlacementApi:
    is_window_visible: Callable[[int], bool]
    get_window_placement: Callable[[int], _WindowPlacement]
    set_window_placement: Callable[[int, _WindowPlacement], None]


class _ApplicationFactory(Protocol):
    def __call__(self, *, backend: str) -> _Application: ...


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
        screen_factory: _ScreenFactory | None = None,
        png_encoder: _PngEncoder | None = None,
        region_factory: _RegionFactory | None = None,
        process_not_found_error: type[Exception] | None = None,
        window_placement_api: _WindowPlacementApi | None = None,
    ) -> None:
        if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be finite and positive")
        self._terminal_path = terminal_path
        self._timeout_seconds = timeout_seconds

        if window_placement_api is None:
            try:
                import win32gui  # type: ignore[import-untyped]
            except ImportError as exc:
                raise ChartCaptureError(
                    "Windows chart capture requires the pywin32 window-placement API"
                ) from exc
            window_placement_api = _PyWin32WindowPlacementApi(
                is_window_visible=lambda handle: bool(win32gui.IsWindowVisible(handle)),
                get_window_placement=lambda handle: cast(
                    "_WindowPlacement", win32gui.GetWindowPlacement(handle)
                ),
                set_window_placement=lambda handle, placement: win32gui.SetWindowPlacement(
                    handle, placement
                ),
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
                from pywinauto.application import ProcessNotFoundError  # type: ignore[import-untyped]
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
            if process_not_found_error is None:
                process_not_found_error = ProcessNotFoundError

        self._application_factory = application_factory
        self._screen_factory = screen_factory
        self._png_encoder = png_encoder
        self._region_factory = region_factory
        self._process_not_found_error = process_not_found_error
        self._window_placement_api = window_placement_api

    def capture_chart(self) -> ChartCapture:
        """Capture the unique visible chart and return its observed identity."""
        if not self._terminal_path.is_file():
            raise ChartCaptureError(
                f"MetaTrader terminal executable does not exist: {self._terminal_path}"
            )

        try:
            application = self._application_factory(backend="uia")
            try:
                application.connect(
                    path=str(self._terminal_path),
                    timeout=self._timeout_seconds,
                )
            except Exception as exc:
                if self._process_not_found_error is None or not isinstance(
                    exc, self._process_not_found_error
                ):
                    raise
                application.start(
                    cmd_line=str(self._terminal_path),
                    timeout=self._timeout_seconds,
                )
            main_window = self._wait_for_main_window(application)
            with self._temporarily_maximized(main_window):
                _, identity = self._find_active_chart(main_window)
                workspace = self._find_chart_workspace(main_window)
                rectangle = workspace.rectangle()
                viewport = ScreenRect(
                    left=rectangle.left,
                    top=rectangle.top,
                    width=rectangle.right - rectangle.left,
                    height=rectangle.bottom - rectangle.top,
                )

                with self._screen_factory() as screen:
                    region = self._region_factory(
                        left=viewport.left,
                        top=viewport.top,
                        width=viewport.width,
                        height=viewport.height,
                    )
                    screenshot = screen.grab(region)
                    if (
                        screenshot.size.width != viewport.width
                        or screenshot.size.height != viewport.height
                    ):
                        raise ChartCaptureError(
                            "MSS returned image dimensions different from the "
                            "requested chart region"
                        )
                    image_png = self._png_encoder(screenshot.rgb, screenshot.size)

                # The captured pixels belong to the Workspace pane, not to the
                # selected chart child. Revalidate the one-to-one identity before
                # assigning chart provenance to those pixels.
                _, current_identity = self._find_active_chart(main_window)
                current_workspace = self._find_chart_workspace(main_window)
                current_rectangle = current_workspace.rectangle()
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

                if not image_png.startswith(_PNG_SIGNATURE):
                    raise ChartCaptureError("MSS image encoder did not return valid PNG data")

                return ChartCapture(
                    image_png=image_png,
                    captured_at=datetime.now(UTC),
                    symbol=identity.symbol,
                    timeframe=identity.timeframe,
                    viewport=viewport,
                )
        except ChartCaptureError:
            raise
        except Exception as exc:
            raise ChartCaptureError("Unable to capture the active MetaTrader chart") from exc

    def _wait_for_main_window(self, application: _Application) -> _Window:
        deadline = time.monotonic() + self._timeout_seconds
        while True:
            matches = [
                window
                for window in application.windows()
                if window.class_name() == _MAIN_WINDOW_CLASS
                and self._window_placement_api.is_window_visible(window.handle)
            ]
            if len(matches) == 1:
                return matches[0]
            if len(matches) > 1:
                raise ChartCaptureError(
                    f"Expected exactly one visible MetaTrader main window; found {len(matches)}"
                )
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ChartCaptureError("Timed out waiting for the visible MetaTrader main window")
            time.sleep(min(0.1, remaining))

    @contextmanager
    def _temporarily_maximized(self, window: _Window) -> Iterator[None]:
        handle = window.handle
        placement = self._window_placement_api.get_window_placement(handle)
        if not self._window_placement_api.is_window_visible(handle):
            raise ChartCaptureError("MetaTrader main window is not visible")

        _, show_command, minimum, maximum, normal = placement
        if show_command == _SW_SHOWMAXIMIZED:
            yield
            return

        maximized_placement: _WindowPlacement = (
            0,
            _SW_SHOWMAXIMIZED,
            minimum,
            maximum,
            normal,
        )
        try:
            self._window_placement_api.set_window_placement(handle, maximized_placement)
            current_placement = self._window_placement_api.get_window_placement(handle)
            if current_placement[1] != _SW_SHOWMAXIMIZED:
                raise ChartCaptureError("MetaTrader window did not enter maximized state")
            yield
        finally:
            self._window_placement_api.set_window_placement(handle, placement)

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
