"""The desktop bridge (plan 33): the window calls the app in-process, with no server and no
port. ``main.build_host`` wires it; ``app.desktop`` shows it."""

from app.api.bridge.host import EXPORT_NAME, Host

__all__ = ["EXPORT_NAME", "Host"]
