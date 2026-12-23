from flask import Blueprint, g, jsonify, make_response, request
from urllib.parse import urlparse
from marshmallow import ValidationError as MarshmallowValidationError

from app.application.dto.auth_dto import (
    GoogleAuthInput,
    LoginInput,
    PasswordRecoveryInput,
    RefreshTokenInput,
    RegisterUserInput,
    ResetPasswordInput,
    SignupOtpRequestInput,
    SignupOtpResendInput,
    SignupOtpVerifyInput,
    UpdateUserPreferencesInput,
)
from app.di.container import Container
from app.presentation.decorators.rbac import require_auth, require_roles
from app.presentation.schemas.auth_schemas import (
    LoginSchema,
    LogoutSchema,
    PasswordRecoverySchema,
    RefreshTokenSchema,
    RegisterUserSchema,
    ResetPasswordSchema,
    SignupOtpRequestSchema,
    SignupOtpResendSchema,
    SignupOtpVerifySchema,
    UpdateUserPreferencesSchema,
    GoogleAuthSchema,
)
from app.presentation.serializers import to_dict
from app.domain.enums.user_role import UserRole


auth_bp = Blueprint("auth", __name__, url_prefix="/api/v1/auth")

REFRESH_COOKIE_NAME = "va_refresh_token"
REFRESH_COOKIE_PATH = "/api/v1/auth"
REFRESH_COOKIE_MAX_AGE = 60 * 60 * 24 * 7  # 7 dias


def _is_https_request() -> bool:
    proto = (request.headers.get("X-Forwarded-Proto") or "").split(",")[0].strip().lower()
    return bool(request.is_secure or proto == "https")


def _attach_refresh_cookie(payload: dict, status: int):
    """V-SEC-07 Fase 2: emite cookie HttpOnly e omite refresh_token do JSON para clientes web."""
    refresh_tok = payload.get("refresh_token") if isinstance(payload, dict) else None
    out_payload = dict(payload) if isinstance(payload, dict) else payload
    is_web_cookie_client = (
        (request.headers.get("X-Requested-With") or "").strip().lower() == "viabiliza-web"
    )
    if is_web_cookie_client and isinstance(out_payload, dict) and isinstance(refresh_tok, str) and refresh_tok:
        out_payload.pop("refresh_token", None)
    resp = make_response(jsonify(out_payload), status)
    if isinstance(refresh_tok, str) and refresh_tok:
        resp.set_cookie(
            REFRESH_COOKIE_NAME,
            refresh_tok,
            max_age=REFRESH_COOKIE_MAX_AGE,
            path=REFRESH_COOKIE_PATH,
            httponly=True,
            secure=_is_https_request(),
            samesite="Lax",
        )
    return resp


def _clear_refresh_cookie(payload: dict, status: int):
    resp = make_response(jsonify(payload), status)
    resp.set_cookie(
        REFRESH_COOKIE_NAME,
        "",
        max_age=0,
        expires=0,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=_is_https_request(),
        samesite="Lax",
    )
    return resp


def _is_cookie_csrf_safe(container: Container) -> bool:
    """Proteção CSRF para chamadas /refresh autenticadas via cookie HttpOnly."""
    xrw = (request.headers.get("X-Requested-With") or "").strip().lower()
    if xrw in ("xmlhttprequest", "viabiliza-web", "fetch"):
        return True
    origin = (request.headers.get("Origin") or "").strip()
    if origin:
        allowed_origins = {str(o).rstrip("/").lower() for o in (container.config.CORS_ORIGINS or [])}
        if origin.rstrip("/").lower() in allowed_origins:
            return True
        parsed_origin = urlparse(origin)
        if parsed_origin.netloc and parsed_origin.netloc.lower() == request.host.lower():
            return True
    return False


def _client_meta() -> dict:
    return {
        "ip_address": request.remote_addr,
        "user_agent": request.headers.get("User-Agent"),
    }


@auth_bp.post("/login")
def login():
    """UC02 — Fazer login."""
    try:
        data = LoginSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = auth_bp.container  # type: ignore[attr-defined]
    result = container.login_use_case.execute(
        LoginInput(
            email=data["email"],
            password=data["password"],
            **_client_meta(),
        )
    )
    return _attach_refresh_cookie(to_dict(result), 200)


