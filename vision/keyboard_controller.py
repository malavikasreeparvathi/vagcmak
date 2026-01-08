import cv2
import mediapipe as mp
import math
import time

from state.state_manager import StateManager
from ui.virtual_keyboard import VirtualKeyboard

class KeyboardGestureController:
    """
    Gesture-controlled virtual keyboard.

    Gestures:
    - Thumb + Index movement : Navigate keys
    - Pinch (Thumb + Index close) : Select key
    - Fist : Backspace
    - Rock (Index + Pinky up) : Space
    """

    def __init__(self, state_manager: StateManager, keyboard: VirtualKeyboard):
        self.state_manager = state_manager
        self.keyboard = keyboard

        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils

        self.last_action_time = 0
        self.cooldown = 0.6

        self.keys = keyboard.keys
        self.rows = len(self.keys)
        self.cols = max(len(r) for r in self.keys)

    def _distance(self, p1, p2):
        return math.hypot(p1.x - p2.x, p1.y - p2.y)

    def _is_fist(self, lm):
        tips = [8, 12, 16, 20]
        folded = 0
        for tip in tips:
            if lm[tip].y > lm[tip - 2].y:
                folded += 1
        return folded == 4

    def _is_rock(self, lm):
        index_up = lm[8].y < lm[6].y
        pinky_up = lm[20].y < lm[18].y
        middle_down = lm[12].y > lm[10].y
        ring_down = lm[16].y > lm[14].y
        return index_up and pinky_up and middle_down and ring_down

    def run(self):
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        window = "Keyboard Gesture Control"
        cv2.namedWindow(window, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(window, 320, 240)
        cv2.moveWindow(window, 0, 600)

        with self.mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7,
        ) as hands:

            while cap.isOpened():

                if self.state_manager.get_state() != StateManager.KEYBOARD:
                    break

                success, frame = cap.read()
                if not success:
                    continue

                frame = cv2.flip(frame, 1)
                h, w, _ = frame.shape
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = hands.process(rgb)

                hovered_key = None

                if results.multi_hand_landmarks:
                    lm = results.multi_hand_landmarks[0].landmark

                    index_tip = lm[8]
                    thumb_tip = lm[4]

                    # Map index finger position to keyboard grid
                    row = int(index_tip.y * self.rows)
                    col = int(index_tip.x * self.cols)

                    if 0 <= row < self.rows and 0 <= col < len(self.keys[row]):
                        hovered_key = self.keys[row][col]

                    # Gesture detection
                    pinch = self._distance(index_tip, thumb_tip) < 0.05
                    fist = self._is_fist(lm)
                    rock = self._is_rock(lm)

                    now = time.time()

                    if now - self.last_action_time > self.cooldown:

                        if pinch and hovered_key:
                            self.keyboard.press_key(hovered_key)
                            self.last_action_time = now

                        elif fist:
                            self.keyboard.press_key("BSPACE")
                            self.last_action_time = now

                        elif rock:
                            self.keyboard.press_key("SPACE")
                            self.last_action_time = now

                    self.mp_draw.draw_landmarks(
                        frame,
                        results.multi_hand_landmarks[0],
                        self.mp_hands.HAND_CONNECTIONS,
                    )

                if hovered_key:
                    self.keyboard.highlight_key(hovered_key)
                else:
                    self.keyboard.clear_highlight()

                cv2.imshow(window, frame)
                if cv2.waitKey(1) & 0xFF == 27:
                    break

        self.keyboard.clear_highlight()
        cap.release()
        cv2.destroyAllWindows()
