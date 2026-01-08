import cv2
from mediapipe import solutions
import pyautogui
import math
from enum import IntEnum
from google.protobuf.json_format import MessageToDict

from state.state_manager import StateManager

pyautogui.FAILSAFE = False

mp_drawing = solutions.drawing_utils
mp_hands = solutions.hands


class Gest(IntEnum):
    FIST = 0
    PINKY = 1
    RING = 2
    MID = 4
    LAST3 = 7
    INDEX = 8
    FIRST2 = 12
    LAST4 = 15
    THUMB = 16
    PALM = 31

    V_GEST = 33
    TWO_FINGER_CLOSED = 34
    PINCH_MAJOR = 35
    PINCH_MINOR = 36


class HLabel(IntEnum):
    MINOR = 0
    MAJOR = 1


class HandRecog:
    def __init__(self, hand_label):
        self.finger = 0
        self.ori_gesture = Gest.PALM
        self.prev_gesture = Gest.PALM
        self.frame_count = 0
        self.hand_result = None
        self.hand_label = hand_label

    def update_hand_result(self, hand_result):
        self.hand_result = hand_result

    def get_signed_dist(self, point):
        sign = -1
        if self.hand_result.landmark[point[0]].y < self.hand_result.landmark[point[1]].y:
            sign = 1
        dist = (self.hand_result.landmark[point[0]].x - self.hand_result.landmark[point[1]].x) ** 2
        dist += (self.hand_result.landmark[point[0]].y - self.hand_result.landmark[point[1]].y) ** 2
        return math.sqrt(dist) * sign

    def get_dist(self, point):
        dist = (self.hand_result.landmark[point[0]].x - self.hand_result.landmark[point[1]].x) ** 2
        dist += (self.hand_result.landmark[point[0]].y - self.hand_result.landmark[point[1]].y) ** 2
        return math.sqrt(dist)

    def get_dz(self, point):
        return abs(self.hand_result.landmark[point[0]].z - self.hand_result.landmark[point[1]].z)

    def set_finger_state(self):
        if self.hand_result is None:
            return

        points = [[8, 5, 0], [12, 9, 0], [16, 13, 0], [20, 17, 0]]
        self.finger = 0

        for point in points:
            dist = self.get_signed_dist(point[:2])
            dist2 = self.get_signed_dist(point[1:])
            try:
                ratio = round(dist / dist2, 1)
            except ZeroDivisionError:
                ratio = 0

            self.finger = self.finger << 1
            if ratio > 0.5:
                self.finger |= 1

    def get_gesture(self):
        if self.hand_result is None:
            return Gest.PALM

        current_gesture = Gest.PALM

        if self.finger in [Gest.LAST3, Gest.LAST4] and self.get_dist([8, 4]) < 0.05:
            current_gesture = Gest.PINCH_MAJOR if self.hand_label == HLabel.MAJOR else Gest.PINCH_MINOR

        elif self.finger == Gest.FIRST2:
            dist1 = self.get_dist([8, 12])
            dist2 = self.get_dist([5, 9])
            ratio = dist1 / dist2
            if ratio > 1.7:
                current_gesture = Gest.V_GEST
            else:
                current_gesture = Gest.TWO_FINGER_CLOSED if self.get_dz([8, 12]) < 0.1 else Gest.MID
        else:
            current_gesture = self.finger

        if current_gesture == self.prev_gesture:
            self.frame_count += 1
        else:
            self.frame_count = 0

        self.prev_gesture = current_gesture

        if self.frame_count > 4:
            self.ori_gesture = current_gesture

        return self.ori_gesture


class Controller:
    prev_hand = None
    grabflag = False
    flag = False

    @staticmethod
    def get_position(hand_result):
        point = 9
        sx, sy = pyautogui.size()
        x_old, y_old = pyautogui.position()

        x = int(hand_result.landmark[point].x * sx)
        y = int(hand_result.landmark[point].y * sy)

        if Controller.prev_hand is None:
            Controller.prev_hand = (x, y)

        delta_x = x - Controller.prev_hand[0]
        delta_y = y - Controller.prev_hand[1]
        Controller.prev_hand = (x, y)

        return x_old + delta_x * 2, y_old + delta_y * 2

    @staticmethod
    def handle_controls(gesture, hand_result):
        if gesture != Gest.PALM:
            x, y = Controller.get_position(hand_result)

        if gesture != Gest.FIST and Controller.grabflag:
            Controller.grabflag = False
            pyautogui.mouseUp()

        if gesture == Gest.V_GEST:
            Controller.flag = True
            pyautogui.moveTo(x, y, duration=0.1)

        elif gesture == Gest.FIST:
            if not Controller.grabflag:
                Controller.grabflag = True
                pyautogui.mouseDown()
            pyautogui.moveTo(x, y, duration=0.1)

        elif gesture == Gest.MID and Controller.flag:
            pyautogui.click()
            Controller.flag = False

        elif gesture == Gest.INDEX and Controller.flag:
            pyautogui.rightClick()
            Controller.flag = False

        elif gesture == Gest.TWO_FINGER_CLOSED and Controller.flag:
            pyautogui.doubleClick()
            Controller.flag = False


class MouseController:
    """
    Runs gesture-based mouse control when state is MOUSE_ACTIVE.
    Camera is reinitialized every time so the controller can restart cleanly.
    """

    def __init__(self, state_manager: StateManager):
        self.state_manager = state_manager

    def classify_hands(self, results):
        left, right = None, None
        for i, hand in enumerate(results.multi_hand_landmarks):
            handedness = MessageToDict(results.multi_handedness[i])
            label = handedness["classification"][0]["label"]
            if label == "Right":
                right = hand
            else:
                left = hand
        return right, left

    def run(self):
        cap = cv2.VideoCapture(0)
        Controller.prev_hand = None

        handmajor = HandRecog(HLabel.MAJOR)
        handminor = HandRecog(HLabel.MINOR)

        with mp_hands.Hands(max_num_hands=2,
                            min_detection_confidence=0.6,
                            min_tracking_confidence=0.6) as hands:

            while cap.isOpened():

                if self.state_manager.get_state() != StateManager.MOUSE:
                    break

                success, image = cap.read()
                if not success:
                    continue

                image = cv2.flip(image, 1)
                rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                rgb.flags.writeable = False
                results = hands.process(rgb)
                rgb.flags.writeable = True

                if results.multi_hand_landmarks:
                    right, left = self.classify_hands(results)

                    handmajor.update_hand_result(right)
                    handminor.update_hand_result(left)

                    handmajor.set_finger_state()
                    handminor.set_finger_state()

                    gest = handmajor.get_gesture()
                    if handmajor.hand_result is not None:
                        Controller.handle_controls(gest, handmajor.hand_result)

                    for hl in results.multi_hand_landmarks:
                        mp_drawing.draw_landmarks(image, hl, mp_hands.HAND_CONNECTIONS)
                else:
                    Controller.prev_hand = None

                cv2.imshow("Mouse Control (Press Q to stop)", image)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

        cap.release()
        cv2.destroyAllWindows()
