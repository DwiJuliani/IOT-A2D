# Skrip Build Semua Proyek ESP32 PlatformIO (Week 1 - Week 6)
param(
    [string]$Only = ""
)

$ErrorActionPreference = "Stop"

$pioCmd = Get-Command pio -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source
if (-not $pioCmd) {
    $candidate = Join-Path $env:USERPROFILE ".platformio\penv\Scripts\pio.exe"
    if (Test-Path $candidate) {
        $pioCmd = $candidate
    } else {
        Write-Error "PlatformIO CLI (pio.exe) tidak ditemukan. Pastikan ekstensi PlatformIO IDE terpasang di VS Code."
        exit 1
    }
}

Write-Host "[PIO] Menggunakan: $pioCmd" -ForegroundColor Cyan
& $pioCmd --version

$projects = @(
    @{ Name = "week-1"; Path = "week-1" },
    @{ Name = "week-2"; Path = "week-2" },
    @{ Name = "week-3"; Path = "week-3" },
    @{ Name = "week-4"; Path = "week 4\esp32_sender_wokwi" },
    @{ Name = "week-5"; Path = "week 5\esp32_http_ws_client" },
    @{ Name = "week-6"; Path = "week 6\esp32_mqtt_irrigation" }
)

if ($Only) {
    $projects = $projects | Where-Object { $_.Name -eq $Only -or $_.Path -eq $Only }
}

foreach ($proj in $projects) {
    $fullPath = Join-Path $PSScriptRoot $proj.Path
    Write-Host "`n=== Building $($proj.Name) ($($proj.Path)) ===" -ForegroundColor Yellow
    & $pioCmd run -d $fullPath
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Build gagal pada $($proj.Name)!"
        exit $LASTEXITCODE
    }
}

Write-Host "`n[SUKSES] Semua proyek PlatformIO selesai dikompilasi!" -ForegroundColor Green
