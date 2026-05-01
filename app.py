from flask import Flask, jsonify
from flask_cors import CORS
from flask_socketio import SocketIO

from api import register_blueprints
from api.websocket import register_socket_handlers, start_redis_pubsub_listener
from config import settings

socketio = SocketIO(
    cors_allowed_origins=[settings.frontend_origin, "http://localhost:3000"],
    async_mode="threading",
)


def create_app(start_ws_listener: bool = True) -> Flask:
    app = Flask(__name__)
    CORS(app, resources={r"/api/*": {"origins": [settings.frontend_origin, "http://localhost:3000"]}})
    register_blueprints(app)
    socketio.init_app(app)
    register_socket_handlers(socketio)

    @app.get("/")
    def root():
        return jsonify(
            {
                "service": "social-analytics-backend",
                "architecture": "kappa",
                "api": "/api/health",
            }
        )

    if start_ws_listener:
        try:
            start_redis_pubsub_listener(socketio)
        except Exception:
            # Redis can be unavailable during local imports or tests.
            pass
    return app


app = create_app(start_ws_listener=False)


if __name__ == "__main__":
    socketio.run(create_app(), host=settings.api_host, port=settings.api_port, debug=settings.flask_debug)
