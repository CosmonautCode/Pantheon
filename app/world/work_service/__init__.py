"""Work, skills, treating and teaching (doc 04)."""

from app.world.work_service.service import WorkManager

__all__ = ["WorkManager", "get_work_manager"]

_manager = WorkManager()


def get_work_manager() -> WorkManager:
    return _manager
