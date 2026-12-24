"""What's new: the release list that ships with the app, and when to show it.

The list is `draco/changelog.json`, newest release first. Every new version adds its entry there first.
"""

import json
import time
from pathlib import Path

from . import __version__

CHANGELOG_FILE = Path(__file__).resolve().parent / "changelog.json"
LABELS = ("New", "Improved", "Fixed", "Removed")
SHOWN_RELEASES = 4
NEW_TAG_SECONDS = 3 * 24 * 3600


def releases(version=__version__, path=CHANGELOG_FILE):
    """The installed version and the three releases before it, newest first."""
    entries = json.loads(Path(path).read_text(encoding="utf-8"))
    start = next((i for i, r in enumerate(entries) if r["version"] == version), 0)
    return entries[start:start + SHOWN_RELEASES]


def was_used_before():
    """True when an earlier version has left settings or data here.

    Versions before 1.10.0 did not store which version ran last. Call this before the app writes anything.
    """
    from . import native
    from .config import DOWNLOADS_FILE, SETTINGS_FILE
    return any(p.exists() for p in (SETTINGS_FILE, DOWNLOADS_FILE, native.host_script_path()))


def is_pending(settings, used_before, version=__version__):
    """True when the window should open by itself. A brand-new install only stores its version."""
    last = settings.get("last_seen_version")
    if last == version:
        return False
    if last or used_before:
        return True
    mark_seen(settings, version)
    return False


def mark_seen(settings, version=__version__, now=None):
    """Stores the version, and the time from which the NEW tags are counted."""
    settings["last_seen_version"] = version
    settings["last_seen_since"] = time.time() if now is None else now
    settings.save()


def show_new_tags(settings, version=__version__, now=None):
    """The latest release has red NEW tags for three days after its first start."""
    if settings.get("last_seen_version") != version:
        return False
    age = (time.time() if now is None else now) - (settings.get("last_seen_since") or 0)
    return 0 <= age < NEW_TAG_SECONDS
