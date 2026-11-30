# SPDX-License-Identifier: MPL-2.0
"""Bento marketing: product cards, official brand logo loader and portfolio view (Bento 0.5.0).

Presents `glide_shell.software_catalog.Product` entries in the host's design:
surrounding controls use colours from the Bento context, while each product
retains its original brand logo and colours without altering the host theme.
No tracking, no network, no pop-ups: links are shown as buttons and open only
through the host's `on_link(url)` callback after a click. Missing or unknown
facts are omitted, not invented.

Public interface:

- `CatalogLogoProvider(master, catalog=None, size=80, cache=None, prefer_png=False,
  scale=None)` – safe, cached (`BoundedCache`) loader for SVG/PNG product logos
  declared in `glide_shell.software_catalog`. Validates SVG/PNG via
  `glide_shell.symbols` before rendering; returns `None` on missing/invalid assets.
- `ProductCard(master, context, product, language="en", logo=None, on_link=None,
  texts=None, current=False, logo_size=80)` – a `BentoCard` with official logo
  (or monogram fallback), name, current-app badge, category, status, version,
  summary, full official GitHub description, features, licence and link buttons.
- `PortfolioView(master, context, catalog, current_id=None, language="en",
  logo_provider=None, on_link=None, texts=None, include_current=True,
  logo_size=80)` – a `BentoGrid` with one `ProductCard` per product; `cards`
  maps id -> card. Defaults to `include_current=True` and loads official catalog
  logos automatically via `CatalogLogoProvider` unless overridden.
- `default_texts(language="en")`, `monogram(name)`, `TEXTS`, `DEFAULT_LOGO_SIZE`.
"""
from __future__ import annotations

import re
import tkinter as tk

from glide_shell import color_roles, resources, software_catalog, symbols

from .card import BentoCard
from .components import BentoActions
from .grid import BentoGrid
from .specs import BentoCardSpec

DEFAULT_LOGO_SIZE = 80
_MAX_LOGO_PX = 256
_MIN_LOGO_PX = 24

TEXTS = {
    "status": {
        "concept": "Concept",
        "development": "In development",
        "prerelease": "Pre-release",
        "released": "Released",
        "maintenance": "Maintenance",
        "discontinued": "Discontinued",
    },
    "links": {
        "website": "Website",
        "repository": "Source code",
        "documentation": "Documentation",
        "download": "Downloads",
    },
    "license": "Licence",
    "version": "Version",
    "this_app": "This app",
}

TEXTS_DE = {
    "status": {
        "concept": "Konzept",
        "development": "In Entwicklung",
        "prerelease": "Vorabversion",
        "released": "Veröffentlicht",
        "maintenance": "Wartung",
        "discontinued": "Eingestellt",
    },
    "links": {
        "website": "Website",
        "repository": "Quellcode",
        "documentation": "Dokumentation",
        "download": "Downloads",
    },
    "license": "Lizenz",
    "version": "Version",
    "this_app": "Diese Anwendung",
}


def default_texts(language="en"):
    """Return default DE or EN marketing UI labels."""
    base = TEXTS_DE if str(language).casefold().startswith("de") else TEXTS
    return {
        "status": dict(base["status"]),
        "links": dict(base["links"]),
        "license": base["license"],
        "version": base["version"],
        "this_app": base["this_app"],
    }


def monogram(name):
    teile = [t for t in str(name).replace("&", " ").split() if t[:1].isalnum()]
    return ("".join(t[0] for t in teile[:2]) or str(name)[:2]).upper()


def _on_color(farbe):
    try:
        return "#FFFFFF" if color_roles.contrast_ratio(farbe, "#FFFFFF") >= color_roles.contrast_ratio(farbe, "#000000") else "#000000"
    except ValueError:
        return "#FFFFFF"


def _merge_texts(language, overrides):
    merged = default_texts(language)
    if not overrides:
        return merged
    for key, val in overrides.items():
        if key in ("status", "links") and isinstance(val, dict):
            merged[key] = {**merged[key], **val}
        else:
            merged[key] = val
    return merged


