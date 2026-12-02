from flask import Flask, Blueprint
from flask_cors import CORS
from api.terminal_routes import terminalBp, sock
from api.browse_routes import browseBp
from api.desktop_routes import desktopBp
from api.editor_routes import editorBp

# Session configuration

app = Flask(__name__)

app.secret_key = "LAKSJDHFG"

CORS(
    app,
    resources={
        r"/api/*": {
            "origins": ["http://localhost:5173", r"http://[a-zA-Z0-9-]+\.local(?::\d+)?"],
        }
    },
    methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    # allow_headers=["Content-Type", "Authorization"]
)

app.register_blueprint(browseBp, url_prefix="/api")
app.register_blueprint(desktopBp, url_prefix="/api")
app.register_blueprint(editorBp, url_prefix="/api")
app.register_blueprint(terminalBp, url_prefix="/api")

# Initialize WebSocket
sock.init_app(app)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
