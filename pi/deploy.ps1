# deploy.ps1 - Push all Pi files to the Raspberry Pi.
# Run from the pi/ folder:
#   .\deploy.ps1               # normal deploy (restarts service)
#   .\deploy.ps1 -firstDeploy  # fresh Pi / after reflash (clears old host key)

param(
    [switch]$firstDeploy
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# ============================================================
# 1. Load deploy.cfg
# ============================================================
$CfgFile = Join-Path $ScriptDir "deploy.cfg"
if (-not (Test-Path $CfgFile)) {
    $example = Join-Path $ScriptDir "deploy.cfg.example"
    if (Test-Path $example) { Copy-Item $example $CfgFile }
    else {
        @"
PI_USER=ismail
PI_IP=pointage.local
REMOTE_DIR=/home/ismail/face_model
"@ | Set-Content $CfgFile
    }
    Write-Host "deploy.cfg created - fill in PI_IP then re-run." -ForegroundColor Cyan
    exit 1
}

$cfg = @{}
Get-Content $CfgFile | ForEach-Object {
    $line = $_.Trim()
    if ($line -and -not $line.StartsWith("#") -and $line -match "^([^=]+)=(.*)$") {
        $cfg[$matches[1].Trim()] = $matches[2].Trim()
    }
}

$PI_USER = $cfg["PI_USER"]
$PI_IP   = $cfg["PI_IP"]
$REMOTE  = $cfg["REMOTE_DIR"]
$TARGET  = "${PI_USER}@${PI_IP}"

if (-not $PI_USER -or -not $PI_IP -or -not $REMOTE -or $PI_IP -match "xxx") {
    Write-Error "PI_USER, PI_IP, or REMOTE_DIR is missing/placeholder in deploy.cfg"
    exit 1
}

# ============================================================
# 2. Verify pi/.env exists locally
# ============================================================
$EnvFile = Join-Path $ScriptDir ".env"
if (-not (Test-Path $EnvFile)) {
    Write-Host ""
    Write-Host "ERROR: pi/.env not found." -ForegroundColor Red
    Write-Host "Create it from pi/.env.example, fill in your values, then re-run." -ForegroundColor Yellow
    exit 1
}

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  Deploying to ${TARGET}:${REMOTE}"       -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

# ============================================================
# 3. SSH key setup (password-free auth)
# ============================================================
Write-Host ""
Write-Host "[1/5] Checking SSH key..." -ForegroundColor Yellow

$KeyFile = "$env:USERPROFILE\.ssh\id_ed25519"
if (-not (Test-Path $KeyFile)) {
    Write-Host "  No SSH key found - generating one..." -ForegroundColor DarkGray
    ssh-keygen -t ed25519 -C "pointage-deploy" -N '""' -f $KeyFile
    Write-Host "  Key generated at $KeyFile" -ForegroundColor Green
}
else {
    Write-Host "  SSH key exists at $KeyFile" -ForegroundColor Green
}

# Test if passwordless auth already works
$testResult = ssh -o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=accept-new `
    $TARGET "echo ok" 2>$null

if ($testResult -eq "ok") {
    Write-Host "  Passwordless auth already configured - OK" -ForegroundColor Green
}
else {
    Write-Host "  Setting up passwordless auth (enter Pi password ONE last time)..." -ForegroundColor Yellow
    $pubKey = Get-Content "${KeyFile}.pub"

    # Use ssh to append the public key to authorized_keys on the Pi
    $cmd = "mkdir -p ~/.ssh && chmod 700 ~/.ssh && echo '$pubKey' >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
    ssh -o StrictHostKeyChecking=accept-new $TARGET $cmd

    if ($LASTEXITCODE -ne 0) {
        Write-Host "  Failed to copy SSH key - check Pi credentials" -ForegroundColor Red
        exit 1
    }
    Write-Host "  SSH key copied - future deploys will be password-free" -ForegroundColor Green
}

# ============================================================
# 4. Remove stale host key (firstDeploy only)
# ============================================================
if ($firstDeploy) {
    Write-Host ""
    Write-Host "[pre] Removing old SSH host key (fresh Pi)..." -ForegroundColor Yellow
    ssh-keygen -R $PI_IP 2>$null
    Write-Host "  Old host key removed" -ForegroundColor Green
}

# ============================================================
# 5. Create remote directories
# ============================================================
Write-Host ""
Write-Host "[2/5] Creating remote directories..." -ForegroundColor Yellow

ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new $TARGET `
    "mkdir -p ${REMOTE}/models ${REMOTE}/dataset"

if ($LASTEXITCODE -ne 0) {
    Write-Error "SSH failed - check PI_IP and PI_USER in deploy.cfg"
    exit 1
}
Write-Host "  OK" -ForegroundColor Green

# ============================================================
# 6. Stage all files into a temp folder, copy in one shot
# ============================================================
Write-Host ""
Write-Host "[3/5] Copying files..." -ForegroundColor Yellow

$files = @(
    "config.py", "logger.py", "face_engine.py",
    "main.py", "mqtt_client.py", "scanner.py",
    "enroll_service.py", "lcd.py", "sensor.py",
    "requirements.txt", "setup_env.sh", "pointage.service",
    ".env"
)

$TmpDir = Join-Path $env:TEMP "pointage_deploy_$(Get-Random)"
New-Item -ItemType Directory -Path $TmpDir | Out-Null

$skipped = @()
foreach ($f in $files) {
    $src = Join-Path $ScriptDir $f
    if (Test-Path $src) {
        Copy-Item $src (Join-Path $TmpDir $f)
    }
    else {
        $skipped += $f
    }
}

# Copy each staged file individually (all use the same cached SSH key - no extra prompts)
$failed = @()
Get-ChildItem -Path $TmpDir -File | ForEach-Object {
    scp -o BatchMode=yes -o StrictHostKeyChecking=accept-new `
        $_.FullName "${TARGET}:${REMOTE}/$($_.Name)" | Out-Null
    if ($LASTEXITCODE -ne 0) { $failed += $_.Name }
}

if ($failed.Count -eq 0) {
    Write-Host "  All files copied OK" -ForegroundColor Green
}
else {
    Write-Host "  Failed to copy: $($failed -join ', ')" -ForegroundColor Red
    Remove-Item -Recurse -Force $TmpDir
    exit 1
}

# Clean up temp folder
Remove-Item -Recurse -Force $TmpDir

if ($skipped.Count -gt 0) {
    Write-Host "  Skipped (not found locally): $($skipped -join ', ')" -ForegroundColor DarkGray
}

# ============================================================
# 7. Copy ONNX models
# ============================================================
Write-Host ""
Write-Host "[4/5] Copying ONNX models..." -ForegroundColor Yellow

$modelsDir = Join-Path $ScriptDir "models"
if (Test-Path $modelsDir) {
    # Copy each model file directly into REMOTE/models/ (avoids models/models/ nesting)
    $modelFailed = @()
    Get-ChildItem -Path $modelsDir -File | ForEach-Object {
        scp -o BatchMode=yes -o StrictHostKeyChecking=accept-new `
            $_.FullName "${TARGET}:${REMOTE}/models/$($_.Name)" | Out-Null
        if ($LASTEXITCODE -ne 0) { $modelFailed += $_.Name }
    }
    if ($modelFailed.Count -eq 0) {
        Write-Host "  models/ copied OK" -ForegroundColor Green
    }
    else {
        Write-Host "  Failed to copy models: $($modelFailed -join ', ')" -ForegroundColor Red
    }
}
else {
    Write-Host "  SKIP models/ not found locally (download ONNX files first)" -ForegroundColor DarkGray
}

