# this is the main entry point of the system
# it initializes the state manager, voice listener, mouse controller and keyboard controller
# the system continuously checks the state and launches the corresponding module

import time
import os
import threading

from state.state_manager import StateManager
from voice.voice_listener import VoiceListener
from vision.mouse_controller import MouseController
from vision.keyboard_controller import KeyboardGestureController
from ui.virtual_keyboard import VirtualKeyboard


def main():

    # initialize system state manager
    state_manager = StateManager()

    # locate vosk speech model
    base_dir = os.path.dirname(os.path.abspath(__file__))
    vosk_model_path = os.path.join(base_dir, "vosk-model-small-en-us-0.15")

    # initialize keyboard first so voice system can control caps state
    keyboard = VirtualKeyboard(state_manager)

    # start voice listener
    voice_listener = VoiceListener(state_manager, vosk_model_path)

    # connect keyboard to voice system
    voice_listener.set_keyboard(keyboard)

    voice_listener.start()

    # initialize controllers
    mouse_controller = MouseController(state_manager)
    keyboard_controller = KeyboardGestureController(state_manager, keyboard)

    kb_thread = None

    # startup messages
    print("system running")
    print("voice commands available:")
    print("computer open mouse")
    print("computer close mouse")
    print("computer open keyboard")
    print("computer close keyboard")
    print("computer scroll up")
    print("computer scroll down")
    print("computer right click")
    print("computer double click")
    print("computer minimize window")
    print("computer uppercase")
    print("computer lowercase")
    print("press ctrl+c to exit")

    try:

        while True:

            state = state_manager.get_state()

            # start mouse control mode
            if state == StateManager.MOUSE:

                print("mouse mode activated")

                mouse_controller.run()

                print("mouse mode stopped")

            # start keyboard mode
            elif state == StateManager.KEYBOARD:

                print("keyboard mode activated")

                # run keyboard gesture controller in background
                kb_thread = threading.Thread(
                    target=keyboard_controller.run, daemon=True
                )
                kb_thread.start()

                # run keyboard ui in main thread
                keyboard.show()

                print("keyboard mode stopped")

            time.sleep(0.2)

    except KeyboardInterrupt:

        print("exiting system")

        voice_listener.stop()


if __name__ == "__main__":
    main()