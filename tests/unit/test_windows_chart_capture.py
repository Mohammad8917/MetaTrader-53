from __future__ import annotations

import builtins
import ctypes
import struct
import zlib
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from metatrader.application.ports.chart_interaction import ScreenRect

import cv2
import numpy as np
import pytest
from mss.tools import to_png

import metatrader.adapters.windows.chart_capture as chart_capture_module
from metatrader.adapters.windows.chart_capture import (
    ChartCaptureError,
    WindowsChartCaptureAdapter,
)


@dataclass(frozen=True, slots=True)
class FakeRectangle:
    left: int
    top: int
    right: int
    bottom: int


@dataclass(frozen=True, slots=True)
class FakeElementInfo:
    control_type: str
    name: str


@dataclass(frozen=True, slots=True)
class FakeSize:
    width: int
    height: int


@dataclass(frozen=True, slots=True)
class FakeRegion:
    left: int
    top: int
    width: int
    height: int


@dataclass(frozen=True, slots=True)
class FakeScreenshot:
    rgb: bytes
    size: FakeSize


class FakeWindow:
    def __init__(
        self,
        *,
        name: str = "",
        control_type: str = "Window",
        visible: bool = True,
        focused: bool = False,
        minimized: bool = False,
        window_class: str = "ChartWindow",
        handle: int = 101,
        rectangle: FakeRectangle = FakeRectangle(12, 76, 616, 437),
        children: list[FakeWindow] | None = None,
    ) -> None:
        self.element_info = FakeElementInfo(control_type, name)
        self.handle = handle
        self._visible = visible
        self._focused = focused
        self._minimized = minimized
        self._class = window_class
        self._rectangle = rectangle
        self._children = children or []

    def class_name(self) -> str:
        return self._class

    def descendants(self) -> list[FakeWindow]:
        return self._children

    def has_focus(self) -> bool:
        return self._focused

    def is_visible(self) -> bool:
        return self._visible

    def is_minimized(self) -> bool:
        return self._minimized

    def rectangle(self) -> FakeRectangle:
        return self._rectangle


class FakeProcessNotFoundError(Exception):
    pass


class FakeApplication:
    def __init__(self, windows: list[FakeWindow]) -> None:
        self._windows = windows
        self.connected_pid: int | None = None
        self.connected_timeout: float | None = None
        self.process = 0
        self.process_override: int | None = None
        self.connect_error: Exception | None = None
        self.started_command: str | None = None
        self.started_timeout: float | None = None
        self.window_results: list[list[FakeWindow]] = []

    def connect(self, *, pid: int, timeout: float) -> None:
        self.connected_pid = pid
        self.process = pid if self.process_override is None else self.process_override
        self.connected_timeout = timeout
        if self.connect_error is not None:
            raise self.connect_error

    def start(self, cmd_line: str, timeout: float) -> FakeApplication:
        self.started_command = cmd_line
        self.started_timeout = timeout
        return self

    def windows(self) -> list[FakeWindow]:
        if self.window_results:
            result = self.window_results.pop(0)
            if self.window_results:
                return result
            self._windows = result
        return self._windows


def _make_png(width: int, height: int, *, grayscale: bool = False) -> bytes:
    if grayscale:
        image = np.zeros((height, width), dtype=np.uint8)
        success, encoded = cv2.imencode(".png", image)
        if not success:
            raise RuntimeError("OpenCV could not encode the grayscale test PNG fixture")
        return encoded.tobytes()
    return to_png(bytes(width * height * 3), (width, height))


def _png_chunk(kind: bytes, payload: bytes) -> bytes:
    body = kind + payload
    return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


class FakeWin32Function:
    def __init__(self, result: object) -> None:
        self.result = result
        self.argtypes: object = ()
        self.restype: object = object
        self.arguments: tuple[object, ...] = ()

    def __call__(self, *arguments: object) -> object:
        self.arguments = arguments
        return self.result


class FakeUser32:
    def __init__(self, contexts_equal: bool) -> None:
        self.GetThreadDpiAwarenessContext = FakeWin32Function(123)
        self.AreDpiAwarenessContextsEqual = FakeWin32Function(contexts_equal)


class FakeNativeCallable:
    def __init__(self, function: Callable[..., object]) -> None:
        self.function = function
        self.argtypes: object = ()
        self.restype: object = object

    def __call__(self, *arguments: object) -> object:
        return self.function(*arguments)


def install_process_discovery_apis(
    monkeypatch: pytest.MonkeyPatch,
    *,
    windows: dict[int, tuple[str, int]],
    executable_paths: dict[int, str],
    open_process_ok: bool = True,
    query_path_ok: bool = True,
    enum_windows_ok: bool = True,
    close_handle_ok: bool = True,
    query_process_times_ok: bool = True,
    creation_times: dict[int, int] | None = None,
    thread_id: int = 1,
    class_name_ok: bool = True,
    reported_process_id: int | None = None,
) -> list[int]:
    closed_handles: list[int] = []

    def enum_windows(callback: Callable[[int, int], bool], _parameter: int) -> bool:
        for handle in windows:
            if not callback(handle, 0):
                return False
        return enum_windows_ok

    def get_class_name(raw_handle: object, buffer: object, _buffer_length: int) -> int:
        if not class_name_ok:
            return 0
        handle = raw_handle.value if isinstance(raw_handle, ctypes.c_void_p) else raw_handle
        class_name = windows[int(handle)][0]
        if not class_name:
            return 0
        buffer.value = class_name
        return len(class_name)

    def get_window_thread_process_id(raw_handle: object, process_id: object) -> int:
        handle = raw_handle.value if isinstance(raw_handle, ctypes.c_void_p) else raw_handle
        process_id._obj.value = (
            windows[int(handle)][1] if reported_process_id is None else reported_process_id
        )
        return thread_id

    def open_process(_access: int, _inherit: bool, process_id: int) -> int | None:
        return process_id + 50000 if open_process_ok else None

    def query_image_path(process_handle: int, _flags: int, buffer: object, _length: object) -> bool:
        if not query_path_ok:
            return False
        buffer.value = executable_paths[process_handle - 50000]
        return True

    def get_process_times(
        process_handle: int,
        creation_time: object,
        _exit_time: object,
        _kernel_time: object,
        _user_time: object,
    ) -> bool:
        if not query_process_times_ok:
            return False
        process_id = process_handle - 50000
        ticks = (
            creation_times[process_id]
            if creation_times is not None
            else process_id * 10
        )
        creation_time._obj.low_date_time = ticks & 0xFFFFFFFF
        creation_time._obj.high_date_time = ticks >> 32
        return True

    def close_handle(process_handle: int) -> bool:
        closed_handles.append(process_handle)
        return close_handle_ok

    user32 = type("FakeProcessUser32", (), {})()
    user32.EnumWindows = FakeNativeCallable(enum_windows)
    user32.GetClassNameW = FakeNativeCallable(get_class_name)
    user32.GetWindowThreadProcessId = FakeNativeCallable(get_window_thread_process_id)
    kernel32 = type("FakeProcessKernel32", (), {})()
    kernel32.OpenProcess = FakeNativeCallable(open_process)
    kernel32.QueryFullProcessImageNameW = FakeNativeCallable(query_image_path)
    kernel32.GetProcessTimes = FakeNativeCallable(get_process_times)
    kernel32.CloseHandle = FakeNativeCallable(close_handle)
    libraries = {"user32": user32, "kernel32": kernel32}
    monkeypatch.setattr(
        chart_capture_module.ctypes,
        "WinDLL",
        lambda name, **_kwargs: libraries[name],
    )
    return closed_handles


