# mouse gesture controller
# uses gesture logic from gesture_engine

import cv2
import pyautogui
from mediapipe import solutions
from google.protobuf.json_format import MessageToDict

from state.state_manager import StateManager
from vision.gesture_engine import HandRecog, Gest, HLabel
import config


pyautogui.FAILSAFE = False

mp_drawing = solutions.drawing_utils
mp_hands = solutions.hands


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


    def __init__(self, state_manager: StateManager):

        self.state_manager = state_manager
        self.current_gesture = "none"


    def classify_hands(self, results):

        right = None

        # detect only the right hand
        for i, hand in enumerate(results.multi_hand_landmarks):

            handedness = MessageToDict(results.multi_handedness[i])
            label = handedness["classification"][0]["label"]

            if label == "Right":
                right = hand

        return right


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


    def draw_gesture_guide(self, frame):

        h, w, _ = frame.shape

        start_x = w - 260
        y = 30

        lines = [
            "mouse gestures",
            "",
            "v gesture : move cursor",
            "fist : drag",
            "middle finger : left click",
            "index finger : right click",
            "two fingers : double click",
            "palm : pause movement"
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


    def run(self):

        cap = cv2.VideoCapture(config.CAMERA_INDEX)

        Controller.prev_hand = None

        handmajor = HandRecog(HLabel.MAJOR)

        with mp_hands.Hands(
            max_num_hands=2,
            min_detection_confidence=config.CONFIDENCE_HAND_DETECTION,
            min_tracking_confidence=config.CONFIDENCE_HAND_TRACKING
        ) as hands:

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

                    right = self.classify_hands(results)

                    # ignore left hand completely
                    if right is None:

                        Controller.prev_hand = None
                        self.current_gesture = "none"

                    else:

                        handmajor.update_hand_result(right)

                        handmajor.set_finger_state()

                        gest = handmajor.get_gesture()

                        # gesture label for display
                        if gest == Gest.V_GEST:
                            self.current_gesture = "v"
                        elif gest == Gest.FIST:
                            self.current_gesture = "fist"
                        elif gest == Gest.MID:
                            self.current_gesture = "middle finger"
                        elif gest == Gest.INDEX:
                            self.current_gesture = "index"
                        elif gest == Gest.TWO_FINGER_CLOSED:
                            self.current_gesture = "two fingers"
                        elif gest == Gest.PALM:
                            self.current_gesture = "palm"
                        else:
                            self.current_gesture = "none"

                        if handmajor.hand_result is not None:

                            Controller.handle_controls(
                                gest,
                                handmajor.hand_result
                            )

                        # draw landmarks only for right hand
                        mp_drawing.draw_landmarks(
                            image,
                            right,
                            mp_hands.HAND_CONNECTIONS
                        )

                else:

                    Controller.prev_hand = None
                    self.current_gesture = "none"

                # draw overlays
                self.draw_current_gesture(image)
                self.draw_gesture_guide(image)

                cv2.imshow(config.WINDOW_NAME_MOUSE, image)

                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

        cap.release()
        cv2.destroyAllWindows()