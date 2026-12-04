"""The nine prompt layers, diary, soul, to-do and self-care (from HyenaBot)."""

from app.mind.social_service.service import SocialManager

__all__ = ["SocialManager", "get_social_manager"]

_manager = SocialManager()


def get_social_manager() -> SocialManager:
    return _manager
