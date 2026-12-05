# Web arayuzunu derler ve depodaki web_dist/ klasorune kopyalar. Sunucu yeni arayuzu git pull ile alir (Flutter gerekmez).
# Kullanim (app klasorunde): ./tool/build_web.ps1   -> sonra web_dist degisikligini commit edin.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot)
flutter build web --release
if ($LASTEXITCODE -ne 0) { throw "Web derlemesi basarisiz" }
$target = Join-Path (Split-Path (Get-Location)) "web_dist"
if (Test-Path $target) { Remove-Item -Recurse -Force $target }
Copy-Item -Recurse build\web $target
Write-Output $target
