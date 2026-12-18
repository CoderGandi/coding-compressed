# Python Code Automation Scripts (`automation.py` & Mobile Variants)

This repository contains Python standard-library automation scripts that generate and emit Python code blocks, loops, classes, functions, comprehensions, and exception handlers while tracking indentation automatically.

* **`automation.py` (Windows + IDLE):** Uses `ctypes` (`user32.dll`) to send keystrokes and shortcuts directly to a focused Python IDLE editor window, relying on IDLE's automatic indentation after `:` and tracking `_INDENT`.
* **`pywriter_mobile.py` (Android / iOS — Buffer & ADB):** Works without `ctypes` on mobile environments (such as Termux, Pydroid 3, and Pythonista) using an in-memory code buffer (`"buffer"` mode) or Android Debug Bridge (`"adb"` mode).
* **No-ADB Mobile Variant (Buffer Only):** A lightweight mobile module that builds code in memory, writes `.py` files, and copies to the clipboard (when supported) with zero ADB dependency.

---

## Safety & Failsafes

* **Windows (`automation.py`):** Move the mouse cursor to the top-left corner `(0, 0)` to trigger `_check_failsafe()` and raise a `RuntimeError`. Modifier keys (`Shift`, `Ctrl`) are released in `finally` blocks, and `_sleep_safe()` checks the failsafe during pauses.
* **Mobile (`pywriter_mobile.py` / No-ADB):** Create a file named `STOP_PYWRITER` in the current working directory to trigger `_check_failsafe()`, or stop execution in your terminal/IDE.

---

## Quick Start

### 1. Windows IDLE Automation (`automation.py`)

```python
import time
import automation as auto

time.sleep(5)  # Click inside an empty IDLE editor window
auto.display("Hello from Windows IDLE!")
auto.savefile("hello_idle.py")
