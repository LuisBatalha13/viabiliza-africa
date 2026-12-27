import re
from uuid import uuid4

from flask import Flask, g, jsonify, request
from werkzeug.middleware.proxy_fix import ProxyFix

from app.config import Config
from app.di.container import Container, build_container
from app.extensions import cors
from app.presentation.api.error_handlers import register_error_handlers
from app.presentation.api.v1.admin_routes import admin_bp
from app.presentation.api.v1.auth_routes import auth_bp
from app.presentation.api.v1.analysis_routes import analysis_bp
from app.presentation.api.v1.automation_routes import automation_bp
from app.presentation.api.v1.collaboration_routes import collaboration_bp
from app.presentation.api.v1.ingestion_routes import ingestion_bp
from app.presentation.api.v1.project_routes import projects_bp
from app.presentation.api.v1.report_routes import reports_bp
from app.presentation.api.v1.subscription_routes import subscriptions_bp
from app.presentation.api.v1.verify_routes import verify_bp
from app.presentation.api.v1.notification_routes import notifications_bp
from app.presentation.api.v1.financier_routes import financier_bp
from app.presentation.api.v1.terminal_routes import terminal_bp
from app.presentation.api.v1.office_routes import office_bp
from app.presentation.api.v1.erp_billing_routes import erp_billing_bp
from app.presentation.api.v1.import_routes import imports_bp
from app.presentation.api.v1.ipo_routes import ipo_bp
from app.presentation.api.v1.fx_routes import fx_bp
from app.presentation.api.v1.market_routes import markets_bp, public_markets_bp
from app.presentation.api.v1.industrias_routes import industrias_bp, public_industrias_bp
from app.presentation.api.v1.academia_routes import academia_bp
from app.presentation.api.v1.connect_routes import connect_bp
from app.presentation.api.v1.cron_routes import cron_bp
from app.presentation.api.v1.telemetry_routes import telemetry_bp
from app.presentation.api.v1.validation_routes import validation_bp
from app.presentation.api.v1.investcontrol_routes import investcontrol_bp
from app.presentation.api.v1.geo_routes import geo_bp
from app.presentation.api.v1.marketing_routes import marketing_bp
from app.presentation.api.v1.summit_routes import summit_bp
from app.presentation.api.v1.ecosystem_routes import ecosystem_bp
from app.presentation.api.v1.command_center_routes import command_center_bp
from app.presentation.api.v1.customs_routes import customs_bp
from app.presentation.api.v1.decision_routes import decision_bp
from app.presentation.api.v1.daas_routes import daas_bp
from app.presentation.api.v1.gov_impact_routes import gov_impact_bp
from app.presentation.api.v1.investor_routes import investor_bp
from app.presentation.api.v1.privacy_routes import privacy_bp
from app.presentation.api.v1.talent_industrial_routes import industrial_bp, talent_bp
from app.presentation.api.v1.tts_routes import tts_bp
from app.presentation.middleware.auth_middleware import register_auth_middleware


