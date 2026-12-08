# Builds build/OpenBike-<Version>.msi. Usage: ./build.ps1 [-World] [-NoLaneCheck] [-PackSfx] [-Version x.y.z]  (-World rebuilds the regents_park and
# london_p1 world data first; -NoLaneCheck skips the lane-clear gate, for quick local builds only; -PackSfx only rewrites content/sfx.7z)
param([switch]$World, [switch]$NoLaneCheck, [switch]$PackSfx, [string]$Version = '0.17.0')
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$godot = if ($env:GODOT) { $env:GODOT } else { Join-Path $PSScriptRoot 'tools/godot/Godot_v4.7.2-stable_mono_win64/Godot_v4.7.2-stable_mono_win64_console.exe' }
function Run($exe, [string[]]$a) { & $exe @a; if ($LASTEXITCODE -ne 0) { throw "$exe failed ($LASTEXITCODE)" } }

# The ElevenLabs sound effects (game/assets/SOURCES.md): their terms forbid making them available as isolated audio files, so git keeps
# them only inside content/sfx.7z (AES-256, names hidden). The key stays off the repo: $env:OPENBIKE_SFX_KEY names its file, else
# ~/.openbike/sfx.key. Without it a checkout builds a game with no sound effects (they are silent when missing), as with the music.
$sevenZip = if ($env:SEVENZIP) { $env:SEVENZIP } elseif (Get-Command 7z -ErrorAction SilentlyContinue) { '7z' } else { 'C:/Program Files/7-Zip/7z.exe' }
$sfxKeyFile = if ($env:OPENBIKE_SFX_KEY) { $env:OPENBIKE_SFX_KEY } else { Join-Path $HOME '.openbike/sfx.key' }
$sfxKey = if (Test-Path $sfxKeyFile) { (Get-Content $sfxKeyFile -Raw).Trim() }
if ($PackSfx) { # after new takes or masters (tools/sfx/README.md): rewrite the archive from the local files, then commit content/sfx.7z
  if (-not $sfxKey) { throw "no sound key at $sfxKeyFile" }
  $list = Join-Path ([IO.Path]::GetTempPath()) "openbike-sfx-$PID.txt"
  @(Get-ChildItem game/assets/sfx -File -Include *.wav, *.mp3, *.ogg -Recurse) + @(Get-ChildItem content/sfx-raw -File -Recurse) |
    ForEach-Object { [IO.Path]::GetRelativePath($PSScriptRoot, $_.FullName) } | Set-Content $list   # relative paths, stored as listed
  Remove-Item content/sfx.7z -ErrorAction SilentlyContinue
  try { Run $sevenZip @('a', '-t7z', '-mhe=on', '-mx=9', '-bso0', '-bsp0', "-p$sfxKey", 'content/sfx.7z', "@$list") } finally { Remove-Item $list }
  return
}
if ($sfxKey -and (Test-Path content/sfx.7z)) { Run $sevenZip @('x', '-aos', '-bso0', '-bsp0', "-p$sfxKey", 'content/sfx.7z', "-o$PSScriptRoot") } # fills in missing files, never overwrites

if ($World) { # the worldbuild venv (tools/worldbuild/README.md); london_p1 needs its OSM + LiDAR cache in tools/worldbuild/data
  Push-Location tools/worldbuild
  try {
    foreach ($a in 'regents_park', 'london_p1') { Run '.venv/Scripts/python' @('-m', 'worldbuild.build_area', $a, '--out', "../../game/world_data/$a") }
    foreach ($a in 'regents_park', 'london_p1') { Run '.venv/Scripts/python' @('-m', 'worldbuild.vegetation', $a, '--out', "../../game/world_data/$a") } # tree species, hedges, beds
    Run '.venv/Scripts/python' @('-m', 'worldbuild.overview', 'london_p1', '--out', '../../game/world_data/london_p1') # the route picker's map
    Run '.venv/Scripts/python' @('-m', 'worldbuild.markings', 'london_p1', '--out', '../../game/world_data/london_p1') # road markings and kerbs
    Run '.venv/Scripts/python' @('-m', 'worldbuild.street_furniture', 'london_p1', '--out', '../../game/world_data/london_p1') # post boxes, bus stops, signs
    Run '.venv/Scripts/python' @('-m', 'worldbuild.parkkit', 'london_p1', '--out', '../../game/world_data/london_p1') # park and street kit (D P2)
    Run '.venv/Scripts/python' @('-m', 'worldbuild.facades', 'london_p1', '--out', '../../game/world_data/london_p1') # facade styles (F2)
  } finally { Pop-Location }
}
# game/world_data and game/assets/music are gitignored: a checkout without them would export a game that silently falls back to the
# single loop (no London) with no world life, or a route map with no London around the routes, so a missing file stops the build.
# (The game itself still runs without overview.json, showing the roads alone, without markings.json, with the 0.11 shader lines and
# kerbs, without vegetation.json, with no OSM hedges, beds or garden squares and species by place alone, without street_furniture.json,
# with no post boxes, bus stops, cycle docks or signs, or without park_kit.json, with no kiosks, bandstands, fountains or telephone kiosks;
# the release must not.)
$missing = @('regents_park/world.json', 'regents_park/footpaths.json', 'regents_park/lanes.json', 'regents_park/poi.json', 'regents_park/vegetation.json',
  'london_p1/graph.json', 'london_p1/routes.json', 'london_p1/chunks/index.json', 'london_p1/overview.json', 'london_p1/markings.json', 'london_p1/vegetation.json',
  'london_p1/street_furniture.json', 'london_p1/park_kit.json', 'london_p1/facades.json') | Where-Object { -not (Test-Path "game/world_data/$_") }