def _tk_supports_svg(widget):
    try:
        patch = str(widget.tk.call("info", "patchlevel"))
        major = int(patch.split(".", 1)[0])
        return major >= 9
    except Exception:  # noqa: BLE001
        return False


def _dpi_factor(widget):
    try:
        scaling = float(widget.tk.call("tk", "scaling"))
        factor = scaling / (96.0 / 72.0)
        return max(0.75, min(2.5, factor))
    except Exception:  # noqa: BLE001
        return 1.0


def _resize_svg_root(svg_text, px):
    def _repl(match):
        tag = match.group(0)
        tag = re.sub(r'\s+width="[^"]*"', "", tag)
        tag = re.sub(r'\s+height="[^"]*"', "", tag)
        return tag[:-1] + f' width="{px}" height="{px}">'
    return re.sub(r"<svg\b[^>]*>", _repl, svg_text, count=1)


def _scale_photoimage(photo, target_px):
    """Aspect-preserving integer scaling for PNG PhotoImage without external dependencies."""
    w, h = photo.width(), photo.height()
    longest = max(w, h, 1)
    if longest <= target_px:
        return photo
    factor = max(1, round(longest / target_px))
    if longest / factor > target_px * 1.15 and target_px >= 48:
        for num in (2, 3, 4, 5):
            den = max(1, round(longest * num / target_px))
            result = round(longest * num / den)
            if abs(result - target_px) <= 4 and longest * num <= 2048:
                zoomed = photo.zoom(num, num)
                return zoomed.subsample(den, den)
    return photo.subsample(factor, factor)


class CatalogLogoProvider:
    """Safe, bounded-cache loader for official product logos from `software_catalog`."""

    def __init__(self, master, catalog=None, size=DEFAULT_LOGO_SIZE, cache=None, prefer_png=False, scale=None):
        self.master = master
        self.catalog = catalog
        self.size = max(_MIN_LOGO_PX, min(_MAX_LOGO_PX, int(size)))
        self.prefer_png = bool(prefer_png)
        self.scale = float(scale) if scale is not None else None
        self.cache = cache if cache is not None else resources.BoundedCache("marketing-logos", max_entries=32)
        self.problems = []

    def pixel_size(self):
        factor = self.scale if self.scale is not None else _dpi_factor(self.master)
        return max(_MIN_LOGO_PX, min(_MAX_LOGO_PX, round(self.size * factor)))

    def clear(self):
        self.cache.clear()

    def __call__(self, product):
        if product is None or not getattr(product, "logo", None):
            return None
        px = self.pixel_size()
        use_png = self.prefer_png or not _tk_supports_svg(self.master)
        key = resources.cache_key(product.id, product.logo, px, use_png)
        cached = self.cache.get(key)
        if cached is not None:
            return cached

        path = (
            self.catalog.logo_path(product, prefer_png=use_png)
            if self.catalog is not None
            else software_catalog.resolve_logo_path(product, prefer_png=use_png)
        )
        if path is None:
            self.problems.append(f"{product.id}: logo asset missing or invalid ({product.logo!r})")
            return None

        try:
            raw = path.read_bytes()
        except OSError as exc:
            self.problems.append(f"{product.id}: logo asset unreadable ({exc})")
            return None

        suffix = path.suffix.casefold()
        if suffix == ".svg":
            ok, probs, _info = symbols.inspect_svg(raw)
            if not ok:
                self.problems.append(f"{product.id}: unsafe svg rejected ({'; '.join(probs)})")
                return None
            try:
                svg_sized = _resize_svg_root(raw.decode("utf-8"), px)
                photo = tk.PhotoImage(master=self.master, data=svg_sized, format="svg")
            except (tk.TclError, UnicodeDecodeError) as exc:
                self.problems.append(f"{product.id}: svg render failed ({exc})")
                png_path = (
                    self.catalog.logo_path(product, prefer_png=True)
                    if self.catalog is not None
                    else software_catalog.resolve_logo_path(product, prefer_png=True)
                )
                if png_path is None or png_path == path:
                    return None
                return self._load_png(product, png_path, px, key)
        elif suffix == ".png":
            return self._load_png(product, path, px, key)
        else:
            self.problems.append(f"{product.id}: unsupported logo format {suffix!r}")
            return None

        self.cache.put(key, photo)
        return photo

    def _load_png(self, product, path, px, key):
        try:
            raw = path.read_bytes()
        except OSError as exc:
            self.problems.append(f"{product.id}: png unreadable ({exc})")
            return None
        ok, probs, _info = symbols.inspect_png(raw)
        if not ok:
            self.problems.append(f"{product.id}: invalid png rejected ({'; '.join(probs)})")
            return None
        try:
            base = tk.PhotoImage(master=self.master, data=raw, format="png")
            photo = _scale_photoimage(base, px)
        except tk.TclError as exc:
            self.problems.append(f"{product.id}: png render failed ({exc})")
            return None
        self.cache.put(key, photo)
        return photo


