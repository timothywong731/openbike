# Builds build/OpenBike-<Version>.msi. Usage: ./build.ps1 [-World] [-NoLaneCheck] [-Version x.y.z]  (-World rebuilds the regents_park and
# london_p1 world data first; -NoLaneCheck skips the lane-clear gate, for quick local builds only)
param([switch]$World, [switch]$NoLaneCheck, [string]$Version = '1.8.7',
      [switch]$SignUpdate, [switch]$Sign, [string]$SigningThumbprint = $env:OPENBIKE_SIGNING_THUMBPRINT)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$godot = if ($env:GODOT) { $env:GODOT } else { Join-Path $PSScriptRoot 'tools/godot/Godot_v4.7.2-stable_mono_win64/Godot_v4.7.2-stable_mono_win64_console.exe' }
function Run($exe, [string[]]$a) { & $exe @a; if ($LASTEXITCODE -ne 0) { throw "$exe failed ($LASTEXITCODE)" } }

if ($Version -notmatch '^\d+\.\d+\.\d+$') { throw 'Expected a three-part version.' }
if ($Sign -or $SigningThumbprint) {
  if ($SigningThumbprint -notmatch '^[a-fA-F0-9]{40}$') { throw 'Signed builds require the SHA-1 thumbprint of a trusted code signing certificate.' }
  $cert = Get-ChildItem Cert:\CurrentUser\My -CodeSigningCert | Where-Object Thumbprint -eq $SigningThumbprint
  if (!$cert -or !$cert.HasPrivateKey -or $cert.NotAfter -lt (Get-Date) -or !$cert.Verify()) {
    throw 'A valid, trusted code signing certificate with its private key is required in CurrentUser\My.'
  }
  $tool = (Get-Command signtool.exe -ErrorAction SilentlyContinue).Source
  if (!$tool) {
    $tool = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\*\x64\signtool.exe" |
      Sort-Object FullName -Descending | Select-Object -First 1 -ExpandProperty FullName
  }
  if (!$tool) { throw 'Install SignTool from the Windows SDK.' }
} else { Write-Warning 'Unsigned local build. Use -Sign and set OPENBIKE_SIGNING_THUMBPRINT for distribution.' }

function Set-OpenBikeSignature([string]$Path) {
  if (!$SigningThumbprint) { return }
  Run $tool @('sign', '/sha1', $SigningThumbprint, '/fd', 'SHA256', '/tr', 'http://timestamp.digicert.com', '/td', 'SHA256', '/d', 'OpenBike', $Path)
  Run $tool @('verify', '/pa', '/tw', $Path)
  $auth = Get-AuthenticodeSignature -LiteralPath $Path
  if ($auth.Status -ne 'Valid' -or !$auth.TimeStamperCertificate -or $auth.SignerCertificate.Thumbprint -ne $SigningThumbprint) {
    throw "Signature or timestamp verification failed for $Path"
  }
}