class FakeScreen:
    def __init__(
        self,
        screenshot: FakeScreenshot,
        monitors: list[dict[str, int]] | None = None,
    ) -> None:
        self.screenshot = screenshot
        self.monitors = (
            monitors
            if monitors is not None
            else [
                {"left": 0, "top": 0, "width": 1920, "height": 1080},
                {"left": 0, "top": 0, "width": 1920, "height": 1080},
            ]
        )
        self.region: FakeRegion | None = None

    def __enter__(self) -> FakeScreen:
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def grab(self, region: FakeRegion) -> FakeScreenshot:
        self.region = region
        return self.screenshot


def make_adapter(
    tmp_path: Path,
    *,
    main_windows: list[FakeWindow] | None = None,
    screenshot: FakeScreenshot = FakeScreenshot(b"rgb", FakeSize(1366, 360)),
    workspace_rectangle: FakeRectangle = FakeRectangle(0, 74, 1366, 434),
    png: bytes | None = None,
    screen: FakeScreen | None = None,
    monitors: list[dict[str, int]] | None = None,
    dpi_awareness_probe: Callable[[], bool] | None = None,
    occlusion_probe: Callable[[int, ScreenRect], bool] | None = None,
    connect_error: Exception | None = None,
    process_override: int | None = None,
    terminal_window_enumerator: Callable[[Path], list[object]] | None = None,
    timeout_seconds: float = 5.0,
) -> tuple[WindowsChartCaptureAdapter, FakeApplication, FakeScreen]:
    terminal = tmp_path / "terminal64.exe"
    terminal.touch()
    chart = FakeWindow(name="XAUUSD.,Weekly")
    main = FakeWindow(
        name="MT5",
        window_class="MetaQuotes::MetaTrader::5.00",
        children=[chart],
    )
    selected_main_windows = main_windows if main_windows is not None else [main]
    for main_window in selected_main_windows:
        main_window._children.append(
            FakeWindow(
                name="Workspace",
                control_type="Pane",
                rectangle=workspace_rectangle,
            )
        )
    application = FakeApplication(selected_main_windows)
    application.connect_error = connect_error
    application.process_override = process_override
    capture_screen = screen or FakeScreen(screenshot, monitors)
    png_bytes = png if png is not None else _make_png(screenshot.size.width, screenshot.size.height)

    def enumerate_terminal_windows(_: Path) -> list[object]:
        matching = [
            window
            for window in selected_main_windows
            if window.class_name() == "MetaQuotes::MetaTrader::5.00"
        ]
        if not matching:
            return []
        return [chart_capture_module._TerminalWindow(1234, matching[0].handle, 0)]

    def application_factory(*, backend: str) -> FakeApplication:
        assert backend == "uia"
        return application

    def screen_factory() -> FakeScreen:
        return capture_screen

    def png_encoder(rgb: bytes, size: FakeSize) -> bytes:
        assert rgb == screenshot.rgb
        assert size == screenshot.size
        return png_bytes

    def region_factory(*, left: int, top: int, width: int, height: int) -> FakeRegion:
        return FakeRegion(left, top, width, height)

    adapter = WindowsChartCaptureAdapter(
        terminal,
        timeout_seconds=timeout_seconds,
        application_factory=cast("object", application_factory),  # type: ignore[arg-type]
        terminal_window_enumerator=cast(
            "object",
            terminal_window_enumerator
            if terminal_window_enumerator is not None
            else enumerate_terminal_windows,
        ),  # type: ignore[arg-type]
        screen_factory=cast("object", screen_factory),  # type: ignore[arg-type]
        png_encoder=cast("object", png_encoder),  # type: ignore[arg-type]
        region_factory=cast("object", region_factory),  # type: ignore[arg-type]
        dpi_awareness_probe=(
            dpi_awareness_probe if dpi_awareness_probe is not None else lambda: True
        ),
        occlusion_probe=(
            occlusion_probe if occlusion_probe is not None else lambda _handle, _viewport: True
        ),
    )
    return adapter, application, capture_screen


def test_terminal_window_enumerator_matches_exact_executable_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    terminal = tmp_path / "terminal64.exe"
    terminal.touch()
    other = tmp_path / "terminal64.exe.backup"
    closed = install_process_discovery_apis(
        monkeypatch,
        windows={
            101: ("MetaQuotes::MetaTrader::5.00", 1234),
            202: ("MetaQuotes::MetaTrader::5.00", 5678),
            303: ("OtherWindow", 9999),
        },
        executable_paths={
            1234: str(terminal),
            5678: str(other),
        },
    )

    assert chart_capture_module._enumerate_terminal_windows(terminal) == [
        chart_capture_module._TerminalWindow(1234, 101, 12340)
    ]
    assert closed == [1234 + 50000, 5678 + 50000]


