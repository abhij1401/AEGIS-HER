import numpy as np

from aegis.perception.audio_detector import AudioDetector
from aegis.perception.bus import bus


def receive_event(event):
    print("\nEVENT:", event.to_dict())


bus.subscribe("perception.audio", receive_event)

detector = AudioDetector()

print("\nSTATUS:")
print(detector.get_status())

# Five seconds of test audio
samples = np.random.normal(
    0, 0.1, 16000 * 5
).astype(np.float32)

result = detector.process_chunk(samples)

print("\nAUDIO RESULT:")
print(result)