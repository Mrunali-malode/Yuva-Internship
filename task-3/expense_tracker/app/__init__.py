"""Application factory. Keeps configuration injectable so tests can use a temp DB."""
import os
from flask import Flask, jsonify
from . import db
from .routes import bp


def create_app(config=None):
    app = Flask(__name__)
    app.config["DATABASE"] = os.path.join(app.instance_path, "expenses.sqlite")
    if config:
        app.config.update(config)
    os.makedirs(os.path.dirname(app.config["DATABASE"]) or ".", exist_ok=True)

    app.teardown_appcontext(db.close_db)
    with app.app_context():
        db.init_db()
    app.register_blueprint(bp)

    # Consistent JSON errors for the API
    @app.errorhandler(404)
    def not_found(_):
        return jsonify(error="Not found"), 404

    @app.errorhandler(405)
    def bad_method(_):
        return jsonify(error="Method not allowed"), 405

    return app
