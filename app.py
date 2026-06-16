# importing necessary libraries and modules
import os
from flask import Flask
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

from database.db import init_db
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.learning import learning_bp
from routes.mentor import mentor_bp


def create_app():
    app = Flask(__name__)
    app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    CORS(app, supports_credentials=True)

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(learning_bp)
    app.register_blueprint(mentor_bp)

    return app


if __name__ == "__main__":
    print("Initializing Adaptive Learning Platform...")
    init_db()
    app = create_app()
    print("Server starting at http://localhost:5000")
    app.run(debug=os.getenv("FLASK_DEBUG", "True") == "True", host="0.0.0.0", port=5000)
