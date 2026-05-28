"""
main.py
-------
Entry point for the College Event Analytics Platform.
Launches the Streamlit dashboard.

Usage:
    python main.py
    -- OR --
    streamlit run dashboard/app.py
"""

import subprocess
import sys
import os

if __name__ == "__main__":
    dashboard_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard", "app.py")
    subprocess.run(
        [sys.executable, "-m", "streamlit", "run", dashboard_path, "--server.headless", "false"],
        check=True,
    )
