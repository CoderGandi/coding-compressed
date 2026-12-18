from concurrent.futures import ThreadPoolExecutor, as_completed
import ctypes
import os
import platform
import shutil
import subprocess
import sys
import time


def detect_os():
    """Auto-detect the current operating system."""
    plat = sys.platform.lower()
    sys_name = platform.system().lower()
    if plat.startswith("win") or "windows" in sys_name:
        return "windows"
    if plat.startswith("linux") or "linux" in sys_name:
        return "linux"
    if plat == "darwin" or "darwin" in sys_name or "macos" in sys_name:
        return "macos"
    return sys_name or "other"


OS_TYPE = detect_os()

# Windows Win32 constants
_WM_KEYDOWN = 0x0100
_WM_KEYUP = 0x0101
_WM_CHAR = 0x0102
_VK_RETURN = 0x0D
_VK_TAB = 0x09
_VK_BACK = 0x08
_SW_RESTORE = 9

if OS_TYPE == "windows":
    _user32 = ctypes.windll.user32
    _WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    _user32.EnumWindows.argtypes = [_WNDENUMPROC, ctypes.c_void_p]
    _user32.EnumWindows.restype = ctypes.c_bool
    _user32.IsWindowVisible.argtypes = [ctypes.c_void_p]
    _user32.IsWindowVisible.restype = ctypes.c_bool
    _user32.IsIconic.argtypes = [ctypes.c_void_p]
    _user32.IsIconic.restype = ctypes.c_bool
    _user32.GetWindowTextLengthW.argtypes = [ctypes.c_void_p]
    _user32.GetWindowTextLengthW.restype = ctypes.c_int
    _user32.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    _user32.GetWindowTextW.restype = ctypes.c_int
    _user32.FindWindowExW.argtypes = [
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p
    ]
    _user32.FindWindowExW.restype = ctypes.c_void_p
    _user32.SetForegroundWindow.argtypes = [ctypes.c_void_p]
    _user32.SetForegroundWindow.restype = ctypes.c_bool
    _user32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
    _user32.ShowWindow.restype = ctypes.c_bool
    _user32.PostMessageW.argtypes = [
        ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t
    ]
    _user32.PostMessageW.restype = ctypes.c_bool


def _get_win_title(hwnd):
    length = _user32.GetWindowTextLengthW(hwnd)
    if length <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    _user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value


def find_windows(title_contains=""):
    """
    Find matching windows.
    - Windows: returns list of dicts [{'id': hwnd, 'title': title, 'minimized': bool}]
    - Linux (X11 via wmctrl/xdotool if available): returns list of dicts
    """
    query = str(title_contains).lower().strip()
    results = []

    if OS_TYPE == "windows":
        def _cb(hwnd, _):
            title = _get_win_title(hwnd)
            if title and (not query or query in title.lower()):
                results.append({
                    "id": int(hwnd),
                    "title": title,
                    "minimized": bool(_user32.IsIconic(hwnd)),
                })
            return True

        cb = _WNDENUMPROC(_cb)
        _user32.EnumWindows(cb, 0)
        return results

    if OS_TYPE == "linux" and shutil.which("xdotool"):
        try:
            cmd = ["xdotool", "search", "--onlyvisible", "--name", query] if query else ["xdotool", "search", "--name", ".*"]
            out = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL)
            for line in out.splitlines():
                wid = line.strip()
                if not wid:
                    continue
                name = subprocess.check_output(
                    ["xdotool", "getwindowname", wid],
                    text=True,
                    stderr=subprocess.DEVNULL,
                ).strip()
                results.append({"id": wid, "title": name, "minimized": False})
        except subprocess.SubprocessError:
            pass
    return results


def resolve_window(window):
    """Resolve a window title substring or native window ID into a target handle/ID."""
    if window is None:
        return None
    if isinstance(window, int) and OS_TYPE == "windows":
        return window
    matches = find_windows(str(window))
    return matches[0]["id"] if matches else None


def focus_window(window, restore_if_minimized=True):
    """Bring a target window to the foreground (restoring first if minimized)."""
    target = resolve_window(window)
    if not target:
        return False

    if OS_TYPE == "windows":
        if restore_if_minimized and _user32.IsIconic(target):
            _user32.ShowWindow(target, _SW_RESTORE)
            time.sleep(0.05)
        return bool(_user32.SetForegroundWindow(target))

    if OS_TYPE == "linux" and shutil.which("xdotool"):
        try:
            subprocess.run(["xdotool", "windowactivate", "--sync", str(target)], check=True, timeout=5)
            return True
        except subprocess.SubprocessError:
            return False

    return False


def _win_best_input_target(hwnd):
    """Find a child edit/document control if present, otherwise use top-level hwnd."""
    for cls_name in ("Edit", "RichEdit20W", "RichEdit50W", "Scintilla"):
        child = _user32.FindWindowExW(hwnd, None, cls_name, None)
        if child:
            return child
    return hwnd


