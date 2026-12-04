# Anato Motion 0.26.0-dev — superficial tissue shells

Opt-in continuation of v0.25. The three superficial layers use closed, triangulated offset shells with cut rims, normal-based depth and bounded subcutaneous relief. Fascia is a sixth independent group; deeper models are unchanged. These are garment-derived schematic surfaces, not segmented skin, adipose or fascia, nor measured tissue thickness. The depth intervals are in model units. No collision or self-intersection validation, physical dissection or clinical certification.

```sh
ANATO_TEST_VTK=1 xvfb-run -a python -m unittest discover -s tests -p test_surface_engine.py -v
ANATO_TEST_VTK=1 xvfb-run -a python -m unittest discover -s tests -p test_layer_reveal.py -v
python scripts/production_surface_reveal.py demo/surfaces
python scripts/production_surface_reveal.py demo/surfaces_fhd --fhd --opacity fascia=0.65
```

14 seconds, 336 frames, 24 FPS, silent, MP4 output FHD. Default native 1280x720; --fhd selects native 1920x1080. Camera closer to the knee with additional lower margin. Keep the v0.25 workflow and previous profiles intact. Inspect the rendered sequence, verify anatomy against appropriate sources and run Anato Master QA before integrating a new client scene. Preserve sources, manifest, and original resources.
