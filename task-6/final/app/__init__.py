"""Application factory. Keeps configuration injectable so tests can use a temp DB."""
import logging
import os
import sqlite3
import time
import uuid
from logging.handlers import RotatingFileHandler

from flask import Flask, g, jsonify, request
from werkzeug.middleware.proxy_fix import ProxyFix

from . import db
from .config import Config
from .routes import bp

metrics = {"requests": 0, "errors_5xx": 0, "errors_4xx": 0, "slow": 0, "started": time.time()}


def _setup_logging(app):
    level = getattr(logging, app.config["LOG_LEVEL"], logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s")
    app.logger.handlers.clear()
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    app.logger.addHandler(sh)
    if app.config["LOG_FILE"]:
        os.makedirs(os.path.dirname(app.config["LOG_FILE"]) or ".", exist_ok=True)
        fh = RotatingFileHandler(app.config["LOG_FILE"], maxBytes=5_000_000, backupCount=5)
        fh.setFormatter(fmt)
        app.logger.addHandler(fh)
    app.logger.setLevel(level)
    app.logger.propagate = False


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config["DATABASE"] = os.path.join(app.instance_path, "expenses.sqlite")
    if os.environ.get("DATABASE"):
        app.config["DATABASE"] = os.environ["DATABASE"]
    if config:
        app.config.update(config)
    os.makedirs(os.path.dirname(app.config["DATABASE"]) or ".", exist_ok=True)

    _setup_logging(app)
    if app.config["TRUST_PROXY"]:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    app.teardown_appcontext(db.close_db)
    with app.app_context():
        db.init_db()
    app.register_blueprint(bp)

    # ---- request logging + metrics -------------------------------------
    @app.before_request
    def _start():
        g.t0 = time.perf_counter()
        g.request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]

    @app.after_request
    def _after(resp):
        ms = (time.perf_counter() - getattr(g, "t0", time.perf_counter())) * 1000
        resp.headers["X-Request-ID"] = getattr(g, "request_id", "-")
        if app.config["SECURE_HEADERS"]:
            resp.headers.setdefault("X-Content-Type-Options", "nosniff")
            resp.headers.setdefault("X-Frame-Options", "DENY")
            resp.headers.setdefault("Referrer-Policy", "same-origin")
            resp.headers.setdefault("Content-Security-Policy",
                                    "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
            if app.config["HSTS"]:
                resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        if request.path != "/health":                       # keep health probes out of logs
            metrics["requests"] += 1
            if resp.status_code >= 500:
                metrics["errors_5xx"] += 1
            elif resp.status_code >= 400:
                metrics["errors_4xx"] += 1
            if ms > app.config["SLOW_REQUEST_MS"]:
                metrics["slow"] += 1
                app.logger.warning("SLOW %s %s %.0fms rid=%s", request.method, request.path, ms, g.request_id)
            app.logger.info("%s %s %s %.1fms rid=%s ip=%s", request.method, request.path,
                            resp.status_code, ms, g.request_id, request.remote_addr)
        return resp

    # ---- operational endpoints -----------------------------------------
    @app.get("/health")
    def health():
        """Liveness: process is up. Cheap, no DB."""
        return jsonify(status="ok")

    @app.get("/ready")
    def ready():
        """Readiness: DB reachable. Used by load balancer / deploy smoke test."""
        try:
            db.get_db().execute("SELECT 1").fetchone()
        except sqlite3.Error:
            app.logger.exception("readiness check failed")
            return jsonify(status="unavailable"), 503
        return jsonify(status="ready", env=app.config["APP_ENV"], version=app.config["APP_VERSION"])

    @app.get("/metrics")
    def metrics_view():
        up = time.time() - metrics["started"]
        return jsonify(uptime_seconds=round(up), version=app.config["APP_VERSION"],
                       **{k: v for k, v in metrics.items() if k != "started"})

    # ---- JSON errors ----------------------------------------------------
    @app.errorhandler(404)
    def not_found(_):
        return jsonify(error="Not found"), 404

    @app.errorhandler(405)
    def bad_method(_):
        return jsonify(error="Method not allowed"), 405

    @app.errorhandler(413)
    def too_large(_):
        return jsonify(error="Request body too large"), 413

    @app.errorhandler(500)
    def server_error(e):
        app.logger.error("500 on %s %s rid=%s", request.method, request.path,
                         getattr(g, "request_id", "-"), exc_info=getattr(e, "original_exception", e))
        return jsonify(error="Internal server error", request_id=getattr(g, "request_id", "-")), 500

    return app
