# Anato Motion v0.47 — Autonomous Action Planner

Finite-state cost-based planning for a hand/object delivery task on the native CC0 MakeHuman rig. Dijkstra search selects a sequence from four actions with explicit preconditions and effects. The initial plan is take, place_primary, retreat. An explicit availability event after take blocks the primary destination; the search runs again from the held state and chooses place_alternate, retreat. The no-obstacle case reaches primary; the two-blocked case holds the object and does not declare success. Replanning is at an action boundary, not during arbitrary movement. Object motion follows an interpolated target with a calibrated hand anchor and inverse kinematics. No general obstacle perception, collision simulation, physical grasp, free locomotion, arbitrary goal language, or multi-agent execution. The v0.46 utility model remains independent and unchanged; this is a separate planning prototype. Silent demo.

## Reproduce

Use pinned CC0 MakeHuman assets and license as documented in examples/full_human_rig/README.md. Python, NumPy, SciPy, VTK, Pillow, FFmpeg, DejaVu fonts; OpenCV and eSpeak for inherited tests.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LP_NUM_THREADS=4 LIBGL_ALWAYS_SOFTWARE=1
ANATO_MAKEHUMAN_DATA=upstream python -m unittest discover -s tests -p test_action_planner.py -v
mkdir -p build
for i in 0 1 2 3; do
  python scripts/preview_planner.py upstream build/part$i.mp4 --start $((i*36)) --end $(((i+1)*36))
done
printf "file 'part0.mp4'\nfile 'part1.mp4'\nfile 'part2.mp4'\nfile 'part3.mp4'\n" > build/concat.txt
ffmpeg -v error -f concat -safe 0 -i build/concat.txt -c copy -movflags +faststart demo.mp4
ffmpeg -v error -xerror -i demo.mp4 -f null -
```

Local portable package verification: 76 tests passed (four new), no skips. 435 native rig poses across three availability scenarios, wrist IK and attached contact residual under 1e-6 m, stable ankle anchors, finite continuous joint trajectories. These mathematical checks do not guarantee no surface intersections. 144 native FHD frames at 24 FPS, six seconds, H.264 CRF16, FXAA requested, four segments joined without re-encoding; full decode verified. No remote CI validation.