def test_terminal_window_enumerator_preserves_full_process_creation_timestamp(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    terminal = tmp_path / "terminal64.exe"
    terminal.touch()
    creation_ticks = (1 << 48) + 0x12345678
    install_process_discovery_apis(
        monkeypatch,
        windows={101: ("MetaQuotes::MetaTrader::5.00", 1234)},
        executable_paths={1234: str(terminal)},
        creation_times={1234: creation_ticks},
    )

    assert chart_capture_module._enumerate_terminal_windows(terminal) == [
        chart_capture_module._TerminalWindow(1234, 101, creation_ticks)
    ]


def test_terminal_window_enumerator_rejects_zero_process_creation_timestamp(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    terminal = tmp_path / "terminal64.exe"
    terminal.touch()
    install_process_discovery_apis(
        monkeypatch,
        windows={101: ("MetaQuotes::MetaTrader::5.00", 1234)},
        executable_paths={1234: str(terminal)},
        creation_times={1234: 0},
    )

    with pytest.raises(OSError, match="Invalid creation time"):
        chart_capture_module._enumerate_terminal_windows(terminal)


def test_terminal_window_enumerator_skips_null_and_unreadable_non_mt5_windows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    terminal = tmp_path / "terminal64.exe"
    terminal.touch()
    install_process_discovery_apis(
        monkeypatch,
        windows={0: ("", 0), 303: ("OtherWindow", 9999), 404: ("", 1111)},
        executable_paths={},
    )

    assert chart_capture_module._enumerate_terminal_windows(terminal) == []


def test_terminal_window_enumerator_skips_windows_with_unreadable_class_names(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    terminal = tmp_path / "terminal64.exe"
    terminal.touch()
    install_process_discovery_apis(
        monkeypatch,
        windows={101: ("MetaQuotes::MetaTrader::5.00", 1234)},
        executable_paths={},
        class_name_ok=False,
    )

    assert chart_capture_module._enumerate_terminal_windows(terminal) == []


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"thread_id": 0}, "Could not identify the process"),
        ({"reported_process_id": 0}, "Could not identify the process"),
        ({"open_process_ok": False}, "Could not inspect MT5 process"),
        ({"query_path_ok": False}, "Could not read executable path"),
        ({"query_process_times_ok": False}, "Could not read creation time"),
        ({"close_handle_ok": False}, "Could not close process handle"),
    ],
)
def test_terminal_window_enumerator_fails_closed_on_process_inspection_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    overrides: dict[str, object],
    message: str,
) -> None:
    terminal = tmp_path / "terminal64.exe"
    terminal.touch()
    options: dict[str, object] = {
        "windows": {101: ("MetaQuotes::MetaTrader::5.00", 1234)},
        "executable_paths": {1234: str(terminal)},
    }
    options.update(overrides)
    install_process_discovery_apis(monkeypatch, **options)  # type: ignore[arg-type]

    with pytest.raises(OSError, match=message):
        chart_capture_module._enumerate_terminal_windows(terminal)


def test_terminal_window_enumerator_reports_enumwindows_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    terminal = tmp_path / "terminal64.exe"
    terminal.touch()
    install_process_discovery_apis(
        monkeypatch,
        windows={},
        executable_paths={},
        enum_windows_ok=False,
    )
    monkeypatch.setattr(chart_capture_module.ctypes, "get_last_error", lambda: 5)

    with pytest.raises(OSError, match="EnumWindows failed"):
        chart_capture_module._enumerate_terminal_windows(terminal)


def test_terminal_window_enumerator_is_windows_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    terminal = tmp_path / "terminal64.exe"
    terminal.touch()
    monkeypatch.setattr(chart_capture_module.sys, "platform", "linux")

    with pytest.raises(OSError, match="only on Windows"):
        chart_capture_module._enumerate_terminal_windows(terminal)


