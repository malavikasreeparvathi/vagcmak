# mic_test.py

# this script checks whether the microphone is receiving audio

import sounddevice as sd
import numpy as np


def callback(indata, frames, time, status):

    volume_norm = np.linalg.norm(indata) * 10

    print("microphone level:", round(volume_norm, 2))


print("speak into the microphone. press ctrl+c to stop")

with sd.InputStream(callback=callback):

    while True:
        pass