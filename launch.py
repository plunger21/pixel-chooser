"""
PyInstaller entry point.
Starts the Flask server in a background thread, then opens the browser.
"""
import sys
import threading
import webbrowser
import time

from app import app


def _open_browser():
    time.sleep(2)
    webbrowser.open("http://localhost:5000")


if __name__ == "__main__":
    print("Starting GrapheneOS Pixel Phone Selector...")
    print("Opening browser at http://localhost:5000")
    print("Close this window to stop the app.")
    threading.Thread(target=_open_browser, daemon=True).start()
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)
