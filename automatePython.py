import ctypes
import time

# Global indentation tracker for Python IDLE
_INDENT = 0

# Typing & safety configuration
_CHAR_DELAY = 0.01
_LINE_DELAY = 0.04
_KEY_DELAY = 0.02
_FAILSAFE_ENABLED = True

# Windows API constants
_VK_BACK = 0x08
_VK_TAB = 0x09
_VK_RETURN = 0x0D
_VK_SHIFT = 0x10
_VK_CONTROL = 0x11
_VK_S = 0x53
_KEYEVENTF_KEYUP = 0x0002

_user32 = ctypes.windll.user32


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


def _check_failsafe():
    """Abort safely if the mouse cursor is moved to the top-left corner (0, 0)."""
    if not _FAILSAFE_ENABLED:
        return
    pt = _POINT()
    if _user32.GetCursorPos(ctypes.byref(pt)):
        if pt.x == 0 and pt.y == 0:
            raise RuntimeError("Failsafe triggered: mouse cursor moved to (0, 0).")


def _press_vk(vk_code, delay=_KEY_DELAY):
    """Press and release a single virtual key via keybd_event."""
    _check_failsafe()
    _user32.keybd_event(vk_code, 0, 0, 0)
    time.sleep(delay)
    _user32.keybd_event(vk_code, 0, _KEYEVENTF_KEYUP, 0)
    time.sleep(delay)


def _hotkey(modifier_vk, key_vk, delay=_KEY_DELAY):
    """Press a modifier + key combination via keybd_event."""
    _check_failsafe()
    _user32.keybd_event(modifier_vk, 0, 0, 0)
    time.sleep(delay)
    _user32.keybd_event(key_vk, 0, 0, 0)
    time.sleep(delay)
    _user32.keybd_event(key_vk, 0, _KEYEVENTF_KEYUP, 0)
    time.sleep(delay)
    _user32.keybd_event(modifier_vk, 0, _KEYEVENTF_KEYUP, 0)
    time.sleep(delay)


def _type_char(ch):
    """Type a single character using VkKeyScanW and keybd_event."""
    if ch == "\n":
        _press_vk(_VK_RETURN)
        return
    if ch == "\t":
        _press_vk(_VK_TAB)
        return

    res = _user32.VkKeyScanW(ord(ch))
    if res == -1:
        return

    vk = res & 0xFF
    shift_state = (res >> 8) & 0xFF

    if shift_state & 1:
        _user32.keybd_event(_VK_SHIFT, 0, 0, 0)
    if shift_state & 2:
        _user32.keybd_event(_VK_CONTROL, 0, 0, 0)

    _user32.keybd_event(vk, 0, 0, 0)
    time.sleep(_CHAR_DELAY)
    _user32.keybd_event(vk, 0, _KEYEVENTF_KEYUP, 0)

    if shift_state & 2:
        _user32.keybd_event(_VK_CONTROL, 0, _KEYEVENTF_KEYUP, 0)
    if shift_state & 1:
        _user32.keybd_event(_VK_SHIFT, 0, _KEYEVENTF_KEYUP, 0)

    time.sleep(_CHAR_DELAY)


def _type_text(text):
    """Type a string character by character safely."""
    for ch in text:
        _check_failsafe()
        _type_char(ch)


def _emit_line(line):
    """Type a single line (without manual leading indentation), press Enter, and track ':' indents."""
    global _INDENT
    clean_line = line.rstrip("\r\n")
    _type_text(clean_line)
    _press_vk(_VK_RETURN)
    time.sleep(_LINE_DELAY)

    stripped = clean_line.split("#", 1)[0].strip()
    if stripped.endswith(":"):
        _INDENT += 1


def _dedent_pure(text):
    """Pure-Python helper to remove common leading whitespace from multi-line strings."""
    lines = text.splitlines()
    non_empty = [ln for ln in lines if ln.strip()]
    if not non_empty:
        return []
    min_indent = min(len(ln) - len(ln.lstrip(" \t")) for ln in non_empty)
    return [ln[min_indent:] if len(ln) >= min_indent else "" for ln in lines]


def _run_action(action):
    """Execute a callable action or emit 'pass' if None."""
    if action is None:
        _emit_line("pass")
    elif callable(action):
        action()
    else:
        raise TypeError("Block action must be callable or None.")


# ---------------------------------------------------------------------------
# Required Public Functions
# ---------------------------------------------------------------------------

def removeIndent(levels=1):
    """Unindent in IDLE via keybd_event (Backspace) and decrement _INDENT safely."""
    global _INDENT
    if levels <= 0:
        return
    for _ in range(int(levels)):
        if _INDENT <= 0:
            _INDENT = 0
            break
        _press_vk(_VK_BACK)
        _INDENT -= 1


def display(text, is_string=True):
    """Type print("text") if is_string=True, else print(text)."""
    if is_string:
        escaped = str(text).replace("\\", "\\\\").replace('"', '\\"')
        _emit_line(f'print("{escaped}")')
    else:
        _emit_line(f"print({text})")


