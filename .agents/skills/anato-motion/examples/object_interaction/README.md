# Anato Motion v0.33 — Object Interaction Engine

Experimental scripted rigid-prop interaction, independent of Anato Master. Retains the pinned CC0 MakeHuman rig, procedural wardrobe, face and Spanish eSpeak phoneme clock. Two-link IK targets a calibrated palm anchor on a cylindrical container. Five finger chains curl toward the prop. The wrist and object share a world-space trajectory during attachment; gaze is biased toward the object during approach and return.

Limitations: fixed choreography, not general grasp planning or physical collision response. Mathematical palm anchoring is not proof of exact skin contact. Some finger intersections and stylized wrist/arm deformation remain. The audio is synthetic and robotic.

Dependencies: Python 3, NumPy, SciPy, VTK, Pillow, libespeak.so.1, FFmpeg, Xvfb and DejaVu fonts. Obtain the CC0 source described in examples/full_human_rig/README.md, pinned revision a8bc2d54ff0ac92e78ff71431b1023eda42bf482.

From the skill root:
```sh
PYTHONPATH=models python -c "import speech_engine as s; s.synthesize('Primero, tomo el objeto. Lo levanto y lo muestro mientras explico. Después, lo devuelvo a la mesa.', 'interaction.wav','interaction.json',speed=145)"
ANATO_MAKEHUMAN_DATA=upstream ANATO_INTERACTION_TIMING=interaction.json OPENBLAS_NUM_THREADS=1 python -m unittest discover -s tests -p test_object_engine.py -v
OPENBLAS_NUM_THREADS=1 LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a python scripts/preview_object.py upstream silent.mp4 interaction.json
ffmpeg -v error -y -i interaction.wav -af 'adelay=400:all=1,apad' -t 12 interaction_audio.wav
ffmpeg -v error -y -i silent.mp4 -i interaction_audio.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 128k -t 12 -movflags +faststart demo.mp4
ffmpeg -v error -i demo.mp4 -f null -
```

Local delivery: 20 tests passed (4 new and 16 inherited), 153 anchor samples from 2.2–9.8 seconds, 289 continuity samples, 288 frames, 960x540, 24 FPS, H.264 + AAC, 12 seconds; full decode passed. Rendered six 48-frame chunks before concatenation and mux. Two simultaneous views share the same transforms. No remote CI run or general collision accuracy claimed.
