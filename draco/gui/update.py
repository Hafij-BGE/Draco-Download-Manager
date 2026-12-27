"""The pop-up that offers a new version."""

import time

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402

from .. import __version__, updater  # noqa: E402
from .dialogs import Dialog  # noqa: E402


def check(app, asked=False):
    """At start (once a day), or `asked` for in Options."""
    settings = app.settings
    if not asked and not (settings.get("check_updates", True) and updater.due(settings.get("update_last_check", 0))):
        return

    def checked():
        settings["update_last_check"] = time.time()
        settings.save()

    def found(release):
        if asked or release["version"] != settings.get("update_skipped"):
            UpdateDialog(app, release)

    updater.check_async(__version__, found, checked,
                        none=(lambda: app.window.toast("Reefora Fetch is up to date")) if asked else None,
                        failed=(lambda: app.window.toast("Could not check for a new version")) if asked else None)


class UpdateDialog(Dialog):
    def __init__(self, app, release):
        super().__init__(app, "New version", 480)
        self.release = release
        self.body.append(self._text(f"Reefora Fetch {release['version']} is available", "title-3"))
        self.body.append(self._text(f"You have {__version__}.", "dim-label"))
        for note in release["notes"]:
            self.body.append(self._text("•  " + note))
        self.state = self._text("")
        self.state.set_visible(False)
        self.body.append(self.state)
        self.skip = self.button("Skip this version", self._skip)
        self.later = self.button("Later", self.close)
        can = updater.installable(release)
        self.go = self.button("Update" if can else "Open download page", self._install if can else self._open,
                              suggested=True)
        self.finish()
        self.go.grab_focus()

    @staticmethod
    def _text(text, css=None):
        label = Gtk.Label(label=text, wrap=True, xalign=0)
        if css:
            label.add_css_class(css)
        return label

    def _skip(self):
        self.app.settings["update_skipped"] = self.release["version"]
        self.app.settings.save()
        self.close()

    def _open(self):
        Gtk.UriLauncher(uri=self.release["page"]).launch(self, None, None)
        self.close()

    def _say(self, text):
        self.state.set_label(text)
        self.state.set_visible(True)

    def _install(self):
        self._say("Downloading and installing…")
        for b in (self.skip, self.later, self.go):
            b.set_sensitive(False)
        updater.install_async(self.release, self._installed)

    def _installed(self, error):
        self.later.set_sensitive(True)
        if error:
            self._say(f"Update failed: {error}")
            self.go.set_sensitive(True)
            return
        self._say("The update is installed. Quit Reefora Fetch and open it again to use it.")
        self.skip.set_visible(False)
        self.go.set_visible(False)
        self.later.set_label("Close")
