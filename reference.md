# Python `ctypes` Reference: C Interop & Windows Automation

`ctypes` is Python's built-in foreign function interface to C libraries and operating-system APIs. It lets you call custom compiled C code, talk directly to system libraries (`user32.dll`, `kernel32.dll`, `gdi32.dll`, `shell32.dll`, `winmm.dll`, `msvcrt`, or `libc`), work with C data types and memory layouts, and automate Windows GUIs when needed.

---

## Part 1: Core `ctypes` & C Interop

### 1. Loading Libraries & Calling Custom C Code

Python is fast to write, while compiled C is strong for tight loops, heavy math, or binary/image work. You can load shared libraries (`.dll` on Windows, `.so` on Linux, `.dylib` on macOS) and declare function signatures explicitly.

```python
import ctypes
from ctypes.util import find_library

# 1. Custom compiled library (Windows .dll / Linux .so / macOS .dylib)
# my_lib = ctypes.CDLL("./my_math.dll")
# my_lib.add_numbers.argtypes = [ctypes.c_int, ctypes.c_int]
# my_lib.add_numbers.restype = ctypes.c_int
# print(my_lib.add_numbers(10, 25))  # 35

# 2. Standard C runtime library (msvcrt on Windows, libc on Unix)
libc_name = find_library("c") or "msvcrt"
libc = ctypes.CDLL(libc_name)
libc.printf(b"Hello from C! Number: %d\n", 42)

```

### 2. Windows System DLLs (`windll` / `WinDLL`)

On Windows, `ctypes.windll` (or `ctypes.WinDLL(..., use_last_error=True)`) loads `stdcall` system DLLs:

* **`user32.dll`:** Windows, popups, screen resolution, mouse, keyboard, clipboard, cursor position.
* **`kernel32.dll`:** System memory info, process management, environment variables, timers, file attributes, and speaker beeps.
* **`winmm.dll`:** Multimedia/audio playback and timers.
* **`shell32.dll`:** Opening files, folders, or URLs (`ShellExecuteW`) and querying shell paths.
* **`gdi32.dll`:** Reading pixel colors (`GetPixel`), device contexts, fonts, and bitmaps.

```python
import ctypes

user32 = ctypes.windll.user32
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

# Simple alert dialog and speaker beep
user32.MessageBoxW(None, "Ready to run.", "Status", 0)
kernel32.Beep(750, 200)  # 750 Hz for 200 ms
print("Last Win32 error code:", ctypes.get_last_error())

```

### 3. C Data Types

| Python / `ctypes` | C Equivalent | Typical Use |
| --- | --- | --- |
| `ctypes.c_int` | `int` | Signed integer (commonly 32-bit) |
| `ctypes.c_longlong` | `long long` | 64-bit signed integer |
| `ctypes.c_uint` / `c_ulong` | `unsigned int` / `unsigned long` | Unsigned integers / flags |
| `ctypes.c_float` / `c_double` | `float` / `double` | 32-bit / 64-bit floating-point numbers |
| `ctypes.c_bool` | `_Bool` | Boolean values |
| `ctypes.c_char` / `c_wchar` | `char` / `wchar_t` | Single byte / wide character |
| `ctypes.c_char_p` | `char *` | Null-terminated byte string (`b"text"`) |
| `ctypes.c_wchar_p` | `wchar_t *` | Null-terminated wide string (`"text"`) |
| `ctypes.c_void_p` | `void *` | Pointer / 64-bit handle (`HWND`, `HDC`, etc.) |
| `ctypes.c_size_t` | `size_t` | Sizes and pointer-sized integers |

### 4. Structs, Unions, Arrays, Pointers & Buffers

Many C and Win32 APIs expect structured records, contiguous arrays, or writable output buffers:

