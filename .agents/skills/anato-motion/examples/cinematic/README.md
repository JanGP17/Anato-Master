# Anato Motion v0.39 — Cinematic Rendering Engine

Native VTK PBR room and human rig from v0.38, with a six-second cinematic sequence of three continuous dolly shots and two hard cuts. Uses perspective depth-buffer linearization, masked normalized Gaussian defocus, a restrained color grade and a conservative 10% previous-frame blend (reset at cuts). Blur is a screen-space approximation, not physically simulated optical bokeh or motion-vector shutter blur. SSAO is optional, disabled in this demo for performance. Some edge halos, procedural character materials and rig deformation remain. No photorealism claimed. No Anato Master changes. The independent cinematic_post_engine preserves the existing cinematic_engine.

## Reproduce
Python, NumPy, SciPy, OpenCV, VTK, Pillow, FFmpeg, DejaVu fonts; eSpeak for regression tests. Use pinned CC0 MakeHuman source data described in examples/full_human_rig/README.md.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LP_NUM_THREADS=3 LIBGL_ALWAYS_SOFTWARE=1
python -m unittest discover -s tests -p test_cinematic.py -v
python scripts/preview_cinematic.py upstream shot0.mp4 --start 0 --end 48
python scripts/preview_cinematic.py upstream shot1.mp4 --start 48 --end 96
python scripts/preview_cinematic.py upstream shot2.mp4 --start 96 --end 144
printf "file 'shot0.mp4'\nfile 'shot1.mp4'\nfile 'shot2.mp4'\n" > concat039.txt
ffmpeg -v error -f concat -safe 0 -i concat039.txt -c copy -movflags +faststart demo.mp4
ffmpeg -v error -xerror -i demo.mp4 -f null -
```

For 4K, use --resolution 4k. Validated a single frame at native 3840x2160, not a complete 4K movie. Segment on shot boundaries to reset temporal blend correctly. --ssao enables optional VTK SSAO. Default FHD, FXAA requested, CRF 16, H.264 at 24 FPS, silent. Local portable package verification: 44/44 tests passed (four cinematic tests rerun after rename), six-second Full HD video with 144 frames fully decoded without error. No remote test claimed.
