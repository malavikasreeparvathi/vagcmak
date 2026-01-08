import tkinter as tk
from functools import partial
import pyautogui

from state.state_manager import StateManager


class VirtualKeyboard:
    def __init__(self, state_manager: StateManager):
        self.state_manager = state_manager
        self.root = None
        self.visible = False

        self.keys = [
            ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"],
            ["A", "S", "D", "F", "G", "H", "J", "K", "L"],
            ["Z", "X", "C", "V", "B", "N", "M"],
            ["SPACE", "BSPACE", "ENTER"],
        ]

        self.buttons = {}
        self.default_bg = None

    def press_key(self, key: str):
        if key == "SPACE":
            pyautogui.press("space")
        elif key == "BSPACE":
            pyautogui.press("backspace")
        elif key == "ENTER":
            pyautogui.press("enter")
        else:
            pyautogui.press(key.lower())

    def _on_key_press(self, key):
        self.press_key(key)

    # -------- Thread-safe UI updates --------
    def highlight_key(self, key):
        if self.root:
            self.root.after(0, self._highlight_key_ui, key)

    def _highlight_key_ui(self, key):
        for btn in self.buttons.values():
            btn.config(bg=self.default_bg)
        if key in self.buttons:
            self.buttons[key].config(bg="yellow")

    def clear_highlight(self):
        if self.root:
            self.root.after(0, self._clear_highlight_ui)

    def _clear_highlight_ui(self):
        for btn in self.buttons.values():
            btn.config(bg=self.default_bg)

    # ---------------------------------------

    def _poll_state(self):
        if self.state_manager.get_state() != StateManager.KEYBOARD:
            self.hide()
        elif self.root:
            self.root.after(200, self._poll_state)

    def show(self):
        if self.visible:
            return

        self.root = tk.Tk()
        self.root.title("Virtual Keyboard")
        self.root.attributes("-topmost", True)
        self.root.resizable(False, False)

        for r, row in enumerate(self.keys):
            for c, key in enumerate(row):
                btn = tk.Button(
                    self.root,
                    text=key,
                    width=8,
                    height=3,
                    font=("Arial", 12),
                    command=partial(self._on_key_press, key),
                )
                btn.grid(row=r, column=c, padx=3, pady=3)

                if self.default_bg is None:
                    self.default_bg = btn.cget("bg")
                self.buttons[key] = btn

        # Dock to right
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        ww = self.root.winfo_reqwidth()
        wh = self.root.winfo_reqheight()

        x = sw - ww - 20
        y = (sh - wh) // 2
        self.root.geometry(f"+{x}+{y}")

        self.visible = True
        self.root.protocol("WM_DELETE_WINDOW", self.hide)

        self.root.after(200, self._poll_state)
        self.root.mainloop()

    def hide(self):
        if self.root:
            self.visible = False
            self._clear_highlight_ui()
            self.root.destroy()
            self.root = None
