# SPDX-License-Identifier: MPL-2.0
"""Bento licence page for the settings category ``license`` (Bento 0.8.0, D114 G3).

`LicenseView` shows what `glide_shell.licensing.Entitlements` decided: the
current tier, the reason when a licence was rejected, licensee and expiry, and
which premium features are covered. It never decides anything itself and never
claims a purchase: there is no buy button, no price and no activation without a
verified licence document. Free features are not listed as premium.

Actions call host callbacks only: ``on_import()`` (host picks a file, reads it
and calls ``entitlements.load``) and ``on_remove()``. The view follows the
entitlements through `Entitlements.subscribe` and rebuilds itself.

`license_pages(entitlements, ...)` returns ``{"license": factory}`` for
`SettingsView(pages=...)`.
"""
from __future__ import annotations

import datetime as _dt
import tkinter as tk

from glide_shell.text_fit import follow_width

from .card import BentoCard
from .charts import BentoTable
from .components import BentoActions
from .specs import BentoCardSpec

TEXTS = {
    "en": {
        "status_heading": "Licence status",
        "features_heading": "Premium features",
        "tier": {"free": "Free", "premium": "Premium", "ecosystem_premium": "Ecosystem Premium",
                 "development": "Development licence"},
        "free_note": "Every feature available today stays free. Premium only adds features.",
        "licensee": "Licensed to",
        "expires": "Valid until",
        "no_expiry": "No expiry date",
        "rejected": "The licence file could not be accepted: {reason}.",
        "reasons": {"bad_signature": "signature not valid", "unknown_key": "issued with an unknown key",
                    "other_product": "issued for another product", "expired": "expired",
                    "not_yet_valid": "not valid yet", "development_not_allowed": "development licences are not accepted here",
                    "malformed": "file is not a licence"},
        "feature_column": "Feature", "state_column": "Status",
        "included": "Included", "not_included": "Not included",
        "no_premium": "This app has no premium features yet.",
        "import": "Import licence file", "remove": "Remove licence",
        "limits": "Checked offline on this device. No account, no network connection.",
    },
    "de": {
        "status_heading": "Lizenzstatus",
        "features_heading": "Premium-Funktionen",
        "tier": {"free": "Kostenlos", "premium": "Premium", "ecosystem_premium": "Ecosystem Premium",
                 "development": "Entwicklungslizenz"},
        "free_note": "Alle heute verfügbaren Funktionen bleiben kostenlos. Premium ergänzt nur Funktionen.",
        "licensee": "Lizenziert für",
        "expires": "Gültig bis",
        "no_expiry": "Ohne Ablaufdatum",
        "rejected": "Die Lizenzdatei konnte nicht übernommen werden: {reason}.",
        "reasons": {"bad_signature": "Signatur ungültig", "unknown_key": "mit unbekanntem Schlüssel ausgestellt",
                    "other_product": "für ein anderes Produkt ausgestellt", "expired": "abgelaufen",
                    "not_yet_valid": "noch nicht gültig", "development_not_allowed": "Entwicklungslizenzen werden hier nicht angenommen",
                    "malformed": "Datei ist keine Lizenz"},
        "feature_column": "Funktion", "state_column": "Status",
        "included": "Enthalten", "not_included": "Nicht enthalten",
        "no_premium": "Diese App hat noch keine Premium-Funktionen.",
        "import": "Lizenzdatei importieren", "remove": "Lizenz entfernen",
        "limits": "Geprüft offline auf diesem Gerät. Kein Konto, keine Netzverbindung.",
    },
}


def _texts(language, texts):
    base = dict(TEXTS["de" if language == "de" else "en"])
    base.update(texts or {})
    return base


def _date(epoch):
    return _dt.datetime.fromtimestamp(epoch, tz=_dt.timezone.utc).strftime("%Y-%m-%d")