```python
import ctypes

class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

class RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]

class SampleUnion(ctypes.Union):
    _fields_ = [("as_int", ctypes.c_int), ("as_bytes", ctypes.c_ubyte * 4)]

user32 = ctypes.windll.user32
user32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
user32.GetCursorPos.restype = ctypes.c_bool

pt = POINT()
user32.GetCursorPos(ctypes.byref(pt))  # Pass reference to fill struct

# Fixed-size C array & writable text buffer
IntArray5 = ctypes.c_int * 5
arr = IntArray5(10, 20, 30, 40, 50)

hwnd = user32.GetForegroundWindow()
buf = ctypes.create_unicode_buffer(256)
user32.GetWindowTextW(hwnd, buf, 256)

# Memory helpers
u = SampleUnion(as_int=0x01020304)
print(
    "pos:", (pt.x, pt.y),
    "arr[2]:", arr[2],
    "title:", buf.value,
    "sizeof(POINT):", ctypes.sizeof(POINT),
    "addr:", hex(ctypes.addressof(pt)),
    "union byte0:", u.as_bytes[0],
)

```

* Use **`ctypes.byref(obj)`** to pass a lightweight reference to a C function; use **`ctypes.pointer(obj)`** when you need a standalone pointer object; use **`ctypes.cast(ptr, target_type)`** to reinterpret pointer types; use **`ctypes.memmove` / `ctypes.memset`** for raw memory copy/fill.
* When passing arrays or buffers into custom C libraries, keep references in Python variables until the native call completes so garbage collection does not free them early.

```python
# Example custom C signature:
# void scale_values(double* data, int length, double factor);
# Compile example:
#   Windows: gcc -shared -O2 math_tools.c -o math_tools.dll
#   Linux:   gcc -shared -fPIC -O2 math_tools.c -o math_tools.so
#
# lib = ctypes.CDLL("./math_tools.dll")
# DoubleArray = ctypes.c_double * 4
# values = DoubleArray(1.5, 2.0, 3.5, 4.0)
# lib.scale_values.argtypes = [ctypes.POINTER(ctypes.c_double), ctypes.c_int, ctypes.c_double]
# lib.scale_values.restype = None
# lib.scale_values(values, 4, 2.0)
# print(list(values))  # [3.0, 4.0, 7.0, 8.0]

```

### 5. Callbacks (`WINFUNCTYPE` & `CFUNCTYPE`)

Use `ctypes.WINFUNCTYPE` for Windows `stdcall` callbacks and `ctypes.CFUNCTYPE` for standard C callbacks. Keep a reference to the callback object for as long as native code may invoke it.

```python
import ctypes

user32 = ctypes.windll.user32
WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
user32.EnumWindows.argtypes = [WNDENUMPROC, ctypes.c_void_p]
user32.EnumWindows.restype = ctypes.c_bool

titles = []

def _enum_cb(hwnd, _lparam):
    if user32.IsWindowVisible(hwnd):
        length = user32.GetWindowTextLengthW(hwnd)
        if length > 0:
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            if buf.value:
                titles.append(buf.value)
    return True

callback = WNDENUMPROC(_enum_cb)
user32.EnumWindows(callback, 0)
print("Visible windows:", titles[:5])

```

---

## Part 2: Windows GUI & IDLE Automation Reference

### 6. Screen Metrics, DPI Scaling & Window Management

Call `SetProcessDPIAware()` early when working with pixel coordinates on high-DPI displays. Use `EnumWindows` for partial title matching (such as IDLE windows whose titles change when modified or saved), and `FindWindowExW` for child controls.

```python
import ctypes
import time

user32 = ctypes.windll.user32
user32.SetProcessDPIAware()

user32.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
user32.FindWindowW.restype = ctypes.c_void_p

user32.FindWindowExW.argtypes = [
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p
]
user32.FindWindowExW.restype = ctypes.c_void_p

user32.GetForegroundWindow.restype = ctypes.c_void_p
user32.SetForegroundWindow.argtypes = [ctypes.c_void_p]
user32.SetForegroundWindow.restype = ctypes.c_bool
user32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
user32.ShowWindow.restype = ctypes.c_bool
user32.MoveWindow.argtypes = [
    ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_bool
]
user32.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]

screen_w = user32.GetSystemMetrics(0)  # SM_CXSCREEN
screen_h = user32.GetSystemMetrics(1)  # SM_CYSCREEN

```

| `ShowWindow` Flag | Constant | Effect |
| --- | --- | --- |
| `3` | `SW_MAXIMIZE` | Maximize window |
| `5` | `SW_SHOW` | Show window in current size/position |
| `6` | `SW_MINIMIZE` | Minimize window |
| `9` | `SW_RESTORE` | Restore minimized/maximized window |

