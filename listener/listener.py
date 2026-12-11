# Author: Hayden Schroeder
# Description: Simple listener for respeaker pi hat. With this class I should be able to easily pull, analyze, then write interesting data to a wav file.

import os
import pyaudio
import wave
from datetime import datetime
import numpy as np

RESPEAKER_RATE = 16000
RESPEAKER_CHANNELS = 2
RESPEAKER_WIDTH = 2
# Matched against PortAudio device names, case-insensitive. Looked up by name because
# device indexes differ between the host and the container, and can change across boots.
RESPEAKER_NAME = os.environ.get("RESPEAKER_NAME", "seeed")
# Finished clips land here for the uploader to ship to the server.
OUTBOX_DIR = os.environ.get("OUTBOX_DIR", "outbox")
CHUNK = 1024
RECORD_SECONDS = 5
CHUNKS_PER_READ = 1

SQUAWK_BAND = (1000, 3000)  # Hz
THRESHOLD_DB = -30  # dB

class Listener:
    p = pyaudio.PyAudio()

    def __init__(self):
        os.makedirs(OUTBOX_DIR, exist_ok=True)
        self.stream = self.p.open(
            rate=RESPEAKER_RATE,
            format=self.p.get_format_from_width(RESPEAKER_WIDTH),
            channels=RESPEAKER_CHANNELS,
            input=True,
            input_device_index=self.find_device(),
        )

    def find_device(self):
        names = []
        for i in range(self.p.get_device_count()):
            info = self.p.get_device_info_by_index(i)
            names.append(f"{i}: {info['name']}")
            if RESPEAKER_NAME.lower() in info["name"].lower() and info["maxInputChannels"] >= RESPEAKER_CHANNELS:
                return i
        raise RuntimeError(f"No input device matching '{RESPEAKER_NAME}'. Available devices:\n" + "\n".join(names))

    def __del__(self):
        self.stream.stop_stream()
        self.stream.close()
        self.p.terminate()

    def get_next_chunks(self, n):
        frames = []
        for i in range(n):
            data = self.stream.read(CHUNK)
            frames.append(data)
        return frames

    def write_wav(self, frames):
        filename = os.path.join(OUTBOX_DIR, "recording-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".wav")
        # Write to a .tmp file and rename when done, so the uploader never ships a partial file.
        tmp = filename + ".tmp"
        with wave.open(tmp, 'wb') as wf:
            wf.setnchannels(RESPEAKER_CHANNELS)
            wf.setsampwidth(self.p.get_sample_size(self.p.get_format_from_width(RESPEAKER_WIDTH)))
            wf.setframerate(RESPEAKER_RATE)
            wf.writeframes(b''.join(frames))
        os.rename(tmp, filename)
        print(f"Wrote {filename}")

    def detect_squawk(self, frames):
        window = np.hanning(CHUNK)                                          # Window function to reduce spectral leakage
        freqs = np.fft.rfftfreq(CHUNK, d=1 / RESPEAKER_RATE)                # Frequencies corresponding to FFT bins
        in_band = (freqs >= SQUAWK_BAND[0]) & (freqs <= SQUAWK_BAND[1])     # Boolean mask for frequencies in the squawk band

        for chunk in frames:
            x = np.frombuffer(chunk, dtype=np.int16)            # 1. bytes -> ints
            x = x.reshape(-1, RESPEAKER_CHANNELS).mean(axis=1)  # 2. stereo -> mono
            x = x / 32768.0                                     # 3. scale to [-1, 1]
            spectrum = np.abs(np.fft.rfft(x * window))          # 4. FFT
            spectrum *= 2 / window.sum()                        # 5. full-scale sine = 1.0
            peak_db = 20 * np.log10(spectrum[in_band].max() + 1e-12)  # 6. loudest in-band, in dB
            if peak_db > THRESHOLD_DB:                          # 7. threshold
                return True
        return False

    def listen(self):
        print("Listening for squawks...")
        chunks = []
        while True:
            next_chunks = self.get_next_chunks(CHUNKS_PER_READ)  # list of SAMPLE_SIZE chunks (bytes each)
            if self.detect_squawk(next_chunks):
                print("Squawk detected!")
                chunks.extend(next_chunks)  # extend, not append: keep frames a flat list of bytes
            else:
                if chunks:
                    self.write_wav(chunks)
                    chunks = []


if __name__ == "__main__":
    Listener().listen()
