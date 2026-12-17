### 1. Setup (Always at the top of your file)

* **`import ctypes`**
Loads Python's built-in bridge to C and Windows.
* **`win = ctypes.windll.user32`**
Opens Windows' built-in GUI toolbox (`user32.dll`) and saves it in a short variable called `win`.

---

### 2. Popups & Screen Info

* **`win.MessageBoxW(None, "Message", "Title", 0)`**
Pops up a real Windows alert box. (`None` = no parent window, `0` = standard OK button).
* **`win.GetSystemMetrics(0)`**
Returns your screen **width** in pixels (e.g., `1366`).
* **`win.GetSystemMetrics(1)`**
Returns your screen **height** in pixels (e.g., `768`).

---

### 3. Mouse Control

* **`win.SetCursorPos(x, y)`**
Teleports the mouse cursor straight to the `(x, y)` spot on your screen. *(Must be whole integers, not decimals).*
* **`win.mouse_event(action, 0, 0, 0, 0)`**
Sends a mouse button action where the cursor is sitting:
* `2` = Left button **DOWN**
* `4` = Left button **UP**
* `8` = Right button **DOWN**
* `16` = Right button **UP**



---

### 4. Keyboard Control

* **`win.keybd_event(key_code, 0, action, 0)`**
Presses or releases a keyboard key:
* `key_code` = The key's ID number (`65` = `'A'`, `13` = `Enter`, or use Python's `ord('A')` to get it automatically).
* `action`:
* `0` = Key **DOWN**
* `2` = Key **UP**





---

### 5. Finding Windows (Lesson 6)

* **`win.FindWindowW.restype = ctypes.c_void_p`**
Tells Python to read a full 64-bit window ID number without cutting it in half.
* **`win.FindWindowW(None, "Exact Window Title")`**
Searches open windows for that exact title and returns its secret Window ID number (or `None` if it isn't open).

---

### Quick Memory Trick for the Numbers

Notice how every action comes in a **DOWN / UP** pair:

* **Mouse Left:** `2` (down), `4` (up)
* **Mouse Right:** `8` (down), `16` (up)
* **Keyboard:** `0` (down), `2` (up)
