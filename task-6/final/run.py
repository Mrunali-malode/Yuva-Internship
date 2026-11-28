"""Development entry point: python run.py   (production uses gunicorn via wsgi.py)"""
import os
from app import create_app

app = create_app()

if __name__ == "__main__":
    # Debug mode is opt-in and refused in production (the debugger allows remote code execution).
    debug = os.environ.get("FLASK_DEBUG", "0") == "1" and app.config["APP_ENV"] != "production"
    app.run(debug=debug)
