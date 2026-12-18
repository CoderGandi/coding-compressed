Got it—I've updated the `README.md` to use `automatePythonUniversal.py` throughout.

```markdown
# coding-compressed

Compress your code with inbuilt python automating everything.

This repository contains Python standard-library automation scripts that generate and emit Python code blocks, loops, classes, functions, comprehensions, and exception handlers while tracking indentation automatically—plus a cross-platform multi-window automation module.

## Repository Files

* **`automatePython.py` (Windows + IDLE):** Uses `ctypes` (`user32.dll`) to send keystrokes and shortcuts directly to a focused Python IDLE editor window, relying on IDLE's automatic indentation after `:` and tracking `_INDENT`.
* **`automatePythonforMobile.py` (Android / iOS — Buffer & ADB):** Works without `ctypes` on mobile environments (such as Termux, Pydroid 3, and Pythonista) using an in-memory code buffer (`"buffer"` mode) or Android Debug Bridge (`"adb"` mode).
* **`automatePythonUniversal.py` (Cross-Platform Multi-Window Automation):** Auto-detects the OS (Windows, Linux, macOS), accepts a target `window` parameter (title substring or native handle/ID), attempts background/minimized typing on supported controls, and runs tasks concurrently across 10+ windows via `ThreadPoolExecutor`.
* **`reference.md`:** Comprehensive reference documentation covering general `ctypes` C interop and Windows GUI automation.

---

## Safety & Failsafes

* **Windows (`automatePython.py`):** Move the mouse cursor to the top-left corner `(0, 0)` to trigger `_check_failsafe()` and raise a `RuntimeError`. Modifier keys (`Shift`, `Ctrl`) are released in `finally` blocks, and `_sleep_safe()` checks the failsafe during pauses.
* **Mobile (`automatePythonforMobile.py`):** Create a file named `STOP_PYWRITER` in the current working directory to trigger `_check_failsafe()`, or stop execution in your terminal/IDE.
* **Universal / Multi-Window (`automatePythonUniversal.py`):** Uses `strict=False` by default so missing or unsupported windows return `False` instead of crashing the thread pool. Note that on Windows, classic Win32 controls (like classic Notepad) accept background `PostMessageW` (`WM_CHAR`) messages while minimized, whereas modern apps like VS Code, Chrome, and IDLE often require focus. On Linux, `xdotool` is required for X11 window targeting.

---

## Quick Start

### 1. Windows IDLE Automation (`automatePython.py`)

```python
import time
import automatePython as auto

time.sleep(5)  # Click inside an empty IDLE editor window
auto.display("Hello from Windows IDLE!")
auto.savefile("hello_idle.py")

```

### 2. Mobile Automation Without ADB (`mode="buffer"`)

```python
import automatePythonforMobile as auto

auto.set_mode("buffer")
auto.display("Hello from mobile!")
auto.savefile("hello_mobile.py")
print(auto.get_code())

```

### 3. Mobile Live Typing via ADB (`mode="adb"`)

```python
import time
import automatePythonforMobile as auto

auto.set_mode("adb", auto_indent_editor=False)
time.sleep(5)  # Focus target Android editor
auto.display("Typed over ADB")

```

### 4. Cross-Platform & Multi-Window Automation (`automatePythonUniversal.py`)

```python
import automatePythonUniversal as uauto

print("Detected OS:", uauto.OS_TYPE)

# Type into a single window (attempts background typing if minimized)
uauto.type_into_window("Hello Notepad!\n", window="Notepad", allow_minimized=True)

# Run tasks concurrently across 10+ windows
tasks = [
    {"window": f"Notepad #{i}", "text": f"Task {i}\n", "allow_minimized": True}
    for i in range(1, 13)
]
results = uauto.run_multi_window_tasks(tasks, max_workers=12)
print(results)

```

---

## `automatePythonUniversal.py` Function Reference

* **`detect_os()`** — Returns `"windows"`, `"linux"`, `"macos"`, or the lowercased system name.
* **`find_windows(title_contains="")`** — Returns a list of dicts (`{'id', 'title', 'minimized'}`) for matching open windows.
* **`resolve_window(window)`** — Converts a window title substring or native window ID into a handle/ID.
* **`focus_window(window, restore_if_minimized=True)`** — Restores (if minimized) and brings the target window to the foreground.
* **`type_into_window(text, window=None, allow_minimized=True, delay=0.01, strict=False)`** — Types into the specified window using `PostMessageW` on Windows or `xdotool` on Linux.
* **`run_multi_window_tasks(tasks, max_workers=12)`** — Dispatches a list of `(window, text)` tuples or dicts across 10+ windows concurrently using a thread pool and returns sorted results.

---

## Code Generator Function Reference (`automatePython.py` & `automatePythonforMobile.py`)

Below is an illustration for each of the 16 code-generation and control functions.

### 1. `removeIndent(levels=1)`

Decreases the tracked `_INDENT` level (never going below `0`) and sends Backspace keystrokes in `automatePython.py` (or in `automatePythonforMobile.py` when `mode="adb"` and `auto_indent_editor=True`).

```python
auto._emit_line("if True:")
auto.display("Inside block")
auto.removeIndent(1)
auto.display("Back to outer level")

```

### 2. `display(text, is_string=True)`

Emits `print("...")` when `is_string=True` (escaping backslashes, quotes, `\r`, and `\n`), or `print(<text>)` when `is_string=False` for expressions and variables.

```python
auto.display("Score report:")                    # print("Score report:")
auto.display("total + bonus", is_string=False)   # print(total + bonus)

