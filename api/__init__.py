"""Flask application factory."""
import os

from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS

from .blueprints import register_blueprints


def create_app():
    load_dotenv()
    app = Flask(__name__)
    CORS(app, origins=['http://localhost:3000'], expose_headers=['Authorization'])
    register_blueprints(app)
    return app


app = create_app()

