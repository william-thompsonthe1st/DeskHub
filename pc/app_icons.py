"""Extract small monochrome app icons using Windows Shell and GDI."""
import ctypes
from ctypes import wintypes
from functools import lru_cache
import sys


class SHFILEINFO(ctypes.Structure):
    _fields_ = [("hIcon", wintypes.HICON), ("iIcon", ctypes.c_int),
                ("dwAttributes", wintypes.DWORD), ("szDisplayName", wintypes.WCHAR * 260),
                ("szTypeName", wintypes.WCHAR * 80)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
                ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
                ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


@lru_cache(maxsize=128)
def icon_bitmap(path):
    """Return a 16x16, row-major, one-bit bitmap as hex, or an empty string."""
    if sys.platform != "win32" or not path:
        return ""
    shell = ctypes.WinDLL("shell32", use_last_error=True)
    user = ctypes.WinDLL("user32", use_last_error=True)
    gdi = ctypes.WinDLL("gdi32", use_last_error=True)
    ole = ctypes.WinDLL("ole32", use_last_error=True)
    shell.SHGetFileInfoW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(SHFILEINFO), wintypes.UINT, wintypes.UINT]
    shell.SHGetFileInfoW.restype = ctypes.c_size_t
    gdi.CreateCompatibleDC.argtypes = [wintypes.HDC]
    gdi.CreateCompatibleDC.restype = wintypes.HDC
    gdi.CreateDIBSection.argtypes = [wintypes.HDC, ctypes.POINTER(BITMAPINFO), wintypes.UINT, ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD]
    gdi.CreateDIBSection.restype = wintypes.HBITMAP
    gdi.SelectObject.argtypes = [wintypes.HDC, wintypes.HANDLE]
    gdi.SelectObject.restype = wintypes.HANDLE
    gdi.DeleteObject.argtypes = [wintypes.HANDLE]
    gdi.DeleteDC.argtypes = [wintypes.HDC]
    user.DrawIconEx.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.HICON, ctypes.c_int, ctypes.c_int, wintypes.UINT, wintypes.HANDLE, wintypes.UINT]
    user.DestroyIcon.argtypes = [wintypes.HICON]
    ole.CoInitializeEx.argtypes = [ctypes.c_void_p, wintypes.DWORD]
    ole.CoInitializeEx.restype = ctypes.c_long
    initialized = ole.CoInitializeEx(None, 2) in (0, 1)
    info = SHFILEINFO()
    dc = bitmap = old = None
    try:
        if not shell.SHGetFileInfoW(path, 0, ctypes.byref(info), ctypes.sizeof(info), 0x100 | 0x1) or not info.hIcon:
            return ""
        dc = gdi.CreateCompatibleDC(None)
        header = BITMAPINFO()
        header.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        header.bmiHeader.biWidth = 16
        header.bmiHeader.biHeight = -16
        header.bmiHeader.biPlanes = 1
        header.bmiHeader.biBitCount = 32
        bits = ctypes.c_void_p()
        bitmap = gdi.CreateDIBSection(dc, ctypes.byref(header), 0, ctypes.byref(bits), None, 0)
        if not dc or not bitmap or not bits.value:
            return ""
        old = gdi.SelectObject(dc, bitmap)

        def render(background):
            ctypes.memset(bits, background, 16 * 16 * 4)
            if not user.DrawIconEx(dc, 0, 0, info.hIcon, 16, 16, 0, None, 3):
                return None
            return ctypes.string_at(bits, 16 * 16 * 4)

        pixels = render(0)
        if pixels is None:
            return ""
        if sum(max(pixels[i:i + 3]) >= 30 for i in range(0, len(pixels), 4)) < 4:
            pixels = render(255)
            if pixels is None:
                return ""
            intensities = [255 - (int(pixels[i]) + int(pixels[i + 1]) + int(pixels[i + 2])) // 3
                           for i in range(0, len(pixels), 4)]
        else:
            intensities = [(int(pixels[i]) * 11 + int(pixels[i + 1]) * 59 + int(pixels[i + 2]) * 30) // 100
                           for i in range(0, len(pixels), 4)]
        # Ordered dithering retains detail when a color icon becomes 1-bit.
        bayer = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
        lit = [value > 16 + bayer[(i // 16) % 4][i % 4] * 15
               for i, value in enumerate(intensities)]
        if sum(lit) < 4:
            return ""
        packed = bytearray(32)
        for i, on in enumerate(lit):
            if on:
                packed[i // 8] |= 0x80 >> (i % 8)
        return packed.hex()
    except (OSError, ValueError):
        return ""
    finally:
        if old and dc:
            gdi.SelectObject(dc, old)
        if bitmap:
            gdi.DeleteObject(bitmap)
        if dc:
            gdi.DeleteDC(dc)
        if info.hIcon:
            user.DestroyIcon(info.hIcon)
        if initialized:
            ole.CoUninitialize()
