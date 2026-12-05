# Anato Motion v0.32 — Speech & Lip Sync Engine

Independent experimental motion module. Native MakeHuman hierarchy and v0.31 appearance/expressions retained. Demonstration uses locally generated eSpeak es-la speech, with phoneme callbacks on the same audio clock, 12 viseme classes, 106 raw events, a 400 ms lead, jaw/lip/lingual controls, and CC0 dental/tongue helper surfaces with the original weights. Dental helpers are simplified arches, not individually modeled teeth. Their geometry is recessed slightly. The tongue is weighted to its native joints; lip closure/contact and naturalness are not certified. The demo is fixed to the provided Spanish phrase and 12-second timeline; arbitrary recorded audio requires a separate aligner. eSpeak audio is synthetic and robotic. No changes to Anato Master.

## Reproduction

Python 3, NumPy, VTK, Pillow, libespeak.so.1 (eSpeak 1.48), FFmpeg, Xvfb and DejaVu fonts. Source CC0 MakeHuman commit a8bc2d54ff0ac92e78ff71431b1023eda42bf482; obtain upstream files as documented in examples/full_human_rig/README.md.

```sh
PYTHONPATH=models python -c "import speech_engine as s; s.synthesize(s.TEXT,'speech.wav','phonemes.json')"
ffmpeg -v error -y -i speech.wav -af 'adelay=400:all=1,apad' -t 12 audio.wav
OPENBLAS_NUM_THREADS=1 LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a python scripts/preview_speech.py upstream silent.mp4 phonemes.json
ffmpeg -v error -y -i silent.mp4 -i audio.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 128k -movflags +faststart -t 12 demo.mp4
ANATO_MAKEHUMAN_DATA="$PWD/upstream" OPENBLAS_NUM_THREADS=1 python -m unittest discover -s tests -p test_speech_engine.py -v
ffmpeg -v error -i demo.mp4 -f null -
```

The locally delivered demonstration was rendered as six 48-frame chunks and losslessly concatenated before muxing. 960x540, 24 FPS, 288 video frames, 12 seconds, H.264 + AAC, 22050 Hz. Four new tests and twelve previous native rig/appearance/facial tests passed locally. No forced alignment for external audio or independent visual lip-sync accuracy metric. Visual comparison uses the same face and motion, with speech-specific controls disabled on the left. Subtitles are illustrative clause labels for this phrase.
