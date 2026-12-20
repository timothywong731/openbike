# Both xUnit projects reference Core. Count a source line once even if both hit it.
param([string]$Results = 'build/coverage')
$ErrorActionPreference = 'Stop'
$lines = @{ 'OpenBike.Core' = @{}; 'OpenBike.Ble.Windows' = @{} }
foreach ($file in Get-ChildItem $Results -Recurse -Filter coverage.cobertura.xml) {
  $report = ([xml](Get-Content $file.FullName -Raw)).coverage
  foreach ($package in $report.packages.package) {
    $hits = $lines[$package.name]
    foreach ($class in $package.classes.class) {
      # Count authored source only. The SDK emits its own regular expression implementations.
      if ($class.filename -like '*.g.cs') { continue }
      $path = Join-Path $report.sources.source $class.filename
      foreach ($line in $class.lines.line) {
        $key = "$path#$($line.number)"
        $hits[$key] = $hits[$key] -or [int]$line.hits -gt 0
      }
    }
  }
}

$allCovered = $allTotal = 0
foreach ($name in 'OpenBike.Ble.Windows', 'OpenBike.Core') {
  $total = $lines[$name].Count
  if (!$total) { throw "No line coverage collected for $name" }
  $covered = $lines[$name].Values.Where({ $_ }).Count
  $allCovered += $covered
  $allTotal += $total
  '{0}: {1}/{2} lines ({3:P3})' -f $name, $covered, $total, ($covered / $total)
  # The Windows adapter talks directly to WinRT devices unavailable on hosted runners.
  if ($name -eq 'OpenBike.Core' -and $covered * 100 -lt 95 * $total) {
    throw 'OpenBike.Core unit test line coverage is below 95%'
  }
}
'Combined: {0}/{1} lines ({2:P3})' -f $allCovered, $allTotal, ($allCovered / $allTotal)
if ($allCovered * 100 -lt 95 * $allTotal) { throw 'Combined .NET unit test line coverage is below 95%' }
