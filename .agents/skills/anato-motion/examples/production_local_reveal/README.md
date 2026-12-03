# Localized anatomical reveal — v0.24 (experimental)

Run from the Anato Motion root with Python, VTK, NumPy, SciPy, Pillow and FFmpeg/FFprobe installed:

```sh
python scripts/production_local_reveal.py demo/local_reveal
ANATO_TEST_VTK=1 python -m unittest discover -s tests -p test_local_reveal.py -v
```

The silent six-second clip uses one shared renderer. The anterior garment mesh of one leg is divided using an ellipsoidal clipping function. The posterior shell, other leg, upper body and shoes remain visible. The clipped region fades, the anatomy is registered to the moving knee pivot, and the camera approaches and returns. The anatomy moves with the character's knee angle (0–40 degrees); the existing functional tissue geometry and surface fibre traces are reused. This is a didactic garment window, not segmentation of skin, adipose tissue or muscle layers. The schematic geometry may not match the exact limb envelope; collisions and clinical validity are not certified. The default render is 1280x720, exported FHD/24; `--fhd` selects native FHD. Use a fresh output directory; no client project is modified.
