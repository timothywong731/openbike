# Builds build/OpenBike-<Version>.msi. Usage: ./build.ps1 [-World] [-Version x.y.z]  (-World rebuilds regents_park world data first)
param([switch]$World, [string]$Version = '0.1.0')
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$godot = if ($env:GODOT) { $env:GODOT } else { Join-Path $PSScriptRoot 'tools/godot/Godot_v4.7.2-stable_mono_win64/Godot_v4.7.2-stable_mono_win64_console.exe' }
function Run($exe, [string[]]$a) { & $exe @a; if ($LASTEXITCODE -ne 0) { throw "$exe failed ($LASTEXITCODE)" } }

Run dotnet @('test')
if ($World) {
  Push-Location tools/worldbuild
  try { Run '.venv/Scripts/python' @('-m', 'worldbuild.build_area', 'regents_park', '--out', '../../game/world_data/regents_park') } finally { Pop-Location }
}
if (-not (Test-Path game/world_data/regents_park/world.json)) { throw 'world data missing; run ./build.ps1 -World' }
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
