# SFX generator

One-off tool that generates the game's sound effects with ElevenLabs Sound Effects. The takes go to `content/sfx-raw/<date>/` (the
masters); `master.py` masters them into `game/assets/sfx/`. Both are in git as plain files (see "In the repository").

    python tools/sfx/generate.py [--env PATH] [--only id,..] [--force] [--out DIR]

- Key: `ELEVENLABS_API_KEY` from the environment, else from the `--env` file (default `D:/Repositories/openbike/.env`, git-ignored). Never printed.
- Entries live in `sfx.toml`. Every entry is requested as lossless `pcm_44100` (ids ending `_loop` with `loop=true`) and saved as a
  16-bit mono WAV in `content/sfx-raw/<today>/` (`--out` for another folder): the take is the master.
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

### In the repository (2026-12-11)

The sounds are part of the game, so they are in git as plain files: the mastered sounds in `game/assets/sfx/` and the raw takes in
`content/sfx-raw/`. Contributors can use and edit them for OpenBike with no key or extra step. ElevenLabs' Sound Effects terms
(ElevenCreative Terms, Exhibit 4 section 2) allow the sounds combined with other material (the game) and forbid offering them on
their own, as isolated audio files or samples, or in a sound library or pack. So use them only as part of OpenBike: don't
republish them as a separate sound collection. The README's Licence table says the same. `tools/sfx/tests/test_repo_audio.py` checks
that the sounds and the music are tracked and that every sound is credited in `game/assets/SOURCES.md`.

From 2026-12-08 to 2026-12-11 the sounds lived in an encrypted archive (`content/sfx.7z`, removed). The owner then decided the
media should be plain files so contributors can work on them. Commits from before 2026-12-08 were rewritten then, so old SHAs in
notes no longer resolve.

## 2026-12-15 weather beds

`rain_loop`, `wind_strong_loop` and `snow_hush_loop` (entries at the end of `sfx.toml`) were generated with `generate.py` into
`content/sfx-raw/2026-12-15/` and mastered with `master.py IN OUT --loop --even-bands` (rain and snow also `--crest 12`). Prompts in
`game/assets/SOURCES.md`.

## Music (`music.py`, `music.toml`)

    python tools/sfx/music.py generate [--areas a,b] [--max-minutes 58] [--env PATH] [--raw DIR]
    python tools/sfx/music.py encode IN OUT.ogg
    python tools/sfx/music.py check FILE.ogg ...

The area music (game/assets/music/<area>/<title>.ogg, areas in `game/assets/music/areas.json`) comes from ElevenLabs Music
(`POST /v1/music`, model `music_v2_5`, `force_instrumental`, 125 s, mp3 44.1 kHz 128 kbps). `music.toml` holds every track's prompt
and the shared `brief`, which `music.py` appends to every prompt: upbeat, positive workout music with a steady beat to pedal to,
bright major keys, no quiet, slow or gloomy stretches, no vocals. The area sets the instruments and the style, never the energy.
Never name a real song, artist, score, label or lyric in a prompt (Music Terms 2.1).

- `generate` requests each missing track, keeps the take in `--raw` (default `D:/Repositories/openbike/build/music-raw/<today>/`,
  git-ignored), encodes it and checks it. A track that fails the check is generated once more (a true-peak miss is first re-encoded
  with a harder limiter); a second failure is reported and not written. It stops at the first error that isn't a 429/5xx and
  before `--max-minutes` of audio has been requested in the run. It prints the credits used.
- `encode` trims leading and trailing silence, gains to -14 LUFS integrated (-2 dBFS limiter, -3.5 on a retry), 20 ms fade-in,
  3 s fade-out, 44.1 kHz stereo OGG Vorbis at 112 kbps. The 15 general tracks were converted from the owner's mp3s the same way.
- `check`: length 110-160 s, no silence over 2 s, true peak at or under -0.5 dBTP, -14 +/- 1 LUFS, and no low-energy stretch
  (short-term loudness 10 LU or more under the track's for 8 s or longer, away from the first 4 s and last 6 s). Vocals can't be
  measured here; `force_instrumental` guarantees none.
- Tests: `python -m pytest tools/sfx/tests/test_music.py` (HTTP and ffmpeg mocked).

Plan limits: on the owner's Creator plan Eleven Music has a 62-minute monthly generation limit (Music Terms, Exhibit A), shared
with the credit balance. The 2026-12-15 run generated four areas (westminster, regents-park, kew-richmond, ealing-acton; 26 takes,
54 minutes, 42,975 credits). A second run that evening generated three of west-end's six tracks (6.25 minutes, 5,157 credits), which brought the month to about 60 of its 62 minutes. The other eight areas and west-end's last three tracks wait for the next billing period: run `generate` again then.

Terms (ElevenLabs Music Terms, 9 October 2026): paid-plan output is cleared for commercial use with no attribution, except film,
TV, radio and "Studio Games" (monetised games above the Indie thresholds). Section 4.2 forbids compiling or contributing to a
"Music Library", a collection of output made available to third parties to use, license, download or incorporate, and Exhibit A
lists Music Library distribution as prohibited on Creator. The tracks are in this public repository as part of the game, and the
README's Licence table grants no rights to them; don't publish them anywhere as a stand-alone collection.
