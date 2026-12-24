"""The What's new window: one card per release, the latest open and the older ones collapsed."""

from datetime import date

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Pango  # noqa: E402

from .. import __version__, whatsnew  # noqa: E402
from . import util  # noqa: E402
from .dialogs import Dialog  # noqa: E402


class WhatsNewDialog(Dialog):
    def __init__(self, app):
        super().__init__(app, "What's new", 560, 620)
        self.set_transient_for(app.window)     # it follows the main window, so it never opens behind it
        self.connect("close-request", self._closed)
        tags = whatsnew.show_new_tags(app.settings)
        cards = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_end=12)
        for i, release in enumerate(whatsnew.releases()):
            cards.append(self._card(release, latest=i == 0, tags=tags and i == 0))
        scroll = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER, child=cards)
        self.body.append(scroll)
        close = self.button("Close", self.close, suggested=True)
        self.finish()
        close.grab_focus()

    def _closed(self, *_):
        self.app.whats_new_window = None
        return False

    def _card(self, release, latest, tags):
        head = Gtk.Box(spacing=10, margin_start=6)
        title = util.label(f"Version {release['version']}", css=["wn-version"])
        title.set_hexpand(True)
        head.append(title)
        if release["version"] == __version__:
            head.append(util.label("Installed", css=["wn-installed"], ellipsize=False))
        day = date.fromisoformat(release["date"])
        head.append(util.label(f"{day.day} {day:%b %Y}", css=["dim-label"], ellipsize=False))

        rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_top=12)
        for kind, text in release["changes"]:
            row = Gtk.Box(spacing=10)
            label = util.label(kind, css=["wn-label", f"wn-{kind.lower()}"], ellipsize=False)
            label.set_xalign(0.5)
            label.set_size_request(76, -1)
            label.set_valign(Gtk.Align.START)
            row.append(label)
            line = Gtk.Label(label=text, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, xalign=0, hexpand=True)
            row.append(line)
            if tags:
                tag = util.label("NEW", css=["wn-tag"], ellipsize=False)
                tag.set_valign(Gtk.Align.START)
                row.append(tag)
            rows.append(row)

        card = Gtk.Expander(label_widget=head, child=rows, expanded=latest)
        head.set_hexpand(True)
        card.add_css_class("wn-card")
        return card
