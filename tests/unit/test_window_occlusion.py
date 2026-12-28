from __future__ import annotations

import ctypes
from typing import Any

import pytest

from metatrader.adapters.windows import window_occlusion
from metatrader.adapters.windows.window_occlusion import WindowOcclusionProbe
from metatrader.application.ports.chart_interaction import ScreenRect

_VIEWPORT = ScreenRect(left=100, top=100, width=100, height=100)


class FakeWindowApi:
    def __init__(
        self,
        *,
        topmost: list[int] | None = None,
        normal: list[int] | None = None,
        bounds: dict[int, tuple[int, int, int, int] | None] | None = None,
        visible: set[int] | None = None,
        cloaked: set[int] | None = None,
        extra_valid: set[int] | None = None,
    ) -> None:
        self.topmost = topmost or []
        self.normal = normal or []
        self.bounds = bounds or {}
        self.visible = set(self.topmost + self.normal) if visible is None else visible
        self.cloaked = cloaked or set()
        self.valid = set(self.topmost + self.normal) | (extra_valid or set())

    def is_window(self, handle: int) -> bool:
        return handle in self.valid

    def get_top_window(self) -> int | None:
        if self.topmost:
            return self.topmost[0]
        if self.normal:
            return self.normal[0]
        return None

    def get_window(self, handle: int, command: int) -> int | None:
        band = self.topmost if handle in self.topmost else self.normal
        if command == window_occlusion._GW_HWNDFIRST:
            return band[0] if band else None
        if command == window_occlusion._GW_HWNDNEXT:
            if handle not in band:
                return None
            index = band.index(handle)
            return band[index + 1] if index + 1 < len(band) else None
        raise ValueError(f"Unsupported GetWindow command: {command}")

    def is_window_topmost(self, handle: int) -> bool:
        return handle in self.topmost

    def is_window_visible(self, handle: int) -> bool:
        return handle in self.visible

    def is_window_cloaked(self, handle: int) -> bool:
        return handle in self.cloaked

    def get_window_bounds(self, handle: int) -> tuple[int, int, int, int] | None:
        return self.bounds.get(handle)


class CyclicWindowApi(FakeWindowApi):
    def get_window(self, handle: int, command: int) -> int | None:
        if command == window_occlusion._GW_HWNDNEXT:
            return handle
        return super().get_window(handle, command)


class RaisingWindowApi(FakeWindowApi):
    def get_top_window(self) -> int | None:
        raise OSError("z-order query failed")


class TargetBecomesTopmostApi(FakeWindowApi):
    def __init__(self) -> None:
        super().__init__(
            topmost=[1, 20],
            normal=[10],
            bounds={1: (400, 400, 500, 500)},
        )
        self.target_checks = 0

    def is_window_topmost(self, handle: int) -> bool:
        if handle == 20:
            self.target_checks += 1
            return self.target_checks > 1
        return super().is_window_topmost(handle)


class FakeNativeFunction:
    def __init__(self, callback: Any) -> None:
        self.callback = callback
        self.argtypes: object = ()
        self.restype: object = object

    def __call__(self, *arguments: object) -> object:
        return self.callback(*arguments)


class FakeUser32:
    def __init__(
        self,
        *,
        top_window: int | None = 101,
        next_window: int | None = 202,
        style: int = window_occlusion._WS_EX_TOPMOST,
        visible: bool = True,
        rect_success: bool = True,
    ) -> None:
        self.top_window = top_window
        self.next_window = next_window
        self.style = style
        self.visible = visible
        self.rect_success = rect_success
        self.GetTopWindow = FakeNativeFunction(lambda _parent: self.top_window)
        self.GetWindow = FakeNativeFunction(lambda _handle, _command: self.next_window)
        self.IsWindow = FakeNativeFunction(lambda _handle: True)
        self.IsWindowVisible = FakeNativeFunction(lambda _handle: self.visible)
        self.GetWindowLongW = FakeNativeFunction(lambda _handle, _index: self.style)
        self.GetWindowRect = FakeNativeFunction(self._get_window_rect)

    @staticmethod
    def _get_window_rect(_handle: object, pointer: object) -> bool:
        rect = ctypes.cast(
            pointer,
            ctypes.POINTER(window_occlusion._NativeRect),
        ).contents
        rect.left = -40
        rect.top = -20
        rect.right = 300
        rect.bottom = 280
        return True


