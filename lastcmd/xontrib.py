"""xonsh entry point for lastcmd."""

from __future__ import annotations

from .xonsh_integration import (
    enable_xonsh_output_capture,
    record_postcommand,
    xonsh_alias,
)

_MISSING = object()
_ALIASES = ("lastcmd", "lnc")
_previous_aliases = {}
_capture_changed = False
_previous_capture = None
_installed = False


def _default_xsh():
    from xonsh.built_ins import XSH

    return XSH


def _default_events():
    from xonsh.events import events

    return events


def install(xsh=None, events=None) -> dict[str, object]:
    global _capture_changed, _installed, _previous_aliases, _previous_capture

    xsh = xsh or _default_xsh()
    events = events or _default_events()
    if _installed:
        return {}
    _previous_aliases = {name: xsh.aliases.get(name, _MISSING) for name in _ALIASES}
    _capture_changed, _previous_capture = enable_xonsh_output_capture(xsh.env)
    events.on_postcommand(record_postcommand)
    for name in _ALIASES:
        xsh.aliases[name] = xonsh_alias
    _installed = True
    return {}


def uninstall(xsh=None, events=None) -> bool:
    global _installed

    xsh = xsh or _default_xsh()
    events = events or _default_events()
    if not _installed:
        return True
    events.on_postcommand.discard(record_postcommand)
    for name in _ALIASES:
        if xsh.aliases.get(name) is not xonsh_alias:
            continue
        previous = _previous_aliases.get(name, _MISSING)
        if previous is _MISSING:
            del xsh.aliases[name]
        else:
            xsh.aliases[name] = previous
    if _capture_changed and xsh.env.get("XONSH_CAPTURE_ALWAYS") is True:
        xsh.env["XONSH_CAPTURE_ALWAYS"] = _previous_capture
    _installed = False
    return True


def _load_xontrib_(xsh=None) -> dict[str, object]:
    return install(xsh=xsh)


def _unload_xontrib_(xsh=None) -> bool:
    return uninstall(xsh=xsh)
