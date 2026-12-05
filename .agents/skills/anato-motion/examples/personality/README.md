# Anato Motion v0.44 — Character Personality Engine

Four authored communication styles (calm, energetic, reserved, confident), each using the same two-second surprise cue at 0.30 s. Reaction delay, rise, hold, recovery, facial strength, gesture amplitude, asymmetry, posture, gaze, curl, respiration and blinking vary independently. The v0.43 pose solver is exposed as pose_from_controls; the existing transforms API is preserved. Same model, camera, lighting and wardrobe across all four scenes. Illustrative artistic styles, not personality inference or validated psychological profiles. Silent, planted feet; no collision or speech validation in this scene.

## Reproduce

Use pinned CC0 upstream MakeHuman source as documented in examples/full_human_rig/README.md. Python, NumPy, SciPy, VTK, Pillow, FFmpeg and DejaVu fonts; eSpeak and OpenCV for inherited tests.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LP_NUM_THREADS=3 LIBGL_ALWAYS_SOFTWARE=1
ANATO_MAKEHUMAN_DATA=upstream python -m unittest discover -s tests -p test_personality_engine.py -v
mkdir -p build
for profile in calm energetic reserved confident; do
  python scripts/preview_personality.py upstream "build/$profile.mp4" "$profile"
done
printf "file 'calm.mp4'\nfile 'energetic.mp4'\nfile 'reserved.mp4'\nfile 'confident.mp4'\n" > build/concat.txt
ffmpeg -v error -f concat -safe 0 -i build/concat.txt -c copy -movflags +faststart demo.mp4
ffmpeg -v error -xerror -i demo.mp4 -f null -
```

Local portable package verification: 64 tests passed (40 before execution limit, 24 remaining run in groups), 4 new tests with 196 poses across 4 profiles. Wrist IK residual below 1e-6 m, orthonormal transforms, fixed ankle positions and reproducibility tested. 192 frames, 8 seconds, native FHD 24 FPS, H.264 CRF16, FXAA requested. Four 48-frame segments concatenated without re-encoding; full decode passed. No remote CI validation.
