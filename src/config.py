"""
Configuration loader.
Reads personal info from .env and preferences from preferences.yaml.
Auto-creates missing directories (profile/, output/).
"""

import os
import sys

import yaml
from dotenv import dotenv_values

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Directories that should exist at runtime
_RUNTIME_DIRS = [
    os.path.join(_PROJECT_ROOT, "profile"),
    os.path.join(_PROJECT_ROOT, "output"),
    os.path.join(_PROJECT_ROOT, "output", "general"),
    os.path.join(_PROJECT_ROOT, "output", "applications"),
]


def _ensure_dirs():
    """Create runtime directories if they don't exist."""
    for d in _RUNTIME_DIRS:
        os.makedirs(d, exist_ok=True)


def load_env():
    """Load personal info from .env file.

    Returns a dict with keys: FULL_NAME, EMAIL, PHONE, LOCATION, LINKEDIN, GITHUB, etc.
    Raises SystemExit with helpful message if .env is missing.
    """
    env_path = os.path.join(_PROJECT_ROOT, ".env")
    if not os.path.exists(env_path):
        example_path = os.path.join(_PROJECT_ROOT, ".env.example")
        print(
            "ERROR: .env file not found.\n"
            f"  Copy the example:  cp {example_path} {env_path}\n"
            "  Then fill in your personal details.",
            file=sys.stderr,
        )
        sys.exit(1)

    env = dotenv_values(env_path)

    # Validate required fields
    required = ["FULL_NAME", "EMAIL", "PHONE", "LOCATION"]
    missing = [k for k in required if not env.get(k)]
    if missing:
        print(
            f"ERROR: Missing required fields in .env: {', '.join(missing)}\n"
            "  See .env.example for the expected format.",
            file=sys.stderr,
        )
        sys.exit(1)

    return env


def load_preferences():
    """Load preferences from preferences.yaml (optional).

    Returns a dict with defaults if the file doesn't exist.
    """
    prefs_path = os.path.join(_PROJECT_ROOT, "preferences.yaml")
    defaults = {
        "template": "professional",
        "output_formats": ["pdf"],
        "max_experience_bullets": 9,
        "max_projects": 3,
        "include_summary": True,
        "include_skills": True,
    }

    if not os.path.exists(prefs_path):
        return defaults

    with open(prefs_path, "r", encoding="utf-8") as f:
        user_prefs = yaml.safe_load(f) or {}

    defaults.update(user_prefs)
    return defaults


def load_config():
    """Load all configuration: .env + preferences.yaml + ensure directories.

    Returns (env_dict, preferences_dict).
    """
    _ensure_dirs()
    env = load_env()
    prefs = load_preferences()
    return env, prefs


def project_root():
    """Return the project root directory."""
    return _PROJECT_ROOT


def build_contact_string(env):
    """Build a contact string from .env fields for PDF header.

    Format: Location  •  email  •  phone  •  linkedin  •  github
    """
    parts = [env.get("LOCATION", ""), env.get("EMAIL", ""), env.get("PHONE", "")]
    if env.get("LINKEDIN"):
        parts.append(env["LINKEDIN"])
    if env.get("GITHUB"):
        parts.append(env["GITHUB"])
    return "  \u2022  ".join(p for p in parts if p)
