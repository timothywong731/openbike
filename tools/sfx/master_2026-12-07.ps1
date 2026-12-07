# The 2026-12-07 batch, as mastered (README: "2026-12-07 batch"). $Raw holds the ElevenLabs downloads named <id>.mp3, the takes used (not in
# git: the sound-effects terms forbid handing out isolated generated files). They are kept, with the first takes, in the research folder
# D:/Repositories/openbike-research/assets/sfx-raw/2026-12-07/ (a take can't be generated again and each costs credits: keep it).
# $Orig: the four re-mastered 0.11 files, as in git (git show e0c54f4:game/assets/sfx/...), copied to orig-0.11/ there.
param([string]$Raw = 'D:/Repositories/openbike-research/assets/sfx-raw/2026-12-07', [string]$Orig = "$Raw/orig-0.11")
$ErrorActionPreference = 'Stop'
$out = Join-Path $PSScriptRoot '..\..\game\assets\sfx'
function M([string]$src, [string]$id) { python (Join-Path $PSScriptRoot 'master.py') $src (Join-Path $out "$id.wav") @args; if ($LASTEXITCODE) { throw "master $id failed" } }
foreach ($id in 'bus_brakes', 'clock_chime_far', 'bike_creak') { M "$Raw\$id.mp3" $id --crest 16 }
# pass-bys: the lead-in cut so the loudest moment lands ~1.25 s in, as car_pass's does (they play once, where the car is at 15 m)
M "$Raw\bus_pass.mp3" bus_pass --segment 1.2 5.0 --fadein 0.3 --crest 16
M "$Raw\cab_pass.mp3" cab_pass --segment 1.0 4.0 --fadein 0.3 --crest 16
M "$Raw\pigeons.mp3" pigeons --crest 18
foreach ($id in 'ui_open', 'ui_close', 'banner_pop') { M "$Raw\$id.mp3" $id }
foreach ($id in 'children_far_loop', 'plaza_crowd_loop') { M "$Raw\$id.mp3" $id --even --crest 14 --xfade 0.5 }
M "$Raw\fountain_loop.mp3" fountain_loop --even --crest 14 --xfade 0.3
# tyres: these takes dull for seconds then brighten (and the MP3's top octave comes and goes): evened per band, cut at 12 kHz
foreach ($id in 'roll_asphalt_loop', 'roll_gravel_loop') { M "$Raw\$id.mp3" $id --even-bands --lowpass 12000 --crest 12 --xfade 0.3 }
M "$Raw\roll_red_loop.mp3" roll_red_loop --segment 0 3.15 --even --crest 12 --xfade 0.3  # the take's gritty first half
M "$Raw\roll_setts_loop.mp3" roll_setts_loop --even-bands --lowpass 12000 --crest 14 --xfade 0.3
foreach ($id in 'traffic_far_loop', 'crowd_murmur_loop') { M "$Orig\$id.wav" $id --xfade 0 }  # already seamless: gain only
foreach ($id in 'church_bells_far', 'notify') { M "$Orig\$id.mp3" $id }
