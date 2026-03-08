# this module continuously listens for voice commands using vosk speech recognition
# commands must start with the wake word "computer"

import json
import threading
import time
import queue
import pyautogui

import sounddevice as sd
from vosk import Model, KaldiRecognizer

from state.state_manager import StateManager


class VoiceListener:

    # background voice command listener using vosk

    def __init__(self, state_manager: StateManager, model_path: str):

        self.state_manager = state_manager
        self.model_path = model_path

        print("loading vosk speech model")

        self.model = Model(self.model_path)

        # reference to virtual keyboard (set later from main)
        self.keyboard = None

        # available commands
        self.commands = [
            "computer open mouse",
            "computer close mouse",
            "computer open keyboard",
            "computer close keyboard",
            "computer scroll up",
            "computer scroll down",
            "computer right click",
            "computer double click",
            "computer minimize window",
            "computer uppercase",
            "computer lowercase"
        ]

        grammar = json.dumps(self.commands)

        self.recognizer = KaldiRecognizer(self.model, 16000, grammar)
        self.recognizer.SetWords(True)

        self.audio_queue = queue.Queue()

        self._stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

        self.last_command_time = 0
        self.cooldown = 1.6
        self.confidence_threshold = 0.75


    def set_keyboard(self, keyboard):

        # allow voice system to control keyboard caps state
        self.keyboard = keyboard


    def start(self):

        # start voice recognition thread
        self.thread.start()

        print("voice listener started")
        print("say commands starting with the word computer")


    def stop(self):

        self._stop.set()


    def _audio_callback(self, indata, frames, time_info, status):

        if status:
            print(status)

        self.audio_queue.put(bytes(indata))


    def _safe_switch(self, new_state):

        # safely switch modes

        current = self.state_manager.get_state()

        if current != StateManager.IDLE:
            self.state_manager.set_state(StateManager.IDLE)
            time.sleep(0.3)

        self.state_manager.set_state(new_state)


    def _average_confidence(self, result_json: dict) -> float:

        words = result_json.get("result", [])

        if not words:
            return 0.0

        return sum(w.get("conf", 0.0) for w in words) / len(words)


    def _handle_command(self, text: str):

        now = time.time()

        if now - self.last_command_time < self.cooldown:
            return

        print("voice command recognized:", text)

        if text == "computer open mouse":

            self._safe_switch(StateManager.MOUSE)

        elif text == "computer close mouse":

            self.state_manager.set_state(StateManager.IDLE)

        elif text == "computer open keyboard":

            self._safe_switch(StateManager.KEYBOARD)

        elif text == "computer close keyboard":

            self.state_manager.set_state(StateManager.IDLE)

        elif text == "computer scroll up":

            pyautogui.scroll(400)

        elif text == "computer scroll down":

            pyautogui.scroll(-400)

        elif text == "computer right click":

            pyautogui.rightClick()

        elif text == "computer double click":

            pyautogui.doubleClick()

        elif text == "computer minimize window":

            import ctypes

            hwnd = ctypes.windll.user32.GetForegroundWindow()
            ctypes.windll.user32.ShowWindow(hwnd, 6)

        elif text == "computer uppercase":

            # enable caps mode on keyboard
            if self.keyboard is not None:
                self.keyboard.set_caps_on()

        elif text == "computer lowercase":

            # disable caps mode on keyboard
            if self.keyboard is not None:
                self.keyboard.set_caps_off()

        self.last_command_time = now


    def _run(self):

        with sd.RawInputStream(
            samplerate=16000,
            blocksize=8000,
            dtype="int16",
            channels=1,
            callback=self._audio_callback,
        ):

            while not self._stop.is_set():

                try:
                    data = self.audio_queue.get(timeout=0.2)
                except queue.Empty:
                    continue

                if self.recognizer.AcceptWaveform(data):

                    result = json.loads(self.recognizer.Result())

                    text = result.get("text", "").strip().lower()

                    if text:

                        avg_conf = self._average_confidence(result)

                        print("voice detected:", text, "confidence:", round(avg_conf, 2))

                        if text in self.commands and avg_conf >= self.confidence_threshold:

                            self._handle_command(text)

                        else:

                            print("voice command rejected due to low confidence")