# asgi.py - PythonAnywhere ASGI entrypoint for FastAPI
from app import app

# PythonAnywhere looks for 'application' variable as the entry point
application = app