@auth_bp.get("/registration/config")
def registration_config():
    """Configuração pública de registo (modo, termos)."""
    container: Container = auth_bp.container  # type: ignore[attr-defined]
    return jsonify(container.registration_policy_service.public_config()), 200


@auth_bp.get("/registration/status")
def registration_status():
    """Estado de aprovação — polling em tempo real (página pending-approval)."""
    email = (request.args.get("email") or "").strip()
    if not email:
        return jsonify(
            {"error": {"code": "validation_error", "message": "Email em falta"}}
        ), 400

    container: Container = auth_bp.container  # type: ignore[attr-defined]
    result = container.get_registration_status_use_case.execute(
        email=email,
        ip_address=request.remote_addr,
    )
    return jsonify(result), 200


@auth_bp.get("/google/config")
def google_auth_config():
    """Configuração pública para o botão Google no frontend."""
    container: Container = auth_bp.container  # type: ignore[attr-defined]
    config = container.config
    enabled = bool(config.GOOGLE_CLIENT_ID and config.GOOGLE_CLIENT_SECRET)
    return jsonify(
        {
            "enabled": enabled,
            "client_id": config.GOOGLE_CLIENT_ID if enabled else None,
        }
    ), 200


@auth_bp.post("/google")
def google_auth():
    """Login ou registo via Google OAuth."""
    try:
        data = GoogleAuthSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    if not data.get("credential") and not data.get("code"):
        return jsonify(
            {"error": {"code": "validation_error", "message": "Credencial Google em falta"}}
        ), 400

    container: Container = auth_bp.container  # type: ignore[attr-defined]
    result, is_new_user = container.google_auth_use_case.execute(
        GoogleAuthInput(
            credential=data.get("credential"),
            code=data.get("code"),
            terms_accepted=bool(data.get("terms_accepted")),
            terms_version=data.get("terms_version"),
            **_client_meta(),
        )
    )
    payload = to_dict(result)
    payload["is_new_user"] = is_new_user
    return _attach_refresh_cookie(payload, 201 if is_new_user else 200)


@auth_bp.post("/signup/request-otp")
def request_signup_otp():
    """Registo público — envia código OTP por email."""
    try:
        data = SignupOtpRequestSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = auth_bp.container  # type: ignore[attr-defined]
    result = container.request_signup_otp_use_case.execute(
        SignupOtpRequestInput(
            email=data["email"],
            password=data["password"],
            full_name=data["full_name"],
            terms_accepted=bool(data.get("terms_accepted")),
            terms_version=data.get("terms_version"),
            **_client_meta(),
        )
    )
    return jsonify(result), 200


@auth_bp.post("/signup/verify-otp")
def verify_signup_otp():
    """Registo público — valida OTP, cria conta e inicia sessão."""
    try:
        data = SignupOtpVerifySchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = auth_bp.container  # type: ignore[attr-defined]
    if request.remote_addr:
        container.auth_rate_limiter.check("verify_otp_ip", request.remote_addr)
    container.auth_rate_limiter.check("verify_otp_email", data["email"])
    result = container.verify_signup_otp_use_case.execute(
        SignupOtpVerifyInput(
            email=data["email"],
            code=data["code"],
            terms_accepted=bool(data.get("terms_accepted")),
            terms_version=data.get("terms_version"),
            **_client_meta(),
        )
    )
    return _attach_refresh_cookie(to_dict(result), 201)


@auth_bp.post("/signup/resend-otp")
def resend_signup_otp():
    """Reenvia código OTP de registo."""
    try:
        data = SignupOtpResendSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = auth_bp.container  # type: ignore[attr-defined]
    if request.remote_addr:
        container.auth_rate_limiter.check("resend_otp_ip", request.remote_addr)
    container.auth_rate_limiter.check("resend_otp_email", data["email"])
    result = container.resend_signup_otp_use_case.execute(
        SignupOtpResendInput(email=data["email"], **_client_meta())
    )
    return jsonify(result), 200


