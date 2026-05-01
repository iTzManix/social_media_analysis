import json
import threading

from config import settings
from infrastructure.redis.connection import get_redis_client


def register_socket_handlers(socketio):
    @socketio.on("connect")
    def on_connect():
        socketio.emit("connected", {"message": "connected"})

    @socketio.on("disconnect")
    def on_disconnect():
        pass

    @socketio.on("subscribe_posts")
    def on_subscribe_posts():
        socketio.emit("subscribed", {"channel": "posts"})


def start_redis_pubsub_listener(socketio) -> None:
    thread = threading.Thread(target=_listen, args=(socketio,), daemon=True)
    thread.start()


def _listen(socketio) -> None:
    pubsub = get_redis_client().pubsub()
    pubsub.subscribe(settings.redis_ws_channel)
    for message in pubsub.listen():
        if message.get("type") != "message":
            continue
        try:
            payload = json.loads(message.get("data") or "{}")
        except json.JSONDecodeError:
            continue
        socketio.emit(payload.get("event", "new_post"), payload)
