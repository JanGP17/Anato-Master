# Anato Motion v0.37 — Multi-Character Interaction Engine

Two MakeHuman CC0 characters share a deterministic Spanish dialogue clock in the v0.35 room. Same geometry, independent transforms and colour profiles. Each speaker uses its own phoneme timing and gesture envelope; listener nods and bounded eye tracking are scripted. Positions are fixed 1.66 m apart; sampled body mesh separation on the X axis is not general collision detection. Both use the same eSpeak es-la voice at different speeds. No walking, hand contact, automatic dialogue generation or naturalistic voice. The prior v0.34 secondary dynamics and v0.36 physics are retained as separate modules, not activated in this particular scene.

## Reproduce

Use pinned MakeHuman data from examples/full_human_rig/README.md. Requires NumPy, SciPy, VTK, Pillow, eSpeak, FFmpeg, DejaVu fonts.

```sh
PYTHONPATH=models python -c "import speech_engine as s; s.synthesize('¿Cómo funciona esta animación?', 'a.wav','a.json',speed=155)"
PYTHONPATH=models python -c "import speech_engine as s; s.synthesize('Cada personaje habla, escucha y reacciona.', 'b.wav','b.json',speed=166)"
PYTHONPATH=models python -c "import dialogue_engine as d; d.mix_audio('.','dialogue.wav',d.load('.'))"
ANATO_MAKEHUMAN_DATA=upstream ANATO_DIALOGUE_DATA=. OPENBLAS_NUM_THREADS=1 python -m unittest discover -s tests -p test_dialogue.py -v
OPENBLAS_NUM_THREADS=1 LP_NUM_THREADS=4 OMP_NUM_THREADS=1 LIBGL_ALWAYS_SOFTWARE=1 python scripts/preview_dialogue.py upstream silent.mp4 .
ffmpeg -y -i silent.mp4 -i dialogue.wav -c:v copy -c:a aac -b:a 128k -t 8 -movflags +faststart demo.mp4
```

Local verification: 36 tests passed, including four new dialogue tests. 192 native Full HD frames, 24 FPS, 8 seconds, H.264 CRF16 + AAC, FXAA requested rather than MSAA; six segments joined without re-encoding. Full decode passed. No remote test claimed.
