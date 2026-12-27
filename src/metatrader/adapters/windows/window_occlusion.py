from __future__ import annotations

import ctypes
import sys
from typing import TYPE_CHECKING, Any, Protocol

if TYPE_CHECKING:
    from metatrader.application.ports.chart_interaction import ScreenRect

_GW_HWNDFIRST = 0
_GW_HWNDNEXT = 2
_GWL_EXSTYLE = -20
_WS_EX_TOPMOST = 0x00000008
_DWMWA_EXTENDED_FRAME_BOUNDS = 9
_DWMWA_CLOAKED = 14


class _NativeRect(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


class _WindowApi(Protocol):
    def is_window(self, handle: int) -> bool: ...

    def get_top_window(self) -> int | None: ...

    def get_window(self, handle: int, command: int) -> int | None: ...

    def is_window_topmost(self, handle: int) -> bool: ...

    def is_window_visible(self, handle: int) -> bool: ...

    def is_window_cloaked(self, handle: int) -> bool: ...

    def get_window_bounds(self, handle: int) -> tuple[int, int, int, int] | None: ...


class _Ctypes_WindowApi:
    def __init__(self) -> None:
        if sys.platform != "win32":
            raise OSError("Windows window inspection is unavailable on this platform")

        self._user32 = ctypes.WinDLL("user32", use_last_error=True)
        self._user32.IsWindow.argtypes = [ctypes.c_void_p]
        self._user32.IsWindow.restype = ctypes.c_bool
        self._user32.GetTopWindow.argtypes = [ctypes.c_void_p]
        self._user32.GetTopWindow.restype = ctypes.c_void_p
        self._user32.GetWindow.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        self._user32.GetWindow.restype = ctypes.c_void_p
        self._user32.IsWindowVisible.argtypes = [ctypes.c_void_p]
        self._user32.IsWindowVisible.restype = ctypes.c_bool
        self._user32.GetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int]
        self._user32.GetWindowLongW.restype = ctypes.c_long
        self._user32.GetWindowRect.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(_NativeRect),
        ]
        self._user32.GetWindowRect.restype = ctypes.c_bool

        self._dwmapi: Any | None
        try:
            self._dwmapi = ctypes.WinDLL("dwmapi", use_last_error=True)
        except OSError:
            self._dwmapi = None
        if self._dwmapi is not None:
            self._dwmapi.DwmGetWindowAttribute.argtypes = [
                ctypes.c_void_p,
                ctypes.c_uint,
                ctypes.c_void_p,
                ctypes.c_uint,
            ]
            self._dwmapi.DwmGetWindowAttribute.restype = ctypes.c_long

    def is_window(self, handle: int) -> bool:
        return bool(self._user32.IsWindow(ctypes.c_void_p(handle)))

    def get_top_window(self) -> int | None:
        handle = self._user32.GetTopWindow(None)
        return int(handle) if handle else None

    def get_window(self, handle: int, command: int) -> int | None:
        next_handle = self._user32.GetWindow(ctypes.c_void_p(handle), command)
        return int(next_handle) if next_handle else None

    def is_window_topmost(self, handle: int) -> bool:
        ctypes.set_last_error(0)
        style = self._user32.GetWindowLongW(ctypes.c_void_p(handle), _GWL_EXSTYLE)
        error = ctypes.get_last_error()
        if style == 0 and error:
            raise OSError(error, "GetWindowLongW failed")
        return bool(style & _WS_EX_TOPMOST)

    def is_window_visible(self, handle: int) -> bool:
        return bool(self._user32.IsWindowVisible(ctypes.c_void_p(handle)))

    def is_window_cloaked(self, handle: int) -> bool:
        if self._dwmapi is None:
            return False
        cloaked = ctypes.c_uint()
        result = self._dwmapi.DwmGetWindowAttribute(
            ctypes.c_void_p(handle),
            _DWMWA_CLOAKED,
            ctypes.byref(cloaked),
            ctypes.sizeof(cloaked),
        )
        return result == 0 and cloaked.value != 0

    def get_window_bounds(self, handle: int) -> tuple[int, int, int, int] | None:
        if self._dwmapi is not None:
            bounds = _NativeRect()
            result = self._dwmapi.DwmGetWindowAttribute(
                ctypes.c_void_p(handle),
                _DWMWA_EXTENDED_FRAME_BOUNDS,
                ctypes.byref(bounds),
                ctypes.sizeof(bounds),
            )
            if result == 0:
                return bounds.left, bounds.top, bounds.right, bounds.bottom

        bounds = _NativeRect()
        if not self._user32.GetWindowRect(ctypes.c_void_p(handle), ctypes.byref(bounds)):
            return None
        return bounds.left, bounds.top, bounds.right, bounds.bottom


class WindowOcclusionProbe:
    """Fail closed when a visible top-level window overlaps the target viewport."""

    def __init__(self, api: _WindowApi | None = None) -> None:
        self._api = api

    def __call__(self, target_handle: int, viewport: ScreenRect) -> bool:
        try:
            api = self._api if self._api is not None else _Ctypes_WindowApi()
            if target_handle <= 0 or not api.is_window(target_handle):
                return False

            if api.is_window_topmost(target_handle):
                first = api.get_window(target_handle, _GW_HWNDFIRST)
                return self._walk_band(api, first, target_handle, viewport, set())

            first_topmost = api.get_top_window()
            if first_topmost is None:
                return False

            visited: set[int] = set()
            current: int | None = first_topmost
            while current is not None and api.is_window_topmost(current):
                if current == target_handle:
                    return True
                if current in visited:
                    return False
                visited.add(current)
                if self._occludes(api, current, viewport):
                    return False
                current = api.get_window(current, _GW_HWNDNEXT)

            first_non_topmost = api.get_window(target_handle, _GW_HWNDFIRST)
            return self._walk_band(
                api,
                first_non_topmost,
                target_handle,
                viewport,
                visited,
            )
        except (AttributeError, OSError, ValueError, ctypes.ArgumentError):
            return False

    def _walk_band(
        self,
        api: _WindowApi,
        first_handle: int | None,
        target_handle: int,
        viewport: ScreenRect,
        visited: set[int],
    ) -> bool:
        current = first_handle
        while current is not None:
            if current == target_handle:
                return True
            if current in visited:
                return False
            visited.add(current)
            if self._occludes(api, current, viewport):
                return False
            current = api.get_window(current, _GW_HWNDNEXT)
        return False

    @staticmethod
    def _occludes(api: _WindowApi, handle: int, viewport: ScreenRect) -> bool:
        if not api.is_window_visible(handle) or api.is_window_cloaked(handle):
            return False
        bounds = api.get_window_bounds(handle)
        if bounds is None:
            return True

        left, top, right, bottom = bounds
        if right <= left or bottom <= top:
            return True
        return (
            viewport.left < right
            and viewport.left + viewport.width > left
            and viewport.top < bottom
            and viewport.top + viewport.height > top
        )