@auth_bp.post("/register")
@require_roles(UserRole.ADMIN)
def register_user():
    """UC01 — Registar novo utilizador (Administrador)."""
    try:
        data = RegisterUserSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = auth_bp.container  # type: ignore[attr-defined]
    result = container.register_user_use_case.execute(
        RegisterUserInput(
            email=data["email"],
            password=data["password"],
            full_name=data["full_name"],
            role=data["role"],
            bank_code=data.get("bank_code"),
            admin_user_id=g.current_user.id,
            **_client_meta(),
        )
    )
    return _attach_refresh_cookie(to_dict(result), 201)


@auth_bp.post("/recover-password")
def recover_password():
    """UC03 — Solicitar recuperação de palavra-passe."""
    try:
        data = PasswordRecoverySchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = auth_bp.container  # type: ignore[attr-defined]
    if request.remote_addr:
        container.auth_rate_limiter.check("recover_pw_ip", request.remote_addr)
    container.auth_rate_limiter.check("recover_pw_email", data["email"])
    result = container.recover_password_use_case.execute(
        PasswordRecoveryInput(email=data["email"], **_client_meta())
    )
    return jsonify(result), 200


@auth_bp.post("/reset-password")
def reset_password():
    """UC03 — Redefinir palavra-passe com token."""
    try:
        data = ResetPasswordSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = auth_bp.container  # type: ignore[attr-defined]
    if request.remote_addr:
        container.auth_rate_limiter.check("reset_pw_ip", request.remote_addr)
    result = container.reset_password_use_case.execute(
        ResetPasswordInput(
            token=data["token"],
            new_password=data["new_password"],
            **_client_meta(),
        )
    )
    return jsonify(result), 200


@auth_bp.post("/refresh")
def refresh_token():
    """Renovar access token (dual-mode: JSON body ou cookie HttpOnly com verificação CSRF)."""
    try:
        data = RefreshTokenSchema().load(request.get_json(silent=True) or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = auth_bp.container  # type: ignore[attr-defined]
    body_token = (data.get("refresh_token") or "").strip() if isinstance(data.get("refresh_token"), str) else ""
    cookie_token = (request.cookies.get(REFRESH_COOKIE_NAME) or "").strip()
    if body_token:
        eff_token = body_token
    elif cookie_token:
        if not _is_cookie_csrf_safe(container):
            return jsonify(
                {
                    "error": {
                        "code": "csrf_check_failed",
                        "message": "Cabeçalho de protecção CSRF ou origem autorizada em falta.",
                    }
                }
            ), 403
        eff_token = cookie_token
    else:
        return jsonify(
            {
                "error": {
                    "code": "validation_error",
                    "details": {"refresh_token": ["Missing data for required field."]},
                }
            }
        ), 400

    result = container.refresh_token_use_case.execute(
        RefreshTokenInput(refresh_token=eff_token, **_client_meta())
    )
    return _attach_refresh_cookie(to_dict(result), 200)


@auth_bp.post("/logout")
@require_auth
def logout():
    """Terminar sessão e revogar refresh token."""
    try:
        data = LogoutSchema().load(request.get_json(silent=True) or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = auth_bp.container  # type: ignore[attr-defined]
    eff_token = data.get("refresh_token") or request.cookies.get(REFRESH_COOKIE_NAME)
    result = container.logout_use_case.execute(
        user_id=g.current_user.id,
        refresh_token=eff_token,
        **_client_meta(),
    )
    return _clear_refresh_cookie(result, 200)


@auth_bp.get("/me")
@require_auth
def get_current_user():
    """Perfil do utilizador autenticado (inclui escopo administrativo por Direcção/País)."""
    container: Container = auth_bp.container  # type: ignore[attr-defined]
    result = container.get_current_user_use_case.execute(g.current_user.id)
    out = to_dict(result)
    if isinstance(out, dict):
        out["admin_scope"] = container.admin_scope_service.resolve_scope(g.current_user)
    return jsonify(out), 200


@auth_bp.patch("/me/preferences")
@require_auth
def update_user_preferences():
    """Actualizar preferências do utilizador (moeda de exibição)."""
    try:
        data = UpdateUserPreferencesSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = auth_bp.container  # type: ignore[attr-defined]
    result = container.update_user_preferences_use_case.execute(
        UpdateUserPreferencesInput(
            user_id=g.current_user.id,
            preferred_currency=data["preferred_currency"],
            **_client_meta(),
        )
    )
    return jsonify(to_dict(result)), 200
