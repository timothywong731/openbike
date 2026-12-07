# Licence gate for what ships. Every NuGet package the game restores must be under a licence on the allowlist; Core and
# Ble.Windows come in through its project references. Test and tool packages don't ship and aren't checked (README, Licence).
# Run it after a restore: ./.github/check-licences.ps1
param([string]$Project = 'game/OpenBike.csproj')
$ErrorActionPreference = 'Stop'
$allowed = 'MIT', 'Apache-2.0', 'BSD-2-Clause', 'BSD-3-Clause', 'ISC', 'Zlib', 'BSL-1.0', 'Unlicense', 'CC0-1.0', 'OFL-1.1'

$assets = Get-Content (dotnet msbuild $Project -getProperty:ProjectAssetsFile).Trim() -Raw | ConvertFrom-Json
$roots = $assets.packageFolders.PSObject.Properties.Name
$bad = 0
foreach ($lib in $assets.libraries.PSObject.Properties | Where-Object { $_.Value.type -eq 'package' }) {
  $id = $lib.Name.Split('/')[0]
  $nuspec = $roots | ForEach-Object { Join-Path $_ $lib.Value.path "$($id.ToLowerInvariant()).nuspec" } | Where-Object { Test-Path $_ } | Select-Object -First 1
  $lic = ([xml](Get-Content $nuspec -Raw)).package.metadata.license
  # Only SPDX expressions count: a licence file or URL fails, to be reviewed by hand.
  $expr = if ($lic -and $lic.type -eq 'expression') { $lic.'#text' } else { $null }
  $terms = @($expr -split '\s+(?:AND|OR|WITH)\s+|[()\s]' | Where-Object { $_ })
  # ponytail: "A AND B" needs every term allowed, anything else needs one; nested mixed AND/OR isn't parsed
  $ok = $expr -and $(if ($expr -match '\sAND\s') { -not ($terms | Where-Object { $_ -notin $allowed }) } else { [bool]($terms | Where-Object { $_ -in $allowed }) })
  '{0,-5} {1,-52} {2}' -f $(if ($ok) { 'ok' } else { 'FAIL' }), $lib.Name, ($expr ?? 'no SPDX licence expression')
  if (-not $ok) { $bad++ }
}
if ($bad) { throw "$bad shipped package(s) outside the allowlist: $($allowed -join ', ')" }
