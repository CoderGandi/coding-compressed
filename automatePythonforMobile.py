import os
import shutil
import subprocess

# Global indentation tracker and code buffer
_INDENT = 0
_BUFFER = []
_SPACES_PER_INDENT = 4
_STOP_FILE = "STOP_PYWRITER"


def set_indent_size(spaces=4):
    """Set number of spaces per indentation level."""
    global _SPACES_PER_INDENT
    _SPACES_PER_INDENT = max(1, int(spaces))


def reset_buffer():
    """Clear generated code buffer and reset indentation to 0."""
    global _INDENT
    _BUFFER.clear()
    _INDENT = 0


def get_code():
    """Return the generated Python code as a single string."""
    return "\n".join(_BUFFER) + ("\n" if _BUFFER else "")


def copy_to_clipboard():
    """Copy buffered code to clipboard when Termux:API or Pythonista is available."""
    code = get_code()
    if not code:
        return False

    # Termux:API (Android)
    if shutil.which("termux-clipboard-set"):
        try:
            subprocess.run(
                ["termux-clipboard-set"],
                input=code,
                text=True,
                check=True,
                timeout=5,
            )
            return True
        except (subprocess.SubprocessError, OSError):
            return False

    # Pythonista (iOS)
    try:
        cb = __import__("clipboard")
        cb.set(code)
        return True
    except (ImportError, AttributeError):
        return False


def _check_failsafe():
    """Abort safely if the stop file exists."""
    if _STOP_FILE and os.path.exists(_STOP_FILE):
        raise RuntimeError(f"Failsafe triggered: stop file '{_STOP_FILE}' detected.")


def _emit_line(line):
    """Append an indented line to the buffer and track ':' indents."""
    global _INDENT
    _check_failsafe()
    clean_line = str(line).rstrip("\r\n")
    indent_prefix = " " * (_INDENT * _SPACES_PER_INDENT)
    _BUFFER.append(f"{indent_prefix}{clean_line}" if clean_line else "")

    stripped = clean_line.split("#", 1)[0].strip()
    if stripped.endswith(":"):
        _INDENT += 1


def _dedent_pure(text):
    """Pure-Python helper to remove common leading whitespace from multi-line strings."""
    expanded_lines = [ln.expandtabs(_SPACES_PER_INDENT) for ln in str(text).splitlines()]
    non_empty = [ln for ln in expanded_lines if ln.strip()]
    if not non_empty:
        return []
    min_indent = min(len(ln) - len(ln.lstrip(" ")) for ln in non_empty)
    return [ln[min_indent:] if len(ln) >= min_indent else "" for ln in expanded_lines]


def _run_action(action):
    """Execute a callable action or emit 'pass' if None."""
    if action is None:
        _emit_line("pass")
    elif callable(action):
        action()
    else:
        raise TypeError("Block action must be callable or None.")


# ---------------------------------------------------------------------------
# Public Functions
# ---------------------------------------------------------------------------

def removeIndent(levels=1):
    """Decrease _INDENT safely (never below 0)."""
    global _INDENT
    if levels <= 0:
        return
    _INDENT = max(0, _INDENT - int(levels))


def display(text, is_string=True):
    """Emit print("text") if is_string=True, else print(text)."""
    if is_string:
        escaped = (
            str(text)
            .replace("\\", "\\\\")
            .replace('"', '\\"')
            .replace("\r", "\\r")
            .replace("\n", "\\n")
        )
        _emit_line(f'print("{escaped}")')
    else:
        _emit_line(f"print({text})")


def moreCode(code):
    """Dedents multi-line code or lists of lines and restores _INDENT afterward."""
    start_indent = _INDENT

    if isinstance(code, (list, tuple)):
        raw_lines = [str(item).expandtabs(_SPACES_PER_INDENT) for item in code]
    else:
        raw_lines = _dedent_pure(code)

    indent_stack = [0]
    expecting_indent = False

    for raw in raw_lines:
        if not raw.strip():
            _BUFFER.append("")
            continue

        leading = len(raw) - len(raw.lstrip(" "))
        stripped = raw.lstrip(" ")

        if expecting_indent:
            if leading > indent_stack[-1]:
                indent_stack.append(leading)
            expecting_indent = False
        else:
            while len(indent_stack) > 1 and leading < indent_stack[-1]:
                indent_stack.pop()
                removeIndent(1)

        _emit_line(stripped)

        if stripped.split("#", 1)[0].strip().endswith(":"):
            expecting_indent = True

    while _INDENT > start_indent:
        removeIndent(1)


def savefile(filename="generated_app.py"):
    """Write buffered code directly to a .py file and copy to clipboard if supported."""
    _check_failsafe()
    target = str(filename)
    parent = os.path.dirname(target)
    if parent:
        os.makedirs(parent, exist_ok=True)

    with open(target, "w", encoding="utf-8") as f:
        f.write(get_code())

    copied = copy_to_clipboard()
    note = " and copied to clipboard" if copied else ""
    print(f"Saved {target}{note}.")


def ifOnly(condition_if, action_if):
    _emit_line(f"if {condition_if}:")
    _run_action(action_if)
    removeIndent(1)


def Ifelse(condition_if, action_if, action_else):
    _emit_line(f"if {condition_if}:")
    _run_action(action_if)
    removeIndent(1)

    _emit_line("else:")
    _run_action(action_else)
    removeIndent(1)


def IfelifNelse(condition_if, action_if, action_else=None, **elif_blocks):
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
    _emit_line(f"for {iterVar} in {iterable}:")
    _run_action(occur)
    removeIndent(1)


def whileLoop(condition, action, terminator=None, max_guard=10000):
    if terminator is not None and str(terminator).strip():
        _emit_line(str(terminator))

    _emit_line("_loop_guard = 0")
    _emit_line(f"while {condition}:")
    _emit_line("_loop_guard += 1")
    _emit_line(f"if _loop_guard >= {int(max_guard)}:")
    _emit_line('raise RuntimeError("While loop exceeded max_guard limit")')
    removeIndent(1)

    _run_action(action)
    removeIndent(1)


def createAdecor(name):
    clean_name = str(name).lstrip("@").strip()
    _emit_line(f"@{clean_name}")


def createAfunction(name, params="", body=None):
    _emit_line(f"def {name}({params}):")
    _run_action(body)
    removeIndent(1)


def createAclass(name, inherit="", body=None):
    if inherit and str(inherit).strip():
        _emit_line(f"class {name}({inherit}):")
    else:
        _emit_line(f"class {name}:")
    _run_action(body)
    removeIndent(1)


def tryExcept(try_action, except_action, error_type="Exception as e"):
    _emit_line("try:")
    _run_action(try_action)
    removeIndent(1)

    _emit_line(f"except {error_type}:")
    _run_action(except_action)
    removeIndent(1)


def tryExceptFinally(try_action, except_action, finally_action, error_type="Exception as e"):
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
    if alias is not None and str(alias).strip():
        _emit_line(f"with {expression} as {alias}:")
    else:
        _emit_line(f"with {expression}:")
    _run_action(action)
    removeIndent(1)


def comp(var_name, expression, iterVar, iterable, condition=None, ds="list"):
    cond_part = f" if {condition}" if condition else ""
    ds_key = str(ds).lower().strip()

    if ds_key == "list":
        _emit_line(f"{var_name} = [{expression} for {iterVar} in {iterable}{cond_part}]")
    elif ds_key in ("set", "dict"):
        _emit_line(f"{var_name} = {{{expression} for {iterVar} in {iterable}{cond_part}}}")
    else:
        raise ValueError("ds must be one of: 'list', 'set', or 'dict'.")
