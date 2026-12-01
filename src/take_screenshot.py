# -*- coding: utf-8 -*-
"""Capture the 今日薪资 window via PrintWindow (works even when not foreground)."""
import ctypes
import time
import os
from PIL import Image

OUT_DIR = "C:/Users/Administrator/WorkBuddy/2026-11-30-16-18-31/output/screenshots"
os.makedirs(OUT_DIR, exist_ok=True)

user32 = ctypes.windll.user32
gdi32 = ctypes.gdi32 if False else ctypes.windll.gdi32
user32.SetProcessDPIAware()

EnumWindows = user32.EnumWindows
EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
GetWindowText = user32.GetWindowTextW
GetWindowTextLength = user32.GetWindowTextLengthW
IsWindowVisible = user32.IsWindowVisible

found = []


def callback(hwnd, lparam):
    if IsWindowVisible(hwnd):
        length = GetWindowTextLength(hwnd)
        if length > 0:
            buf = ctypes.create_unicode_buffer(length + 1)
            GetWindowText(hwnd, buf, length + 1)
            if buf.value == "今日薪资":
                found.append(hwnd)
    return True


EnumWindows(EnumWindowsProc(callback), 0)
if not found:
    raise SystemExit("window not found")

hwnd = found[0]
user32.ShowWindow(hwnd, 9)  # SW_RESTORE
time.sleep(0.8)


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


rect = RECT()
user32.GetWindowRect(hwnd, ctypes.byref(rect))
w, h = rect.right - rect.left, rect.bottom - rect.top
print("window:", w, h)

# PrintWindow with PW_RENDERFULLCONTENT (flag 2) captures WPF/Tkinter content
hdc = user32.GetWindowDC(hwnd)
memdc = gdi32.CreateCompatibleDC(hdc)
bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
gdi32.SelectObject(memdc, bmp)
ok = user32.PrintWindow(hwnd, memdc, 2)
print("PrintWindow ok:", ok)


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", ctypes.c_ulong), ("biWidth", ctypes.c_long),
                ("biHeight", ctypes.c_long), ("biPlanes", ctypes.c_ushort),
                ("biBitCount", ctypes.c_ushort), ("biCompression", ctypes.c_ulong),
                ("biSizeImage", ctypes.c_ulong), ("biXPelsPerMeter", ctypes.c_long),
                ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", ctypes.c_ulong),
                ("biClrImportant", ctypes.c_ulong)]


bi = BITMAPINFOHEADER()
bi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
bi.biWidth = w
bi.biHeight = -h  # top-down
bi.biPlanes = 1
bi.biBitCount = 32
bi.biCompression = 0

buf = ctypes.create_string_buffer(w * h * 4)
gdi32.GetDIBits(memdc, bmp, 0, h, buf, ctypes.byref(bi), 0)

img = Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", 0, 1)
import sys
out_name = sys.argv[1] if len(sys.argv) > 1 else "app-windows.png"
path = os.path.join(OUT_DIR, out_name)
img.save(path)
print("saved:", path, img.size)

gdi32.DeleteObject(bmp)
gdi32.DeleteDC(memdc)
user32.ReleaseDC(hwnd, hdc)
