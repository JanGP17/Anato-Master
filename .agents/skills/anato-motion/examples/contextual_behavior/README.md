# Anato Motion v0.45 — Contextual Behavior Engine

Event-driven artistic acting on the v0.43 native rig and v0.44 personality profiles. The scene supplies question, alert and approval events, target positions, start/end times and priorities. Highest priority wins, with deterministic recency/ID tie-breaking. Only changes in the winning event trigger a transition. The old response is blended into the new one; the previous still-active event resumes when a higher-priority event ends. Profile delay and gesture/face amplitude remain configurable. The default scene uses the confident profile, two visual signals and a silent presentation gesture, not actual speech or audio detection.

Use pinned CC0 MakeHuman data as documented in examples/full_human_rig/README.md. Dependencies: Python, NumPy, SciPy, VTK, Pillow, FFmpeg, DejaVu fonts. From skill root:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LP_NUM_THREADS=4 LIBGL_ALWAYS_SOFTWARE=1
ANATO_MAKEHUMAN_DATA=upstream python -m unittest discover -s tests -p test_contextual_behavior.py -v
python scripts/preview_contextual.py upstream demo.mp4 confident
ffmpeg -v error -xerror -i demo.mp4 -f null -
```

Local portable package validation: 68 tests passed, 4 new. 601 control samples per profile, 145 native rig samples for confident, reachable wrist targets and fixed ankle anchors. 144 frames, native 1920x1080, 24 FPS, 6 seconds, H.264 CRF16, FXAA requested. Four 36-frame segments concatenated without re-encoding; full decode passed. The engine takes supplied scene events, not sensor input; no general reasoning, real-time event ingestion, arbitrary action resumption, speech, or exact world-space gaze/contact guarantee. Base presentation uses global time; only the active behavior is restored. No remote CI validation yet.
