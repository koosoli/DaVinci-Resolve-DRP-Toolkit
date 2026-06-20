#!/bin/bash
# Move to the script's directory so relative paths resolve correctly
cd "$(dirname "$0")"

echo "[*] Checking Python environment..."
if command -v python3 &>/dev/null; then
    PYTHON_CMD="python3"
elif command -v python &>/dev/null; then
    PYTHON_CMD="python"
else
    echo "[-] Error: Python is not installed or not found in PATH."
    echo "[-] Please download and install Python from: https://www.python.org/downloads/"
    read -p "Press Enter to exit..."
    exit 1
fi

echo "[*] Launching DRP Toolkit via $PYTHON_CMD..."
$PYTHON_CMD run.py
