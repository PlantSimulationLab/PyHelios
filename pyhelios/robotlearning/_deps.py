"""Optional dependencies of pyhelios.robotlearning, imported only when used."""

import importlib


def require(module_name: str, purpose: str):
    """Import an optional module, or raise an ImportError naming the extra that provides it."""
    try:
        return importlib.import_module(module_name)
    except ImportError as e:
        raise ImportError(
            f"{purpose} needs the '{module_name}' package, which is not installed. "
            f"Install PyHelios's robot learning extras with:\n"
            f"  pip install pyhelios3d[rl]"
        ) from e