class ProductCard(BentoCard):
    def __init__(self, master, context, product, language="en", logo=None, on_link=None, texts=None, current=False,
                 logo_size=DEFAULT_LOGO_SIZE):
        self.product, self.language = product, language
        self.current = bool(current)
        self.texts = _merge_texts(language, texts)
        self.has_logo = logo is not None
        self.logo_image = logo
        self.current_badge = None
        self.summary_label = None
        self.description_label = None
        self.feature_labels = []
        self.license_label = None
        self.actions = None
        super().__init__(master, context=context, spec=BentoCardSpec(f"product-{product.id}", title=None))

        bg = context.resolve_color("card_bg")
        text = context.resolve_color("text_primary")
        muted = context.resolve_color("text_muted")
        accent = context.resolve_color("accent")

        kopf = tk.Frame(self.body, bg=bg)
        kopf.pack(fill="x", pady=(0, 6))

        if logo is not None:
            marke = tk.Label(kopf, image=logo, bg=bg, bd=0, highlightthickness=0)
            marke.image = logo
            self.logo_widget = marke
        else:
            farbe = product.brand_color or accent
            marke = tk.Label(
                kopf,
                text=monogram(product.name),
                width=4,
                height=2,
                bg=farbe,
                fg=_on_color(farbe),
                font=context.resolve_font(18, "bold"),
            )
            self.logo_widget = marke
        marke.pack(side="left", anchor="n", padx=(0, 14))

        titel = tk.Frame(kopf, bg=bg)
        titel.pack(side="left", fill="x", expand=True, anchor="n")

        tk.Label(
            titel,
            text=product.name,
            bg=bg,
            fg=text,
            anchor="w",
            justify="left",
            font=context.resolve_font(15, "bold"),
        ).pack(fill="x")

        if current:
            badge_row = tk.Frame(titel, bg=bg)
            badge_row.pack(fill="x", pady=(3, 2))
            badge_fg = _on_color(accent)
            self.current_badge = tk.Label(
                badge_row,
                text=self.texts["this_app"],
                bg=accent,
                fg=badge_fg,
                padx=8,
                pady=2,
                font=context.resolve_font(9, "bold"),
            )
            self.current_badge.pack(side="left")

        zeile = []
        if product.known("category"):
            zeile.append(software_catalog.text(product.category, language))
        if product.status in self.texts["status"]:
            zeile.append(self.texts["status"][product.status])
        if product.known("version"):
            zeile.append(f"{self.texts['version']} {product.version}")
        if zeile:
            self.meta_label = tk.Label(
                titel,
                text=" · ".join(zeile),
                bg=bg,
                fg=muted,
                anchor="w",
                justify="left",
                wraplength=240,
                font=context.resolve_font(9),
            )
            self.meta_label.pack(fill="x", pady=(2, 0))
        else:
            self.meta_label = None

        zusammenfassung = software_catalog.text(product.summary, language).strip()
        beschreibung = software_catalog.text(product.description, language).strip()

        if zusammenfassung and beschreibung and zusammenfassung != beschreibung:
            self.summary_label = tk.Label(
                titel,
                text=zusammenfassung,
                bg=bg,
                fg=muted,
                anchor="w",
                justify="left",
                wraplength=240,
                font=context.resolve_font(9),
            )
            self.summary_label.pack(fill="x", pady=(4, 0))

        haupttext = beschreibung or zusammenfassung
        if haupttext:
            self.description_label = tk.Label(
                self.body,
                text=haupttext,
                bg=bg,
                fg=text,
                anchor="w",
                justify="left",
                wraplength=320,
                font=context.resolve_font(10),
            )
            self.description_label.pack(fill="x", pady=(4, 6))
            if self.summary_label is None:
                self.summary_label = self.description_label

        for merkmal in product.features[:5]:
            lbl = tk.Label(
                self.body,
                text="• " + software_catalog.text(merkmal, language),
                bg=bg,
                fg=muted,
                anchor="w",
                justify="left",
                wraplength=320,
                font=context.resolve_font(9),
            )
            lbl.pack(fill="x", pady=(1, 0))
            self.feature_labels.append(lbl)

        if product.known("license"):
            self.license_label = tk.Label(
                self.body,
                text=f"{self.texts['license']}: {product.license}",
                bg=bg,
                fg=muted,
                anchor="w",
                font=context.resolve_font(9),
            )
            self.license_label.pack(fill="x", pady=(6, 0))

        links = [(self.texts["links"][k], product.link(k)) for k in software_catalog.LINK_KEYS if product.link(k)]
        self.link_targets = [url for _label, url in links]
        if links and on_link is not None:
            aktionen = BentoActions(
                self.body,
                context,
                actions=[
                    (label, (lambda u=url: software_catalog.open_link(u, on_link)), "muted")
                    for label, url in links
                ],
            )
            aktionen.pack(fill="x", pady=(10, 0))
            self.actions = aktionen

        def _update_wraps(event):
            body_w = max(160, event.width - 12)
            head_w = max(120, body_w - (int(logo_size) + 20))
            if self.meta_label is not None:
                self.meta_label.configure(wraplength=head_w)
            if self.summary_label is not None and self.summary_label is not self.description_label:
                self.summary_label.configure(wraplength=head_w)
            if self.description_label is not None:
                self.description_label.configure(wraplength=body_w)
            for lbl in self.feature_labels:
                lbl.configure(wraplength=body_w)

        self.body.bind("<Configure>", _update_wraps, add="+")


