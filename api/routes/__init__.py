from .analytics import analytics_bp
from .health import health_bp
from .posts import posts_bp
from .rankings import rankings_bp
from .trends import trends_bp
from .users import users_bp


def register_blueprints(app):
    app.register_blueprint(health_bp)
    app.register_blueprint(posts_bp)
    app.register_blueprint(rankings_bp)
    app.register_blueprint(trends_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(users_bp)
