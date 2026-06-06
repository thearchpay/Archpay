from flask import Flask, jsonify
from flask_cors import CORS
from .config import Config
from .utils import get_logger

log = get_logger("app")


def create_app(config=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config)
    CORS(app)

    from .api.credit import bp as credit_bp
    from .api.loan import bp as loan_bp
    from .api.vault import bp as vault_bp
    from .api.market import bp as market_bp

    for bp in (credit_bp, loan_bp, vault_bp, market_bp):
        app.register_blueprint(bp, url_prefix="/api")

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "archpay"})

    @app.errorhandler(404)
    def not_found(_):
        return jsonify({"error": "not found"}), 404

    log.info("Archpay API ready")
    return app