class FakeDwmApi:
    def __init__(
        self,
        *,
        cloaked: int = 0,
        frame_success: bool = True,
        cloak_success: bool = True,
    ) -> None:
        self.cloaked = cloaked
        self.frame_success = frame_success
        self.cloak_success = cloak_success
        self.DwmGetWindowAttribute = FakeNativeFunction(self._get_attribute)

    def _get_attribute(
        self,
        _handle: object,
        attribute: int,
        pointer: object,
        _size: int,
    ) -> int:
        if attribute == window_occlusion._DWMWA_CLOAKED:
            if not self.cloak_success:
                return 1
            value = ctypes.cast(pointer, ctypes.POINTER(ctypes.c_uint)).contents
            value.value = self.cloaked
            return 0
        if attribute == window_occlusion._DWMWA_EXTENDED_FRAME_BOUNDS:
            if not self.frame_success:
                return 1
            rect = ctypes.cast(
                pointer,
                ctypes.POINTER(window_occlusion._NativeRect),
            ).contents
            rect.left = -10
            rect.top = -5
            rect.right = 250
            rect.bottom = 240
            return 0
        return 1


def test_probe_accepts_unoccluded_non_topmost_target() -> None:
    api = FakeWindowApi(normal=[10, 20], bounds={10: (400, 400, 500, 500)})

    assert WindowOcclusionProbe(api)(20, _VIEWPORT)


def test_probe_rejects_overlapping_topmost_window() -> None:
    api = FakeWindowApi(
        topmost=[1],
        normal=[20],
        bounds={1: (150, 150, 250, 250)},
    )

    assert not WindowOcclusionProbe(api)(20, _VIEWPORT)


def test_probe_rejects_overlapping_non_topmost_window() -> None:
    api = FakeWindowApi(
        normal=[10, 20],
        bounds={10: (150, 150, 250, 250)},
    )

    assert not WindowOcclusionProbe(api)(20, _VIEWPORT)


def test_probe_accepts_non_overlapping_windows_in_both_z_order_bands() -> None:
    api = FakeWindowApi(
        topmost=[1],
        normal=[10, 20],
        bounds={1: (400, 400, 500, 500), 10: (-200, -200, -100, -100)},
    )

    assert WindowOcclusionProbe(api)(20, _VIEWPORT)


def test_probe_checks_windows_above_a_topmost_target() -> None:
    api = FakeWindowApi(
        topmost=[1, 2],
        normal=[20],
        bounds={1: (150, 150, 250, 250)},
    )

    assert not WindowOcclusionProbe(api)(2, _VIEWPORT)


def test_probe_ignores_hidden_and_cloaked_windows() -> None:
    api = FakeWindowApi(
        topmost=[1, 2],
        normal=[20],
        bounds={1: (150, 150, 250, 250), 2: (150, 150, 250, 250)},
        visible={2, 20},
        cloaked={2},
    )

    assert WindowOcclusionProbe(api)(20, _VIEWPORT)


def test_probe_fails_closed_when_window_bounds_are_unavailable() -> None:
    api = FakeWindowApi(topmost=[1], normal=[20], bounds={})

    assert not WindowOcclusionProbe(api)(20, _VIEWPORT)


def test_probe_fails_closed_when_window_bounds_are_invalid() -> None:
    api = FakeWindowApi(
        topmost=[1],
        normal=[20],
        bounds={1: (200, 200, 100, 100)},
    )

    assert not WindowOcclusionProbe(api)(20, _VIEWPORT)


def test_probe_detects_partial_viewport_intersection() -> None:
    api = FakeWindowApi(
        topmost=[1],
        normal=[20],
        bounds={1: (199, 150, 300, 200)},
    )

    assert not WindowOcclusionProbe(api)(20, _VIEWPORT)


def test_probe_rejects_invalid_target_handle() -> None:
    api = FakeWindowApi(normal=[20])

    assert not WindowOcclusionProbe(api)(0, _VIEWPORT)
    assert not WindowOcclusionProbe(api)(99, _VIEWPORT)


def test_probe_fails_closed_when_desktop_has_no_top_window() -> None:
    api = FakeWindowApi(extra_valid={20})

    assert not WindowOcclusionProbe(api)(20, _VIEWPORT)


def test_probe_fails_closed_when_target_is_missing_from_z_order() -> None:
    api = FakeWindowApi(normal=[10], extra_valid={20})

    assert not WindowOcclusionProbe(api)(20, _VIEWPORT)


def test_probe_fails_closed_on_z_order_cycle() -> None:
    api = CyclicWindowApi(normal=[10, 20])

    assert not WindowOcclusionProbe(api)(20, _VIEWPORT)


def test_probe_accepts_target_that_moves_into_topmost_band_during_check() -> None:
    api = TargetBecomesTopmostApi()

    assert WindowOcclusionProbe(api)(20, _VIEWPORT)


