# Gesture and Voice Controlled Virtual Mouse and Keyboard

A computer vision–based system that allows users to control their computer using **hand gestures and voice commands**.
The system uses **MediaPipe for hand tracking**, **Vosk for offline speech recognition**, and **PyQt for the virtual keyboard UI**.

This project enables hands-free interaction with a computer by combining **gesture recognition**, **voice commands**, and **a virtual keyboard with word suggestions**.

---

# Features

## Mouse Control (Gesture-Based)

Control the system mouse using hand gestures detected through a webcam.

| Gesture       | Action         |
| ------------- | -------------- |
| V Gesture     | Move cursor    |
| Fist          | Drag / Hold    |
| Middle Finger | Left Click     |
| Index Finger  | Right Click    |
| Two Fingers   | Double Click   |
| Palm          | Pause Movement |

---

## Virtual Keyboard (Gesture-Based)

Type text using a virtual keyboard controlled by hand gestures.

| Gesture           | Action                |
| ----------------- | --------------------- |
| Move Palm         | Navigate keyboard     |
| Fist              | Press highlighted key |
| Rock Gesture      | Backspace             |
| V Gesture         | Space                 |
| OK Gesture        | Enter                 |
| Pinky             | Select suggestion     |

Additional keyboard features:

* Word suggestion system
* Visual key highlighting
* CAPS button support
* Modern PyQt interface

---

## Voice Commands

The system also supports voice commands using **offline speech recognition**.

| Command                  | Function                    |
| ------------------------ | --------------------------- |
| computer open mouse      | Activate mouse gesture mode |
| computer close mouse     | Exit mouse mode             |
| computer open keyboard   | Activate gesture keyboard   |
| computer close keyboard  | Exit keyboard mode          |
| computer uppercase       | Highlight CAPS button       |
| computer lowercase       | Disable CAPS highlight      |
| computer scroll up       | Scroll page up              |
| computer scroll down     | Scroll page down            |
| computer right click     | Perform right click         |
| computer double click    | Perform double click        |
| computer minimize window | Minimize active window      |

The system automatically detects a **Bluetooth headset microphone** if available.
If no Bluetooth device is connected, it falls back to the **default system microphone**.

---

# Project Structure

```
vagcmak/
│
├── main.py
├── config.py
├── requirements.txt
│
├── state/
│   └── state_manager.py
│
├── vision/
│   ├── mouse_controller.py
│   ├── keyboard_controller.py
│   └── gesture_engine.py
│
├── voice/
│   └── voice_listener.py
│
├── ui/
│   └── virtual_keyboard.py
│
└── vosk-model-small-en-us-0.15/
```

---

# Technologies Used

* Python
* OpenCV
* MediaPipe
* Vosk Speech Recognition
* PyQt5
* PyAutoGUI
* NumPy

---

# Installation

## 1. Clone the repository

```
git clone https://github.com/your-username/your-repo-name.git
cd your-repo-name
```

## 2. Create a virtual environment

```
python -m venv venv
```

Activate it:

Windows

```
venv\Scripts\activate
```

Mac/Linux

```
source venv/bin/activate
```

---

## 3. Install dependencies

```
pip install -r requirements.txt
```

---

## 4. Download the Vosk model

Download the small English model:

https://alphacephei.com/vosk/models

Place it in the project folder as:

```
vosk-model-small-en-us-0.15
```

---

# Running the Project

Start the system:

```
python main.py
```

Then say:

```
computer open mouse
```

or

```
computer open keyboard
```

---

# Configuration

System parameters can be modified in:

```
config.py
```

Examples:

* Mouse sensitivity
* Gesture detection confidence
* Keyboard press delay
* Camera resolution
* UI colors

---

# Future Improvements

Possible enhancements:

* Gesture smoothing improvements
* Custom gesture training
* More voice commands
* Application launcher commands
* Volume and brightness control
* Multi-language speech recognition
* Packaging as a desktop application

---

# Acknowledgements

* MediaPipe – Hand tracking framework
* Vosk – Offline speech recognition
* OpenCV – Computer vision library

---

# License

This project is for educational and research purposes.
