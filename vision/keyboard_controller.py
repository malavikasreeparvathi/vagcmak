# keyboard gesture controller

import cv2
import time
import math
from mediapipe import solutions

from state.state_manager import StateManager
from ui.virtual_keyboard import VirtualKeyboard
import config


mp_drawing = solutions.drawing_utils
mp_hands = solutions.hands


class KeyboardGestureController:

    def __init__(self, state_manager: StateManager, keyboard: VirtualKeyboard):

        self.state_manager = state_manager
        self.keyboard = keyboard

        self.last_press_time = 0
        self.press_delay = 0.7

        self.current_hover = None

        self.keys = keyboard.keys
        self.rows = len(self.keys)

        self.prev_x = 0
        self.prev_y = 0
        self.alpha = 0.7

        self.current_gesture = "none"

    def distance(self, p1, p2):

        return math.sqrt(
            (p1.x - p2.x) ** 2 +
            (p1.y - p2.y) ** 2
        )

    # ---------------- gesture detection ----------------

    def is_fist(self, lm):

        return (
            lm.landmark[8].y > lm.landmark[6].y and
            lm.landmark[12].y > lm.landmark[10].y and
            lm.landmark[16].y > lm.landmark[14].y and
            lm.landmark[20].y > lm.landmark[18].y
        )

    def is_v(self, lm):

        return (
            lm.landmark[8].y < lm.landmark[6].y and
            lm.landmark[12].y < lm.landmark[10].y and
            lm.landmark[16].y > lm.landmark[14].y and
            lm.landmark[20].y > lm.landmark[18].y
        )

    def is_rock(self, lm):

        return (
            lm.landmark[8].y < lm.landmark[6].y and
            lm.landmark[20].y < lm.landmark[18].y and
            lm.landmark[12].y > lm.landmark[10].y and
            lm.landmark[16].y > lm.landmark[14].y
        )

    def is_ok(self, lm):

        thumb = lm.landmark[4]
        index = lm.landmark[8]

        return self.distance(thumb, index) < 0.05

    def is_pinky(self, lm):

        return (
            lm.landmark[20].y < lm.landmark[18].y and
            lm.landmark[8].y > lm.landmark[6].y and
            lm.landmark[12].y > lm.landmark[10].y
        )

    # ---------------- gesture guide ----------------

    def draw_gesture_guide(self, frame):

        h, w, _ = frame.shape

        start_x = w - 260
        y = 30

        lines = [
            "keyboard gestures",
            "",
            "move finger : navigate",
            "fist : press key",
            "rock : backspace",
            "v gesture : space",
            "ok gesture : enter",
            "pinky : suggestion"
        ]

        for line in lines:

            cv2.putText(
                frame,
                line,
                (start_x, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255,255,255),
                1
            )

            y += 25

    def draw_current_gesture(self, frame):

        cv2.putText(
            frame,
            f"current gesture: {self.current_gesture}",
            (20,40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0,255,255),
            2
        )

    # ---------------- main loop ----------------

    def run(self):

        cap = cv2.VideoCapture(config.CAMERA_INDEX)

        with mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=config.CONFIDENCE_HAND_DETECTION,
            min_tracking_confidence=config.CONFIDENCE_HAND_TRACKING
        ) as hands:

            while cap.isOpened():

                if self.state_manager.get_state() != StateManager.KEYBOARD:
                    break

                ok, frame = cap.read()

                if not ok:
                    continue

                frame = cv2.flip(frame,1)

                h, w, _ = frame.shape

                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

                results = hands.process(rgb)

                if results.multi_hand_landmarks:

                    handedness = results.multi_handedness[0].classification[0].label

                    if handedness == "Left":
                        cv2.imshow(config.WINDOW_NAME_KEYBOARD, frame)
                        if cv2.waitKey(1) & 0xFF == 27:
                            break
                        continue

                    lm = results.multi_hand_landmarks[0]

                    ix = int(lm.landmark[8].x * w)
                    iy = int(lm.landmark[8].y * h)

                    sx = int(self.alpha * self.prev_x + (1-self.alpha) * ix)
                    sy = int(self.alpha * self.prev_y + (1-self.alpha) * iy)

                    self.prev_x = sx
                    self.prev_y = sy

                    x_raw = sx / w
                    y_raw = sy / h

                    row = int(y_raw * self.rows)

                    hovered_key = None

                    if 0 <= row < self.rows:

                        row_keys = self.keys[row]
                        col = int(x_raw * len(row_keys))

                        if 0 <= col < len(row_keys):

                            hovered_key = row_keys[col]
                            self.keyboard.highlight_key(hovered_key)
                            self.current_hover = hovered_key

                    now = time.time()

                    # detect gesture

                    if self.is_fist(lm):
                        self.current_gesture = "fist"

                        if now-self.last_press_time > self.press_delay and self.current_hover:
                            self.keyboard.press_key(self.current_hover)
                            self.last_press_time = now

                    elif self.is_rock(lm):
                        self.current_gesture = "rock"

                        if now-self.last_press_time > self.press_delay:
                            self.keyboard.press_key("BSPACE")
                            self.last_press_time = now

                    elif self.is_v(lm):
                        self.current_gesture = "v"

                        if now-self.last_press_time > self.press_delay:
                            self.keyboard.press_key("SPACE")
                            self.last_press_time = now

                    elif self.is_ok(lm):
                        self.current_gesture = "ok"

                        if now-self.last_press_time > self.press_delay:
                            self.keyboard.press_key("ENTER")
                            self.last_press_time = now

                    elif self.is_pinky(lm):
                        self.current_gesture = "pinky"

                        if now-self.last_press_time > self.press_delay:
                            self.keyboard.select_suggestion(0)
                            self.last_press_time = now

                    else:
                        self.current_gesture = "navigate"

                    mp_drawing.draw_landmarks(
                        frame,
                        lm,
                        mp_hands.HAND_CONNECTIONS
                    )

                # draw overlays
                self.draw_current_gesture(frame)
                self.draw_gesture_guide(frame)

                cv2.imshow(config.WINDOW_NAME_KEYBOARD, frame)

                if cv2.waitKey(1) & 0xFF == 27:
                    break

        cap.release()
        cv2.destroyAllWindows()