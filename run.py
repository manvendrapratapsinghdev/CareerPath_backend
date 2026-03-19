"""Root entry point – run the Flask API from the backend root.

Usage:
    python run.py                   # development
    flask --app api/app.py run      # via Flask CLI
"""
from api.app import app

if __name__ == '__main__':
    app.run(debug=True, port=5000)