$previousVersion = $env:OpenBikeVersion
try {
$env:OpenBikeVersion = $Version

if ($World) { # the worldbuild venv (tools/worldbuild/README.md); london_p1 needs its OSM + LiDAR cache in tools/worldbuild/data
  Push-Location tools/worldbuild
  try {
    foreach ($a in 'regents_park', 'london_p1') { Run '.venv/Scripts/python' @('-m', 'worldbuild.build_area', $a, '--out', "../../game/world_data/$a") }
    foreach ($a in 'regents_park', 'london_p1') { Run '.venv/Scripts/python' @('-m', 'worldbuild.vegetation', $a, '--out', "../../game/world_data/$a") } # tree species, hedges, beds
    Run '.venv/Scripts/python' @('-m', 'worldbuild.overview', 'london_p1', '--out', '../../game/world_data/london_p1') # the route picker's map
    Run '.venv/Scripts/python' @('-m', 'worldbuild.markings', 'london_p1', '--out', '../../game/world_data/london_p1') # road markings and kerbs
    Run '.venv/Scripts/python' @('-m', 'worldbuild.street_furniture', 'london_p1', '--out', '../../game/world_data/london_p1') # post boxes, bus stops, signs
    Run '.venv/Scripts/python' @('-m', 'worldbuild.boundaries', 'london_p1', '--out', '../../game/world_data/london_p1') # typed fences, walls, front gardens (1.4)
    Run '.venv/Scripts/python' @('-m', 'worldbuild.parkkit', 'london_p1', '--out', '../../game/world_data/london_p1') # park and street kit (D P2)
    Run '.venv/Scripts/python' @('-m', 'worldbuild.facades', 'london_p1', '--out', '../../game/world_data/london_p1') # facade styles (F2)
    Run '.venv/Scripts/python' @('-m', 'worldbuild.levels', 'london_p1', '--out', '../../game/world_data/london_p1') # raised decks, stairs, sunken squares (W4), flyovers
    Run '.venv/Scripts/python' @('-m', 'worldbuild.car_parks', 'london_p1', '--out', '../../game/world_data/london_p1') # surface car parks (1.4)
    Run '.venv/Scripts/python' @('-m', 'worldbuild.road_structures', 'london_p1', '--out', '../../game/world_data/london_p1') # decks, bridges over, walls, barriers (1.4)
    Run '.venv/Scripts/python' @('-m', 'worldbuild.railways', 'london_p1', '--out', '../../game/world_data/london_p1') # railways, platforms, the track bed (1.4; after road_structures: its spans carry the rails)
    Run '.venv/Scripts/python' @('-m', 'worldbuild.london_finish', '../../game/world_data/london_p1')
    Run '.venv/Scripts/python' @('-m', 'worldbuild.cromwell', '../../game/world_data/london_p1')
  } finally { Pop-Location }
}
# game/world_data is gitignored: a checkout without it would export a game that silently falls back to the
# single loop (no London) with no world life, or a route map with no London around the routes, so a missing file stops the build.
# (The game itself still runs without overview.json, showing the roads alone, without markings.json, with the 0.11 shader lines and
# kerbs, without vegetation.json, with no OSM hedges, beds or garden squares and species by place alone, without street_furniture.json,
# with no post boxes, bus stops, cycle docks or signs, without park_kit.json, with no kiosks, bandstands, fountains or telephone kiosks, or
# without levels.json, with no raised decks, stairs or sunken-square walls and balustrades (the chunks' lowered ground stays) and the
# flyovers on the ground, or without car_parks.json, with no car parks' asphalt, bays, islands or parked cars, or without
# road_structures.json, with its ridden bridges floating and no barriers, or without boundaries.json, with no typed fences, walls or
# front gardens, or without railways.json, with no track, platforms or viaducts; the release must not.)
$missing = @('regents_park/world.json', 'regents_park/footpaths.json', 'regents_park/lanes.json', 'regents_park/poi.json', 'regents_park/vegetation.json',
  'london_p1/graph.json', 'london_p1/routes.json', 'london_p1/chunks/index.json', 'london_p1/overview.json', 'london_p1/markings.json', 'london_p1/vegetation.json',
  'london_p1/street_furniture.json', 'london_p1/park_kit.json', 'london_p1/facades.json', 'london_p1/levels.json',
  'london_p1/car_parks.json', 'london_p1/road_structures.json', 'london_p1/boundaries.json', 'london_p1/railways.json') | Where-Object { -not (Test-Path "game/world_data/$_") }
if ($missing) { throw "world data missing: $($missing -join ', ') under game/world_data; run ./build.ps1 -World (or copy the built data in)" }
if (-not (Select-String -Path game/world_data/london_p1/graph.json -SimpleMatch '"cromwell-west"' -Quiet)) {
  throw 'London world predates the Hammersmith to South Kensington link. Run worldbuild.cromwell as documented in tools/worldbuild/README.md or rebuild with -World.'
}
# The music and sound effects are in the repository (README, Licence): missing ones mean a broken checkout, not an optional extra.
if (-not (Get-ChildItem game/assets/music -File -Include *.mp3, *.ogg -Recurse -ErrorAction SilentlyContinue)) { throw 'game/assets/music has no tracks' }
if (-not (Get-ChildItem game/assets/sfx -File -Include *.wav, *.mp3, *.ogg -Recurse -ErrorAction SilentlyContinue)) { throw 'game/assets/sfx has no sounds' }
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
$assembly = [Reflection.AssemblyName]::GetAssemblyName((Resolve-Path 'build/win/data_OpenBike_windows_x86_64/OpenBike.dll').Path)
if ($assembly.Version.ToString(3) -ne $Version) { throw "Exported game version differs from MSI version $Version" }
Set-OpenBikeSignature 'build/win/OpenBike.exe'
Copy-Item LICENSE, LICENSE-ASSETS build/win # the installer ships the code (MIT) and asset (CC BY-SA 4.0) licences
Run wix @('build', 'installer/OpenBike.wxs', '-arch', 'x64', '-d', "Version=$Version", '-acceptEula', 'wix7', '-o', "build/OpenBike-$Version.msi")
Set-OpenBikeSignature "build/OpenBike-$Version.msi"
if ($SignUpdate) { & "$PSScriptRoot/installer/SignUpdate.ps1" -Version $Version }
Get-Item build/OpenBike-$Version.msi | Format-Table Name, Length
} finally { $env:OpenBikeVersion = $previousVersion }
