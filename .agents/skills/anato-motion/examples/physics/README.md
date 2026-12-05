# Anato Motion v0.36 — Physics & Collision Engine

Experimental translational sphere solver at 240 Hz. Semi-implicit Euler integration, five sequential contact iterations, gravity 9.81 m/s², restitution .48 and friction .32. Sphere/sphere, plane and static axis-aligned box contacts, mass-weighted impulses and penetration correction. The comparison starts from identical positions and velocities, with contact resolution disabled on the left (transparent obstacles) and enabled on the right. The 10-second video displays 2.4 seconds of physical time in slow motion. Static table legs are visual only.

```sh
OPENBLAS_NUM_THREADS=1 python -m unittest discover -s tests -p test_physics.py -v
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LP_NUM_THREADS=2 LIBGL_ALWAYS_SOFTWARE=1 python scripts/preview_physics.py demo.mp4
ffmpeg -v error -i demo.mp4 -f null -
```

Local validation: 32 tests passed (4 new, 28 inherited); 240 frames, native 1920x1080, 24 FPS, 10 seconds, H.264 CRF 16, MSAA 4 requested, full decode passed. Three segments joined without re-encoding. Dependencies NumPy, VTK, Pillow, FFmpeg, DejaVu system fonts. No rotation/spin, general mesh collisions, continuous collision detection, human-body collisions, hand grasp physics or validation beyond the specified test scene. No changes to prior modes or Anato Master. No remote CI run yet.
