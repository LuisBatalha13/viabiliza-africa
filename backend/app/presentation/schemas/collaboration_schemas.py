from marshmallow import Schema, fields, validate

from app.domain.enums.task_status import TaskStatus


_PHASE_GATES = ("conceptual_pip", "detailed_pip", "execution", "commissioning")


class CreateTaskSchema(Schema):
    title = fields.String(required=True, validate=validate.Length(min=1, max=200))
    description = fields.String(required=False, allow_none=True)
    assignee_id = fields.UUID(required=False, allow_none=True)
    due_date = fields.Date(required=False, allow_none=True)
    wbs_code = fields.String(required=False, allow_none=True, validate=validate.Length(max=32))
    duration_days = fields.Float(required=False, validate=validate.Range(min=0.5, max=3650))
    optimistic_days = fields.Float(required=False, allow_none=True, validate=validate.Range(min=0.5, max=3650))
    most_likely_days = fields.Float(required=False, allow_none=True, validate=validate.Range(min=0.5, max=3650))
    pessimistic_days = fields.Float(required=False, allow_none=True, validate=validate.Range(min=0.5, max=3650))
    raci_responsible = fields.String(required=False, allow_none=True, validate=validate.Length(max=160))
    raci_accountable = fields.String(required=False, allow_none=True, validate=validate.Length(max=160))
    raci_consulted = fields.String(required=False, allow_none=True, validate=validate.Length(max=160))
    raci_informed = fields.String(required=False, allow_none=True, validate=validate.Length(max=160))
    phase_gate = fields.String(required=False, validate=validate.OneOf(_PHASE_GATES))
    budget_allocation = fields.Float(required=False, validate=validate.Range(min=0))


class UpdateTaskSchema(Schema):
    title = fields.String(required=False, validate=validate.Length(min=1, max=200))
    description = fields.String(required=False, allow_none=True)
    assignee_id = fields.UUID(required=False, allow_none=True)
    due_date = fields.Date(required=False, allow_none=True)
    wbs_code = fields.String(required=False, allow_none=True, validate=validate.Length(max=32))
    duration_days = fields.Float(required=False, validate=validate.Range(min=0.5, max=3650))
    optimistic_days = fields.Float(required=False, allow_none=True, validate=validate.Range(min=0.5, max=3650))
    most_likely_days = fields.Float(required=False, allow_none=True, validate=validate.Range(min=0.5, max=3650))
    pessimistic_days = fields.Float(required=False, allow_none=True, validate=validate.Range(min=0.5, max=3650))
    raci_responsible = fields.String(required=False, allow_none=True, validate=validate.Length(max=160))
    raci_accountable = fields.String(required=False, allow_none=True, validate=validate.Length(max=160))
    raci_consulted = fields.String(required=False, allow_none=True, validate=validate.Length(max=160))
    raci_informed = fields.String(required=False, allow_none=True, validate=validate.Length(max=160))
    phase_gate = fields.String(required=False, validate=validate.OneOf(_PHASE_GATES))
    budget_allocation = fields.Float(required=False, validate=validate.Range(min=0))


class MoveTaskSchema(Schema):
    status = fields.String(
        required=True,
        validate=validate.OneOf(TaskStatus.values()),
    )
    position = fields.Integer(required=False, validate=validate.Range(min=0))


class CreateTaskDependencySchema(Schema):
    predecessor_task_id = fields.UUID(required=True)
    successor_task_id = fields.UUID(required=True)


class SendChatMessageSchema(Schema):
    content = fields.String(
        required=True,
        validate=validate.Length(min=1, max=5000),
    )
