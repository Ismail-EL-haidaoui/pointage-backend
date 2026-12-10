#!/bin/bash
# setup_env.sh — Run once on the Pi after deploy.ps1 and placing .env.
# Usage: bash ~/face_model/setup_env.sh
#
# What this script does:
#   0. Verify .env exists (refuses to continue if missing)
#   1. Set Ethernet priority over WiFi
#   2. Install system packages (apt)
#   3. Enable I2C for the LCD
#   4. Enable camera
#   5. Create venv with --system-site-packages
#   6. Install pip packages
#   7. Install & enable the systemd service
#   8. Disable WiFi power management
#   9. Verify all Python imports
#  10. Start the service immediately

set -eu

PROJECT_DIR="${HOME}/face_model"
VENV_DIR="${PROJECT_DIR}/venv"
SERVICE_SRC="${PROJECT_DIR}/pointage.service"
SERVICE_DST="/etc/systemd/system/pointage.service"

echo "============================================"
echo " Pointage Pi — Environment Setup"
echo "============================================"

# ------------------------------------------------------------------
# [0/10] Pre-flight: .env must exist
# ------------------------------------------------------------------
echo ""
echo "[0/10] Checking .env..."
if [ ! -f "${PROJECT_DIR}/.env" ]; then
    echo ""
    echo "  ERROR: ${PROJECT_DIR}/.env not found."
    echo "  Create it before running this script."
    echo "  Example contents:"
    echo ""
    echo "    BROKER_IP=192.168.137.1"
    echo "    BROKER_PORT=1883"
    echo "    MQTT_USERNAME=pi01"
    echo "    MQTT_PASSWORD=your_pi_password"
    echo "    DEVICE_ID=pi01"
    echo "    KEEPALIVE=60"
    echo "    TRIG_PIN=23"
    echo "    ECHO_PIN=24"
    echo "    DETECT_DISTANCE_CM=150"
    echo "    N_PHOTOS=5"
    echo "    VOTE_THRESHOLD=3"
    echo "    FACE_THRESHOLD=0.36"
    echo "    LCD_ADDRESS=0x27"
    echo "    LCD_PORT=1"
    echo "    LCD_COLS=16"
    echo "    LCD_ROWS=2"
    echo "    SCAN_COOLDOWN_S=3.0"
    echo "    LCD_DISPLAY_S=4.0"
    echo "    DECISION_TIMEOUT_S=10.0"
    echo "    LOG_LEVEL=INFO"
    echo ""
    exit 1
fi
echo "  .env found — OK"

# ------------------------------------------------------------------
# [1/10] Ethernet priority over WiFi
# ------------------------------------------------------------------
echo ""
echo "[1/10] Setting Ethernet priority over WiFi..."
if ! grep -q "metric 100" /etc/dhcpcd.conf 2>/dev/null; then
    printf "\n# Prefer Ethernet over WiFi\ninterface eth0\nmetric 100\n\ninterface wlan0\nmetric 300\n" \
        | sudo tee -a /etc/dhcpcd.conf > /dev/null
    echo "  Ethernet priority set (eth0=100, wlan0=300)"
else
    echo "  Already configured — skipping"
fi

# ------------------------------------------------------------------
# [2/10] System packages
# ------------------------------------------------------------------
echo ""
echo "[2/10] Updating apt and installing system packages..."
sudo apt update -qq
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
    i2c-tools \
    mosquitto-clients

# ------------------------------------------------------------------
# [3/10] Enable I2C
# ------------------------------------------------------------------
echo ""
echo "[3/10] Enabling I2C (LCD)..."
if command -v raspi-config &>/dev/null; then
    sudo raspi-config nonint do_i2c 0
    echo "  I2C enabled via raspi-config"
fi
if [ ! -e /dev/i2c-1 ]; then
    echo "  WARNING: /dev/i2c-1 not present — a reboot may be required"
fi

# ------------------------------------------------------------------
# [4/10] Enable camera
# ------------------------------------------------------------------
echo ""
echo "[4/10] Enabling camera..."
if command -v raspi-config &>/dev/null; then
    sudo raspi-config nonint do_camera 0 2>/dev/null || true
