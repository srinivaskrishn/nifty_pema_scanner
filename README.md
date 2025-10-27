# NIFTY50 PEMA Scanner (PythonAnywhere Ready)

Scans NIFTY50 stocks for (H+L+C)/3 EMA (8,13,21) signals on 125-minute and Daily charts.

## Install on PythonAnywhere
1. Upload this folder to your home directory.
2. In a Bash console:
   pip install --user -r nifty_pema_scanner/requirements.txt
3. Create a new **Manual Web App** (Python 3.x).
4. Edit the WSGI path to:
   /home/<yourusername>/nifty_pema_scanner/wsgi.py
5. Reload the app.

Endpoints:
- /health → check API
- /scan?only_signals=true → get signals (both 125m and 1d)
