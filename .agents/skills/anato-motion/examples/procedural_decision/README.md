# Anato Motion v0.46 — Procedural Intelligence & Decision Engine

Bounded deterministic utility selection on the v0.45 behavior engine. Supplied historical outcomes are weighted by recency; only outcomes strictly before the decision time are included. Four alternatives (assist, verify, delegate, wait) are scored; deadline feasibility and collaborator availability are hard constraints. Wait is a fallback, not an executed task. The two three-second scenes use identical current situations and supplied histories with two positive or negative outcomes; chosen actions drive existing illustrative acting presets. No learned policy, perception, persistent memory across sessions, general goals, or actual multi-agent execution. The trust index is a procedural score. Silent demonstration, one character.

Use pinned CC0 MakeHuman source from examples/full_human_rig/README.md. Python, NumPy, SciPy, VTK, Pillow, FFmpeg, DejaVu fonts.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LP_NUM_THREADS=4 LIBGL_ALWAYS_SOFTWARE=1
ANATO_MAKEHUMAN_DATA=upstream python -m unittest discover -s tests -p test_decision_engine.py -v
mkdir -p build
for case in success failure; do
  for i in 0 1; do
    python scripts/preview_decision.py upstream build/${case}${i}.mp4 $case --start $((i*36)) --end $(((i+1)*36))
  done
done
printf "file 'success0.mp4'\nfile 'success1.mp4'\nfile 'failure0.mp4'\nfile 'failure1.mp4'\n" > build/concat.txt
ffmpeg -v error -f concat -safe 0 -i build/concat.txt -c copy -movflags +faststart demo.mp4
ffmpeg -v error -xerror -i demo.mp4 -f null -
```

Local portable package verification: 72 tests passed, 4 new; 146 native pose samples, wrist IK residual below 1e-6 m, stable ankle anchors. 144 frames at native 1920x1080, 24 FPS, 6 seconds, H.264 CRF16, FXAA requested. Four 36-frame segments joined without re-encoding and fully decoded. No remote CI validation. Prior modules remain unchanged.
