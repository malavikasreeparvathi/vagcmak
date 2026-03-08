import sys
import threading
import pyautogui
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QPushButton, 
                             QGridLayout, QHBoxLayout, QVBoxLayout, QLabel, QFrame,
                             QGraphicsDropShadowEffect)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QObject
from PyQt5.QtGui import QColor

import config
from state.state_manager import StateManager


COMMON_WORDS = [
    "the","be","to","of","and","a","in","that","have","i","it","for","not","on",
    "with","he","as","you","do","at","this","but","his","by","from","they","we",
    "say","her","she","or","an","will","my","one","all","would","there","their",
    "what","so","up","out","if","about","who","get","which","go","me","when",
    "make","can","like","time","no","just","him","know","take","people","into",
    "year","your","good","some","could","them","see","other","than","then","now"
]


class KeyboardSignals(QObject):

    press_key_sig = pyqtSignal(str)
    highlight_key_sig = pyqtSignal(str)
    update_suggestions_sig = pyqtSignal(list)
    highlight_suggestion_sig = pyqtSignal(int)
    select_suggestion_sig = pyqtSignal(int)
    close_sig = pyqtSignal()


class ModernKeyboardWindow(QMainWindow):

    def __init__(self, signals, key_layout):

        super().__init__()

        self.signals = signals
        self.key_layout = key_layout
        self.buttons = {}
        self.suggestion_buttons = []

        self.init_ui()
        self.connect_signals()

    # enable dragging of the keyboard window
    def mousePressEvent(self, event):
        self.oldPos = event.globalPos()

    def mouseMoveEvent(self, event):
        delta = event.globalPos() - self.oldPos
        self.move(self.x() + delta.x(), self.y() + delta.y())
        self.oldPos = event.globalPos()

    def init_ui(self):

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)

        main_widget = QWidget()
        self.setCentralWidget(main_widget)

        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(20,20,20,20)

        self.setStyleSheet(f"""
            QWidget {{
                background-color: {config.UI_BG_TRANSPARENT};
                border-radius: 20px;
                border: 2px solid {config.UI_BORDER_COLOR};
                font-family: 'Segoe UI';
            }}
            QPushButton {{
                background-color: {config.UI_KEY_DEFAULT};
                color: {config.UI_NEON_BLUE};
                border: 1px solid {config.UI_BORDER_COLOR};
                border-radius: 10px;
                font-size: 24px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {config.UI_KEY_HOVER};
            }}
            QPushButton:pressed {{
                background-color: {config.UI_KEY_PRESS};
                color: white;
            }}
        """)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(config.UI_NEON_BLUE))
        shadow.setOffset(0,0)
        main_widget.setGraphicsEffect(shadow)

        suggestion_layout = QHBoxLayout()

        # only one suggestion button
        btn = QPushButton("")
        btn.setFixedSize(250,70)

        btn.setStyleSheet(f"""
            QPushButton {{
                color: {config.UI_NEON_PURPLE};
                border: 1px solid {config.UI_NEON_PURPLE};
                font-size: 20px;
            }}
        """)

        btn.clicked.connect(lambda checked, idx=0: self.on_suggestion_click(idx))
        suggestion_layout.addWidget(btn)
        self.suggestion_buttons.append(btn)

        main_layout.addLayout(suggestion_layout)

        keyboard_layout = QVBoxLayout()
        keyboard_layout.setSpacing(10)

        for row_keys in self.key_layout:

            row_layout = QHBoxLayout()
            row_layout.setSpacing(10)

            for key in row_keys:

                btn = QPushButton(key)
                btn.setFixedHeight(85)

                btn.clicked.connect(lambda checked, k=key: self.on_key_click(k))

                row_layout.addWidget(btn)
                self.buttons[key] = btn

            keyboard_layout.addLayout(row_layout)

        main_layout.addLayout(keyboard_layout)

        screen_geo = QApplication.primaryScreen().availableGeometry()

        w,h = 1000,650

        x = max(0,screen_geo.width()-w-50)
        y = max(0,(screen_geo.height()-h)//2)

        self.setGeometry(x,y,w,h)


    def connect_signals(self):

        self.signals.press_key_sig.connect(self.animate_key_press)
        self.signals.highlight_key_sig.connect(self.update_highlight)
        self.signals.update_suggestions_sig.connect(self.update_suggestions_ui)
        self.signals.highlight_suggestion_sig.connect(self.update_suggestion_highlight)
        self.signals.close_sig.connect(self.close)


    def on_key_click(self,key):

        self.signals.press_key_sig.emit(key)


    def on_suggestion_click(self,index):

        self.signals.select_suggestion_sig.emit(index)


    def animate_key_press(self,key):

        if key in self.buttons:

            btn = self.buttons[key]

            btn.setStyleSheet(f"""
                background-color: {config.UI_KEY_PRESS};
                color: white;
                border: 2px solid white;
            """)

            QTimer.singleShot(200, lambda: self.reset_key_style(btn))


    def reset_key_style(self,btn):

        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {config.UI_KEY_DEFAULT};
                color: {config.UI_NEON_BLUE};
                border: 1px solid {config.UI_BORDER_COLOR};
                border-radius: 10px;
                font-size: 14px;
                font-weight: bold;
            }}
        """)


    def update_highlight(self,key):

        for k,btn in self.buttons.items():
            if k != key:
                self.reset_key_style(btn)

        if key in self.buttons:

            self.buttons[key].setStyleSheet(f"""
                background-color: {config.UI_KEY_HOVER};
                color: white;
                border: 1px solid {config.UI_NEON_BLUE};
            """)


    def update_suggestions_ui(self,suggestions):

        if suggestions:
            self.suggestion_buttons[0].setText(suggestions[0])


    def update_suggestion_highlight(self,index):

        if index == 0:

            btn = self.suggestion_buttons[0]

            btn.setStyleSheet(f"""
                background-color: {config.UI_KEY_HOVER};
                color: white;
                border: 2px solid {config.UI_NEON_PURPLE};
            """)


class VirtualKeyboard:

    def __init__(self,state_manager:StateManager):

        self.state_manager = state_manager

        self.keys = [
            ["Q","W","E","R","T","Y","U","I","O","P"],
            ["A","S","D","F","G","H","J","K","L"],
            ["Z","X","C","V","B","N","M"],
            ["SPACE","BSPACE","ENTER","CAPS"]
        ]

        self.current_word = ""
        self.suggestions = [""]

        # caps state variable
        self.caps_enabled = False

        self.signals = KeyboardSignals()

        self.app = None
        self.window = None


    def show(self):

        if not QApplication.instance():
            self.app = QApplication(sys.argv)
        else:
            self.app = QApplication.instance()

        self.window = ModernKeyboardWindow(self.signals,self.keys)

        self.signals.press_key_sig.connect(self.press_key)
        self.signals.select_suggestion_sig.connect(self.select_suggestion)

        self.window.show()

        self.poll_timer = QTimer()
        self.poll_timer.timeout.connect(self._poll_state)
        self.poll_timer.start(200)

        self.update_suggestions()

        self.app.exec_()


    def _poll_state(self):

        if self.state_manager.get_state() != StateManager.KEYBOARD:

            self.window.close()
            self.app.quit()


    def press_key(self,key):

        self.highlight_key(key)

        if key == "SPACE":

            pyautogui.press("space")
            self.current_word = ""
            self.update_suggestions()

        elif key == "BSPACE":

            pyautogui.press("backspace")
            self.current_word = self.current_word[:-1]
            self.update_suggestions()

        elif key == "ENTER":

            pyautogui.press("enter")
            self.current_word = ""
            self.update_suggestions()

        elif key == "CAPS":

            return

        else:

            # apply caps logic
            if self.caps_enabled:
                pyautogui.press(key.upper())
            else:
                pyautogui.press(key.lower())

            self.current_word += key.lower()
            self.update_suggestions()


    def select_suggestion(self,index):

        if index == 0:

            word = self.suggestions[0]

            if word:

                for _ in range(len(self.current_word)):
                    pyautogui.press("backspace")

                pyautogui.write(word)
                pyautogui.press("space")

                self.current_word = ""
                self.update_suggestions()


    def update_suggestions(self):

        if not self.current_word:

            self.suggestions = [""]

        else:

            matches = [w for w in COMMON_WORDS if w.startswith(self.current_word.lower())]
            self.suggestions = matches[:1] if matches else [""]

        self.signals.update_suggestions_sig.emit(self.suggestions)


    def highlight_key(self,key):

        self.signals.highlight_key_sig.emit(key)


    def highlight_suggestion(self,index):

        self.signals.highlight_suggestion_sig.emit(index)


    def clear_highlight(self):

        self.signals.highlight_key_sig.emit("")
        self.signals.highlight_suggestion_sig.emit(-1)


    def set_caps_on(self):

        # enable caps state and highlight caps key

        self.caps_enabled = True

        if self.window and "CAPS" in self.window.buttons:

            btn = self.window.buttons["CAPS"]

            btn.setStyleSheet(f"""
                background-color: {config.UI_KEY_PRESS};
                color: white;
                border: 2px solid white;
            """)


    def set_caps_off(self):

        # disable caps state and remove highlight

        self.caps_enabled = False

        if self.window and "CAPS" in self.window.buttons:

            btn = self.window.buttons["CAPS"]
            self.window.reset_key_style(btn)