Polling for a window or dialog is generally more reliable than a fixed sleep:

```python
WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
user32.EnumWindows.argtypes = [WNDENUMPROC, ctypes.c_void_p]

def find_window_containing(text):
    target = text.lower()
    found = []

    def _cb(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            if n > 0:
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                if target in buf.value.lower():
                    found.append(hwnd)
                    return False
        return True

    cb = WNDENUMPROC(_cb)
    user32.EnumWindows(cb, 0)
    return found[0] if found else None

def wait_for_window(title_part, timeout=5.0, poll=0.1):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        hwnd = find_window_containing(title_part)
        if hwnd:
            return hwnd
        time.sleep(poll)
    return None

```

### 7. Mouse Control & Pixel Checks

`SetCursorPos` requires whole integers (`int`), not floats. `mouse_event` uses down/up flags, while `gdi32.GetPixel` reads RGB values from a device context.

```python
import ctypes
import time

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

user32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
user32.mouse_event.argtypes = [
    ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_int, ctypes.c_size_t
]

user32.GetDC.argtypes = [ctypes.c_void_p]
user32.GetDC.restype = ctypes.c_void_p
user32.ReleaseDC.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
gdi32.GetPixel.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
gdi32.GetPixel.restype = ctypes.c_uint32

def click_at(x, y, button="left", hold=0.03):
    user32.SetCursorPos(int(x), int(y))
    down, up = (2, 4) if button == "left" else (8, 16)
    user32.mouse_event(down, 0, 0, 0, 0)
    time.sleep(hold)
    user32.mouse_event(up, 0, 0, 0, 0)

def scroll_vertical(delta=120):
    user32.mouse_event(0x0800, 0, 0, int(delta), 0)  # +120 up, -120 down

def get_pixel_rgb(x, y):
    hdc = user32.GetDC(None)
    try:
        color = gdi32.GetPixel(hdc, int(x), int(y))
        if color == 0xFFFFFFFF:
            return None
        return (color & 0xFF, (color >> 8) & 0xFF, (color >> 16) & 0xFF)
    finally:
        user32.ReleaseDC(None, hdc)

```

| Action / Event | Hex / Value | Decimal | Notes |
| --- | --- | --- | --- |
| Left button down / up | `0x0002` / `0x0004` | `2` / `4` | Pair down then up |
| Right button down / up | `0x0008` / `0x0010` | `8` / `16` | Pair down then up |
| Middle button down / up | `0x0020` / `0x0040` | `32` / `64` | Pair down then up |
| Vertical wheel | `0x0800` | `2048` | `dwData` = ±120 per notch |

### 8. Keyboard Input, `SendInput`, Key Mapping & Clipboard Paste

`keybd_event` uses `0` for key down and `2` (`KEYEVENTF_KEYUP`) for key up. `VkKeyScanW` maps characters to `(vk, shift/ctrl/alt)` for your active keyboard layout, `MapVirtualKeyW` translates virtual keys and scan codes, and `SendInput` provides the modern struct-array alternative. For larger code blocks, copying Unicode text to the clipboard and pasting (`Ctrl+V`) is often faster and avoids character-mapping gaps.

```python
import ctypes
import time

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

KEYEVENTF_KEYUP = 0x0002
VK_BACK = 0x08
VK_TAB = 0x09
VK_RETURN = 0x0D
VK_SHIFT = 0x10
VK_CONTROL = 0x11
VK_MENU = 0x12
VK_ESCAPE = 0x1B
VK_SPACE = 0x20

user32.VkKeyScanW.argtypes = [ctypes.c_wchar]
user32.VkKeyScanW.restype = ctypes.c_short
user32.MapVirtualKeyW.argtypes = [ctypes.c_uint, ctypes.c_uint]
user32.MapVirtualKeyW.restype = ctypes.c_uint

def press_key(vk, delay=0.02):
    user32.keybd_event(vk, 0, 0, 0)
    try:
        time.sleep(delay)
    finally:
        user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)

def hotkey(*vks, delay=0.02):
    pressed = []
    try:
        for vk in vks:
            user32.keybd_event(vk, 0, 0, 0)
            pressed.append(vk)
            time.sleep(delay)
    finally:
        for vk in reversed(pressed):
            user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)

def type_char(ch, delay=0.01):
    if ch == "\n":
        press_key(VK_RETURN, delay)
        return
    if ch == "\t":
        press_key(VK_TAB, delay)
        return

    scan = user32.VkKeyScanW(ch)
    if scan == -1:
        return

    vk = scan & 0xFF
    mods = (scan >> 8) & 0xFF
    pressed = []
    try:
        if mods & 1:
            user32.keybd_event(VK_SHIFT, 0, 0, 0)
            pressed.append(VK_SHIFT)
        if mods & 2:
            user32.keybd_event(VK_CONTROL, 0, 0, 0)
            pressed.append(VK_CONTROL)
        if mods & 4:
            user32.keybd_event(VK_MENU, 0, 0, 0)
            pressed.append(VK_MENU)

        user32.keybd_event(vk, 0, 0, 0)
        pressed.append(vk)
        time.sleep(delay)
    finally:
        for code in reversed(pressed):
            user32.keybd_event(code, 0, KEYEVENTF_KEYUP, 0)

```

