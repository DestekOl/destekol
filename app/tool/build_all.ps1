# Web, Windows ve Android surumlerini derler. Kullanim: ./tool/build_all.ps1 [-ApiUrl https://...]
# Visual Studio 2026'yi Flutter 3.35 henuz tanimadigi icin Windows surumu CMake ile dogrudan derlenir.
param([string]$ApiUrl = "")
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot)
$define = if ($ApiUrl) { @("--dart-define=API_URL=$ApiUrl") } else { @() }

flutter build web --release @define
flutter build apk --release @define

$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vs = & $vswhere -latest -requires Microsoft.VisualStudio.Component.VC.CMake.Project -property installationPath
$major = (& $vswhere -latest -requires Microsoft.VisualStudio.Component.VC.CMake.Project -property installationVersion).Split(".")[0]
if ([int]$major -le 17) {
    flutter build windows --release @define
} else {
    # Bu komut yalniz ara dosyalari (generated_config.cmake) uretir; CMake adiminda durmasi beklenir.
    flutter build windows --release @define | Out-Null
    $cmake = "$vs\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe"
    Remove-Item -Recurse -Force build\windows -ErrorAction SilentlyContinue
    & $cmake -S windows -B build\windows\x64 -G "Visual Studio $major 2026" -A x64 -DFLUTTER_TARGET_PLATFORM=windows-x64
    & $cmake --build build\windows\x64 --config Release --target INSTALL
}
if ($LASTEXITCODE -ne 0) { throw "Windows derlemesi basarisiz" }
Write-Output "build\web", "build\app\outputs\flutter-apk\app-release.apk", "build\windows\x64\runner\Release\destekol.exe"
