#!/usr/bin/env python3
"""Seamless loop from a Godot movie-maker AVI: drop warm-up frames, crossfade the tail into the head (last frame = head), encode H.264.
usage: loop.py IN.avi OUT.mp4 SKIP LENGTH FADE"""
import subprocess
import sys

import numpy as np

src, out, skip, length, fade = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                        '-of', 'csv=p=0', src], capture_output=True, text=True).stdout.strip().split(',')
w, h = int(probe[0]), int(probe[1])
dec = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-i', src, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                       stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}',
                        '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-pix_fmt', 'yuv420p',
                        '-movflags', '+faststart', out], stdin=subprocess.PIPE)
size = w * h * 3
head = []
for i in range(skip + length + fade):
    buf = dec.stdout.read(size)
    assert len(buf) == size, f'video ended at frame {i}'
    if i < skip:
        continue
    k = i - skip
    if k < fade:
        head.append(np.frombuffer(buf, np.uint8).astype(np.float32))
    elif k < length:
        enc.stdin.write(buf)
    else:
        j = k - length
        a = np.frombuffer(buf, np.uint8).astype(np.float32)
        t = (j + 1) / fade
        enc.stdin.write((a * (1 - t) + head[j] * t).astype(np.uint8).tobytes())
dec.kill()
enc.stdin.close()
rc = enc.wait()
if rc:
    sys.exit(f'loop.py: encoder rc {rc}')
print('LOOP frames', length, 'fade', fade, out)
