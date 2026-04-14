import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from dotenv import load_dotenv

db = SQLAlchemy()
login_manager = LoginManager()

def create_app():
    load_dotenv()
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-me-before-production")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///cleareats.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY", "")
    app.config["OPENAI_MODEL"] = os.getenv("OPENAI_MODEL", "gpt-5.4-mini")
    app.config["OPENAI_EMBEDDING_MODEL"] = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    app.config["KNOWLEDGE_PDF_PATH"] = os.getenv("KNOWLEDGE_PDF_PATH", "").strip()
    app.config["ALLOW_SEED_ADMIN_ROUTE"] = os.getenv("ALLOW_SEED_ADMIN_ROUTE", "false").strip().lower() == "true"
    app.config["SEED_ADMIN_EMAIL"] = os.getenv("SEED_ADMIN_EMAIL", "admin@cleareats.local").strip()
    app.config["SEED_ADMIN_PASSWORD"] = os.getenv("SEED_ADMIN_PASSWORD", "").strip()

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"

    from .models import User
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from .auth import auth_bp
    from .routes import main_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    return app
