# SFX generator

One-off tool that generates the game's sound effects with ElevenLabs Sound Effects. Output is committed to `game/assets/sfx/`.

    python tools/sfx/generate.py [--env PATH] [--only id,..] [--force]

- Key: `ELEVENLABS_API_KEY` from the environment, else from the `--env` file (default `D:/Repositories/openbike/.env`, git-ignored). Never printed.
- Entries live in `sfx.toml`. Ids ending `_loop` are requested with `loop=true` as `pcm_44100` and saved as 16-bit mono WAV; the rest are mp3.
- Existing files are skipped unless `--force`. 429/5xx retry with backoff; other 4xx stop that entry.
- The API minimum duration is 0.5 s, so shorter entries are clamped.
- Tests: `python -m pytest tools/sfx/tests` (HTTP mocked).
