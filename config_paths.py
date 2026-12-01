import sys
from pathlib import Path


def _launch_directory():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path.cwd()


def config_file(*parts):
    """Return a path under the external config directory beside the launch location."""
    return _launch_directory() / "config" / Path(*parts)


def asset_file(*parts):
    """Return a path under the external assets directory beside the launch location."""
    return _launch_directory() / "assets" / Path(*parts)
