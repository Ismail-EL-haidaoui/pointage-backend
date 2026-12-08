#!/bin/bash
# setup_env.sh — Run once on the Pi to install all dependencies and enable hardware.
# Usage: bash setup_env.sh
set -eu

PROJECT_DIR="${HOME}/face_model"
VENV_DIR="${PROJECT_DIR}/venv"
SERVICE_SRC="${PROJECT_DIR}/pointage.service"
SERVICE_DST="/etc/systemd/system/pointage.service"

echo "============================================"
echo " Pointage Pi — Environment Setup"
echo "============================================"

echo ""
echo "[0/6] Setting Ethernet priority over WiFi..."
if ! grep -q "metric 100" /etc/dhcpcd.conf 2>/dev/null; then
    printf "\n# Prefer Ethernet over WiFi\ninterface eth0\nmetric 100\n\ninterface wlan0\nmetric 300\n" | sudo tee -a /etc/dhcpcd.conf > /dev/null
    echo "  Ethernet priority set (eth0=100, wlan0=300)"
else
    echo "  Already configured — skipping"
fi

echo ""
echo "[1/6] Updating apt and installing system packages..."
sudo apt update
sudo apt install -y \
    python3-venv \
    python3-pip \
    python3-picamera2 \
    python3-libcamera \
    python3-kms++ \
    python3-opencv \
    python3-numpy \
    python3-smbus \
    python3-gpiozero \
    i2c-tools

echo ""
echo "[2/7] Enabling I2C (LCD)..."
if command -v raspi-config &>/dev/null; then
    sudo raspi-config nonint do_i2c 0
    echo "  I2C enabled via raspi-config"
fi
if [ ! -e /dev/i2c-1 ]; then
    echo "  WARNING: /dev/i2c-1 not present — a reboot may be required"
fi

echo ""
echo "[3/7] Enabling camera..."
if command -v raspi-config &>/dev/null; then
    sudo raspi-config nonint do_camera 0 2>/dev/null || true
fi

echo ""
echo "[4/7] Creating venv with --system-site-packages..."
mkdir -p "${PROJECT_DIR}"
if [ ! -d "${VENV_DIR}" ]; then
    python3 -m venv --system-site-packages "${VENV_DIR}"
fi

echo ""
echo "[5/7] Installing Python packages in venv..."
source "${VENV_DIR}/bin/activate"
python -m pip install --upgrade pip
pip install \
    paho-mqtt==1.6.1 \
    RPLCD==1.3.0 \
    gpiozero \
    python-dotenv \
    opencv-contrib-python

echo ""
echo "[6/7] Installing systemd service..."
if [ -f "${SERVICE_SRC}" ]; then
    sudo cp "${SERVICE_SRC}" "${SERVICE_DST}"
    sudo systemctl daemon-reload
    sudo systemctl enable pointage
    echo "  Service installed and enabled — will start on next boot"
    echo "  Start now with: sudo systemctl start pointage"
else
    echo "  WARNING: pointage.service not found at ${SERVICE_SRC} — skipping"
fi

echo ""
echo "[7/7] Disabling WiFi power management..."
sudo iwconfig wlan0 power off 2>/dev/null || true
# Make it permanent
if ! grep -q "iwconfig wlan0 power off" /etc/rc.local 2>/dev/null; then
    sudo sed -i 's/^exit 0/iwconfig wlan0 power off\nexit 0/' /etc/rc.local 2>/dev/null || true
fi
echo "  WiFi power management disabled"

echo ""
echo "============================================"
echo " Verifying imports..."
echo "============================================"
python -c "
import picamera2, cv2, numpy, paho.mqtt, dotenv
print('  picamera2  OK')
print('  opencv     OK')
print('  numpy      OK')
print('  paho-mqtt  OK')
print('  dotenv     OK')
try:
    import RPLCD; print('  RPLCD      OK')
except: print('  RPLCD      MISSING')
try:
    import gpiozero; print('  gpiozero   OK')
except: print('  gpiozero   MISSING')
"

echo ""
echo "Setup complete."
echo "If I2C or camera were just enabled, reboot first:"
echo "  sudo reboot"