def test_capture_chart_waits_for_matching_terminal_window_to_appear(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    selected = chart_capture_module._TerminalWindow(1234, 101, 0)
    calls = 0
    clock = [0.0]

    def enumerate_windows(_: Path) -> list[object]:
        nonlocal calls
        calls += 1
        return [] if calls == 1 else [selected]

    monkeypatch.setattr(chart_capture_module.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(
        chart_capture_module.time,
        "sleep",
        lambda duration: clock.__setitem__(0, clock[0] + duration),
    )
    adapter, application, _ = make_adapter(
        tmp_path,
        terminal_window_enumerator=enumerate_windows,
    )

    capture = adapter.capture_chart()

    assert capture.symbol == "XAUUSD."
    assert application.connected_pid == 1234
    assert calls >= 4


def test_capture_chart_rejects_multiple_matching_terminal_processes(tmp_path: Path) -> None:
    windows = [
        chart_capture_module._TerminalWindow(1234, 101, 0),
        chart_capture_module._TerminalWindow(5678, 202, 0),
    ]
    adapter, application, screen = make_adapter(
        tmp_path,
        terminal_window_enumerator=lambda _path: windows,
    )

    with pytest.raises(ChartCaptureError, match="found 2"):
        adapter.capture_chart()

    assert application.connected_pid is None
    assert screen.region is None


def test_capture_chart_rejects_unexpected_connected_process_id(tmp_path: Path) -> None:
    adapter, application, screen = make_adapter(tmp_path, process_override=9876)

    with pytest.raises(ChartCaptureError, match="unexpected process"):
        adapter.capture_chart()

    assert application.connected_pid == 1234
    assert screen.region is None


def test_capture_chart_rejects_main_window_handle_mismatch(tmp_path: Path) -> None:
    adapter, _, screen = make_adapter(
        tmp_path,
        terminal_window_enumerator=lambda _path: [chart_capture_module._TerminalWindow(1234, 999, 0)],
    )

    with pytest.raises(ChartCaptureError, match="main window changed during discovery"):
        adapter.capture_chart()

    assert screen.region is None


def test_capture_chart_discards_image_when_connected_process_changes_during_capture(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    adapter, application, screen = make_adapter(tmp_path)
    original_grab = screen.grab

    def change_process_after_grab(region: FakeRegion) -> FakeScreenshot:
        screenshot = original_grab(region)
        application.process = 9876
        return screenshot

    monkeypatch.setattr(screen, "grab", change_process_after_grab)

    with pytest.raises(ChartCaptureError, match="identity changed during capture"):
        adapter.capture_chart()

    assert screen.region == FakeRegion(0, 74, 1366, 360)


def test_capture_chart_rejects_restarted_process_with_reused_pid_and_window_handle(
    tmp_path: Path,
) -> None:
    original = chart_capture_module._TerminalWindow(1234, 101, 10_000)
    restarted = chart_capture_module._TerminalWindow(1234, 101, 20_000)
    calls = 0

    def enumerate_windows(_: Path) -> list[object]:
        nonlocal calls
        calls += 1
        return [original] if calls < 3 else [restarted]

    adapter, _, screen = make_adapter(
        tmp_path,
        terminal_window_enumerator=enumerate_windows,
    )

    with pytest.raises(ChartCaptureError, match="identity changed during capture"):
        adapter.capture_chart()

    assert calls == 3
    assert screen.region == FakeRegion(0, 74, 1366, 360)


def test_capture_chart_rejects_terminal_identity_change_before_capture(tmp_path: Path) -> None:
    selected = chart_capture_module._TerminalWindow(1234, 101, 0)
    changed = chart_capture_module._TerminalWindow(5678, 202, 0)
    calls = 0

    def enumerate_windows(_: Path) -> list[object]:
        nonlocal calls
        calls += 1
        return [selected] if calls == 1 else [changed]

    adapter, _, screen = make_adapter(
        tmp_path,
        terminal_window_enumerator=enumerate_windows,
    )

    with pytest.raises(ChartCaptureError, match="identity changed before capture"):
        adapter.capture_chart()

    assert screen.region is None


def test_capture_chart_discards_image_when_terminal_identity_changes_after_capture(
    tmp_path: Path,
) -> None:
    selected = chart_capture_module._TerminalWindow(1234, 101, 0)
    calls = 0

    def enumerate_windows(_: Path) -> list[object]:
        nonlocal calls
        calls += 1
        return [selected] if calls < 3 else []

    adapter, _, screen = make_adapter(
        tmp_path,
        terminal_window_enumerator=enumerate_windows,
    )

    with pytest.raises(ChartCaptureError, match="identity changed during capture"):
        adapter.capture_chart()

    assert screen.region == FakeRegion(0, 74, 1366, 360)


@pytest.mark.parametrize("contexts_equal", [True, False])
def test_dpi_probe_compares_the_calling_thread_with_per_monitor_v2(
    monkeypatch: pytest.MonkeyPatch, contexts_equal: bool
) -> None:
    user32 = FakeUser32(contexts_equal)
    monkeypatch.setattr(
        chart_capture_module.ctypes,
        "WinDLL",
        lambda *_args, **_kwargs: user32,
    )

    assert chart_capture_module._is_per_monitor_v2_dpi_aware() is contexts_equal
    assert user32.GetThreadDpiAwarenessContext.arguments == ()
    assert user32.AreDpiAwarenessContextsEqual.arguments[0] == 123
    context_argument = user32.AreDpiAwarenessContextsEqual.arguments[1]
    assert isinstance(context_argument, chart_capture_module.ctypes.c_void_p)
    assert context_argument.value == chart_capture_module.ctypes.c_void_p(-4).value


def test_dpi_probe_fails_closed_when_windows_api_is_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def unavailable(*_args: object, **_kwargs: object) -> object:
        raise OSError("user32 unavailable")

    monkeypatch.setattr(chart_capture_module.ctypes, "WinDLL", unavailable)

    assert chart_capture_module._is_per_monitor_v2_dpi_aware() is False


def test_dpi_probe_fails_closed_outside_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(chart_capture_module.sys, "platform", "linux")

    assert chart_capture_module._is_per_monitor_v2_dpi_aware() is False


def test_capture_chart_requires_per_monitor_v2_dpi_awareness_before_connect(
    tmp_path: Path,
) -> None:
    adapter, application, screen = make_adapter(tmp_path, dpi_awareness_probe=lambda: False)

    with pytest.raises(ChartCaptureError, match="Per-Monitor V2 DPI awareness"):
        adapter.capture_chart()

    assert application.connected_pid is None
    assert screen.region is None


def test_capture_chart_does_not_start_terminal_when_process_is_missing(tmp_path: Path) -> None:
    adapter, application, _ = make_adapter(
        tmp_path,
        connect_error=FakeProcessNotFoundError("terminal is closed"),
    )
    with pytest.raises(ChartCaptureError, match="Unable to capture"):
        adapter.capture_chart()
    assert application.started_command is None


def test_capture_chart_waits_for_main_window_after_connect(tmp_path: Path) -> None:
    adapter, application, _ = make_adapter(tmp_path)
    expected_windows = application.windows()
    application.window_results = [[], expected_windows]
    capture = adapter.capture_chart()
    assert capture.symbol == "XAUUSD."
    assert application.started_command is None


def test_capture_chart_times_out_when_main_window_never_appears(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    adapter, application, _ = make_adapter(tmp_path, timeout_seconds=0.25)
    application.window_results = [[], [], [], []]
    clock = [0.0]
    monkeypatch.setattr(chart_capture_module.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(
        chart_capture_module.time,
        "sleep",
        lambda duration: clock.__setitem__(0, clock[0] + duration),
    )
    with pytest.raises(
        ChartCaptureError,
        match="Timed out waiting for the visible MetaTrader main window",
    ):
        adapter.capture_chart()
    assert application.started_command is None


def test_capture_chart_fails_closed_for_connection_errors_without_launch(tmp_path: Path) -> None:
    adapter, application, _ = make_adapter(
        tmp_path,
        connect_error=RuntimeError("UI automation unavailable"),
    )
    with pytest.raises(ChartCaptureError, match="Unable to capture"):
        adapter.capture_chart()
    assert application.started_command is None


def test_capture_chart_preserves_window_geometry_and_identity(tmp_path: Path) -> None:
    adapter, application, screen = make_adapter(tmp_path)

    capture = adapter.capture_chart()

    assert application.connected_pid == 1234
    assert application.connected_timeout == 5.0
    assert capture.symbol == "XAUUSD."
    assert capture.timeframe == "Weekly"
    assert capture.capture_scope == "workspace"
    assert capture.viewport.left == 0
    assert capture.viewport.top == 74
    assert capture.viewport.width == 1366
    assert capture.viewport.height == 360
    assert capture.image_png.startswith(b"\x89PNG\r\n\x1a\n")
    assert capture.captured_at.tzinfo is not None
    assert screen.region == FakeRegion(0, 74, 1366, 360)


def test_capture_chart_uses_workspace_instead_of_oversized_chart_child(
    tmp_path: Path,
) -> None:
    chart = FakeWindow(
        name="XAUUSD.,Weekly",
        rectangle=FakeRectangle(-10, 41, 1376, 444),
    )
    main = FakeWindow(
        window_class="MetaQuotes::MetaTrader::5.00",
        children=[chart],
    )
    adapter, _, screen = make_adapter(tmp_path, main_windows=[main])

    capture = adapter.capture_chart()

    assert capture.symbol == "XAUUSD."
    assert capture.timeframe == "Weekly"
    assert capture.viewport.left == 0
    assert capture.viewport.top == 74
    assert capture.viewport.width == 1366
    assert capture.viewport.height == 360
    assert screen.region == FakeRegion(left=0, top=74, width=1366, height=360)


def test_capture_chart_selects_the_only_visible_chart(tmp_path: Path) -> None:
    hidden_chart = FakeWindow(name="EURUSD,H1", visible=False)
    non_window = FakeWindow(name="EURUSD,H1", control_type="Pane")
    chart = FakeWindow(name="[GBPUSD.a,H4]")
    main = FakeWindow(
        window_class="MetaQuotes::MetaTrader::5.00",
        children=[hidden_chart, non_window, chart],
    )
    adapter, _, _ = make_adapter(tmp_path, main_windows=[main])

    capture = adapter.capture_chart()

    assert capture.symbol == "GBPUSD.a"
    assert capture.timeframe == "H4"


def test_capture_chart_rejects_concurrent_capture_transaction(
    tmp_path: Path,
) -> None:
    adapter, _, screen = make_adapter(tmp_path)

    with (
        chart_capture_module._CAPTURE_LOCK,
        pytest.raises(
            ChartCaptureError,
            match="already in progress",
        ),
    ):
        adapter.capture_chart()

    assert screen.region is None


@pytest.mark.parametrize("window_state", ["hidden", "minimized"])
def test_capture_chart_rejects_window_state_change_during_capture(
    tmp_path: Path,
    window_state: str,
) -> None:
    adapter, application, screen = make_adapter(tmp_path)
    main_window = application.windows()[0]
    original_grab = screen.grab

    def change_window_state(region: FakeRegion) -> FakeScreenshot:
        screenshot = original_grab(region)
        if window_state == "hidden":
            main_window._visible = False
        else:
            main_window._minimized = True
        return screenshot

    screen.grab = change_window_state

    with pytest.raises(ChartCaptureError, match="no longer visible and restored"):
        adapter.capture_chart()


def test_capture_timestamp_is_recorded_after_mss_returns(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    adapter, _, screen = make_adapter(tmp_path)
    expected = datetime(2026, 12, 27, tzinfo=UTC)

    class CaptureClock:
        @staticmethod
        def now(tz: object) -> datetime:
            assert tz is UTC
            assert screen.region is not None
            return expected

    monkeypatch.setattr(chart_capture_module, "datetime", CaptureClock)

    capture = adapter.capture_chart()

    assert capture.captured_at == expected


def test_capture_chart_rejects_occlusion_before_grabbing_pixels(
    tmp_path: Path,
) -> None:
    adapter, _, screen = make_adapter(
        tmp_path,
        occlusion_probe=lambda _handle, _viewport: False,
    )

    with pytest.raises(ChartCaptureError, match="occluded"):
        adapter.capture_chart()

    assert screen.region is None


def test_capture_chart_discards_pixels_if_occlusion_changes_during_capture(
    tmp_path: Path,
) -> None:
    probe_results = iter([True, False])
    adapter, _, screen = make_adapter(
        tmp_path,
        occlusion_probe=lambda _handle, _viewport: next(probe_results),
    )

    with pytest.raises(ChartCaptureError, match="became occluded"):
        adapter.capture_chart()

    assert screen.region is not None


def test_capture_chart_rejects_child_popup_that_appears_during_capture(
    tmp_path: Path,
) -> None:
    chart = FakeWindow(name="XAUUSD.,Weekly", handle=101)
    main = FakeWindow(
        name="MT5",
        window_class="MetaQuotes::MetaTrader::5.00",
        children=[chart],
    )
    adapter, _, screen = make_adapter(tmp_path, main_windows=[main])
    original_grab = screen.grab

    def add_popup(region: FakeRegion) -> FakeScreenshot:
        main._children.append(
            FakeWindow(
                name="Popup",
                control_type="ToolTip",
                handle=303,
                rectangle=FakeRectangle(150, 150, 260, 260),
            )
        )
        return original_grab(region)

    screen.grab = add_popup

    with pytest.raises(ChartCaptureError, match="child popup appeared"):
        adapter.capture_chart()


def test_capture_chart_rejects_child_overlay_with_invalid_bounds(
    tmp_path: Path,
) -> None:
    chart = FakeWindow(name="XAUUSD.,Weekly", handle=101)
    popup = FakeWindow(
        name="Malformed popup",
        control_type="Dialog",
        handle=303,
        rectangle=FakeRectangle(150, 150, 150, 260),
    )
    main = FakeWindow(
        name="MT5",
        window_class="MetaQuotes::MetaTrader::5.00",
        children=[chart, popup],
    )
    adapter, _, screen = make_adapter(tmp_path, main_windows=[main])

    with pytest.raises(ChartCaptureError, match="child popup"):
        adapter.capture_chart()

    assert screen.region is None


def test_capture_chart_rejects_visible_child_popup_over_workspace(
    tmp_path: Path,
) -> None:
    chart = FakeWindow(name="XAUUSD.,Weekly", handle=101)
    popup = FakeWindow(
        name="Context menu",
        control_type="Menu",
        handle=303,
        rectangle=FakeRectangle(150, 150, 260, 260),
    )
    main = FakeWindow(
        name="MT5",
        window_class="MetaQuotes::MetaTrader::5.00",
        children=[chart, popup],
    )
    adapter, _, screen = make_adapter(tmp_path, main_windows=[main])

    with pytest.raises(ChartCaptureError, match="child popup"):
        adapter.capture_chart()

    assert screen.region is None


def test_capture_chart_ignores_hidden_child_popup(
    tmp_path: Path,
) -> None:
    chart = FakeWindow(name="XAUUSD.,Weekly", handle=101)
    popup = FakeWindow(
        name="Hidden menu",
        control_type="Menu",
        visible=False,
        handle=303,
        rectangle=FakeRectangle(150, 150, 260, 260),
    )
    main = FakeWindow(
        name="MT5",
        window_class="MetaQuotes::MetaTrader::5.00",
        children=[chart, popup],
    )
    adapter, _, _ = make_adapter(tmp_path, main_windows=[main])

    capture = adapter.capture_chart()

    assert capture.symbol == "XAUUSD."


def test_capture_chart_ignores_child_popup_outside_workspace(
    tmp_path: Path,
) -> None:
    chart = FakeWindow(name="XAUUSD.,Weekly", handle=101)
    popup = FakeWindow(
        name="Detached menu",
        control_type="Menu",
        handle=303,
        rectangle=FakeRectangle(1500, 150, 1600, 260),
    )
    main = FakeWindow(
        name="MT5",
        window_class="MetaQuotes::MetaTrader::5.00",
        children=[chart, popup],
    )
    adapter, _, _ = make_adapter(tmp_path, main_windows=[main])

    capture = adapter.capture_chart()

    assert capture.symbol == "XAUUSD."


def test_capture_chart_rejects_multiple_charts_even_when_one_is_focused(
    tmp_path: Path,
) -> None:
    first = FakeWindow(name="EURUSD,H1")
    focused = FakeWindow(name="XAUUSD.,D1", focused=True)
    main = FakeWindow(
        window_class="MetaQuotes::MetaTrader::5.00",
        children=[first, focused],
    )
    adapter, _, _ = make_adapter(tmp_path, main_windows=[main])

    with pytest.raises(ChartCaptureError, match="exactly one visible chart identity"):
        adapter.capture_chart()


@pytest.mark.parametrize(
    ("main_windows", "expected_message"),
    [
        (
            [],
            "Timed out waiting for an MT5 main window matching the configured executable",
        ),
        (
            [FakeWindow()],
            "Timed out waiting for an MT5 main window matching the configured executable",
        ),
        (
            [
                FakeWindow(window_class="MetaQuotes::MetaTrader::5.00"),
                FakeWindow(window_class="MetaQuotes::MetaTrader::5.00"),
            ],
            "exactly one visible MetaTrader main window",
        ),
    ],
)
def test_capture_chart_rejects_missing_or_ambiguous_main_window(
    tmp_path: Path, main_windows: list[FakeWindow], expected_message: str
) -> None:
    adapter, _, _ = make_adapter(tmp_path, main_windows=main_windows, timeout_seconds=0.01)

    with pytest.raises(ChartCaptureError, match=expected_message):
        adapter.capture_chart()


def test_capture_chart_rejects_chart_ambiguity_without_unique_focus(tmp_path: Path) -> None:
    main = FakeWindow(
        window_class="MetaQuotes::MetaTrader::5.00",
        children=[FakeWindow(name="EURUSD,H1"), FakeWindow(name="XAUUSD.,D1")],
    )
    adapter, _, _ = make_adapter(tmp_path, main_windows=[main])

    with pytest.raises(ChartCaptureError, match="exactly one visible chart identity"):
        adapter.capture_chart()


def test_capture_chart_rejects_no_readable_chart(tmp_path: Path) -> None:
    main = FakeWindow(
        window_class="MetaQuotes::MetaTrader::5.00",
        children=[FakeWindow(name="unlabelled chart")],
    )
    adapter, _, _ = make_adapter(tmp_path, main_windows=[main])

    with pytest.raises(ChartCaptureError, match="No visible chart"):
        adapter.capture_chart()


def test_capture_chart_discards_image_when_workspace_geometry_changes_during_capture(
    tmp_path: Path,
) -> None:
    adapter, application, screen = make_adapter(tmp_path)
    main = application.windows()[0]
    workspace = next(child for child in main._children if child.element_info.name == "Workspace")

    def change_workspace(_: FakeRegion) -> FakeScreenshot:
        workspace._rectangle = FakeRectangle(0, 74, 1367, 434)
        return screen.screenshot

    screen.grab = change_workspace  # type: ignore[method-assign]

    with pytest.raises(ChartCaptureError, match="geometry changed during capture"):
        adapter.capture_chart()


def test_capture_chart_discards_image_when_chart_identity_changes_during_capture(
    tmp_path: Path,
) -> None:
    adapter, application, screen = make_adapter(tmp_path)
    main = application.windows()[0]
    chart = next(child for child in main._children if child.element_info.control_type == "Window")

    def change_identity(_: FakeRegion) -> FakeScreenshot:
        chart.element_info = FakeElementInfo("Window", "EURUSD,H1")
        return screen.screenshot

    screen.grab = change_identity  # type: ignore[method-assign]

    with pytest.raises(ChartCaptureError, match="identity changed during capture"):
        adapter.capture_chart()


def test_capture_chart_rejects_missing_terminal_executable(tmp_path: Path) -> None:
    adapter, _, _ = make_adapter(tmp_path)
    adapter._terminal_path = tmp_path / "missing.exe"

    with pytest.raises(ChartCaptureError, match="does not exist"):
        adapter.capture_chart()


def test_capture_chart_rejects_mss_dimension_mismatch(tmp_path: Path) -> None:
    adapter, _, _ = make_adapter(
        tmp_path,
        screenshot=FakeScreenshot(b"rgb", FakeSize(603, 361)),
    )

    with pytest.raises(ChartCaptureError, match="dimensions different"):
        adapter.capture_chart()


def test_capture_chart_rejects_valid_signature_but_short_png(tmp_path: Path) -> None:
    adapter, _, _ = make_adapter(
        tmp_path,
        png=chart_capture_module._PNG_SIGNATURE + b"short",
    )

    with pytest.raises(ChartCaptureError, match="valid RGB PNG"):
        adapter.capture_chart()


@pytest.mark.parametrize(
    ("offset", "replacement"),
    [(8, b"\x00\x00\x00\x0c"), (12, b"JHDR")],
)
def test_capture_chart_rejects_invalid_ihdr_header(
    tmp_path: Path,
    offset: int,
    replacement: bytes,
) -> None:
    image_png = bytearray(_make_png(1366, 360))
    image_png[offset : offset + 4] = replacement
    adapter, _, _ = make_adapter(tmp_path, png=bytes(image_png))

    with pytest.raises(ChartCaptureError, match="valid RGB PNG"):
        adapter.capture_chart()


def test_capture_chart_rejects_truncated_chunk_header(tmp_path: Path) -> None:
    adapter, _, _ = make_adapter(tmp_path, png=_make_png(1366, 360)[:-1])

    with pytest.raises(ChartCaptureError, match="valid RGB PNG"):
        adapter.capture_chart()


def test_capture_chart_rejects_chunk_length_beyond_buffer(tmp_path: Path) -> None:
    image_png = bytearray(_make_png(1366, 360))
    idat_type_offset = image_png.index(b"IDAT")
    struct.pack_into(">I", image_png, idat_type_offset - 4, 0xFFFFFFFF)
    adapter, _, _ = make_adapter(tmp_path, png=bytes(image_png))

    with pytest.raises(ChartCaptureError, match="valid RGB PNG"):
        adapter.capture_chart()


def test_capture_chart_rejects_duplicate_ihdr_chunk(tmp_path: Path) -> None:
    image_png = _make_png(1366, 360)
    idat_type_offset = image_png.index(b"IDAT")
    idat_length = struct.unpack_from(">I", image_png, idat_type_offset - 4)[0]
    idat_start = idat_type_offset + 4
    idat_end = idat_start + idat_length
    ihdr = image_png[8 : idat_type_offset - 4]
    idat = image_png[idat_type_offset - 4 : idat_end + 4]
    iend = image_png[idat_end + 4 :]
    duplicate_ihdr = image_png[:8] + ihdr + ihdr + idat + iend
    adapter, _, _ = make_adapter(tmp_path, png=duplicate_ihdr)

    with pytest.raises(ChartCaptureError, match="valid RGB PNG"):
        adapter.capture_chart()


def test_capture_chart_rejects_png_without_idat_chunk(tmp_path: Path) -> None:
    image_png = _make_png(1366, 360)
    idat_type_offset = image_png.index(b"IDAT")
    idat_length = struct.unpack_from(">I", image_png, idat_type_offset - 4)[0]
    idat_start = idat_type_offset + 4
    idat_end = idat_start + idat_length
    without_idat = image_png[: idat_type_offset - 4] + image_png[idat_end + 4 :]
    adapter, _, _ = make_adapter(tmp_path, png=without_idat)

    with pytest.raises(ChartCaptureError, match="valid RGB PNG"):
        adapter.capture_chart()


def test_capture_chart_rejects_png_with_trailing_bytes_after_iend(tmp_path: Path) -> None:
    adapter, _, _ = make_adapter(tmp_path, png=_make_png(1366, 360) + b"trailing")

    with pytest.raises(ChartCaptureError, match="valid RGB PNG"):
        adapter.capture_chart()


def test_capture_chart_rejects_nonzero_iend_chunk_length(tmp_path: Path) -> None:
    image_png = _make_png(1366, 360)
    idat_type_offset = image_png.index(b"IDAT")
    idat_length = struct.unpack_from(">I", image_png, idat_type_offset - 4)[0]
    idat_end = idat_type_offset + 4 + idat_length
    iend_start = idat_end + 4
    malformed = image_png[:iend_start] + _png_chunk(b"IEND", b"x")
    adapter, _, _ = make_adapter(tmp_path, png=malformed)

    with pytest.raises(ChartCaptureError, match="valid RGB PNG"):
        adapter.capture_chart()


@pytest.mark.parametrize("missing_module", ["cv2", "numpy"])
def test_capture_chart_fails_closed_when_png_dependencies_are_missing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    missing_module: str,
) -> None:
    adapter, _, _ = make_adapter(tmp_path, png=_make_png(1366, 360))
    original_import = builtins.__import__

    def guarded_import(name: str, *args: object, **kwargs: object) -> object:
        if name == missing_module:
            raise ImportError(f"{missing_module} unavailable")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    with pytest.raises(ChartCaptureError, match="locked OpenCV and NumPy"):
        adapter.capture_chart()


def test_capture_chart_rejects_opencv_decoder_exception(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    adapter, _, _ = make_adapter(tmp_path)

    def fail_decode(*_args: object, **_kwargs: object) -> object:
        raise cv2.error("decoder failed")

    monkeypatch.setattr(cv2, "imdecode", fail_decode)

    with pytest.raises(ChartCaptureError, match="valid RGB PNG"):
        adapter.capture_chart()


@pytest.mark.parametrize(
    "decoded",
    [None, np.empty((0, 0, 3), dtype=np.uint8)],
)
def test_capture_chart_rejects_empty_decoded_image(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    decoded: np.ndarray | None,
) -> None:
    adapter, _, _ = make_adapter(tmp_path)
    monkeypatch.setattr(cv2, "imdecode", lambda *_args: decoded)

    with pytest.raises(ChartCaptureError, match="valid RGB PNG"):
        adapter.capture_chart()


@pytest.mark.parametrize(
    "decoded_shape",
    [(359, 1366, 3), (360, 1365, 3), (360, 1366, 4), (360, 1366)],
)
def test_capture_chart_rejects_decoded_image_shape_mismatch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    decoded_shape: tuple[int, ...],
) -> None:
    adapter, _, _ = make_adapter(tmp_path)
    monkeypatch.setattr(
        cv2,
        "imdecode",
        lambda *_args: np.zeros(decoded_shape, dtype=np.uint8),
    )

    with pytest.raises(ChartCaptureError, match="valid RGB PNG"):
        adapter.capture_chart()


def test_mss_to_png_output_passes_strict_capture_validation() -> None:
    image_png = to_png(bytes(1366 * 360 * 3), (1366, 360))

    assert chart_capture_module._validate_png_image(image_png, 1366, 360)


def test_capture_chart_rejects_png_with_corrupt_chunk_crc(tmp_path: Path) -> None:
    corrupted = bytearray(_make_png(1366, 360))
    corrupted[-1] ^= 0x01
    adapter, _, _ = make_adapter(tmp_path, png=bytes(corrupted))

    with pytest.raises(ChartCaptureError, match="valid RGB PNG"):
        adapter.capture_chart()


def test_capture_chart_rejects_png_with_mismatched_ihdr_dimensions(tmp_path: Path) -> None:
    adapter, _, _ = make_adapter(tmp_path, png=_make_png(1365, 360))

    with pytest.raises(ChartCaptureError, match="matching dimensions"):
        adapter.capture_chart()


def test_capture_chart_rejects_png_without_iend_chunk(tmp_path: Path) -> None:
    truncated = _make_png(1366, 360)[:-12]
    adapter, _, _ = make_adapter(tmp_path, png=truncated)

    with pytest.raises(ChartCaptureError, match="valid RGB PNG"):
        adapter.capture_chart()


def test_capture_chart_rejects_grayscale_png(tmp_path: Path) -> None:
    adapter, _, _ = make_adapter(tmp_path, png=_make_png(1366, 360, grayscale=True))

    with pytest.raises(ChartCaptureError, match="RGB PNG"):
        adapter.capture_chart()


def test_capture_chart_rejects_png_with_non_contiguous_idat_chunks(tmp_path: Path) -> None:
    image_png = _make_png(1366, 360)
    idat_type_offset = image_png.index(b"IDAT")
    idat_length = struct.unpack_from(">I", image_png, idat_type_offset - 4)[0]
    idat_start = idat_type_offset + 4
    idat_end = idat_start + idat_length
    idat_data = image_png[idat_start:idat_end]
    split = len(idat_data) // 2

    ihdr = image_png[8 : idat_type_offset - 4]
    iend = image_png[idat_end + 4 :]
    non_contiguous = (
        image_png[:8]
        + ihdr
        + _png_chunk(b"IDAT", idat_data[:split])
        + _png_chunk(b"tEXt", b"k\x00v")
        + _png_chunk(b"IDAT", idat_data[split:])
        + iend
    )
    adapter, _, _ = make_adapter(tmp_path, png=non_contiguous)

    with pytest.raises(ChartCaptureError, match="valid RGB PNG"):
        adapter.capture_chart()


def test_capture_chart_rejects_corrupt_idat_payload_even_with_valid_crc(
    tmp_path: Path,
) -> None:
    image_png = bytearray(_make_png(1366, 360))
    idat_type_offset = image_png.index(b"IDAT")
    idat_length = struct.unpack_from(">I", image_png, idat_type_offset - 4)[0]
    idat_start = idat_type_offset + 4
    idat_end = idat_start + idat_length
    image_png[idat_start] ^= 0xFF
    crc = zlib.crc32(image_png[idat_type_offset:idat_end]) & 0xFFFFFFFF
    struct.pack_into(">I", image_png, idat_end, crc)
    adapter, _, _ = make_adapter(tmp_path, png=bytes(image_png))

    with pytest.raises(ChartCaptureError, match="valid RGB PNG"):
        adapter.capture_chart()


def test_capture_chart_rejects_invalid_png_encoder_output(tmp_path: Path) -> None:
    adapter, _, _ = make_adapter(tmp_path, png=b"not-a-png")

    with pytest.raises(ChartCaptureError, match="valid RGB PNG"):
        adapter.capture_chart()


def test_capture_chart_wraps_unexpected_capture_errors(tmp_path: Path) -> None:
    adapter, _, screen = make_adapter(tmp_path)

    def fail_grab(_: FakeRegion) -> FakeScreenshot:
        raise OSError("display unavailable")

    screen.grab = fail_grab  # type: ignore[method-assign]

    with pytest.raises(ChartCaptureError, match="Unable to capture"):
        adapter.capture_chart()


@pytest.mark.parametrize("timeout", [0.0, -1.0, float("inf"), float("nan")])
def test_adapter_requires_finite_positive_timeout(tmp_path: Path, timeout: float) -> None:
    terminal = tmp_path / "terminal64.exe"
    terminal.touch()

    with pytest.raises(ValueError, match="finite and positive"):
        WindowsChartCaptureAdapter(
            terminal,
            timeout_seconds=timeout,
            application_factory=cast("object", lambda **_: None),  # type: ignore[arg-type]
            screen_factory=cast("object", lambda: None),  # type: ignore[arg-type]
            png_encoder=cast("object", lambda *_: b""),  # type: ignore[arg-type]
            region_factory=cast("object", lambda **_: None),  # type: ignore[arg-type]
        )


def test_adapter_loads_real_optional_dependencies_when_not_injected(
    tmp_path: Path,
) -> None:
    terminal = tmp_path / "terminal64.exe"
    terminal.touch()

    adapter = WindowsChartCaptureAdapter(terminal)

    assert adapter._terminal_path == terminal


def test_adapter_reports_missing_optional_dependencies(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    terminal = tmp_path / "terminal64.exe"
    terminal.touch()
    original_import = builtins.__import__

    def unavailable_import(name: str, *args: object, **kwargs: object) -> object:
        if name == "mss":
            raise ImportError("MSS unavailable")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", unavailable_import)

    with pytest.raises(ChartCaptureError, match="optional desktop dependencies"):
        WindowsChartCaptureAdapter(terminal)


@pytest.mark.parametrize("title", [",H1", "EURUSD,"])
def test_capture_chart_rejects_empty_chart_identity(tmp_path: Path, title: str) -> None:
    main = FakeWindow(
        window_class="MetaQuotes::MetaTrader::5.00",
        children=[FakeWindow(name=title)],
    )
    adapter, _, _ = make_adapter(tmp_path, main_windows=[main])

    with pytest.raises(ChartCaptureError, match="No visible chart"):
        adapter.capture_chart()


def test_capture_chart_rejects_minimized_main_window(tmp_path: Path) -> None:
    minimized_main = FakeWindow(window_class="MetaQuotes::MetaTrader::5.00", minimized=True)
    adapter, _, _ = make_adapter(tmp_path, main_windows=[minimized_main])
    with pytest.raises(ChartCaptureError, match="main window is minimized"):
        adapter.capture_chart()


def test_capture_chart_rejects_hidden_main_window(tmp_path: Path) -> None:
    hidden_main = FakeWindow(
        window_class="MetaQuotes::MetaTrader::5.00",
        visible=False,
    )
    adapter, _, _ = make_adapter(tmp_path, main_windows=[hidden_main], timeout_seconds=0.01)

    with pytest.raises(
        ChartCaptureError,
        match="Timed out waiting for the visible MetaTrader main window",
    ):
        adapter.capture_chart()


@pytest.mark.parametrize(
    "screenshot",
    [
        FakeScreenshot(b"rgb", FakeSize(1366, 359)),
        FakeScreenshot(b"rgb", FakeSize(1365, 360)),
    ],
)
def test_capture_chart_rejects_each_dimension_mismatch(
    tmp_path: Path, screenshot: FakeScreenshot
) -> None:
    adapter, _, _ = make_adapter(tmp_path, screenshot=screenshot)

    with pytest.raises(ChartCaptureError, match="dimensions different"):
        adapter.capture_chart()


def test_capture_chart_rejects_missing_physical_monitor_bounds(tmp_path: Path) -> None:
    screen = FakeScreen(
        FakeScreenshot(b"rgb", FakeSize(1366, 360)),
        [{"left": 0, "top": 0, "width": 1920, "height": 1080}],
    )
    adapter, _, _ = make_adapter(tmp_path, screen=screen)

    with pytest.raises(ChartCaptureError, match="individual physical monitor bounds"):
        adapter.capture_chart()

    assert screen.region is None


def test_capture_chart_accepts_negative_coordinates_on_a_physical_monitor(
    tmp_path: Path,
) -> None:
    monitors = [
        {"left": -1920, "top": 0, "width": 3840, "height": 1080},
        {"left": -1920, "top": 0, "width": 1920, "height": 1080},
        {"left": 0, "top": 0, "width": 1920, "height": 1080},
    ]
    workspace = FakeRectangle(-1600, 74, -234, 434)
    screen = FakeScreen(FakeScreenshot(b"rgb", FakeSize(1366, 360)), monitors)
    adapter, _, _ = make_adapter(
        tmp_path,
        workspace_rectangle=workspace,
        screen=screen,
    )

    capture = adapter.capture_chart()

    assert capture.viewport.left == -1600
    assert screen.region is not None
    assert screen.region.left == -1600


def test_capture_chart_rejects_workspace_spanning_physical_monitors(
    tmp_path: Path,
) -> None:
    monitors = [
        {"left": 0, "top": 0, "width": 3840, "height": 1080},
        {"left": 0, "top": 0, "width": 1920, "height": 1080},
        {"left": 1920, "top": 0, "width": 1920, "height": 1080},
    ]
    screen = FakeScreen(FakeScreenshot(b"rgb", FakeSize(500, 360)), monitors)
    adapter, _, _ = make_adapter(
        tmp_path,
        workspace_rectangle=FakeRectangle(1600, 74, 2100, 434),
        screenshot=FakeScreenshot(b"rgb", FakeSize(500, 360)),
        screen=screen,
    )

    with pytest.raises(ChartCaptureError, match="exactly one physical monitor"):
        adapter.capture_chart()

    assert screen.region is None


def test_capture_chart_rejects_missing_workspace(tmp_path: Path) -> None:
    adapter, application, _ = make_adapter(tmp_path)
    main = application.windows()[0]
    main._children = [
        control for control in main._children if control.element_info.name != "Workspace"
    ]

    with pytest.raises(ChartCaptureError, match="exactly one visible MetaTrader chart workspace"):
        adapter.capture_chart()


def test_capture_chart_rejects_ambiguous_workspaces(tmp_path: Path) -> None:
    adapter, application, _ = make_adapter(tmp_path)
    main = application.windows()[0]
    main._children.append(FakeWindow(name="Workspace", control_type="Pane"))

    with pytest.raises(ChartCaptureError, match="exactly one visible MetaTrader chart workspace"):
        adapter.capture_chart()


@pytest.mark.parametrize("missing_factory", ["application", "screen", "encoder", "region"])
def test_adapter_fills_only_missing_optional_factory(tmp_path: Path, missing_factory: str) -> None:
    base, _, _ = make_adapter(tmp_path)
    terminal = tmp_path / "terminal64.exe"

    if missing_factory == "application":
        adapter = WindowsChartCaptureAdapter(
            terminal,
            screen_factory=base._screen_factory,
            png_encoder=base._png_encoder,
            region_factory=base._region_factory,
        )
    elif missing_factory == "screen":
        adapter = WindowsChartCaptureAdapter(
            terminal,
            application_factory=base._application_factory,
            png_encoder=base._png_encoder,
            region_factory=base._region_factory,
        )
    elif missing_factory == "encoder":
        adapter = WindowsChartCaptureAdapter(
            terminal,
            application_factory=base._application_factory,
            screen_factory=base._screen_factory,
            region_factory=base._region_factory,
        )
    else:
        adapter = WindowsChartCaptureAdapter(
            terminal,
            application_factory=base._application_factory,
            screen_factory=base._screen_factory,
            png_encoder=base._png_encoder,
        )

    assert adapter._application_factory is not None
    assert adapter._screen_factory is not None
    assert adapter._png_encoder is not None
    assert adapter._region_factory is not None
