import json
import threading
import time
import queue
import pyautogui
import sounddevice as sd
from vosk import Model, KaldiRecognizer

from state.state_manager import StateManager


class VoiceListener:
    """
    background voice command listener using vosk
    automatically selects bluetooth headset mic if available
    otherwise falls back to default microphone
    """

    def __init__(self, state_manager: StateManager, model_path: str, keyboard=None):

        self.state_manager = state_manager
        self.model_path = model_path
        self.keyboard = keyboard

        print("loading vosk model")
        self.model = Model(self.model_path)

        self.commands = [
            "computer open mouse",
            "computer close mouse",
            "computer open keyboard",
            "computer close keyboard",
            "computer uppercase",
            "computer lowercase",
            "computer scroll up",
            "computer scroll down",
            "computer right click",
            "computer double click",
            "computer minimize window",
            "computer sleep"
        ]

        grammar = json.dumps(self.commands)

        self.recognizer = KaldiRecognizer(self.model, 16000, grammar)
        self.recognizer.SetWords(True)

        self.audio_queue = queue.Queue()

        self._stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

        self.last_command_time = 0
        self.cooldown = 1.6

        # detect microphone device
        self.device_index = self._detect_microphone()

    # --------------------------------------------------

    def _detect_microphone(self):
        """
        find bluetooth headset microphone
        fallback to default mic if not found
        """

        print("detecting microphone devices...")

        devices = sd.query_devices()

        bluetooth_index = None

        for i, device in enumerate(devices):

            name = device["name"].lower()

            if device["max_input_channels"] > 0:

                if "bluetooth" in name or "headset" in name or "airpods" in name:

                    bluetooth_index = i
                    print("bluetooth microphone detected:", device["name"])
                    break

        if bluetooth_index is not None:
            return bluetooth_index

        print("no bluetooth microphone found, using default microphone")

        return None

    # --------------------------------------------------

    def start(self):

        self.thread.start()

        print("voice listener started")
        print("supported commands:")

        for cmd in self.commands:
            print(cmd)

    # --------------------------------------------------

    def stop(self):

        self._stop.set()

    # --------------------------------------------------

    def _audio_callback(self, indata, frames, time_info, status):

        if status:
            print(status)

        self.audio_queue.put(bytes(indata))

    # --------------------------------------------------

    def _safe_switch(self, new_state):

        current = self.state_manager.get_state()

        if current != StateManager.IDLE:

            self.state_manager.set_state(StateManager.IDLE)
            time.sleep(0.3)

        self.state_manager.set_state(new_state)

    # --------------------------------------------------

    def _handle_command(self, text):

        now = time.time()

        if now - self.last_command_time < self.cooldown:
            return

        print("voice command detected:", text)

        if text == "computer open mouse":

            self._safe_switch(StateManager.MOUSE)

        elif text == "computer close mouse":

            self.state_manager.set_state(StateManager.IDLE)

        elif text == "computer open keyboard":

            self._safe_switch(StateManager.KEYBOARD)

        elif text == "computer close keyboard":

            self.state_manager.set_state(StateManager.IDLE)

        elif text == "computer uppercase":

            if self.keyboard:
                self.keyboard.set_caps_on()

        elif text == "computer lowercase":

            if self.keyboard:
                self.keyboard.set_caps_off()

        elif text == "computer scroll up":

            pyautogui.scroll(400)

        elif text == "computer scroll down":

            pyautogui.scroll(-400)

        elif text == "computer right click":

            pyautogui.rightClick()

        elif text == "computer double click":

            pyautogui.doubleClick()

        elif text == "computer sleep":

            import os
            os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")

        elif text == "computer minimize window":

            import ctypes
            hwnd = ctypes.windll.user32.GetForegroundWindow()
            ctypes.windll.user32.ShowWindow(hwnd, 6)

        self.last_command_time = now

    # --------------------------------------------------

    def _run(self):

        with sd.RawInputStream(
                samplerate=16000,
                blocksize=8000,
                dtype="int16",
                channels=1,
                device=self.device_index,
                callback=self._audio_callback):

            while not self._stop.is_set():

                try:

                    data = self.audio_queue.get(timeout=0.2)

                except queue.Empty:
                    continue

                if self.recognizer.AcceptWaveform(data):

                    result = json.loads(self.recognizer.Result())

                    text = result.get("text", "").strip().lower()

                    if text:

                        if text in self.commands:
                            self._handle_command(text)
                        else:
                            print("unknown command:", text)