def test_probe_fails_closed_on_topmost_z_order_cycle() -> None:
    api = CyclicWindowApi(
        topmost=[1],
        normal=[20],
        bounds={1: (400, 400, 500, 500)},
    )

    assert not WindowOcclusionProbe(api)(20, _VIEWPORT)


def test_probe_fails_closed_on_non_topmost_z_order_cycle() -> None:
    api = CyclicWindowApi(
        normal=[10, 20],
        bounds={10: (400, 400, 500, 500)},
    )

    assert not WindowOcclusionProbe(api)(20, _VIEWPORT)


def test_probe_fails_closed_when_target_is_not_reached_in_window_band() -> None:
    api = FakeWindowApi(
        normal=[10],
        bounds={10: (400, 400, 500, 500)},
        extra_valid={20},
    )

    assert not WindowOcclusionProbe(api)(20, _VIEWPORT)


def test_probe_fails_closed_when_z_order_api_raises() -> None:
    api = RaisingWindowApi(normal=[20])

    assert not WindowOcclusionProbe(api)(20, _VIEWPORT)


def test_probe_default_api_fails_closed_outside_windows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(window_occlusion.sys, "platform", "linux")

    assert not WindowOcclusionProbe()(20, _VIEWPORT)


def test_ctypes_api_reads_user32_and_dwm_attributes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user32 = FakeUser32()
    dwmapi = FakeDwmApi(cloaked=1)
    libraries = {"user32": user32, "dwmapi": dwmapi}
    monkeypatch.setattr(
        window_occlusion.ctypes,
        "WinDLL",
        lambda name, **_kwargs: libraries[name],
    )

    api = window_occlusion._CtypesWindowApi()

    assert api.get_top_window() == 101
    assert api.get_window(101, window_occlusion._GW_HWNDNEXT) == 202
    assert api.is_window(101)
    assert api.is_window_topmost(101)
    assert api.is_window_visible(101)
    assert api.is_window_cloaked(101)
    assert api.get_window_bounds(101) == (-10, -5, 250, 240)


def test_ctypes_api_uses_getwindowrect_when_dwm_bounds_fail(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user32 = FakeUser32()
    dwmapi = FakeDwmApi(frame_success=False, cloak_success=False)
    libraries = {"user32": user32, "dwmapi": dwmapi}
    monkeypatch.setattr(
        window_occlusion.ctypes,
        "WinDLL",
        lambda name, **_kwargs: libraries[name],
    )

    api = window_occlusion._CtypesWindowApi()

    assert not api.is_window_cloaked(101)
    assert api.get_window_bounds(101) == (-40, -20, 300, 280)


def test_ctypes_api_falls_back_when_dwmapi_is_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user32 = FakeUser32()

    def load_library(name: str, **_kwargs: object) -> object:
        if name == "dwmapi":
            raise OSError("DWM unavailable")
        return user32

    monkeypatch.setattr(window_occlusion.ctypes, "WinDLL", load_library)

    api = window_occlusion._CtypesWindowApi()

    assert not api.is_window_cloaked(101)
    assert api.get_window_bounds(101) == (-40, -20, 300, 280)


def test_ctypes_api_returns_none_when_getwindowrect_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user32 = FakeUser32(rect_success=False)
    user32.GetWindowRect = FakeNativeFunction(lambda _handle, _pointer: False)
    dwmapi = FakeDwmApi(frame_success=False)
    libraries = {"user32": user32, "dwmapi": dwmapi}
    monkeypatch.setattr(
        window_occlusion.ctypes,
        "WinDLL",
        lambda name, **_kwargs: libraries[name],
    )

    api = window_occlusion._CtypesWindowApi()

    assert api.get_window_bounds(101) is None


def test_ctypes_api_reports_non_topmost_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user32 = FakeUser32(style=0)
    dwmapi = FakeDwmApi()
    libraries = {"user32": user32, "dwmapi": dwmapi}
    monkeypatch.setattr(
        window_occlusion.ctypes,
        "WinDLL",
        lambda name, **_kwargs: libraries[name],
    )

    api = window_occlusion._CtypesWindowApi()

    assert not api.is_window_topmost(101)


def test_ctypes_api_raises_when_window_style_query_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user32 = FakeUser32(style=0)
    dwmapi = FakeDwmApi()
    libraries = {"user32": user32, "dwmapi": dwmapi}
    monkeypatch.setattr(
        window_occlusion.ctypes,
        "WinDLL",
        lambda name, **_kwargs: libraries[name],
    )
    monkeypatch.setattr(window_occlusion.ctypes, "get_last_error", lambda: 5)

    api = window_occlusion._CtypesWindowApi()

    with pytest.raises(OSError, match="GetWindowLongW failed"):
        api.is_window_topmost(101)
