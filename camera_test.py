# camera_test.py

# simple camera test to verify that opencv can access the webcam

import cv2

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("cannot access camera")
    exit()

while True:

    ret, frame = cap.read()

    if not ret:
        break

    cv2.imshow("camera test - press q to quit", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()