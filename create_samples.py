"""
Helper utility to generate sample test media files (photos & video frames)
for the Data Management (DM) course project demonstration.
"""

import zlib
import struct
from pathlib import Path


def create_sample_png(file_path: Path, width: int = 120, height: int = 120):
    """Generates a valid 100% standard PNG file in pure Python without third-party libraries."""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    
    # PNG Signature
    png_sig = b'\x89PNG\r\n\x1a\n'
    
    # IHDR chunk: width, height, bit_depth=8, color_type=2 (RGB), compression=0, filter=0, interlace=0
    ihdr_data = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    ihdr_crc = struct.pack('>I', zlib.crc32(b'IHDR' + ihdr_data) & 0xffffffff)
    ihdr_chunk = struct.pack('>I', len(ihdr_data)) + b'IHDR' + ihdr_data + ihdr_crc
    
    # Raw pixel scanlines (filter byte 0 per scanline, followed by RGB bytes)
    raw_scanlines = bytearray()
    for y in range(height):
        raw_scanlines.append(0)  # Filter type 0 (None)
        for x in range(width):
            # Create a synthetic tactical pattern: border cyan, center dark with simulated victim & bystander regions
            if x < 4 or x > width - 5 or y < 4 or y > height - 5:
                # Cyan border
                raw_scanlines.extend((6, 182, 212))
            elif 30 <= x <= 60 and 30 <= y <= 90:
                # Simulated Victim Region of Interest (Amber)
                raw_scanlines.extend((245, 158, 11))
            elif 70 <= x <= 100 and 30 <= y <= 90:
                # Simulated Bystander Region to be blurred (Blue)
                raw_scanlines.extend((59, 130, 246))
            else:
                # Dark background
                raw_scanlines.extend((15, 23, 42))
                
    # IDAT chunk
    compressed_data = zlib.compress(bytes(raw_scanlines))
    idat_crc = struct.pack('>I', zlib.crc32(b'IDAT' + compressed_data) & 0xffffffff)
    idat_chunk = struct.pack('>I', len(compressed_data)) + b'IDAT' + compressed_data + idat_crc
    
    # IEND chunk
    iend_data = b''
    iend_crc = struct.pack('>I', zlib.crc32(b'IEND' + iend_data) & 0xffffffff)
    iend_chunk = struct.pack('>I', len(iend_data)) + b'IEND' + iend_data + iend_crc
    
    with open(file_path, 'wb') as f:
        f.write(png_sig + ihdr_chunk + idat_chunk + iend_chunk)


def create_sample_video_clip(file_path: Path):
    """Generates a sample raw video container payload."""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    # 2 seconds of synthetic 1080p forensic video frames
    header = (
        b"AEGIS-RAW-FORENSIC-VIDEO-CONTAINER-V1.0\n"
        b"METADATA: CODEC=H.264 | FPS=30 | DURATION=2.0s | RESOLUTION=1920x1080 | AUDIO=16kHz-PCM\n"
        b"LOCATION: METROPOLITAN SECTOR 04 // NORTH JUNCTION (18.4636 N, 73.8682 E)\n"
        b"TIMESTAMP: 2026-11-18 10:30:00 UTC\n"
        b"------------------ FORENSIC FRAME PAYLOAD BEGIN ------------------\n"
    )
    # Generate 60 simulated compressed frame blocks
    frames = bytearray(header)
    for f in range(60):
        frame_marker = f"[FRAME-{f:03d}: PTS={f*33.33:.1f}ms: TYPE={'I' if f%15==0 else 'P'}: CHKSUM={f*1337:08x}]".encode('ascii')
        frames.extend(frame_marker)
        frames.extend(b"\x9a\xbc\xde\xf0" * 32)  # Simulated frame payload
        frames.append(ord('\n'))
    frames.extend(b"------------------- FORENSIC FRAME PAYLOAD END -------------------\n")
    
    with open(file_path, 'wb') as f:
        f.write(frames)


if __name__ == "__main__":
    p_img = Path("data/samples/sample_cctv_frame.png")
    p_vid = Path("data/samples/sample_cctv_clip.mp4.raw")
    create_sample_png(p_img)
    create_sample_video_clip(p_vid)
    print(f"Sample photo created: {p_img} ({p_img.stat().st_size} bytes)")
    print(f"Sample video created: {p_vid} ({p_vid.stat().st_size} bytes)")
