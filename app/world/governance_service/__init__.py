"""Self-rule: proposals, votes, laws, offices and the Clerk (doc 05 section 7)."""

from app.world.governance_service.service import GovernanceManager

__all__ = ["GovernanceManager", "get_governance_manager"]

_manager = GovernanceManager()


def get_governance_manager() -> GovernanceManager:
    return _manager
