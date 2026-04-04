"""Register all blueprints with the Flask application."""
from .public.streams   import bp as public_streams_bp
from .public.nodes     import bp as public_nodes_bp
from .public.resources import bp as public_resources_bp
from .admin.auth       import bp as admin_auth_bp
from .admin.streams    import bp as admin_streams_bp
from .admin.nodes      import bp as admin_nodes_bp
from .admin.books      import bp as admin_books_bp
from .admin.institutes import bp as admin_institutes_bp
from .admin.sectors    import bp as admin_sectors_bp

from .admin.exams import bp as admin_exams_bp
from .public.exams import bp as public_exams_bp

_BLUEPRINTS = [
    public_streams_bp,
    public_nodes_bp,
    public_resources_bp,
    admin_auth_bp,
    admin_streams_bp,
    admin_nodes_bp,
    admin_books_bp,
    admin_institutes_bp,
    admin_sectors_bp,
    admin_exams_bp,
    public_exams_bp,
]


def register_blueprints(app):
    for bp in _BLUEPRINTS:
        app.register_blueprint(bp)