fi

# ------------------------------------------------------------------
# [5/10] Create venv
# ------------------------------------------------------------------
echo ""
echo "[5/10] Creating venv with --system-site-packages..."
mkdir -p "${PROJECT_DIR}"
if [ ! -d "${VENV_DIR}" ]; then
    python3 -m venv --system-site-packages "${VENV_DIR}"
    echo "  Venv created at ${VENV_DIR}"
else
    echo "  Venv already exists — skipping creation"
fi

# ------------------------------------------------------------------
# [6/10] Install pip packages
# ------------------------------------------------------------------
echo ""
echo "[6/10] Installing Python packages in venv..."
source "${VENV_DIR}/bin/activate"
python -m pip install --upgrade pip -q
pip install -q \
    paho-mqtt==1.6.1 \
    RPLCD==1.3.0 \
    gpiozero \
    python-dotenv \
    opencv-contrib-python
echo "  Packages installed"

# ------------------------------------------------------------------
# [7/10] Install systemd service
# ------------------------------------------------------------------
echo ""
echo "[7/10] Installing systemd service..."
if [ ! -f "${SERVICE_SRC}" ]; then
    echo "  ERROR: ${SERVICE_SRC} not found — was deploy.ps1 run?"
    exit 1
fi

# Strip Windows CR line endings before installing
sed 's/\r//' "${SERVICE_SRC}" | sudo tee "${SERVICE_DST}" > /dev/null
sudo systemctl daemon-reload
sudo systemctl enable pointage
echo "  Service installed and enabled at boot"

# ------------------------------------------------------------------
# [8/10] Disable WiFi power management
# ------------------------------------------------------------------
echo ""
echo "[8/10] Disabling WiFi power management..."
sudo iwconfig wlan0 power off 2>/dev/null || true
if ! grep -q "iwconfig wlan0 power off" /etc/rc.local 2>/dev/null; then
    sudo sed -i 's/^exit 0/iwconfig wlan0 power off\nexit 0/' /etc/rc.local 2>/dev/null || true
fi
echo "  WiFi power management disabled"

# ------------------------------------------------------------------
# [9/10] Verify imports
# ------------------------------------------------------------------
echo ""
echo "[9/10] Verifying Python imports..."
python -c "
import sys
ok = True

def chk(name, mod):
    global ok
    try:
        __import__(mod)
        print(f'  {name:<12} OK')
    except ImportError as e:
        print(f'  {name:<12} MISSING ({e})')
        ok = False

chk('picamera2',  'picamera2')
chk('opencv',     'cv2')
chk('numpy',      'numpy')
chk('paho-mqtt',  'paho.mqtt')
chk('dotenv',     'dotenv')
chk('RPLCD',      'RPLCD')
chk('gpiozero',   'gpiozero')

if not ok:
    print('')
    print('  Some packages are missing — check errors above.')
    sys.exit(1)
"

# ------------------------------------------------------------------
# [10/10] Start the service now
# ------------------------------------------------------------------
echo ""
echo "[10/10] Starting pointage service..."
sudo systemctl start pointage

# Give it 3 seconds then check status
sleep 3
if systemctl is-active --quiet pointage; then
    echo "  Service is RUNNING"
else
    echo "  WARNING: Service did not start cleanly. Check logs:"
    echo "    journalctl -u pointage -n 30 --no-pager"
    sudo systemctl status pointage --no-pager || true
fi

# ------------------------------------------------------------------
# Done
# ------------------------------------------------------------------
echo ""
echo "============================================"
echo " Setup complete!"
echo "============================================"
echo ""
echo " Watch live logs:"
echo "   journalctl -u pointage -f"
echo ""
echo " Service commands:"
echo "   sudo systemctl status pointage"
echo "   sudo systemctl restart pointage"
echo "   sudo systemctl stop pointage"
echo ""
echo " NOTE: If I2C or camera were just enabled for the"
echo " first time, reboot then run this script again:"
echo "   sudo reboot"
echo ""
