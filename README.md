# coding-compressed

Compress your code with inbuilt python automating everything[cite: 1].

This repository contains Python standard-library automation scripts that generate and emit Python code blocks, loops, classes, functions, comprehensions, and exception handlers while tracking indentation automatically.

## Repository Files

* **`automatePython.py` (Windows + IDLE):** Uses `ctypes` (`user32.dll`) to send keystrokes and shortcuts directly to a focused Python IDLE editor window, relying on IDLE's automatic indentation after `:` and tracking `_INDENT`[cite: 1].
* **`automatePythonforMobile.py` (Android / iOS — Buffer & ADB):** *(Update filename if different)* Works without `ctypes` on mobile environments (such as Termux, Pydroid 3, and Pythonista) using an in-memory code buffer (`"buffer"` mode) or Android Debug Bridge (`"adb"` mode)[cite: 1].
* **`reference.md`:** Reference documentation for the project[cite: 1].

---

## Safety & Failsafes

* **Windows (`automatePython.py`):** Move the mouse cursor to the top-left corner `(0, 0)` to trigger `_check_failsafe()` and raise a `RuntimeError`. Modifier keys (`Shift`, `Ctrl`) are released in `finally` blocks, and `_sleep_safe()` checks the failsafe during pauses[cite: 1].
* **Mobile (`automatePythonforMobile.py`):** Create a file named `STOP_PYWRITER` in the current working directory to trigger `_check_failsafe()`, or stop execution in your terminal/IDE[cite: 1].

---

## Quick Start

### 1. Windows IDLE Automation (`automatePython.py`)

```python
import time
import automatePython as auto

time.sleep(5)  # Click inside an empty IDLE editor window
auto.display("Hello from Windows IDLE!")
auto.savefile("hello_idle.py")