def moreCode(code):
    """
    Accept a single-line string, triple-quoted multi-line string, or list of strings.
    Dedents outer whitespace using pure string methods, types each line while respecting
    IDLE's auto-indent, and returns _INDENT to the exact level it started at.
    """
    global _INDENT
    start_indent = _INDENT

    if isinstance(code, (list, tuple)):
        raw_lines = [str(item) for item in code]
    else:
        raw_lines = _dedent_pure(str(code))

    # Track relative indent levels from leading spaces in the input code
    indent_stack = [0]

    for raw in raw_lines:
        if not raw.strip():
            _press_vk(_VK_RETURN)
            time.sleep(_LINE_DELAY)
            continue

        leading = len(raw) - len(raw.lstrip(" \t"))
        stripped = raw.lstrip(" \t")

        while len(indent_stack) > 1 and leading < indent_stack[-1]:
            indent_stack.pop()
            removeIndent(1)

        _emit_line(stripped)

        if stripped.split("#", 1)[0].strip().endswith(":"):
            indent_stack.append(leading + 4)

    while _INDENT > start_indent:
        removeIndent(1)


def savefile(filename="generated_app.py"):
    """Press Ctrl+S, wait 0.8 seconds, type filename, and press Enter."""
    _hotkey(_VK_CONTROL, _VK_S)
    time.sleep(0.8)
    _type_text(str(filename))
    _press_vk(_VK_RETURN)
    time.sleep(_LINE_DELAY)


def ifOnly(condition_if, action_if):
    """Emit an if block, run action_if(), and close the block with removeIndent(1)."""
    _emit_line(f"if {condition_if}:")
    _run_action(action_if)
    removeIndent(1)


def Ifelse(condition_if, action_if, action_else):
    """Emit if and else blocks, running their respective callables and closing each block."""
    _emit_line(f"if {condition_if}:")
    _run_action(action_if)
    removeIndent(1)

    _emit_line("else:")
    _run_action(action_else)
    removeIndent(1)


def IfelifNelse(condition_if, action_if, action_else=None, **elif_blocks):
    """Emit if, all elif blocks in order, and an optional else block."""
    _emit_line(f"if {condition_if}:")
    _run_action(action_if)
    removeIndent(1)

    for _, block in elif_blocks.items():
        if not isinstance(block, (tuple, list)) or len(block) != 2:
            raise ValueError("Each elif_blocks value must be a (condition_str, action_callable) tuple.")
        elif_cond, elif_action = block
        _emit_line(f"elif {elif_cond}:")
        _run_action(elif_action)
        removeIndent(1)

    if action_else is not None:
        _emit_line("else:")
        _run_action(action_else)
        removeIndent(1)


def forLoop(iterVar, iterable, occur):
    """Emit a for loop, call occur(), and close the block."""
    _emit_line(f"for {iterVar} in {iterable}:")
    _run_action(occur)
    removeIndent(1)


def whileLoop(condition, action, terminator=None, max_guard=10000):
    """
    Optionally emit a terminator setup line before the loop, inject a pure-Python _guard
    iteration counter inside the while block, call action(), and close the block.
    """
    if terminator is not None and str(terminator).strip():
        _emit_line(str(terminator))

    _emit_line("_guard = 0")
    _emit_line(f"while {condition}:")
    _emit_line("_guard += 1")
    _emit_line(f"if _guard > {int(max_guard)}:")
    _emit_line('raise RuntimeError("While loop exceeded max_guard limit")')
    removeIndent(1)

    _run_action(action)
    removeIndent(1)


def createAdecor(name):
    """Emit @<name> ensuring a single leading '@' without increasing _INDENT."""
    clean_name = str(name).lstrip("@").strip()
    _emit_line(f"@{clean_name}")


def createAfunction(name, params="", body=None):
    """Emit a function definition, run body() (or 'pass' if None), and close the block."""
    _emit_line(f"def {name}({params}):")
    _run_action(body)
    removeIndent(1)


def createAclass(name, inherit="", body=None):
    """Emit a class definition, run body() (or 'pass' if None), and close the block."""
    if inherit and str(inherit).strip():
        _emit_line(f"class {name}({inherit}):")
    else:
        _emit_line(f"class {name}:")
    _run_action(body)
    removeIndent(1)


def tryExcept(try_action, except_action, error_type="Exception as e"):
    """Emit try and except blocks."""
    _emit_line("try:")
    _run_action(try_action)
    removeIndent(1)

    _emit_line(f"except {error_type}:")
    _run_action(except_action)
    removeIndent(1)


def tryExceptFinally(try_action, except_action, finally_action, error_type="Exception as e"):
    """Emit try, except, and finally blocks."""
    _emit_line("try:")
    _run_action(try_action)
    removeIndent(1)

    _emit_line(f"except {error_type}:")
    _run_action(except_action)
    removeIndent(1)

    _emit_line("finally:")
    _run_action(finally_action)
    removeIndent(1)


def withBlock(expression, alias, action):
    """Emit a with block (with or without 'as <alias>'), run action(), and close the block."""
    if alias is not None and str(alias).strip():
        _emit_line(f"with {expression} as {alias}:")
    else:
        _emit_line(f"with {expression}:")
    _run_action(action)
    removeIndent(1)


def comp(var_name, expression, iterVar, iterable, condition=None, ds="list"):
    """Emit a one-line list, set, or dict comprehension assigned to var_name."""
    cond_part = f" if {condition}" if condition else ""
    ds_key = str(ds).lower().strip()

    if ds_key == "list":
        _emit_line(f"{var_name} = [{expression} for {iterVar} in {iterable}{cond_part}]")
    elif ds_key == "set":
        _emit_line(f"{var_name} = {{{expression} for {iterVar} in {iterable}{cond_part}}}")
    elif ds_key == "dict":
        _emit_line(f"{var_name} = {{{expression} for {iterVar} in {iterable}{cond_part}}}")
    else:
        raise ValueError("ds must be one of: 'list', 'set', or 'dict'.")
