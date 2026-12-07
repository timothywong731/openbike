# Asset sources

## Nearby London expansion

Admiralty Arch, Apsley Gate and Marble Arch in `models/landmarks/`, the street pieces and the trees (`tree-*`) in `models/urban/`, the surface tile in `textures/urban/` and the Union Flag shader are original OpenBike assets. Layout uses the existing OSM/EA data. Editable sources and rebuild commands live in `content/landmarks/SOURCES.md` and `content/urban/SOURCES.md`.

## First-person handlebars

`models/rider/handlebars.glb` (the first-person view's drop bar in bar tape, stem, hoods and levers, fingerless gloves, wrists and jersey sleeves) is original OpenBike geometry (project licence), swept low-poly tubes generated headless in Blender 5.3 by `tools/assets/handlebars.py`; editable source `content/rider/handlebars.blend`. No external model or texture was used.

## Buckingham Palace pilot

Palace, Victoria Memorial, gates, lanterns, railings, fitted ground, formal flowerbeds and the avenue's tree markers in `models/landmarks/` are original OpenBike geometry (project MIT licence). Editable source: `content/landmarks/buckingham-palace.blend`; reproducible generator: `tools/assets/palace.py`. Site registration uses the existing OSM/EA data with the game's existing attribution. Gate visitors reuse the CC0 Kenney people listed below. Full provenance, observations and rebuild instructions: `content/landmarks/SOURCES.md`. No external landmark model or photographic texture was imported.

Models (Poly Pizza, https://poly.pizza), all CC0 1.0 (public domain, no attribution required; credited anyway), in `game/assets/models/polypizza/`:
- Bush (bush_a) by Quaternius, CC0 1.0, https://poly.pizza/m/ooG6CkLyE8
- Bush (bush_b) by Quaternius, CC0 1.0, https://poly.pizza/m/92EytlU1El
- Street Light by Quaternius, CC0 1.0, https://poly.pizza/m/nFwrlcLvM5
- Iron Fence by Kay Lousberg, CC0 1.0, https://poly.pizza/m/MDROOJeCSQ
- Bench by Quaternius, CC0 1.0, https://poly.pizza/m/jLxjFxFRpw
- Trashcan by Quaternius, CC0 1.0, https://poly.pizza/m/vlVx279xut
- Traffic Barrier by Quaternius, CC0 1.0, https://poly.pizza/m/cM3aJPU9NS
- Mosque, aviary, BT Tower, gate piers: generated in code from primitives (`game/scripts/world/SceneryBuilder.cs`). No licence obligations.
- Start/finish gantry, clouds (merged icospheres), birds, flags and lamp-post banners: generated in code (`game/scripts/world/Gantry.cs`, `SkyLife.cs`, `SceneryBuilder.cs`), animated by shaders in `game/style/shaders/` (tree sway, flag wave, wing flap, water). No licence obligations.
- People (walkers and the gantry crowd), in `game/assets/models/people/`: Animated Characters (Protagonists) by Kenney, CC0 1.0 (public domain, no attribution required; credited anyway), https://kenney.nl/assets/animated-characters-1 (downloaded from that page, version 1.2). Used: the large, feminine and small bodies, the walk and idle clips and the adventurer, criminal-masculine, skater-feminine and skater-masculine skins. Converted by `tools/assets/people.py` (Blender 4.2, headless) into `walker-*.glb` (skinned, walk + idle, 1552-1772 triangles, so no decimation), `spectator-*.glb` (the same bodies baked in a cheering pose) and 512 px skins, two of them recoloured by the script (`skin-skater-feminine-b`: brown skin, blue jacket; `skin-adventurer-b`: dark skin). The crowd barriers are generated in code (`game/scripts/world/Crowd.cs`).
- Cars (oncoming, parked and distant traffic), in `game/assets/models/cars/`: Car Kit by Kenney, CC0 1.0 (public domain, no attribution required; credited anyway), https://kenney.nl/assets/car-kit (downloaded from that page, version 3.1). Used as shipped (GLB with a shared `Textures/colormap.png`, no conversion): sedan, sedan-sports, hatchback-sports, suv, suv-luxury, van and delivery, 2032-2476 triangles each, scaled x1.2 in code to 1.56-1.8 m wide (`game/scripts/world/Traffic.cs`). No CC0 bus was readily available (the Poly Pizza double-deckers and buses are CC BY 3.0; Quaternius Public Transport downloads sit behind Drive/itch buttons), so there is no bus.
- Not used: Kenney City Kit / City Pack buildings (CC0); a Quaternius Town House (CC0, 41k triangles) was trialled as terrace frontage and rejected.
- Snowdon Aviary position: no OSM feature in the extract; fixed fallback at BNG 527930, 183700.
- HUD font: Nunito (variable, wght axis), SIL Open Font License 1.1, (c) The Nunito Project Authors, https://github.com/googlefonts/nunito (file from github.com/google/fonts ofl/nunito). `game/assets/fonts/Nunito.ttf`, licence `game/assets/fonts/OFL.txt`. Digits are tabular by default (all 600 units wide). It has no triangle/dot glyphs, so the HUD draws those as shapes.

No model is CC BY, so no model needs a Credits screen entry; the Credits screen thanks the CC0 authors anyway.

## Music (`game/assets/music/`)

Supplied by the OpenBike owner. The tracks are the owner's local files: the folder is git-ignored and packed into the installer by the export preset. Any mp3 or ogg the owner adds there joins the shuffled playlist.

## Sound effects (`game/assets/sfx/`)

Generated with ElevenLabs Sound Effects for OpenBike (owner's account), 2026-12-03. Generator: `tools/sfx/generate.py`. `_loop` files are WAV (API loop mode), the rest mp3. Prompts (the 2026-12-07 batch below replaced `bus_pass` and re-mastered `notify` and `church_bells_far` to WAV):

- `ui_click` (0.3 s), prompt: Single soft, short interface button click, subtle and crisp, clean, no music
- `ui_back` (0.4 s), prompt: Short interface back button blip, clear soft descending two-note pop, full volume, clean, no music
- `ui_toggle` (0.3 s), prompt: Small interface switch toggle tick, light and crisp, clean, no music
- `notify` (0.8 s), prompt: Gentle two-note notification chime, soft bell, clean, no music
- `lap` (1.2 s), prompt: Bright short lap-completed chime, three rising soft bell notes, clean, no music
- `pb_fanfare` (2.5 s), prompt: Short triumphant achievement fanfare with brass and sparkle, celebratory, one phrase
- `medal` (1.2 s), prompt: Medal awarded: bright metallic coin shimmer followed by a clear bell ding, full and present, clean, no music
- `countdown_beep` (0.4 s), prompt: Single clear electronic countdown beep, mid pitch, clean, no music
- `go` (0.8 s), prompt: Higher pitched electronic start beep, bright and decisive, clean, no music
- `finish_win` (3 s), prompt: Uplifting short victory jingle with bells and gentle drums, finish line celebration
- `finish_lose` (2 s), prompt: Soft sympathetic descending two-note sting, mellow, gentle disappointment, clean
- `interval_tone` (0.6 s), prompt: Two quick soft tones signalling a workout interval change, clean, no music
- `workout_complete` (2.5 s), prompt: Warm satisfying completion chime sequence, rising bells, relaxed achievement, clean
- `ramp_result` (2 s), prompt: Gentle reveal sting with a soft rising synth swell and a bell ding, clean
- `crowd_cheer` (4 s), prompt: Outdoor crowd cheering and applauding at a sports finish line, enthusiastic, no music
- `crowd_clap_loop` (8 s, loop), prompt: Steady outdoor crowd clapping, moderate distance, even texture, no music
- `crowd_murmur_loop` (10 s, loop), prompt: Distant crowd murmur at an outdoor event, low continuous chatter, even texture, no music
- `birds_loop` (15 s, loop), prompt: Park birdsong in the morning, several songbirds chirping, calm and even, no music
- `leaves_loop` (10 s, loop), prompt: Gentle breeze rustling tree leaves, soft continuous foliage, no music
- `water_loop` (10 s, loop), prompt: Small river flowing gently over stones, calm continuous water, no music
- `ducks` (2 s), prompt: A few ducks quacking on a pond, natural outdoor recording, clean
- `dog_bark` (1.5 s), prompt: Medium dog barking twice in the distance outdoors, clean, no music
- `church_bells_far` (6 s), prompt: Church bells ringing far away across a city, soft and distant, clean, no music
- `traffic_far_loop` (12 s, loop), prompt: Distant city road traffic hum, constant soft low rumble with occasional far cars, no music
- `car_pass` (3 s), prompt: One car driving past on a road, rises and fades, tyre noise, clean, no music
- `car_horn` (1 s), prompt: Short single car horn beep, polite, clean, no music
- `bus_pass` (4 s), prompt: A diesel city bus driving past, engine rumble rising and fading, clean, no music
- `chatter_loop` (10 s, loop), prompt: Quiet pedestrian chatter on a street, indistinct voices, even texture, no music
- `footsteps_loop` (6 s, loop), prompt: Steady footsteps of a walker on a paved path, even pace, clean, no music
- `wind_loop` (8 s, loop), prompt: Wind rushing past a cyclist, steady airy whoosh, even texture, no music
- `chain_loop` (4 s, loop), prompt: Bicycle chain whirring smoothly while pedalling, soft metallic ticking, even, no music
- `freewheel_loop` (4 s, loop), prompt: Bicycle freewheel ratchet clicking while coasting, fast even clicks, no music
- `flag_flap_loop` (6 s, loop), prompt: Flag flapping in a steady breeze, soft cloth snapping, even texture, no music

### 2026-12-07 batch (audio track J)

Generated with ElevenLabs Sound Effects v3 (model `eleven_text_to_sound_v3`) for OpenBike on the owner's ElevenLabs account, 2026-12-07, through the ElevenLabs connector (Creative flow "OpenBike sfx 2026-12-07 (audio track J)"), one take each, prompt influence 0.5 (the second takes of `cab_pass` and `bike_creak`: 0.6). Mastered by `tools/sfx/master.py` (`tools/sfx/master_2026-12-07.ps1` holds the exact options): 30 Hz high-pass, mono, one-shots trimmed, loops crossfaded at the seam (the asphalt, setts and gravel tyres also evened per band and cut at 12 kHz, so their tone holds all the way round), -16 LUFS integrated (BS.1770-4), true peak -1 dBTP or under; 16-bit mono 44.1 kHz WAV. Prompts:

- `bus_pass` (3.8 s; the take's 1.2-5 s, so it peaks as the bus passes), prompt: London double-decker hybrid bus driving past close on a city street, deep diesel engine rumble with faint electric whine, rises and fades, tyre noise, no music
- `cab_pass` (3 s; second take, the first had no pass-by shape; its 1-4 s, so it peaks as the cab passes), prompt: Diesel taxi drives past close, rattling diesel engine getting louder then fading away, doppler pass-by, tyre noise on asphalt, no music
- `bus_brakes` (3 s), prompt: City bus stopping, air brakes hissing then a sharp pneumatic release sigh, outdoor street, no music
- `clock_chime_far` (8 s), prompt: Large bronze clock tower bell tolling slowly far away across a city, deep resonant strikes, distant, outdoor, no music
- `pigeons` (3 s), prompt: Pigeons cooing and a few wings flapping as they take off, city square, close, no music
- `children_far_loop` (14.5 s, loop), prompt: Children playing and laughing far away in a park, indistinct distant voices, calm and even, no music
- `fountain_loop` (9.7 s, loop), prompt: Large stone fountain splashing into a pool, steady water spray and splash, outdoor, even texture, no music
- `plaza_crowd_loop` (11.5 s, loop), prompt: Busy tourist crowd in a city square, many indistinct voices and footsteps, outdoor, even texture, no music
- `ui_open` (0.5 s), prompt: Short soft interface panel opening swoosh, airy rising whoosh ending in a gentle pop, clean, no music
- `ui_close` (0.4 s), prompt: Short soft interface panel closing swoosh, airy falling whoosh, clean, no music
- `banner_pop` (0.5 s), prompt: Short bright interface notification pop, quick soft whoosh and a light chime tick, clean, no music
- `roll_asphalt_loop` (5.7 s, loop), prompt: Close-mic road bicycle tyres rolling fast on smooth asphalt, steady low tyre hum, no wind, even texture, no music
- `roll_red_loop` (2.85 s, loop; the take's first 3.15 s), prompt: Close-mic road bicycle tyres rolling fast on coarse chip-seal asphalt, gritty textured tyre roar, no wind, even texture, no music
- `roll_setts_loop` (5.7 s, loop), prompt: Road bicycle rolling over granite cobblestones, rapid rhythmic rumble and frame rattle, steady pace, no music
- `roll_gravel_loop` (5.7 s, loop), prompt: Bicycle tyres rolling on a fine gravel path, steady crunching, even pace, no music
- `bike_creak` (1 s; second take, the first was mostly noise), prompt: Single loud creak of a bicycle frame and saddle under load, dry squeak, close-mic, isolated, no music
- Re-mastered from the 2026-12-03 files (gain only, they were 24-27 dB under the rest): `traffic_far_loop`, `crowd_murmur_loop`; and to WAV: `church_bells_far`, `notify`.
- Not used: two takes of a "tab switch tick" came back near silent (-50 dBFS peak); tabs play `ui_toggle`.

ElevenLabs terms (checked 2026-12-07; Terms of Service and the Sound Effects terms, both "last updated 09 October 2026"): the user keeps the rights in the output (ToS 4(c)(ii)); commercial use only on a paid plan (ToS 1(c)), which the owner's account must be for any commercial release (the connector cannot read the plan tier); the Sound Effects terms (Exhibit 4, section 2) allow use, reproduction and distribution in games and applications when combined with other material, and forbid selling, licensing or distributing the output on its own, as isolated audio files or samples, or in any sound, sample or effects library; no attribution is required (credited anyway). So these files ship inside the game, are not covered by the project's code licence, and must not be offered as a standalone sound pack; whether keeping them as loose files in a public source repository counts as "isolated audio files" is a question for the owner (see the audio track report).
