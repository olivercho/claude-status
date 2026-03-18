#!/bin/bash
# ============================================================
# Claude Status Tray - Install Script (macOS / Linux)
# ============================================================
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON=$(command -v python3 || command -v python)

echo "=============================="
echo " Claude Status Tray - Setup"
echo "=============================="
echo "Python: $PYTHON"
echo "Path:   $SCRIPT_DIR"
echo ""

# Install dependencies
echo "[1/3] Installing packages..."
$PYTHON -m pip install --upgrade pystray pillow plyer requests --break-system-packages 2>/dev/null \
  || $PYTHON -m pip install --upgrade pystray pillow plyer requests
echo "[OK] Packages installed."

# -- macOS: LaunchAgent --------------------------------------
if [[ "$OSTYPE" == "darwin"* ]]; then
  PLIST_DIR="$HOME/Library/LaunchAgents"
  PLIST_FILE="$PLIST_DIR/com.claude.statustray.plist"
  mkdir -p "$PLIST_DIR"

  echo "[2/3] Registering LaunchAgent..."
  cat > "$PLIST_FILE" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.claude.statustray</string>
  <key>ProgramArguments</key>
  <array>
    <string>$PYTHON</string>
    <string>$SCRIPT_DIR/claude_tray.py</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <true/>
  <key>StandardOutPath</key>
  <string>$SCRIPT_DIR/tray.log</string>
  <key>StandardErrorPath</key>
  <string>$SCRIPT_DIR/tray_err.log</string>
</dict>
</plist>
EOF

  launchctl unload "$PLIST_FILE" 2>/dev/null || true
  launchctl load   "$PLIST_FILE"
  echo "[OK] LaunchAgent registered: $PLIST_FILE"
  echo "     App will auto-start on login."

# -- Linux: systemd user unit --------------------------------
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
  UNIT_DIR="$HOME/.config/systemd/user"
  mkdir -p "$UNIT_DIR"

  echo "[2/3] Registering systemd user service..."
  cat > "$UNIT_DIR/claude-status-tray.service" <<EOF
[Unit]
Description=Claude Status Tray
After=graphical-session.target

[Service]
ExecStart=$PYTHON $SCRIPT_DIR/claude_tray.py
Restart=always
RestartSec=10
StandardOutput=append:$SCRIPT_DIR/tray.log
StandardError=append:$SCRIPT_DIR/tray_err.log

[Install]
WantedBy=default.target
EOF

  systemctl --user daemon-reload
  systemctl --user enable --now claude-status-tray.service
  echo "[OK] systemd user service registered."
fi

# Launch now
echo "[3/3] Launching tray app..."
$PYTHON "$SCRIPT_DIR/claude_tray.py" &
echo "[OK] Tray app started. Check the menu bar / system tray."

echo ""
echo "=============================="
echo " Setup complete!"
echo "=============================="
echo ""
echo "To run manually:"
echo "  python3 $SCRIPT_DIR/claude_tray.py &"
echo ""
echo "To view logs:"
echo "  tail -f $SCRIPT_DIR/tray.log"
echo ""
echo "To remove autostart (macOS):"
echo "  launchctl unload $HOME/Library/LaunchAgents/com.claude.statustray.plist"
