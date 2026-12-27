from __future__ import annotations

import builtins
from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from pathlib import Path

import pytest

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
        window_class: str = "ChartWindow",
        handle: int = 101,
        rectangle: FakeRectangle = FakeRectangle(12, 76, 616, 437),
        children: list[FakeWindow] | None = None,
    ) -> None:
        self.element_info = FakeElementInfo(control_type, name)
        self.handle = handle
        self._visible = visible
        self._focused = focused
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

    def rectangle(self) -> FakeRectangle:
        return self._rectangle


class FakeProcessNotFoundError(Exception):
    pass


class FakeWindowPlacementApi:
    def __init__(
        self,
        *,
        placements: dict[
            int, tuple[int, int, tuple[int, int], tuple[int, int], tuple[int, int, int, int]]
        ],
        visible_handles: set[int],
    ) -> None:
        self.placements = placements
        self.visible_handles = visible_handles
        self.visibility_results: list[bool] = []
        self.ignore_maximize = False
        self.set_calls: list[tuple[int, int]] = []

    def is_window_visible(self, handle: int) -> bool:
        if self.visibility_results:
            return self.visibility_results.pop(0)
        return handle in self.visible_handles

    def get_window_placement(
        self, handle: int
    ) -> tuple[int, int, tuple[int, int], tuple[int, int], tuple[int, int, int, int]]:
        return self.placements[handle]

    def set_window_placement(
        self,
        handle: int,
        placement: tuple[int, int, tuple[int, int], tuple[int, int], tuple[int, int, int, int]],
    ) -> None:
        self.set_calls.append((handle, placement[1]))
        if not (self.ignore_maximize and placement[1] == 3):
            self.placements[handle] = placement


class FakeApplication:
    def __init__(self, windows: list[FakeWindow]) -> None:
        self._windows = windows
        self.connected_path: str | None = None
        self.connected_timeout: float | None = None
        self.connect_error: Exception | None = None
        self.started_command: str | None = None
        self.started_timeout: float | None = None
        self.start_error: Exception | None = None
        self.window_results: list[list[FakeWindow]] = []

    def connect(self, *, path: str, timeout: float) -> None:
        self.connected_path = path
        self.connected_timeout = timeout
        if self.connect_error is not None:
            raise self.connect_error

    def start(self, cmd_line: str, timeout: float) -> FakeApplication:
        self.started_command = cmd_line
        self.started_timeout = timeout
        if self.start_error is not None:
            raise self.start_error
        return self

    def windows(self) -> list[FakeWindow]:
        if self.window_results:
            result = self.window_results.pop(0)
            if self.window_results:
                return result
            self._windows = result
        return self._windows


class FakeScreen:
    def __init__(self, screenshot: FakeScreenshot) -> None:
        self.screenshot = screenshot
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
    png: bytes = b"\x89PNG\r\n\x1a\nencoded-image",
    screen: FakeScreen | None = None,
    connect_error: Exception | None = None,
    start_error: Exception | None = None,
    process_not_found_error: type[Exception] | None = FakeProcessNotFoundError,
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
    placement_api = FakeWindowPlacementApi(
        placements={
            window.handle: (
                0,
                1,
                (-32000, -32000),
                (-1, -1),
                (220, 41, 1100, 735),
            )
            for window in selected_main_windows
        },
        visible_handles={window.handle for window in selected_main_windows if window._visible},
    )
    application.connect_error = connect_error
    application.start_error = start_error
    capture_screen = screen or FakeScreen(screenshot)

    def application_factory(*, backend: str) -> FakeApplication:
        assert backend == "uia"
        return application

    def screen_factory() -> FakeScreen:
        return capture_screen

    def png_encoder(rgb: bytes, size: FakeSize) -> bytes:
        assert rgb == screenshot.rgb
        assert size == screenshot.size
        return png

    def region_factory(*, left: int, top: int, width: int, height: int) -> FakeRegion:
        return FakeRegion(left, top, width, height)

    adapter = WindowsChartCaptureAdapter(
        terminal,
        timeout_seconds=timeout_seconds,
        application_factory=cast("object", application_factory),  # type: ignore[arg-type]
        screen_factory=cast("object", screen_factory),  # type: ignore[arg-type]
        png_encoder=cast("object", png_encoder),  # type: ignore[arg-type]
        region_factory=cast("object", region_factory),  # type: ignore[arg-type]
        process_not_found_error=process_not_found_error,
        window_placement_api=placement_api,
    )
    return adapter, application, capture_screen