```python
# Modern SendInput example (single virtual key press/release)
INPUT_KEYBOARD = 1
ULONG_PTR = ctypes.c_size_t

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ULONG_PTR),
    ]

class _INPUT_UNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT)]

class INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("union", _INPUT_UNION)]

user32.SendInput.argtypes = [ctypes.c_uint, ctypes.POINTER(INPUT), ctypes.c_int]
user32.SendInput.restype = ctypes.c_uint

def send_input_key(vk, delay=0.02):
    arr = (INPUT * 2)()
    arr[0].type = INPUT_KEYBOARD
    arr[0].union.ki.wVk = vk
    arr[0].union.ki.dwFlags = 0
    arr[1].type = INPUT_KEYBOARD
    arr[1].union.ki.wVk = vk
    arr[1].union.ki.dwFlags = KEYEVENTF_KEYUP
    sent = user32.SendInput(2, arr, ctypes.sizeof(INPUT))
    time.sleep(delay)
    return sent

```

```python
# Fast Unicode clipboard paste (Ctrl+V)
CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002

user32.OpenClipboard.argtypes = [ctypes.c_void_p]
user32.OpenClipboard.restype = ctypes.c_bool
user32.EmptyClipboard.restype = ctypes.c_bool
user32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
user32.SetClipboardData.restype = ctypes.c_void_p

kernel32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
kernel32.GlobalAlloc.restype = ctypes.c_void_p
kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
kernel32.GlobalFree.argtypes = [ctypes.c_void_p]

def set_clipboard_text(text):
    raw = (text + "\0").encode("utf-16-le")
    if not user32.OpenClipboard(None):
        return False
    try:
        user32.EmptyClipboard()
        h_mem = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(raw))
        if not h_mem:
            return False
        ptr = kernel32.GlobalLock(h_mem)
        if not ptr:
            kernel32.GlobalFree(h_mem)
            return False
        ctypes.memmove(ptr, raw, len(raw))
        kernel32.GlobalUnlock(h_mem)
        if not user32.SetClipboardData(CF_UNICODETEXT, h_mem):
            kernel32.GlobalFree(h_mem)
            return False
        return True
    finally:
        user32.CloseClipboard()
    # Windows owns h_mem once SetClipboardData succeeds

```

### 9. Safety Guards & Quick Cheat Sheet

* **Kill-switch & focus checks:** Monitor a stop key (`GetAsyncKeyState(0x77)` for `F8`) or cursor corner `(0, 0)`, and verify the active window title before sending keystrokes or hotkeys.
* **Launching external apps:** Use `subprocess.Popen(["python", "-m", "idlelib"])` for standard app launches unless you specifically need low-level Win32 process handles (`CreateProcessW`).
* **Pairs & rules:**
* Mouse left: `2` down / `4` up; right: `8` down / `16` up; wheel: `0x0800` (`±120`).
* Keyboard (`keybd_event`): `0` down / `2` up; `VkKeyScanW` high byte: `1` Shift, `2` Ctrl, `4` Alt.
* Always set `argtypes` and `restype` (especially `c_void_p` for 64-bit handles/pointers), release keys in `finally`, and match 32-bit/64-bit architectures.
