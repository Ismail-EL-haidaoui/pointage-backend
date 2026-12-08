# deploy.ps1 — Push all Pi files to the Raspberry Pi.
# Run from the pi/ folder:  .\deploy.ps1
# Reads PI_USER, PI_IP, REMOTE_DIR from .env automatically.
# On a fresh Pi after reflash, run with -firstDeploy flag:
#   .\deploy.ps1 -firstDeploy

param(
    [switch]$firstDeploy
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# --- Load .env ---
$EnvFile = Join-Path $ScriptDir ".env"
if (-not (Test-Path $EnvFile)) {
    Write-Error ".env not found at $EnvFile"
    exit 1
}

$env_vars = @{}
Get-Content $EnvFile | ForEach-Object {
    $line = $_.Trim()
    if ($line -ne "" -and -not $line.StartsWith("#") -and $line -match "^([^=]+)=(.*)$") {
        $env_vars[$matches[1].Trim()] = $matches[2].Trim()
    }
}

$PI_USER = $env_vars["PI_USER"]
$PI_IP   = $env_vars["PI_IP"]
$REMOTE  = $env_vars["REMOTE_DIR"]
$TARGET  = "${PI_USER}@${PI_IP}"

if (-not $PI_USER -or -not $PI_IP -or -not $REMOTE) {
    Write-Error "Missing PI_USER, PI_IP, or REMOTE_DIR in .env"
    exit 1
}

Write-Host "======================================" -ForegroundColor Cyan
Write-Host " Deploying to ${TARGET}:${REMOTE}"    -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan

# --- Remove stale host key on fresh reflash ---
if ($firstDeploy) {
    Write-Host "`n[0/4] Removing old SSH host key (fresh Pi)..." -ForegroundColor Yellow
    ssh-keygen -R $PI_IP 2>$null
    Write-Host "  Done — you will be asked to confirm the new host key" -ForegroundColor DarkGray
}

# --- Files to deploy ---
$files = @(
    "config.py", "logger.py", "face_engine.py",
    "main.py", "mqtt_client.py", "scanner.py",
    "enroll_service.py", "lcd.py", "sensor.py",
    "requirements.txt", "setup_env.sh", "pointage.service", ".env"
)

Write-Host "`n[1/4] Creating remote directories..." -ForegroundColor Yellow
ssh -o StrictHostKeyChecking=accept-new $TARGET "mkdir -p ${REMOTE}/models ${REMOTE}/dataset"
if ($LASTEXITCODE -ne 0) {
    Write-Error "SSH failed — check PI_IP and PI_USER in .env"
    exit 1
}
Write-Host "  OK" -ForegroundColor Green

Write-Host "`n[2/4] Copying Python files..." -ForegroundColor Yellow
foreach ($f in $files) {
    $src = Join-Path $ScriptDir $f
    if (Test-Path $src) {
        scp -o StrictHostKeyChecking=accept-new "$src" "${TARGET}:${REMOTE}/$f"
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  OK   $f" -ForegroundColor Green
        } else {
            Write-Host "  FAIL $f (scp error)" -ForegroundColor Red
        }
    } else {
        Write-Host "  SKIP $f (not found locally)" -ForegroundColor DarkGray
    }
}

Write-Host "`n[3/4] Copying ONNX models..." -ForegroundColor Yellow
$modelsDir = Join-Path $ScriptDir "models"
if (Test-Path $modelsDir) {
    scp -o StrictHostKeyChecking=accept-new -r "$modelsDir" "${TARGET}:${REMOTE}/models"
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  OK   models/" -ForegroundColor Green
    } else {
        Write-Host "  FAIL models/ (scp error)" -ForegroundColor Red
    }
} else {
    Write-Host "  SKIP models/ (not found locally)" -ForegroundColor DarkGray
}

Write-Host "`n[4/4] Fixing line endings on Pi..." -ForegroundColor Yellow
ssh -o StrictHostKeyChecking=accept-new $TARGET "find ${REMOTE} -name '*.sh' -o -name '*.service' | xargs sed -i 's/\r//g'"
Write-Host "  Done" -ForegroundColor Green

if ($firstDeploy) {
    Write-Host "`nFirst deploy — run setup on the Pi next:" -ForegroundColor Cyan
    Write-Host "  ssh ${TARGET}" -ForegroundColor Cyan
    Write-Host "  bash ~/face_model/setup_env.sh" -ForegroundColor Cyan
} else {
    Write-Host "`nRestarting pointage service..." -ForegroundColor Yellow
    ssh -o StrictHostKeyChecking=accept-new $TARGET "sudo systemctl restart pointage"
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  Service restarted OK" -ForegroundColor Green
    } else {
        Write-Host "  Service not installed yet - run setup_env.sh first" -ForegroundColor Yellow
    }
}

Write-Host "`nDone!" -ForegroundColor Green
Write-Host "Watch live logs on Pi:" -ForegroundColor Cyan
Write-Host "  ssh ${TARGET}" -ForegroundColor Cyan
Write-Host "  journalctl -u pointage -f" -ForegroundColor Cyan