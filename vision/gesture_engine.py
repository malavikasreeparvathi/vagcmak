# gesture recognition logic used by mouse controller

import math
from enum import IntEnum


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

        points = [[8,5,0],[12,9,0],[16,13,0],[20,17,0]]

        self.finger = 0

        for point in points:

            dist = self.get_signed_dist(point[:2])
            dist2 = self.get_signed_dist(point[1:])

            try:
                ratio = round(dist/dist2,1)
            except ZeroDivisionError:
                ratio = 0

            self.finger = self.finger << 1

            if ratio > 0.5:
                self.finger |= 1


    def get_gesture(self):

        if self.hand_result is None:
            return Gest.PALM

        current_gesture = Gest.PALM

        if self.finger in [Gest.LAST3, Gest.LAST4] and self.get_dist([8,4]) < 0.05:

            if self.hand_label == HLabel.MAJOR:
                current_gesture = Gest.PINCH_MAJOR
            else:
                current_gesture = Gest.PINCH_MINOR

        elif self.finger == Gest.FIRST2:

            dist1 = self.get_dist([8,12])
            dist2 = self.get_dist([5,9])

            ratio = dist1 / dist2

            if ratio > 1.7:
                current_gesture = Gest.V_GEST
            else:
                current_gesture = Gest.TWO_FINGER_CLOSED if self.get_dz([8,12]) < 0.1 else Gest.MID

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