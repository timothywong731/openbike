# SFX generator

One-off tool that generates the game's sound effects with ElevenLabs Sound Effects. The takes go to `content/sfx-raw/<date>/` (the
masters); `master.py` masters them into `game/assets/sfx/`. Git keeps both only inside the encrypted `content/sfx.7z` (see "Masters").

    python tools/sfx/generate.py [--env PATH] [--only id,..] [--force] [--out DIR]

- Key: `ELEVENLABS_API_KEY` from the environment, else from the `--env` file (default `D:/Repositories/openbike/.env`, git-ignored). Never printed.
- Entries live in `sfx.toml`. Every entry is requested as lossless `pcm_44100` (ids ending `_loop` with `loop=true`) and saved as a
  16-bit mono WAV in `content/sfx-raw/<today>/` (kept in `content/sfx.7z`, see "Masters"; `--out` for another folder): the take is the master.
  `master.py` masters it into `game/assets/sfx/`. (The 2026-12-03 one-shots were requested as mp3 and are kept as committed.)
- A sound the game already has is skipped unless `--force`. A take already in the output folder is never overwritten, `--force` or
  not: a second take goes into another folder (`--out content/sfx-raw/<date>/second-takes`). 429/5xx retry with backoff; other 4xx
  stop that entry.
- The API minimum duration is 0.5 s, so shorter entries are clamped.
- Tests: `python -m pytest tools/sfx/tests` (HTTP mocked).

## Mastering (`master.py`)

    python tools/sfx/master.py IN OUT.wav [--loop] [--segment A B] [--fadein S] [--even | --even-bands] [--lowpass HZ] [--crest DB]
                                         [--xfade S] [--lufs -16]
    python tools/sfx/master.py --report game/assets/sfx [--sheet sheet.png]

Decodes with ffmpeg, 30 Hz high-pass, mono; one-shots are trimmed with short fades; loops get an equal-power crossfade of the tail
into the head (`--xfade`, 0 keeps an already seamless WAV loop sample for sample), optionally `--even` (slow level swings flattened),
`--even-bands` (the same in eleven bands, so a bed's tone colour stays put too), `--lowpass HZ` (a steep zero-phase top cut, round the
seam for loops: under an MP3 take's encoder low-pass, which comes and goes), `--fadein S` (a one-shot cut in mid-sound swells in) and
`--crest` (spikes held to N dB over the RMS); then gain to -16 LUFS integrated (BS.1770-4) with the true peak held at -1 dBTP or
under. Output is 16-bit mono 44.1 kHz WAV. `--report` prints the contact list (length, loudness, true peak, loop seam step, and how far
a loop's share above 12 kHz moves between 1 s windows: steady beds read 1-3 dB) and draws
a waveform/spectrogram/seam sheet. Needs numpy, scipy (and matplotlib for the sheet). Tests: `python -m pytest tools/sfx/tests`.

## 2026-12-07 batch

Generated with the ElevenLabs connector (ElevenLabs Sound Effects v3, `eleven_text_to_sound_v3`, one take each, prompt influence 0.5;
the three second takes 0.6) in the Creative flow "OpenBike sfx 2026-12-07 (audio track J)", not with `generate.py` and not with any
key from `.env`. Prompts and dates are in `game/assets/SOURCES.md`.

### Masters

The owner decided on 2026-12-07 that generated media is part of this repository (the ElevenLabs account is on a paid plan) and that
good-quality masters are always kept. The raw downloads are in `content/sfx-raw/2026-12-07/`: the takes used at the top
(`<id>.mp3`, as the connector delivered them), every first take in `first-takes/`, the second takes in `second-takes/`, and the four
0.11 inputs in `orig-0.11/`. A take can't be generated again and each costs credits, so they are the masters: never overwrite them.
`master_2026-12-07.ps1` (its `-Raw` and `-Orig` default to that folder) re-masters every file of the batch bit for bit as committed.
New takes are requested lossless (`generate.py`: `pcm_44100`, WAV) and go into a dated folder beside it. The same run re-mastered
four weak 0.11 sounds (traffic_far_loop, crowd_murmur_loop, church_bells_far, notify) from their committed files.
Two takes of a short "tab switch tick" came back near silent (-50 dBFS peak): tabs reuse `ui_toggle` instead.

### Encrypted in git (2026-12-08)

ElevenLabs' Sound Effects terms (ElevenCreative Terms, Exhibit 4 section 2, which bind UK accounts too) allow the sounds in a game,
"combined with other material", but forbid making them available as isolated audio files or in any collection of sounds. A public
repo of WAV/MP3 files, zipped or not, would do that. So git keeps every take and every mastered sound only inside `content/sfx.7z`
(7-Zip AES-256, file names encrypted too); `game/assets/sfx/*.wav|mp3|ogg` and `content/sfx-raw/` are gitignored, and
`tools/sfx/tests/test_repo_audio.py` fails if a plain audio file is tracked again. The owner purged the plain files from the history
on 2026-12-08.

- The key is a file off the repo: `~/.openbike/sfx.key`, or the file `OPENBIKE_SFX_KEY` names. The owner keeps a backup of it;
  without it the archive can't be opened (the takes can't be generated again).
- `build.ps1` unpacks the archive before every build when the key is there, filling in missing files and never overwriting one. A
  checkout without the key builds a game with no sound effects (they are silent when missing) and a warning, as with the music.
- After new takes or masters: `./build.ps1 -PackSfx` rewrites `content/sfx.7z` from the local `game/assets/sfx` and
  `content/sfx-raw` files; commit it. Each rewrite adds the whole archive (about 14 MB) to the history, so batch the changes.
