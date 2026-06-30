"""xonsh-native last command recorder."""

__all__ = ["__version__"]
__version__ = "0.1.0"


def _load_xontrib_(xsh=None, events=None):
    from .xontrib import install

    return install(xsh=xsh, events=events)


def _unload_xontrib_(xsh=None, events=None):
    from .xontrib import uninstall

    return uninstall(xsh=xsh, events=events)