```

### 3. `moreCode(code)`

Accepts a single-line string, a multi-line triple-quoted string, or a list of strings. It dedents outer whitespace, tracks relative indentation levels, and restores `_INDENT` to its starting level when finished.

```python
auto.moreCode("""
    x = 10
    y = 20
    total = x + y
""")

auto.moreCode([
    "items = [1, 2, 3]",
    "print(len(items))",
])

```

### 4. `savefile(filename="generated_app.py")`

In `automatePython.py`, presses `Ctrl+S`, waits `0.8` seconds, types `filename`, and presses `Enter`. In the mobile script, writes the buffered code to `filename` on disk (and copies to the clipboard if supported).

```python
auto.savefile("my_generated_script.py")

```

### 5. `ifOnly(condition_if, action_if)`

Emits `if <condition_if>:`, runs `action_if()`, and closes the block with `removeIndent(1)`.

```python
auto.ifOnly(
    "score >= 50",
    lambda: auto.display("Passed"),
)

```

### 6. `Ifelse(condition_if, action_if, action_else)`

Emits an `if` block and an `else` block, running each callable and closing both blocks.

```python
auto.Ifelse(
    "is_ready",
    lambda: auto.display("Ready to run"),
    lambda: auto.display("Waiting..."),
)

```

### 7. `IfelifNelse(condition_if, action_if, action_else=None, **elif_blocks)`

Emits an `if` block, iterates through `elif_blocks` in order (each value is a `(condition_str, action_callable)` tuple), and emits an optional `else` block.

```python
auto.IfelifNelse(
    "grade >= 90",
    lambda: auto.display("A"),
    action_else=lambda: auto.display("C or below"),
    b_tier=("grade >= 80", lambda: auto.display("B")),
)

```

### 8. `forLoop(iterVar, iterable, occur)`

Emits `for <iterVar> in <iterable>:`, invokes `occur()`, and closes the block.

```python
auto.forLoop(
    "name",
    '["Ada", "Linus", "Grace"]',
    lambda: auto.display("f'Hello {name}'", is_string=False),
)

```

### 9. `whileLoop(condition, action, terminator=None, max_guard=10000)`

Optionally emits a setup line (`terminator`) before the loop, initializes `_loop_guard = 0`, injects a guard check inside the `while` loop that raises `RuntimeError` if `_loop_guard >= max_guard`, calls `action()`, and closes the block.

```python
def step():
    auto.display("count", is_string=False)
    auto.moreCode("count += 1")

auto.whileLoop(
    "count < 3",
    step,
    terminator="count = 0",
    max_guard=50,
)

```

### 10. `createAdecor(name)`

Emits `@<name>` (stripping any extra leading `@` so only one `@` is written) without increasing `_INDENT`.

```python
auto.createAdecor("@staticmethod")
auto.createAfunction("helper", body=lambda: auto.display("Static helper"))

```

### 11. `createAfunction(name, params="", body=None)`

Emits `def <name>(<params>):`, calls `body()` (or emits `pass` if `body` is `None`), and closes the block.

```python
def add_body():
    auto.moreCode("return a + b")

auto.createAfunction("add", params="a, b", body=add_body)

```

### 12. `createAclass(name, inherit="", body=None)`

Emits `class <name>(<inherit>):` when `inherit` is non-empty or `class <name>:` when empty, runs `body()` (or emits `pass` if `None`), and closes the block.

```python
def worker_body():
    auto.createAfunction("run", params="self", body=lambda: auto.display("Running worker"))

auto.createAclass("Worker", inherit="object", body=worker_body)

```

### 13. `tryExcept(try_action, except_action, error_type="Exception as e")`

Emits `try:` and `except <error_type>:` blocks, executing each callable and closing each block.

```python
auto.tryExcept(
    try_action=lambda: auto.moreCode("value = int('42')"),
    except_action=lambda: auto.display("f'Invalid number: {e}'", is_string=False),
    error_type="ValueError as e",
)

```

### 14. `tryExceptFinally(try_action, except_action, finally_action, error_type="Exception as e")`

Emits `try:`, `except <error_type>:`, and `finally:` blocks, running all three callables and closing each block.

```python
auto.tryExceptFinally(
    try_action=lambda: auto.display("risky_op()", is_string=False),
    except_action=lambda: auto.display("f'Error: {e}'", is_string=False),
    finally_action=lambda: auto.display("Cleanup complete"),
    error_type="Exception as e",
)

```

### 15. `withBlock(expression, alias, action)`

Emits `with <expression> as <alias>:` when `alias` is provided, or `with <expression>:` when `alias` is `None`/empty, runs `action()`, and closes the block.

```python
auto.withBlock(
    'open("notes.txt", "w", encoding="utf-8")',
    "fh",
    lambda: auto.moreCode('fh.write("Hello file\\n")'),
)

```

### 16. `comp(var_name, expression, iterVar, iterable, condition=None, ds="list")`

Emits a single-line comprehension (`list` `[...]`, `set` `{...}`, or `dict` `{...}`) assigned to `var_name`, with an optional `if <condition>` filter.

```python
auto.comp("squares", "n * n", "n", "range(5)", condition="n % 2 == 0", ds="list")
auto.comp("unique_lens", "len(w)", "w", "words", ds="set")
auto.comp("len_map", "w: len(w)", "w", "words", ds="dict")

```

```

```
