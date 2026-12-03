"""Elegibilidade comercial do módulo autónomo ViabilizA+ IPO & Corporate Valuation."""

from __future__ import annotations

from app.application.services.subscription_service import SubscriptionService
from app.domain.entities.user import User
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import ValidationError
from app.domain.repositories.admin_config_repository import ISubscriptionRepository


class IpoEntitlementService:
    """Garante acesso exclusivo a utilizadores com o módulo IPO activo (add-on/plano ipo_advisory, Enterprise ou Admin)."""

    def __init__(
        self,
        subscription_repository: ISubscriptionRepository,
        subscription_service: SubscriptionService,
    ) -> None:
        self._subs_repo = subscription_repository
        self._subs = subscription_service

    def has_ipo_access(self, user: User) -> bool:
        if user.role == UserRole.ADMIN:
            return True
        plan = self._subs.get_user_plan(user.id)
        features = plan.features or {}
        if features.get("ipo_valuation_module") or plan.code in ("ipo_advisory", "enterprise"):
            sub = self._subs_repo.find_active_subscription(user.id)
            return sub is not None
        return False

    def ensure_can_access_ipo(self, user: User) -> None:
        if user.role == UserRole.ADMIN:
            return
        plan = self._subs.get_user_plan(user.id)
        features = plan.features or {}
        if not (features.get("ipo_valuation_module") or plan.code in ("ipo_advisory", "enterprise")):
            raise ValidationError(
                "O módulo autónomo ViabilizA+ IPO & Corporate Valuation é comercializado à parte "
                "(subscrição IPO Advisory ou plano Enterprise). Active em /planos."
            )
        if self._subs_repo.find_active_subscription(user.id) is None:
            raise ValidationError(
                "Subscrição IPO Advisory / Enterprise sem activação financeira confirmada. "
                "Conclua o pagamento em /planos."
            )