if ($missing) { throw "world data missing: $($missing -join ', ') under game/world_data; run ./build.ps1 -World (or copy the built data in)" }
if (-not (Get-ChildItem game/assets/music -File -Include *.mp3, *.ogg -Recurse -ErrorAction SilentlyContinue)) { Write-Warning 'game/assets/music has no tracks: this build has no music' }
if (-not (Get-ChildItem game/assets/sfx -File -Include *.wav, *.mp3, *.ogg -Recurse -ErrorAction SilentlyContinue)) { Write-Warning "game/assets/sfx has no sounds (no key at $sfxKeyFile): this build has no sound effects" }
Run dotnet @('test')
# The lane check runs the game from the project, which loads game/.godot/mono's Debug assembly: `dotnet test` doesn't rebuild it, so build
# the solution first or the check runs yesterday's game (which ignores --lane-check and sits in the menu until the watchdog fires).
if (-not $NoLaneCheck) { Run dotnet @('build', 'OpenBike.sln') }
if (-not $NoLaneCheck) { # the owner's lane rule (game/scripts/LaneCheck.cs): nothing static in any rideable lane, or no release
  $lane = Join-Path ([IO.Path]::GetTempPath()) "openbike-lane-check-$PID"
  New-Item -ItemType Directory $lane -Force | Out-Null; Set-Content "$lane/settings.json" '{}'
  # current imports: the check loads the models as the game will; watched like the lane check (10 minutes at most)
  $i = Start-Process $godot -ArgumentList @('--headless', '--path', 'game', '--import') -NoNewWindow -PassThru
  $null = $i.Handle
  if (-not $i.WaitForExit(600000)) { Stop-Process $i -Force; throw 'Godot --import timed out (10 min) and was stopped' }
  if ($i.ExitCode -ne 0) { throw "Godot --import failed ($($i.ExitCode))" }
  # A window, not --headless: the dummy renderer keeps no mesh or MultiMesh data to test. Watched like the export: 10 minutes at most.
  # (Start-Process joins its arguments into one line: the paths, which may hold spaces, are quoted)
  $c = Start-Process $godot -ArgumentList @('--path', 'game', '--disable-vsync', '--audio-driver', 'Dummy', '--', '--settings-path', "`"$lane/settings.json`"",
    '--rides-dir', "`"$lane/rides`"", '--workouts-dir', "`"$lane/workouts`"", '--lane-check', "`"$lane/lane-check.json`"") `
    -NoNewWindow -PassThru -RedirectStandardOutput "$lane/lane-check.log" -RedirectStandardError "$lane/lane-check.err"
  $null = $c.Handle # keeps the exit code readable once it has exited
  if (-not $c.WaitForExit(600000)) { Stop-Process $c -Force; throw "Lane check timed out (10 min) and was stopped: see $lane/lane-check.log" }
  Get-Content "$lane/lane-check.log" | Where-Object { $_ -match '^\[lane-check\]' } | ForEach-Object { Write-Host $_ }
  switch ($c.ExitCode) {
    0 { Write-Host 'Lane check: every rideable lane is clear' }
    1 { throw "Lane check FAILED: something static stands in a lane; $lane/lane-check.json lists each (path, metres, node, mesh, e, n, h)" }
    default { throw "Lane check could not run or did not finish (exit $($c.ExitCode): no display, a crash, a chunk that would not build, or its canary): see $lane/lane-check.log and lane-check.err" }
  }
}
Remove-Item build -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory build/win -Force | Out-Null
# Godot 4.7.2's console exe often hangs after the export finishes: wait for the completion line, then kill; fail on timeout/error.
$log = Join-Path $PSScriptRoot 'build/godot-export.log'
$g = Start-Process $godot -ArgumentList '--headless','--path','game','--export-release','"Windows Desktop"','../build/win/OpenBike.exe' -NoNewWindow -PassThru -RedirectStandardOutput $log
$sw = [Diagnostics.Stopwatch]::StartNew(); $done = $false
while (-not $g.HasExited -and $sw.Elapsed.TotalMinutes -lt 10) {
  Start-Sleep 2
  if (Select-String -Path $log -Pattern 'DONE.*savepack' -Quiet) { $done = $true; Start-Sleep 5; break }
}
if (-not $g.HasExited) { Stop-Process $g -Force; if ($done) { Write-Host 'Godot hung after export; killed' } else { throw 'Godot export timed out (10 min)' } }
elseif (-not $done -and $g.ExitCode -ne 0) { throw "Godot export failed ($($g.ExitCode))" }
foreach ($f in 'build/win/OpenBike.exe', 'build/win/OpenBike.pck', 'build/win/data_OpenBike_windows_x86_64/OpenBike.dll', 'build/win/data_OpenBike_windows_x86_64/System.Security.Cryptography.ProtectedData.dll') { if (-not (Test-Path $f)) { throw "Godot export incomplete: $f missing" } }
Copy-Item LICENSE, LICENSE-ASSETS build/win # the installer ships the code (MIT) and asset (CC BY-SA 4.0) licences
Run wix @('build', 'installer/OpenBike.wxs', '-arch', 'x64', '-d', "Version=$Version", '-acceptEula', 'wix7', '-o', "build/OpenBike-$Version.msi")
Get-Item build/OpenBike-$Version.msi | Format-Table Name, Length
