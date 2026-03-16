#!/bin/bash

set -e

echo ""
echo "================================================"
echo "  GrapheneOS Pixel Phone Selector"
echo "================================================"
echo ""

# Check Python 3
if ! command -v python3 &>/dev/null; then
    echo "ERROR: Python 3 is not installed."
    echo "Install it from https://www.python.org/downloads/ and try again."
    exit 1
fi

PYTHON=$(command -v python3)
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV="$SCRIPT_DIR/.venv"

# Create venv if it doesn't exist
if [ ! -d "$VENV" ]; then
    echo "Setting up for the first time (this only happens once)..."
    "$PYTHON" -m venv "$VENV"
fi

# Install / upgrade dependencies quietly
"$VENV/bin/pip" install --upgrade pip --quiet
"$VENV/bin/pip" install flask requests beautifulsoup4 --quiet

echo "Starting the app..."
echo ""
echo "  Open this in your browser --> http://localhost:5000"
echo ""
echo "  (Press Ctrl+C to stop the app when you're done)"
echo ""

# Open browser after a short delay (background)
(sleep 2 && open "http://localhost:5000" 2>/dev/null || xdg-open "http://localhost:5000" 2>/dev/null || true) &

cd "$SCRIPT_DIR"
"$VENV/bin/python" app.py
