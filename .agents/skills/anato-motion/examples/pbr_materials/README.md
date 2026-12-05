# Anato Motion v0.38 — Advanced Materials & Lighting

Opt-in VTK PBR prototype, separate from the pre-existing material_engine.py. Reuses the pinned CC0 MakeHuman character, v0.34 dynamics and v0.35 room. Six-second demonstration repeats a three-second animated camera and body sequence, previous Phong-based materials followed by PBR. Twenty-one parameter presets, five procedural texture categories, vertex color detail, procedural environment illumination, and SSAO (radius 0.16 m, bias 0.009 m, 16 samples). Screen/window/chart/light retain Phong to preserve their stylized appearance. No ray-traced global illumination, actual transmission, subsurface scattering, hair strands, or scanned materials. SSAO may show edge noise. No changes to Anato Master.

## Reproduction
Use the pinned CC0 source described in examples/full_human_rig/README.md. Requires Python, NumPy, SciPy, VTK 9.6.2, Pillow, FFmpeg, DejaVu fonts. Run from the skill root:
```sh
export OPENBLAS_NUM_THREADS=1 LP_NUM_THREADS=4 OMP_NUM_THREADS=1 LIBGL_ALWAYS_SOFTWARE=1
python -m unittest discover -s tests -p test_pbr_material_engine.py -v
python scripts/preview_materials.py upstream baseline.mp4
python scripts/preview_materials.py upstream advanced_a.mp4 --enhanced --start 0 --end 24
python scripts/preview_materials.py upstream advanced_b.mp4 --enhanced --start 24 --end 48
python scripts/preview_materials.py upstream advanced_c.mp4 --enhanced --start 48 --end 72
printf "file 'baseline.mp4'\nfile 'advanced_a.mp4'\nfile 'advanced_b.mp4'\nfile 'advanced_c.mp4'\n" > concat.txt
ffmpeg -v error -f concat -safe 0 -i concat.txt -c copy -movflags +faststart demo.mp4
ffmpeg -v error -xerror -i demo.mp4 -f null -
```

Local package verification: 40 tests passed (36 prior, 4 new); four PBR tests also rerun after the module rename. 144 native 1920x1080 frames at 24 FPS, six seconds, H.264 CRF16, silent, full decode passed. FXAA requested. Actual enhanced pass hit the execution limit after 46 encoded frames, recovered remaining 26 frames separately and joined without re-encoding. No remote CI run or photorealism claimed. Existing legacy material module and its tests are preserved; the local 40-test count refers to the portable project package, not the entire repository.
