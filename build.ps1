# Builds build/OpenBike-<Version>.msi. Usage: ./build.ps1 [-World] [-NoLaneCheck] [-Version x.y.z]  (-World rebuilds the regents_park and london_p1
# world data first; -NoLaneCheck skips the lane-clear gate, for quick local builds only)
param([switch]$World, [switch]$NoLaneCheck, [string]$Version = '0.10.0')
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$godot = if ($env:GODOT) { $env:GODOT } else { Join-Path $PSScriptRoot 'tools/godot/Godot_v4.7.2-stable_mono_win64/Godot_v4.7.2-stable_mono_win64_console.exe' }
function Run($exe, [string[]]$a) { & $exe @a; if ($LASTEXITCODE -ne 0) { throw "$exe failed ($LASTEXITCODE)" } }

if ($World) { # the worldbuild venv (tools/worldbuild/README.md); london_p1 needs its OSM + LiDAR cache in tools/worldbuild/data
  Push-Location tools/worldbuild
  try {
    foreach ($a in 'regents_park', 'london_p1') { Run '.venv/Scripts/python' @('-m', 'worldbuild.build_area', $a, '--out', "../../game/world_data/$a") }
    Run '.venv/Scripts/python' @('-m', 'worldbuild.overview', 'london_p1', '--out', '../../game/world_data/london_p1') # the route picker's map
  } finally { Pop-Location }
}
# game/world_data and game/assets/music are gitignored: a checkout without them would export a game that silently falls back to the
# single loop (no London) with no world life, or a route map with no London around the routes, so a missing file stops the build.
# (The game itself still runs without overview.json, showing the roads alone; the release must not.)
$missing = @('regents_park/world.json', 'regents_park/footpaths.json', 'regents_park/lanes.json', 'regents_park/poi.json',
  'london_p1/graph.json', 'london_p1/routes.json', 'london_p1/chunks/index.json', 'london_p1/overview.json') | Where-Object { -not (Test-Path "game/world_data/$_") }
if ($missing) { throw "world data missing: $($missing -join ', ') under game/world_data; run ./build.ps1 -World (or copy the built data in)" }
if (-not (Get-ChildItem game/assets/music -File -Include *.mp3, *.ogg -Recurse -ErrorAction SilentlyContinue)) { Write-Warning 'game/assets/music has no tracks: this build has no music' }
Run dotnet @('test')
if (-not $NoLaneCheck) { # the owner's lane rule (game/scripts/LaneCheck.cs): nothing static in any route's lane, or no release
  $lane = Join-Path ([IO.Path]::GetTempPath()) "openbike-lane-check-$PID"
  New-Item -ItemType Directory $lane -Force | Out-Null; Set-Content "$lane/settings.json" '{}'
  Run $godot @('--headless', '--path', 'game', '--import') # current imports: the check loads the models as the game will
  # a window, not --headless: the dummy renderer keeps no mesh or MultiMesh data to test
  & $godot --path game --disable-vsync --audio-driver Dummy -- --settings-path "$lane/settings.json" --rides-dir "$lane/rides" --workouts-dir "$lane/workouts" --lane-check "$lane/lane-check.json"
  if ($LASTEXITCODE -ne 0) { throw "Lane check failed ($LASTEXITCODE): see $lane/lane-check.json for what stands in a route's lane, and the log above" }
  Write-Host "Lane check: every route's lane is clear"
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
Run wix @('build', 'installer/OpenBike.wxs', '-arch', 'x64', '-d', "Version=$Version", '-acceptEula', 'wix7', '-o', "build/OpenBike-$Version.msi")
Get-Item build/OpenBike-$Version.msi | Format-Table Name, Length
