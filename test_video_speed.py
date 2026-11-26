
import time
import cv2
import numpy as np

from aegis.perception.video_detector import VideoDetector

detector = VideoDetector()

# Create 25 dummy webcam-sized frames
frames = [
    np.random.randint(0, 256, (480, 640, 3), dtype=np.uint8)
    for _ in range(25)
]

# Warm-up
for _ in range(3):
    detector.predict(frames)

# Benchmark
runs = 20
times = []

for _ in range(runs):
    start = time.perf_counter()
    result = detector.predict(frames)
    elapsed = (time.perf_counter() - start) * 1000
    times.append(elapsed)

print("\nVIDEO MODEL PERFORMANCE")
print("-----------------------")
print(f"Prediction: {result['label']}")
print(f"Confidence: {result['confidence']:.2%}")
print(f"Average latency: {np.mean(times):.2f} ms")
print(f"Minimum latency: {np.min(times):.2f} ms")
print(f"Maximum latency: {np.max(times):.2f} ms")
print(f"Approx. inference FPS: {1000 / np.mean(times):.2f}")