def test_capture_chart_starts_terminal_when_process_is_not_found(tmp_path: Path) -> None:
    adapter, application, _ = make_adapter(
        tmp_path,
        connect_error=FakeProcessNotFoundError("terminal is closed"),
    )

    capture = adapter.capture_chart()

    assert capture.symbol == "XAUUSD."
    assert application.started_command == str(tmp_path / "terminal64.exe")
    assert application.started_timeout == 5.0


def test_capture_chart_waits_for_main_window_after_terminal_start(tmp_path: Path) -> None:
    adapter, application, _ = make_adapter(
        tmp_path,
        connect_error=FakeProcessNotFoundError("terminal is closed"),
    )
    expected_windows = application.windows()
    application.window_results = [[], expected_windows]

    capture = adapter.capture_chart()

    assert capture.symbol == "XAUUSD."
    assert application.started_command == str(tmp_path / "terminal64.exe")


def test_capture_chart_times_out_when_main_window_never_appears(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    adapter, application, _ = make_adapter(
        tmp_path,
        connect_error=FakeProcessNotFoundError("terminal is closed"),
        timeout_seconds=0.25,
    )
    application.window_results = [[], [], [], []]
    clock = [0.0]
    monkeypatch.setattr(chart_capture_module.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(
        chart_capture_module.time,
        "sleep",
        lambda duration: clock.__setitem__(0, clock[0] + duration),
    )

    with pytest.raises(
        ChartCaptureError, match="Timed out waiting for the visible MetaTrader main window"
    ):
        adapter.capture_chart()

    assert application.started_command == str(tmp_path / "terminal64.exe")


def test_capture_chart_fails_closed_without_process_error_classifier(tmp_path: Path) -> None:
    adapter, application, _ = make_adapter(
        tmp_path,
        connect_error=FakeProcessNotFoundError("terminal is closed"),
        process_not_found_error=None,
    )

    with pytest.raises(ChartCaptureError, match="Unable to capture"):
        adapter.capture_chart()

    assert application.started_command is None


def test_capture_chart_does_not_start_terminal_for_other_connection_errors(
    tmp_path: Path,
) -> None:
    adapter, application, _ = make_adapter(
        tmp_path,
        connect_error=RuntimeError("UI automation unavailable"),
    )

    with pytest.raises(ChartCaptureError, match="Unable to capture"):
        adapter.capture_chart()

    assert application.started_command is None


def test_capture_chart_reports_terminal_start_failure(tmp_path: Path) -> None:
    adapter, application, _ = make_adapter(
        tmp_path,
        connect_error=FakeProcessNotFoundError("terminal is closed"),
        start_error=OSError("process creation failed"),
    )

    with pytest.raises(ChartCaptureError, match="Unable to capture"):
        adapter.capture_chart()

    assert application.started_command == str(tmp_path / "terminal64.exe")


def test_capture_chart_preserves_window_geometry_and_identity(tmp_path: Path) -> None:
    adapter, application, screen = make_adapter(tmp_path)

    capture = adapter.capture_chart()

    assert application.connected_path == str(tmp_path / "terminal64.exe")
    assert application.connected_timeout == 5.0
    assert capture.symbol == "XAUUSD."
    assert capture.timeframe == "Weekly"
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
        ([], "Timed out waiting for the visible MetaTrader main window"),
        ([FakeWindow()], "Timed out waiting for the visible MetaTrader main window"),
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


def test_capture_chart_rejects_invalid_png_encoder_output(tmp_path: Path) -> None:
    adapter, _, _ = make_adapter(tmp_path, png=b"not-a-png")

    with pytest.raises(ChartCaptureError, match="valid PNG"):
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
            window_placement_api=FakeWindowPlacementApi(
                placements={101: (0, 1, (0, 0), (0, 0), (0, 0, 100, 100))},
                visible_handles={101},
            ),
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


def test_adapter_reports_missing_pywin32_window_placement_api(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    terminal = tmp_path / "terminal64.exe"
    terminal.touch()
    original_import = builtins.__import__

    def unavailable_import(name: str, *args: object, **kwargs: object) -> object:
        if name == "win32gui":
            raise ImportError("pywin32 unavailable")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", unavailable_import)

    with pytest.raises(ChartCaptureError, match="pywin32 window-placement API"):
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


def test_capture_chart_rejects_negative_workspace_origin(tmp_path: Path) -> None:
    main = FakeWindow(
        window_class="MetaQuotes::MetaTrader::5.00",
        children=[FakeWindow(name="XAUUSD.,Weekly")],
    )
    adapter, _, _ = make_adapter(
        tmp_path,
        main_windows=[main],
        workspace_rectangle=FakeRectangle(-1, 74, 1366, 434),
    )

    with pytest.raises(ChartCaptureError, match="Unable to capture"):
        adapter.capture_chart()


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


@pytest.mark.parametrize(
    "missing_factory",
    ["application", "screen", "encoder", "region"],
)
def test_adapter_fills_only_missing_optional_factory(tmp_path: Path, missing_factory: str) -> None:
    base, _, _ = make_adapter(tmp_path)
    terminal = tmp_path / "terminal64.exe"

    if missing_factory == "application":
        adapter = WindowsChartCaptureAdapter(
            terminal,
            screen_factory=base._screen_factory,
            png_encoder=base._png_encoder,
            region_factory=base._region_factory,
            process_not_found_error=FakeProcessNotFoundError,
            window_placement_api=base._window_placement_api,
        )
    elif missing_factory == "screen":
        adapter = WindowsChartCaptureAdapter(
            terminal,
            application_factory=base._application_factory,
            png_encoder=base._png_encoder,
            region_factory=base._region_factory,
            process_not_found_error=FakeProcessNotFoundError,
            window_placement_api=base._window_placement_api,
        )
    elif missing_factory == "encoder":
        adapter = WindowsChartCaptureAdapter(
            terminal,
            application_factory=base._application_factory,
            screen_factory=base._screen_factory,
            region_factory=base._region_factory,
            process_not_found_error=FakeProcessNotFoundError,
            window_placement_api=base._window_placement_api,
        )
    else:
        adapter = WindowsChartCaptureAdapter(
            terminal,
            application_factory=base._application_factory,
            screen_factory=base._screen_factory,
            png_encoder=base._png_encoder,
            process_not_found_error=FakeProcessNotFoundError,
            window_placement_api=base._window_placement_api,
        )

    assert adapter._application_factory is not None
    assert adapter._screen_factory is not None
    assert adapter._png_encoder is not None
    assert adapter._region_factory is not None
    assert adapter._process_not_found_error is FakeProcessNotFoundError
    if missing_factory != "application":
        assert adapter._application_factory is base._application_factory
    if missing_factory != "screen":
        assert adapter._screen_factory is base._screen_factory
    if missing_factory != "encoder":
        assert adapter._png_encoder is base._png_encoder
    if missing_factory != "region":
        assert adapter._region_factory is base._region_factory


@pytest.mark.parametrize("show_command", [1, 2, 3])
def test_capture_chart_restores_original_window_placement(
    tmp_path: Path, show_command: int
) -> None:
    adapter, _, _ = make_adapter(tmp_path)
    api = cast("FakeWindowPlacementApi", adapter._window_placement_api)
    original = (
        0,
        show_command,
        (-32000, -32000),
        (-1, -1),
        (220, 41, 1100, 735),
    )
    api.placements[101] = original

    adapter.capture_chart()

    assert api.get_window_placement(101) == original
    if show_command == 3:
        assert api.set_calls == []
    else:
        assert api.set_calls == [(101, 3), (101, show_command)]


def test_capture_chart_restores_window_placement_when_capture_fails(
    tmp_path: Path,
) -> None:
    adapter, _, screen = make_adapter(tmp_path)
    api = cast("FakeWindowPlacementApi", adapter._window_placement_api)
    original = api.get_window_placement(101)

    def fail_grab(_: FakeRegion) -> FakeScreenshot:
        raise OSError("display unavailable")

    screen.grab = fail_grab  # type: ignore[method-assign]

    with pytest.raises(ChartCaptureError, match="Unable to capture"):
        adapter.capture_chart()

    assert api.get_window_placement(101) == original
    assert api.set_calls == [(101, 3), (101, 1)]


def test_capture_chart_rejects_window_that_becomes_hidden_before_maximize(
    tmp_path: Path,
) -> None:
    adapter, _, _ = make_adapter(tmp_path)
    api = cast("FakeWindowPlacementApi", adapter._window_placement_api)
    api.visibility_results = [True, False]

    with pytest.raises(ChartCaptureError, match="main window is not visible"):
        adapter.capture_chart()

    assert api.set_calls == []


def test_capture_chart_restores_placement_when_maximize_is_not_applied(
    tmp_path: Path,
) -> None:
    adapter, _, _ = make_adapter(tmp_path)
    api = cast("FakeWindowPlacementApi", adapter._window_placement_api)
    original = api.get_window_placement(101)
    api.ignore_maximize = True

    with pytest.raises(ChartCaptureError, match="did not enter maximized state"):
        adapter.capture_chart()

    assert api.get_window_placement(101) == original
    assert api.set_calls == [(101, 3), (101, 1)]
