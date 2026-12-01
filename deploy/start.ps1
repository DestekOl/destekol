# Destekol'u bu bilgisayardan yayinlar: API + web (127.0.0.1) ve Cloudflare Tunnel. Durdurmak icin Ctrl+C.
# Kullanim: ./deploy/start.ps1          kendi alan adiniz (production.env icinde TUNNEL_TOKEN)
#           ./deploy/start.ps1 -Quick   gecici trycloudflare.com adresi, hesap gerekmez
param([switch]$Quick, [int]$Port = 8090)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot
$envFile = Join-Path $PSScriptRoot "production.env"
$live = Join-Path $root "data\live"
$logs = Join-Path $live "logs"
New-Item -ItemType Directory -Force $logs | Out-Null
Set-Location $root

if (-not (Test-Path $envFile)) {
    $lines = Get-Content (Join-Path $PSScriptRoot "production.env.example") | ForEach-Object {
        if ($_ -cmatch "^(SECRET_KEY|IDENTITY_PEPPER)=$") {
            $_ + (& python -c "import secrets; print(secrets.token_urlsafe(48))")
        } else { $_ }
    }
    [IO.File]::WriteAllLines($envFile, $lines)
    Write-Host "deploy\production.env olusturuldu. SMTP (ve alan adi icin TUNNEL_TOKEN) alanlarini doldurup yeniden calistirin."
    exit 1
}

$config = @{}
foreach ($line in Get-Content $envFile) {
    if ($line -cmatch "^\s*([A-Z_]+)=(.*)$") { $config[$Matches[1]] = $Matches[2].Trim() }
}
if ($config["APP_ENV"] -eq "local") { throw "APP_ENV=local ile yayin yapilamaz: dogrulama kodlari herkese gorunur." }
foreach ($name in "SECRET_KEY", "IDENTITY_PEPPER", "SMTP_HOST", "SMTP_FROM") {
    if (-not $config[$name]) { throw "deploy\production.env icinde $name bos." }
}
if (-not $Quick -and -not $config["TUNNEL_TOKEN"]) { throw "TUNNEL_TOKEN bos. Gecici adres icin -Quick kullanin." }
$cloudflared = (Get-Command cloudflared -ErrorAction SilentlyContinue).Source
if (-not $cloudflared) { throw "cloudflared kurulu degil: winget install Cloudflare.cloudflared" }
if (Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue) { throw "$Port portu kullanimda." }

$config["DATABASE_PATH"] = Join-Path $live "destekol.db"
$config["UPLOAD_DIR"] = Join-Path $live "uploads"
$token = $config["TUNNEL_TOKEN"]
$config.Remove("TUNNEL_TOKEN")
foreach ($key in $config.Keys) { Set-Item "env:$key" $config[$key] }

function Start-Part([string]$file, [string[]]$list, [string]$log) {
    Start-Process $file $list -WindowStyle Hidden -PassThru -RedirectStandardOutput "$logs\$log.out.log" -RedirectStandardError "$logs\$log.log"
}
function Start-Api {
    # Istemci adresi cloudflared'in ekledigi basliktan okunur; baslik yalniz bu bilgisayardan gelirse kabul edilir.
    Start-Part "python" @("-m", "uvicorn", "api.main:create_app", "--factory", "--host", "127.0.0.1", "--port", "$Port",
        "--proxy-headers", "--forwarded-allow-ips", "127.0.0.1") "api"
}
function Start-Tunnel {
    if ($Quick) { return Start-Part $cloudflared @("tunnel", "--no-autoupdate", "--url", "http://127.0.0.1:$Port") "tunnel" }
    # Anahtar komut satirinda gorunmesin diye ortam degiskeniyle verilir.
    $env:TUNNEL_TOKEN = $token
    try { Start-Part $cloudflared @("tunnel", "--no-autoupdate", "run") "tunnel" } finally { $env:TUNNEL_TOKEN = $null }
}

# Ekran kapansa da bilgisayar uykuya gecmesin (yalniz bu betik calisirken).
$power = Add-Type -Name Power -Namespace Destekol -PassThru -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint flags);'
[void]$power::SetThreadExecutionState([Convert]::ToUInt32("80000001", 16))
$api = $null; $tunnel = $null; $nextBackup = Get-Date
try {
    $shown = $false
    while ($true) {
        if (-not $api -or $api.HasExited) { $api = Start-Api; Write-Host "$(Get-Date -Format s) API basladi (http://127.0.0.1:$Port)" }
        if (-not $tunnel -or $tunnel.HasExited) { $tunnel = Start-Tunnel; $shown = $false; Write-Host "$(Get-Date -Format s) Tunel basladi" }
        if ($Quick -and -not $shown) {
            $found = Select-String -Path "$logs\tunnel.log" -Pattern "https://[a-z0-9-]+\.trycloudflare\.com" -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($found) { Write-Host "Adres: $($found.Matches[0].Value)"; $shown = $true }
        }
        # Ilk yedek sunucu acildiktan sonra, ardindan gunde bir.
        if ((Get-Date) -ge $nextBackup -and (Test-Path $config["DATABASE_PATH"])) {
            & python -m tools.backup (Join-Path $live "backups") | ForEach-Object { Write-Host "Yedek: $_" }
            $nextBackup = (Get-Date).AddDays(1)
        }
        Start-Sleep -Seconds 5
    }
} finally {
    # /T: Microsoft Store python'u asil sureci alt surec olarak acar, o da kapanmali.
    foreach ($part in $tunnel, $api) { if ($part -and -not $part.HasExited) { & taskkill /T /F /PID $part.Id | Out-Null } }
    [void]$power::SetThreadExecutionState([Convert]::ToUInt32("80000000", 16))
}
