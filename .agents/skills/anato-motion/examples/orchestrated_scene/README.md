# Anato Motion v0.40 — Scene Orchestrator

Experimental controlled Spanish grammar and JSON scene plan, not unrestricted natural-language understanding. Two characters, exactly one turn each, two appearance profiles, one room, fixed or speaker-following camera, Full HD at 24 FPS, 30 seconds maximum. Reuses native MakeHuman rigs, eSpeak phoneme timing, speaker/listener gestures, room and the earlier dialogue renderer. Does not generate new character assets or activate PBR, object interaction or collision dynamics. Prior modules remain available. No changes to Anato Master.

Use pinned MakeHuman data from examples/full_human_rig/README.md. Dependencies: NumPy, SciPy, VTK, Pillow, OpenCV, libespeak, FFmpeg, DejaVu fonts.

Example text file:

En una sala, Alex de azul dice: «¿Listo para la demostración?». Luis de verde responde: «Sí, podemos comenzar». Cámara cinematográfica.

From the skill root:
```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LP_NUM_THREADS=4 LIBGL_ALWAYS_SOFTWARE=1
python scripts/compile_scene.py escena.txt build
python scripts/preview_orchestrated.py upstream silent.mp4 build
ffmpeg -v error -y -i silent.mp4 -i build/scene.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 128k -movflags +faststart demo.mp4
python -m unittest discover -s tests -p test_scene_orchestrator.py -v
ffmpeg -v error -xerror -i demo.mp4 -f null -
```

Local portable package: 48 tests passed; four new tests rerun after fixed-camera correction. 112 frames, native 1920x1080 at 24 FPS, 4.666667 s, H.264 CRF16 + AAC, FXAA requested. Three segments concatenated without re-encoding; full decode passed. No remote CI validation yet. Same underlying geometry, synthetic voice, stylized animation. 
