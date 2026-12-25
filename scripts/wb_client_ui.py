#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
wb_client_ui.py — Minimal, safe Windows desktop UI helper for WorkBuddy official client.

Scope & safety:
- Operates ONLY on the visible WorkBuddy desktop window by screen coordinates.
- Never reads process memory, cookies, tokens, local storage, or internal HTTP APIs.
- DPI-aware: all coordinates returned/consumed are physical screen pixels.

Commands:
  status                                 -> JSON: found, hwnd, rect, screen_size, visible, minimized
  focus                                  -> Restore & bring main WorkBuddy window to front (best effort)
  screenshot --out PATH [--crop X Y W H] -> Save PNG screenshot (full screen or crop in global coords)
  click --x X --y Y [--settle-ms 1500]   -> Single left-button click at global physical pixel (x, y)

Requires: Python 3.8+, Pillow (bundled with WorkBuddy Python).
"""

import argparse
import json
import subprocess
import sys
import time
import ctypes
import ctypes.wintypes

user32 = ctypes.windll.user32

# Windows constants
SW_RESTORE = 9
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004


def set_dpi_aware() -> None:
    """Ensure GetWindowRect / ImageGrab / SetCursorPos all use physical pixels."""
    try:
        user32.SetProcessDPIAware()
    except Exception:
        pass


def find_workbuddy_hwnd() -> int:
    """
    Find the main window HWND of WorkBuddy-app.exe via native PowerShell cmdlet
    (no Add-Type, no COM, safe against Windows shell policy restrictions).
    Returns 0 if not found.
    """
    cmd = (
        "Get-Process WorkBuddy-app -ErrorAction SilentlyContinue "
        "| Where-Object { $_.MainWindowHandle -ne 0 } "
        "| Select-Object -First 1 -ExpandProperty MainWindowHandle"
    )
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", cmd],
            text=True,
            timeout=15,
            stderr=subprocess.DEVNULL,
        ).strip()
        return int(out.splitlines()[0].strip()) if out else 0
    except Exception:
        # Fallback: enumerate top-level visible windows with title containing WorkBuddy
        result = []

        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM)
        def enum_proc(hwnd, lparam):
            if user32.IsWindowVisible(hwnd):
                length = user32.GetWindowTextLengthW(hwnd)
                if length > 0:
                    buf = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buf, length + 1)
                    if "WorkBuddy" in buf.value:
                        result.append(hwnd)
            return True

        user32.EnumWindows(enum_proc, 0)
        return int(result[0]) if result else 0


def get_rect(hwnd: int):
    rect = ctypes.wintypes.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return None
    return [rect.left, rect.top, rect.right, rect.bottom]


def screen_size():
    return [user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)]


def cmd_status(_args) -> dict:
    set_dpi_aware()
    hwnd = find_workbuddy_hwnd()
    if not hwnd:
        return {
            "found": False,
            "hwnd": None,
            "screen_size": screen_size(),
            "message": "WorkBuddy-app main window not found (client may not be started or only in tray).",
        }
    rect = get_rect(hwnd)
    minimized = bool(user32.IsIconic(hwnd))
    visible = bool(user32.IsWindowVisible(hwnd))
    return {
        "found": True,
        "hwnd": hwnd,
        "rect": rect,
        "screen_size": screen_size(),
        "visible": visible,
        "minimized": minimized,
        "message": "ok" if (visible and not minimized) else "Window exists but needs focus/restore.",
    }


def cmd_focus(_args) -> dict:
    set_dpi_aware()
    hwnd = find_workbuddy_hwnd()
    if not hwnd:
        return {"ok": False, "error": "window_not_found"}
    user32.ShowWindow(hwnd, SW_RESTORE)
    time.sleep(0.2)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.5)
    return {
        "ok": True,
        "hwnd": hwnd,
        "foreground_hwnd": int(user32.GetForegroundWindow()),
        "rect": get_rect(hwnd),
    }


def cmd_screenshot(args) -> dict:
    from PIL import ImageGrab  # imported lazily so other commands work without Pillow

    set_dpi_aware()
    img = ImageGrab.grab()
    offset = [0, 0]
    if args.crop:
        x, y, w, h = args.crop
        box = (max(0, x), max(0, y), min(img.width, x + w), min(img.height, y + h))
        img = img.crop(box)
        offset = [box[0], box[1]]
    out_path = args.out
    img.save(out_path, format="PNG")
    return {
        "ok": True,
        "path": out_path,
        "crop_origin": offset,
        "image_size": list(img.size),
        "coordinate_hint": "global_x = crop_origin[0] + local_x; global_y = crop_origin[1] + local_y",
    }


def cmd_click(args) -> dict:
    set_dpi_aware()
    x, y = int(args.x), int(args.y)
    user32.SetCursorPos(x, y)
    time.sleep(0.2)
    user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    time.sleep(0.08)
    user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
    time.sleep(max(0, args.settle_ms) / 1000.0)
    return {"ok": True, "clicked": [x, y]}


def main() -> None:
    parser = argparse.ArgumentParser(description="WorkBuddy official client screen UI helper")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_status = sub.add_parser("status")
    p_status.set_defaults(func=cmd_status)

    p_focus = sub.add_parser("focus")
    p_focus.set_defaults(func=cmd_focus)

    p_shot = sub.add_parser("screenshot")
    p_shot.add_argument("--out", required=True, help="Output PNG path")
    p_shot.add_argument(
        "--crop", type=int, nargs=4, metavar=("X", "Y", "W", "H"), help="Crop rect in global pixels"
    )
    p_shot.set_defaults(func=cmd_screenshot)

    p_click = sub.add_parser("click")
    p_click.add_argument("--x", type=int, required=True)
    p_click.add_argument("--y", type=int, required=True)
    p_click.add_argument("--settle-ms", type=int, default=1500)
    p_click.set_defaults(func=cmd_click)

    args = parser.parse_args()
    result = args.func(args)
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
