"""config_loader.py — Loads environment config from connections.yaml with env var substitution."""
import os
import re
import yaml
from pathlib import Path

CONFIG_PATH = Path(__file__).parent.parent / "config" / "connections.yaml"

def _substitute_env_vars(value):
    """Replace ${VAR_NAME} with actual env variable values."""
    if isinstance(value, str):
        pattern = r'\$\{([^}]+)\}'
        def replacer(match):
            var_name = match.group(1)
            return os.environ.get(var_name, f"<{var_name}_NOT_SET>")
        return re.sub(pattern, replacer, value)
    elif isinstance(value, dict):
        return {k: _substitute_env_vars(v) for k, v in value.items()}
    elif isinstance(value, list):
        return [_substitute_env_vars(i) for i in value]
    return value

def load_config(env: str = "dev") -> dict:
    """Load config for a given environment."""
    with open(CONFIG_PATH, "r") as f:
        raw = yaml.safe_load(f)
    envs = raw.get("environments", {})
    if env not in envs:
        raise ValueError(f"Environment '{env}' not found in connections.yaml")
    return _substitute_env_vars(envs[env])

def get_available_envs() -> list:
    with open(CONFIG_PATH, "r") as f:
        raw = yaml.safe_load(f)
    return list(raw.get("environments", {}).keys())