def create_app(config: Config | None = None) -> Flask:
    """Application Factory Pattern."""
    app = Flask(__name__)
    cfg = config or Config()
    if cfg.FLASK_ENV.lower() == "production" or (
        cfg.FLASK_ENV.lower() != "testing" and cfg.is_hosted_runtime()
    ):
        cfg.validate()
    if cfg.is_hosted_runtime():
        # Confia apenas no último salto do proxy (Render/Vercel) evitando spoofing de X-Forwarded-For (V-SEC-11)
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)  # type: ignore[method-assign]
    app.config["SECRET_KEY"] = cfg.SECRET_KEY
    app.config["DEBUG"] = cfg.DEBUG
    app.config.setdefault("MAX_CONTENT_LENGTH", 25 * 1024 * 1024)

    container: Container = build_container(cfg)
    app.extensions["container"] = container

    # CORS global: cobre todas as rotas da API (incluindo /api/v1/*).
    cors.init_app(
        app,
        origins=cfg.CORS_ORIGINS,
        supports_credentials=True,
        methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-Requested-With", "X-Request-ID", "X-Terminal-Api-Key", "X-Viabiliza-Api-Key", "X-Summit-Token"],
        expose_headers=["Content-Disposition", "X-Request-ID"],
        intercept_exceptions=True,
    )

    auth_bp.container = container  # type: ignore[attr-defined]
    admin_bp.container = container  # type: ignore[attr-defined]
    projects_bp.container = container  # type: ignore[attr-defined]
    automation_bp.container = container  # type: ignore[attr-defined]
    ingestion_bp.container = container  # type: ignore[attr-defined]
    analysis_bp.container = container  # type: ignore[attr-defined]
    collaboration_bp.container = container  # type: ignore[attr-defined]
    reports_bp.container = container  # type: ignore[attr-defined]
    verify_bp.container = container  # type: ignore[attr-defined]
    notifications_bp.container = container  # type: ignore[attr-defined]
    subscriptions_bp.container = container  # type: ignore[attr-defined]
    financier_bp.container = container  # type: ignore[attr-defined]
    terminal_bp.container = container  # type: ignore[attr-defined]
    office_bp.container = container  # type: ignore[attr-defined]
    erp_billing_bp.container = container  # type: ignore[attr-defined]
    imports_bp.container = container  # type: ignore[attr-defined]
    ipo_bp.container = container  # type: ignore[attr-defined]
    fx_bp.container = container  # type: ignore[attr-defined]
    markets_bp.container = container  # type: ignore[attr-defined]
    public_markets_bp.container = container  # type: ignore[attr-defined]
    industrias_bp.container = container  # type: ignore[attr-defined]
    public_industrias_bp.container = container  # type: ignore[attr-defined]
    connect_bp.container = container  # type: ignore[attr-defined]
    cron_bp.container = container  # type: ignore[attr-defined]
    telemetry_bp.container = container  # type: ignore[attr-defined]
    validation_bp.container = container  # type: ignore[attr-defined]
    investcontrol_bp.container = container  # type: ignore[attr-defined]
    geo_bp.container = container  # type: ignore[attr-defined]
    marketing_bp.container = container  # type: ignore[attr-defined]
    summit_bp.container = container  # type: ignore[attr-defined]
    ecosystem_bp.container = container  # type: ignore[attr-defined]
    command_center_bp.container = container  # type: ignore[attr-defined]
    customs_bp.container = container  # type: ignore[attr-defined]
    decision_bp.container = container  # type: ignore[attr-defined]
    daas_bp.container = container  # type: ignore[attr-defined]
    gov_impact_bp.container = container  # type: ignore[attr-defined]
    investor_bp.container = container  # type: ignore[attr-defined]
    privacy_bp.container = container  # type: ignore[attr-defined]
    talent_bp.container = container  # type: ignore[attr-defined]
    industrial_bp.container = container  # type: ignore[attr-defined]
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(projects_bp)
    app.register_blueprint(automation_bp)
    app.register_blueprint(ingestion_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(collaboration_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(verify_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(subscriptions_bp)
    app.register_blueprint(financier_bp)
    app.register_blueprint(terminal_bp)
    app.register_blueprint(office_bp)
    app.register_blueprint(erp_billing_bp)
    app.register_blueprint(imports_bp)
    app.register_blueprint(ipo_bp)
    app.register_blueprint(fx_bp)
    app.register_blueprint(markets_bp)
    app.register_blueprint(public_markets_bp)
    app.register_blueprint(industrias_bp)
    app.register_blueprint(public_industrias_bp)
    app.register_blueprint(academia_bp)
    app.register_blueprint(connect_bp)
    app.register_blueprint(cron_bp)
    app.register_blueprint(telemetry_bp)
    app.register_blueprint(validation_bp)
    app.register_blueprint(investcontrol_bp)
    app.register_blueprint(geo_bp)
    app.register_blueprint(marketing_bp)
    app.register_blueprint(summit_bp)
    app.register_blueprint(ecosystem_bp)
    app.register_blueprint(command_center_bp)
    app.register_blueprint(customs_bp)
    app.register_blueprint(decision_bp)
    app.register_blueprint(daas_bp)
    app.register_blueprint(gov_impact_bp)
    app.register_blueprint(investor_bp)
    app.register_blueprint(privacy_bp)
    app.register_blueprint(talent_bp)
    app.register_blueprint(industrial_bp)
    app.register_blueprint(tts_bp)

    register_error_handlers(app)
    register_auth_middleware(app, container.token_service, container.user_repository)

    _req_id_re = re.compile(r"^[A-Za-z0-9._-]{4,64}$")

    @app.before_request
    def _attach_correlation_id():
        incoming = (request.headers.get("X-Request-ID") or "").strip()
        g.request_id = incoming if _req_id_re.match(incoming) else uuid4().hex[:16]

    @app.after_request
    def _apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        req_id = getattr(g, "request_id", None)
        if req_id:
            response.headers.setdefault("X-Request-ID", req_id)
        if request.path.startswith("/api/v1/auth/"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    @app.get("/health")
    def health():
        return jsonify(
            {
                "status": "ok",
                "service": "viabiliza-africa-api",
                "vfta_release": "2026.12",
                "request_id": getattr(g, "request_id", None),
            }
        ), 200

    return app
