"""JWT authentication helpers shared across all admin blueprints."""
import datetime
import functools
import os
import secrets

import jwt
from dotenv import load_dotenv
from flask import jsonify, request

load_dotenv()

_ADMIN_USER = os.getenv('ADMIN_USERNAME', 'admin')
_ADMIN_PASS = os.getenv('ADMIN_PASSWORD', 'admin123')
# Stable across restarts when JWT_SECRET env var is set
_JWT_SECRET = os.getenv('JWT_SECRET') or secrets.token_hex(32)


def require_admin(f):
    """JWT guard — decorate every admin mutation route with this."""
    @functools.wraps(f)
    def _decorated(*args, **kwargs):
        auth = request.headers.get('Authorization', '')
        if not auth.startswith('Bearer '):
            return jsonify({'error': 'Unauthorized'}), 401
        token = auth.split(' ', 1)[1]
        try:
            jwt.decode(token, _JWT_SECRET, algorithms=['HS256'])
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid or expired token'}), 401
        return f(*args, **kwargs)
    return _decorated


def make_token(username: str) -> str:
    payload = {
        'sub': username,
        'exp': datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=24),
    }
    return jwt.encode(payload, _JWT_SECRET, algorithm='HS256')


def verify_credentials(username: str, password: str) -> bool:
    return (
        secrets.compare_digest(username, _ADMIN_USER)
        and secrets.compare_digest(password, _ADMIN_PASS)
    )