def _win_post_char(target_hwnd, ch):
    if ch == "\r":
        return
    if ch == "\n":
        _user32.PostMessageW(target_hwnd, _WM_KEYDOWN, _VK_RETURN, 1)
        _user32.PostMessageW(target_hwnd, _WM_KEYUP, _VK_RETURN, 1)
        return
    if ch == "\t":
        _user32.PostMessageW(target_hwnd, _WM_KEYDOWN, _VK_TAB, 1)
        _user32.PostMessageW(target_hwnd, _WM_KEYUP, _VK_TAB, 1)
        return
    _user32.PostMessageW(target_hwnd, _WM_CHAR, ord(ch), 1)


def type_into_window(
    text,
    window=None,
    allow_minimized=True,
    delay=0.01,
    strict=False,
):
    """
    Type text into a target window (Notepad, VS Code, Chrome, IDLE, etc.).

    - When allow_minimized=True on Windows, attempts background posting via
      PostMessageW without stealing focus or un-minimizing.
    - If strict=True and the target window/app cannot be reached or rejects
      background typing, raises RuntimeError; otherwise returns False.
    """
    content = str(text)

    if OS_TYPE == "windows":
        hwnd = resolve_window(window) if window is not None else _user32.GetForegroundWindow()
        if not hwnd:
            if strict:
                raise RuntimeError(f"Window not found: {window!r}")
            return False

        is_min = bool(_user32.IsIconic(hwnd))
        if is_min and not allow_minimized:
            if strict:
                raise RuntimeError(f"Window is minimized and allow_minimized=False: {window!r}")
            return False

        if is_min and allow_minimized:
            # Background typing attempt on minimized window
            input_hwnd = _win_best_input_target(hwnd)
            for ch in content:
                _win_post_char(input_hwnd, ch)
                if delay > 0:
                    time.sleep(delay)
            return True

        # Active/non-minimized window: focus if a specific window was requested
        if window is not None:
            _user32.SetForegroundWindow(hwnd)
            time.sleep(0.05)

        input_hwnd = _win_best_input_target(hwnd)
        for ch in content:
            _win_post_char(input_hwnd, ch)
            if delay > 0:
                time.sleep(delay)
        return True

    if OS_TYPE == "linux" and shutil.which("xdotool"):
        try:
            if window is not None:
                wid = resolve_window(window)
                if not wid:
                    if strict:
                        raise RuntimeError(f"X11 window not found: {window!r}")
                    return False
                subprocess.run(
                    ["xdotool", "type", "--window", str(wid), "--delay", str(max(1, int(delay * 1000))), content],
                    check=True,
                    timeout=15,
                )
            else:
                subprocess.run(
                    ["xdotool", "type", "--delay", str(max(1, int(delay * 1000))), content],
                    check=True,
                    timeout=15,
                )
            return True
        except subprocess.SubprocessError as exc:
            if strict:
                raise RuntimeError(f"xdotool typing failed: {exc}") from exc
            return False

    if strict:
        raise RuntimeError(f"Unsupported OS or missing backend for typing on {OS_TYPE}.")
    return False


def run_multi_window_tasks(tasks, max_workers=12):
    """
    Run tasks across 10+ windows concurrently using a thread pool.

    Each item in `tasks` can be:
      - a dict: {"window": "Notepad", "text": "hello", "allow_minimized": True}
      - a tuple: (window, text) or (window, text, allow_minimized)
    """
    task_list = list(tasks)
    workers = max(1, min(int(max_workers), max(10, len(task_list) or 1)))
    results = []

    def _worker(idx, item):
        if isinstance(item, dict):
            win_target = item.get("window")
            text = item.get("text", "")
            allow_min = item.get("allow_minimized", True)
            delay = item.get("delay", 0.005)
        elif isinstance(item, (tuple, list)):
            win_target = item[0]
            text = item[1] if len(item) > 1 else ""
            allow_min = item[2] if len(item) > 2 else True
            delay = item[3] if len(item) > 3 else 0.005
        else:
            raise ValueError("Each task must be a dict or tuple.")

        ok = type_into_window(
            text=text,
            window=win_target,
            allow_minimized=allow_min,
            delay=delay,
            strict=False,
        )
        return {"index": idx, "window": win_target, "ok": ok}

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(_worker, i, t): i for i, t in enumerate(task_list)}
        for fut in as_completed(futures):
            results.append(fut.result())

    results.sort(key=lambda r: r["index"])
    return results


if __name__ == "__main__":
    print("Detected OS:", OS_TYPE)

    # Example: 12 tasks targeting windows (including minimized ones)
    sample_tasks = [
        {"window": f"Notepad #{i}", "text": f"Line for window {i}\n", "allow_minimized": True}
        for i in range(1, 13)
    ]
    summary = run_multi_window_tasks(sample_tasks, max_workers=12)
    print("Dispatched tasks:", len(summary))
