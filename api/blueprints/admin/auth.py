"""Admin routes: POST /api/admin/login, GET /api/admin/verify"""
from flask import Blueprint, jsonify, request

from api.auth import make_token, require_admin, verify_credentials

bp = Blueprint('admin_auth', __name__)


@bp.route('/api/admin/login', methods=['POST'])
def admin_login():
    data = request.get_json(silent=True) or {}
    username = str(data.get('username', ''))
    password = str(data.get('password', ''))
    if not verify_credentials(username, password):
        return jsonify({'error': 'Invalid credentials'}), 401
    return jsonify({'token': make_token(username)})


@bp.route('/api/admin/verify', methods=['GET'])
@require_admin
def admin_verify():
    return jsonify({'valid': True})
