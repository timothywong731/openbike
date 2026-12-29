# The private key stays in the release operator's Windows CNG user key store.
param([Parameter(Mandatory)][string]$Version)
$ErrorActionPreference = 'Stop'
if ($Version -notmatch '^\d+\.\d+\.\d+$') { throw 'Expected a three-part version.' }
$msi = Get-Item -LiteralPath "$PSScriptRoot/../build/OpenBike-$Version.msi"
$key = [Security.Cryptography.CngKey]::Open('OpenBike.Release.1')
$rsa = [Security.Cryptography.RSACng]::new($key)
try {
  if ([Convert]::ToBase64String($rsa.ExportParameters($false).Modulus) -cne (Get-Content "$PSScriptRoot/update-key.txt" -Raw).Trim()) {
    throw 'This signing key does not match the OpenBike updater.'
  }
  $sha = (Get-FileHash -LiteralPath $msi.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
  $bytes = [Text.Encoding]::ASCII.GetBytes("OpenBike $Version $($msi.Length) $sha")
  $signature = $rsa.SignData($bytes, [Security.Cryptography.HashAlgorithmName]::SHA256, [Security.Cryptography.RSASignaturePadding]::Pkcs1)
  [ordered]@{ Version=$Version; Size=$msi.Length; Sha256=$sha; Signature=[Convert]::ToBase64String($signature) } |
    ConvertTo-Json | Set-Content "$($msi.DirectoryName)/OpenBike-update.json" -Encoding Ascii
} finally {
  $rsa.Dispose()
  $key.Dispose()
}