# ============================================================
# 8. Fix line endings (CRLF -> LF) on .sh and .service files
# ============================================================
Write-Host ""
Write-Host "[5/5] Fixing line endings..." -ForegroundColor Yellow

ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new $TARGET `
    "find ${REMOTE} -maxdepth 1 \( -name '*.sh' -o -name '*.service' \) -exec sed -i 's/\r//' {} +"

Write-Host "  Done" -ForegroundColor Green

# ============================================================
# 9. Post-deploy
# ============================================================
Write-Host ""
Write-Host "==========================================" -ForegroundColor Green
Write-Host "  Deploy complete!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green

if ($firstDeploy) {
    Write-Host ""
    Write-Host "  SSH into the Pi and run setup:" -ForegroundColor Cyan
    Write-Host "    ssh ${TARGET}" -ForegroundColor White
    Write-Host "    bash ${REMOTE}/setup_env.sh" -ForegroundColor White
}
else {
    Write-Host ""
    Write-Host "  Restarting service..." -ForegroundColor Yellow
    $restart = ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new $TARGET `
        "sudo systemctl restart pointage 2>&1 || echo NOT_INSTALLED"

    if ($restart -match "NOT_INSTALLED") {
        Write-Host "  Service not installed yet - run setup_env.sh first:" -ForegroundColor Yellow
        Write-Host "    ssh ${TARGET}" -ForegroundColor White
        Write-Host "    bash ${REMOTE}/setup_env.sh" -ForegroundColor White
    }
    else {
        Write-Host "  Service restarted OK" -ForegroundColor Green
        Write-Host ""
        Write-Host "  Watch live logs:" -ForegroundColor Cyan
        Write-Host "    ssh ${TARGET} 'journalctl -u pointage -f'" -ForegroundColor White
    }
}

Write-Host ""