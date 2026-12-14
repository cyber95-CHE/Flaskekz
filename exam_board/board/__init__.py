from flask import Flask

from .auth import load_user
from .config import Config
from .errors import register_errors
from .extensions import db
from .models import Category


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)

    from .routes import bp
    app.register_blueprint(bp)
    app.before_request(load_user)
    register_errors(app)

    with app.app_context():
        db.create_all()
        if Category.query.count() == 0:
            for name in app.config['DEFAULT_CATEGORIES']:
                db.session.add(Category(name=name))
            db.session.commit()

    return app
