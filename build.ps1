# Builds build/OpenBike-0.1.0.msi. Usage: ./build.ps1 [-World]  (-World rebuilds regents_park world data first)
param([switch]$World)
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
# ponytail: Godot 4.7.2 console often hangs after "savepack DONE"; wait up to 2 min, then kill and require the pck.
$g = Start-Process $godot -ArgumentList '--headless','--path','game','--export-release','"Windows Desktop"','../build/win/OpenBike.exe' -NoNewWindow -PassThru
if (-not $g.WaitForExit(120000)) { Stop-Process $g -Force; Write-Host 'Godot hung after export; killed' }
if (-not (Test-Path build/win/OpenBike.pck) -or -not (Test-Path build/win/data_OpenBike_windows_x86_64/OpenBike.dll)) { throw 'Godot export failed' }
Run wix @('build', 'installer/OpenBike.wxs', '-arch', 'x64', '-acceptEula', 'wix7', '-o', 'build/OpenBike-0.1.0.msi')
Get-Item build/OpenBike-0.1.0.msi | Format-Table Name, Length