class LicenseView(tk.Frame):
    def __init__(self, master, context, entitlements, *, language="en", feature_labels=None,
                 on_import=None, on_remove=None, texts=None):
        super().__init__(master, bg=context.resolve_color("canvas_bg"), highlightthickness=0, bd=0)
        self.context = context
        self.entitlements = entitlements
        self.language = language
        self.feature_labels = dict(feature_labels or {})
        self.on_import = on_import
        self.on_remove = on_remove
        self.texts = _texts(language, texts)
        self.status_card = self.features_card = self.actions = None
        self.tier_label = self.reason_label = None
        self.features_table = None
        self._unsubscribe = entitlements.subscribe(lambda _e: self.after_idle(self._rebuild))
        self.bind("<Destroy>", self._on_destroy, add="+")
        self._build()

    # --- state --------------------------------------------------------------
    def status_text(self):
        return self.texts["tier"].get(self.entitlements.tier, self.entitlements.tier)

    def reason_text(self):
        verdict = self.entitlements.verdict
        if verdict.valid or verdict.reason == "no_license":
            return ""
        key = "malformed" if verdict.reason.startswith("malformed") else verdict.reason
        return self.texts["rejected"].format(reason=self.texts["reasons"].get(key, key))

    def feature_rows(self):
        rows = []
        for index, feature in enumerate(sorted(self.entitlements.premium_features)):
            ok = self.entitlements.is_entitled(feature)
            rows.append({"id": f"feature-{index}", "feature": self.feature_labels.get(feature, feature),
                         "state": self.texts["included" if ok else "not_included"]})
        return rows

    # --- build --------------------------------------------------------------
    def _label(self, parent, text, role="text_primary", **kw):
        lbl = tk.Label(parent, text=text, anchor="w", justify="left",
                       bg=self.context.resolve_color("card_bg"), fg=self.context.resolve_color(role), **kw)
        follow_width(lbl)
        lbl.pack(fill="x", pady=(0, 4))
        return lbl

    def _build(self):
        ctx = self.context
        self.status_card = BentoCard(self, context=ctx, spec=BentoCardSpec("license-status",
                                                                           title=self.texts["status_heading"], span=2))
        self.status_card.pack(fill="x")
        body = self.status_card.body
        self.tier_label = self._label(body, self.status_text(), "accent")
        verdict = self.entitlements.verdict
        lic = verdict.license if verdict.valid else None
        if lic is not None:
            if lic.licensee:
                self._label(body, f"{self.texts['licensee']}: {lic.licensee}")
            self._label(body, f"{self.texts['expires']}: {_date(lic.expires_at)}" if lic.expires_at
                        else self.texts["no_expiry"], "text_muted")
        reason = self.reason_text()
        self.reason_label = self._label(body, reason, "danger") if reason else None
        self._label(body, self.texts["free_note"], "text_muted")
        self._label(body, self.texts["limits"], "text_muted")
        actions = []
        if self.on_import is not None:
            actions.append((self.texts["import"], self.on_import, "accent"))
        if self.on_remove is not None and lic is not None:
            actions.append((self.texts["remove"], self.on_remove, "button_bg"))
        if actions:
            self.actions = BentoActions(body, ctx, actions=actions)
            self.actions.pack(fill="x", pady=(6, 0))

        self.features_card = BentoCard(self, context=ctx, spec=BentoCardSpec("license-features",
                                                                             title=self.texts["features_heading"], span=2))
        self.features_card.pack(fill="x", pady=(ctx.tokens.gap_default, 0))
        rows = self.feature_rows()
        if rows:
            self.features_table = BentoTable(self.features_card.body, ctx, columns=[
                ("feature", self.texts["feature_column"], "text"),
                ("state", self.texts["state_column"], "text")], rows=rows)
            self.features_table.pack(fill="x")
        else:
            self._label(self.features_card.body, self.texts["no_premium"], "text_muted")

    def _rebuild(self):
        if not self.winfo_exists():
            return
        for child in self.winfo_children():
            child.destroy()
        self.features_table = self.reason_label = self.actions = None
        self._build()

    def update_theme(self, context):
        self.context = context
        self.configure(bg=context.resolve_color("canvas_bg"))
        self._rebuild()

    def set_language(self, language):
        self.language = language
        self.texts = _texts(language, None)
        self._rebuild()

    def _on_destroy(self, event):
        if event.widget is self and self._unsubscribe is not None:
            self._unsubscribe()
            self._unsubscribe = None


def license_pages(entitlements, *, feature_labels=None, on_import=None, on_remove=None):
    """Return ``{"license": factory}`` for `SettingsView(pages=...)`."""

    def page(parent, context, language):
        return LicenseView(parent, context, entitlements, language=language, feature_labels=feature_labels,
                           on_import=on_import, on_remove=on_remove)

    return {"license": page}


__all__ = ["LicenseView", "license_pages", "TEXTS"]
