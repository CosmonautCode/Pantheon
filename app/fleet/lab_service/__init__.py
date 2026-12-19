"""The Lab: the same world played several times, to answer a question (plan 39, feature 19)."""

from app.fleet.lab_service.models import Arm, LabSpec
from app.fleet.lab_service.service import LabManager

__all__ = ["Arm", "LabManager", "LabSpec", "get_lab_manager"]

_manager = LabManager()


def get_lab_manager() -> LabManager:
    return _manager