class PortfolioView(BentoGrid):
    def __init__(self, master, context, catalog, current_id=None, language="en", logo_provider=None, on_link=None,
                 texts=None, include_current=True, logo_size=DEFAULT_LOGO_SIZE):
        super().__init__(master, context=context)
        self.cards = {}
        self.current_id = current_id
        self.include_current = bool(include_current)
        self._owns_logo_provider = False
        if logo_provider is None:
            self.logo_provider = CatalogLogoProvider(self, catalog=catalog, size=logo_size)
            self._owns_logo_provider = True
            self.bind("<Destroy>", self._on_destroy_cleanup, add="+")
        elif logo_provider is False:
            self.logo_provider = None
        else:
            self.logo_provider = logo_provider

        produkte = catalog.products() if self.include_current else catalog.others(current_id)
        for product in produkte:
            logo = self.logo_provider(product) if self.logo_provider is not None else None
            karte = ProductCard(
                self,
                context,
                product,
                language=language,
                logo=logo,
                on_link=on_link,
                texts=texts,
                current=product.id == current_id,
                logo_size=logo_size,
            )
            self.cards[product.id] = karte
            self.add_card(karte)

    def _on_destroy_cleanup(self, event):
        if event.widget is self and self._owns_logo_provider and self.logo_provider is not None:
            self.logo_provider.clear()
