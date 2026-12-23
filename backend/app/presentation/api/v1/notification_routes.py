from uuid import UUID

from flask import Blueprint, Response, g, jsonify, request, stream_with_context
import json
import time

from marshmallow import ValidationError as MarshmallowValidationError

from app.di.container import Container
from app.presentation.decorators.rbac import require_auth
from app.presentation.schemas.notification_schemas import MarkChatReadSchema, PresenceHeartbeatSchema


notifications_bp = Blueprint("notifications", __name__, url_prefix="/api/v1")


@notifications_bp.get("/notifications")
@require_auth
def list_notifications():
    container: Container = notifications_bp.container  # type: ignore[attr-defined]
    try:
        limit = max(1, min(int(request.args.get("limit", 40)), 200))
        offset = max(0, int(request.args.get("offset", 0)))
    except (ValueError, TypeError):
        return jsonify({"error": {"code": "validation_error", "message": "Parâmetros de paginação inválidos"}}), 400
    result = container.list_notifications_use_case.execute(
        user_id=g.current_user.id,
        limit=limit,
        offset=offset,
        unread_only=request.args.get("unread_only", "false").lower() == "true",
    )
    return jsonify(result), 200


@notifications_bp.patch("/notifications/<uuid:notification_id>/read")
@require_auth
def mark_notification_read(notification_id: UUID):
    container: Container = notifications_bp.container  # type: ignore[attr-defined]
    result = container.mark_notification_read_use_case.execute(
        user_id=g.current_user.id,
        notification_id=notification_id,
    )
    return jsonify(result), 200


@notifications_bp.post("/notifications/read-all")
@require_auth
def mark_all_notifications_read():
    container: Container = notifications_bp.container  # type: ignore[attr-defined]
    result = container.mark_all_notifications_read_use_case.execute(user_id=g.current_user.id)
    return jsonify(result), 200


@notifications_bp.get("/projects/<uuid:project_id>/chat/poll")
@require_auth
def poll_chat(project_id: UUID):
    container: Container = notifications_bp.container  # type: ignore[attr-defined]
    after_id = request.args.get("after_id")
    parsed_after: UUID | None = None
    if after_id:
        try:
            parsed_after = UUID(after_id)
        except ValueError:
            return jsonify({"error": {"code": "validation_error", "message": "after_id inválido"}}), 400
    result = container.poll_chat_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        after_id=parsed_after,
    )
    return jsonify(result), 200


@notifications_bp.post("/projects/<uuid:project_id>/chat/read")
@require_auth
def mark_chat_read(project_id: UUID):
    try:
        data = MarkChatReadSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = notifications_bp.container  # type: ignore[attr-defined]
    result = container.mark_chat_read_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        message_id=data.get("message_id"),
    )
    return jsonify(result), 200


@notifications_bp.post("/projects/<uuid:project_id>/chat/presence")
@require_auth
def chat_presence_heartbeat(project_id: UUID):
    try:
        PresenceHeartbeatSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = notifications_bp.container  # type: ignore[attr-defined]
    result = container.chat_presence_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
    )
    return jsonify(result), 200


@notifications_bp.get("/projects/<uuid:project_id>/chat/stream")
@require_auth
def chat_stream(project_id: UUID):
    """SSE — novas mensagens e presença (fallback auth via query token)."""
    container: Container = notifications_bp.container  # type: ignore[attr-defined]
    after_id = request.args.get("after_id")
    initial_last_id: UUID | None = None
    if after_id:
        try:
            initial_last_id = UUID(str(after_id).strip())
        except (ValueError, TypeError):
            return jsonify({"error": {"code": "validation_error", "message": "Parâmetro 'after_id' inválido (UUID esperado)."}}), 400

    # V-PERF-01: limitar hold de conexão em workers sync (máx ~10s em vez de 240s)
    # para não esgotar workers Gunicorn; EventSource reconecta automaticamente com Last-Event-ID / after_id.
    max_polls = 5
    poll_interval_s = 2

    def generate():
        last_id = initial_last_id
        for poll_idx in range(max_polls):
            result = container.poll_chat_use_case.execute(
                actor_id=g.current_user.id,
                project_id=project_id,
                after_id=last_id,
            )
            if result.get("messages"):
                for msg in result["messages"]:
                    if last_id is None or msg["id"] != str(last_id):
                        last_id = UUID(msg["id"])
                yield f"data: {json.dumps(result)}\n\n"
                return
            yield ": keepalive\n\n"
            if poll_idx < max_polls - 1:
                time.sleep(poll_interval_s)

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
