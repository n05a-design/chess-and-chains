# SPDX-License-Identifier: MPL-2.0
"""Bento marketing: product cards, brand logo loader, portfolio and unified About view (Bento 0.5.5).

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
- `ProductAboutView(master, context, catalog, current_id=None, app_info=None,
  language="en", ...)` – unified, portable About & Ecosystem Product Family view
  composed of: (A) Main Product Hero Card, (B) Other Products in the Ecosystem
  (`PortfolioView` excluding `current_id` by default), and (C) Technical
  Information Card (`BentoTable`). Since 0.7.0 `include_family=False` leaves
  out (B) for settings hosts that show the family in a category of its own,
  and `components=[(name, version, licence), ...]` adds (D) an open-source
  components card listing exactly what the host declares.
- `default_texts(language="en")`, `monogram(name)`, `TEXTS`, `DEFAULT_LOGO_SIZE`.
"""
from __future__ import annotations

import re
import tkinter as tk

from glide_shell import color_roles, resources, software_catalog, symbols

from .card import BentoCard
from .charts import BentoTable
from .components import BentoActions
from .grid import BentoGrid
from .specs import BentoCardSpec, BentoGridSpec

DEFAULT_LOGO_SIZE = 80
DEFAULT_HERO_LOGO_SIZE = 96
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
    "about_prefix": "About",
    "family_heading": "More programs in the Glide ecosystem",
    "family_intro": "All free, offline-first programs from the Glide software family. Links open in your browser only when clicked.",
    "technical_heading": "Technical information",
    "component_column": "Component",
    "components_heading": "Open-source components",
    "version_column": "Version",
    "licence_column": "Licence",
    "value_column": "Version / Value",
    "python": "Python",
    "tk": "Tk",
    "os": "OS",
    "glide_shell": "Glide Shell",
    "glide_bento": "Glide Bento",
    "glide_system": "Glide System",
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
    "about_prefix": "Über",
    "family_heading": "Weitere Programme im Glide-Ökosystem",
    "family_intro": "Alle freien, offline-fähigen Programme aus der Glide-Produktfamilie. Links öffnen sich erst nach deinem Klick im Browser.",
    "technical_heading": "Technische Informationen",
    "component_column": "Komponente",
    "components_heading": "Open-Source-Komponenten",
    "version_column": "Version",
    "licence_column": "Lizenz",
    "value_column": "Version / Wert",
    "python": "Python",
    "tk": "Tk",
    "os": "Betriebssystem",
    "glide_shell": "Glide Shell",
    "glide_bento": "Glide Bento",
    "glide_system": "Glide-System",
}


def default_texts(language="en"):
    """Return default DE or EN marketing UI labels."""
    base = TEXTS_DE if str(language).casefold().startswith("de") else TEXTS
    return {
        key: dict(val) if isinstance(val, dict) else val
        for key, val in base.items()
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
            # Tk's built-in nanosvg does not apply CSS <style> rules (renders class-styled paths solid black).
            # When a verified sibling PNG exists, prefer it for accurate brand colours.
            if (b"<style" in raw.lower() or
                    (b"matrix(" in raw and b"fill-rule:" in raw)):
                # Preserve brand pixels for complex inherited SVG styles too.
                png_path = (
                    self.catalog.logo_path(product, prefer_png=True)
                    if self.catalog is not None
                    else software_catalog.resolve_logo_path(product, prefer_png=True)
                )
                if png_path is not None and png_path != path:
                    return self._load_png(product, png_path, px, key)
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
        self._head_frame = kopf
        self._title_frame = titel
        self._name_label = titel.winfo_children()[0]
        self._badge_row = self.current_badge.master if self.current_badge is not None else None

    def set_theme(self, context_or_bg, fill_color=None, outline_color=None, **options):
        """Re-apply semantic surface and text colours after a host theme switch."""
        super().set_theme(context_or_bg, fill_color=fill_color, outline_color=outline_color, **options)
        if not hasattr(context_or_bg, "resolve_color"):
            return
        context = context_or_bg
        bg = context.resolve_color("card_bg")
        text = context.resolve_color("text_primary")
        muted = context.resolve_color("text_muted")
        accent = context.resolve_color("accent")
        for frame in (self._head_frame, self._title_frame, self._badge_row):
            if frame is not None and frame.winfo_exists():
                frame.configure(bg=bg)
        if self.has_logo and self.logo_widget is not None and self.logo_widget.winfo_exists():
            self.logo_widget.configure(bg=bg)
        elif not self.has_logo and self.logo_widget is not None and self.logo_widget.winfo_exists():
            farbe = self.product.brand_color or accent
            self.logo_widget.configure(bg=farbe, fg=_on_color(farbe))
        if self._name_label is not None and self._name_label.winfo_exists():
            self._name_label.configure(bg=bg, fg=text)
        if self.current_badge is not None and self.current_badge.winfo_exists():
            self.current_badge.configure(bg=accent, fg=_on_color(accent))
        for lbl in (self.meta_label, self.license_label, *self.feature_labels):
            if lbl is not None and lbl.winfo_exists():
                lbl.configure(bg=bg, fg=muted)
        if self.summary_label is not None and self.summary_label is not self.description_label and self.summary_label.winfo_exists():
            self.summary_label.configure(bg=bg, fg=muted)
        if self.description_label is not None and self.description_label.winfo_exists():
            self.description_label.configure(bg=bg, fg=text)
        if self.actions is not None and hasattr(self.actions, "update_theme"):
            self.actions.update_theme(context)

    def update_theme(self, context):
        """Alias for `set_theme(context)` for BentoGrid/host callers."""
        self.set_theme(context)


class PortfolioView(BentoGrid):
    def __init__(self, master, context, catalog, current_id=None, language="en", logo_provider=None, on_link=None,
                 texts=None, include_current=True, logo_size=DEFAULT_LOGO_SIZE, max_columns=None,
                 grid_margin=None, grid_gap=None):
        self._max_columns = max(1, int(max_columns)) if max_columns is not None else None
        self._grid_margin = grid_margin
        self._grid_gap = grid_gap
        spec = BentoGridSpec(margin=grid_margin, gap=grid_gap) if (grid_margin is not None or grid_gap is not None) else None
        super().__init__(master, context=context, spec=spec)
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

    def _execute_layout(self) -> None:
        if self._max_columns is not None:
            try:
                avail = self.winfo_width()
            except tk.TclError:
                avail = 0
            if avail <= 1:
                avail = self.winfo_reqwidth()
            auto_cols = self.planner.compute_column_count(avail)
            cols = max(1, min(self._max_columns, auto_cols))
            self.grid_spec = BentoGridSpec(columns=cols, margin=self._grid_margin, gap=self._grid_gap)
        super()._execute_layout()

    def _on_destroy_cleanup(self, event):
        if event.widget is self and self._owns_logo_provider and self.logo_provider is not None:
            self.logo_provider.clear()


class ProductAboutView(tk.Frame):
    """Unified, portable About & Ecosystem Product Family view (Bento 0.5.5).

    Structured into three clear Bento sections without duplicating the current product:
      A. Main Product Hero Card (full width): official logo, product name,
         runtime version & status, licence, tagline/description, credits,
         and validated click-only external links.
      B. Further Products in the Ecosystem (`PortfolioView` with
         `include_current=False` by default): sibling `ProductCard`s retaining
         their own brand logos and verified catalog descriptions.
      C. Technical Information Card (full width `BentoTable`):
         app runtime version, host metadata, Glide Shell, Glide Bento,
         Python, Tk, OS, and licence.
      D. Open-source components (0.7.0, only with `components`).

    Host-neutral: contains no hardcoded product text or domain dependencies.
    """

    def __init__(
        self,
        master,
        context,
        catalog,
        current_id=None,
        app_info=None,
        *,
        language="en",
        tagline=None,
        description_title=None,
        description=None,
        credits=None,
        extra_links=None,
        license_text=None,
        system_rows=None,
        on_link=None,
        logo_provider=None,
        hero_logo_size=DEFAULT_HERO_LOGO_SIZE,
        card_logo_size=DEFAULT_LOGO_SIZE,
        texts=None,
        include_current_in_family=False,
        include_family=True,
        components=None,
    ):
        self.context = context
        self.catalog = catalog
        self.current_id = current_id or (app_info.product_id if app_info is not None else None)
        self.app_info = app_info
        self.language = language
        self.texts = _merge_texts(language, texts)
        self.hero_logo_size = max(_MIN_LOGO_PX, min(_MAX_LOGO_PX, int(hero_logo_size)))
        self.card_logo_size = max(_MIN_LOGO_PX, min(_MAX_LOGO_PX, int(card_logo_size)))
        self._owns_hero_logo_provider = False
        self._owns_card_logo_provider = False

        canvas_bg = context.resolve_color("canvas_bg")
        super().__init__(master, bg=canvas_bg)

        tokens = context.tokens
        gap_section = tokens.gap_default
        gap_compact = tokens.gap_compact
        card_bg = context.resolve_color("card_bg")
        text_primary = context.resolve_color("text_primary")
        text_muted = context.resolve_color("text_muted")
        accent = context.resolve_color("accent")

        if logo_provider is None:
            self.hero_logo_provider = CatalogLogoProvider(self, catalog=catalog, size=self.hero_logo_size)
            self._owns_hero_logo_provider = True
            self.logo_provider = CatalogLogoProvider(self, catalog=catalog, size=self.card_logo_size)
            self._owns_card_logo_provider = True
            self.bind("<Destroy>", self._on_destroy_cleanup, add="+")
        elif logo_provider is False:
            self.hero_logo_provider = None
            self.logo_provider = None
        else:
            self.hero_logo_provider = logo_provider
            self.logo_provider = logo_provider

        product = catalog.get(self.current_id) if (catalog is not None and self.current_id) else None
        self.product = product

        product_name = (
            (app_info.name if app_info is not None and app_info.name else None)
            or (product.name if product is not None else None)
            or (self.current_id or "")
        )
        runtime_version = (
            (app_info.version if app_info is not None and app_info.version else None)
            or (product.known("version") if product is not None else None)
        )
        runtime_status = (
            (app_info.status if app_info is not None and app_info.status and app_info.status != software_catalog.UNKNOWN else None)
            or (product.status if product is not None and product.status != software_catalog.UNKNOWN else None)
        )
        resolved_license = (
            (license_text if isinstance(license_text, str) and license_text.strip() else None)
            or (product.known("license") if product is not None else None)
        )
        resolved_tagline = (
            (tagline.strip() if isinstance(tagline, str) and tagline.strip() else None)
            or (software_catalog.text(product.summary, language).strip() if product is not None else None)
        )
        resolved_description = (
            (description.strip() if isinstance(description, str) and description.strip() else None)
            or (software_catalog.text(product.description, language).strip() if product is not None else None)
        )
        if resolved_description == resolved_tagline:
            resolved_description = None

        # --- Section A: Main Product Hero Card --------------------------------
        hero_title = f"{self.texts['about_prefix']} {product_name}".strip() if product_name else None
        self.hero_card = BentoCard(
            self,
            context=context,
            spec=BentoCardSpec("product-about-hero", title=hero_title, span=2),
        )
        self.hero_card.pack(fill="x", pady=(0, gap_section))

        hero_top = tk.Frame(self.hero_card.body, bg=card_bg)
        hero_top.pack(fill="x")
        self._hero_top = hero_top

        hero_logo = self.hero_logo_provider(product) if (product is not None and self.hero_logo_provider is not None) else None
        self.hero_logo_image = hero_logo
        self.has_hero_logo = hero_logo is not None
        if hero_logo is not None:
            logo_lbl = tk.Label(hero_top, image=hero_logo, bg=card_bg, bd=0, highlightthickness=0)
            logo_lbl.image = hero_logo
            self.hero_logo_widget = logo_lbl
        else:
            farbe = (product.brand_color if product is not None and product.brand_color else accent)
            logo_lbl = tk.Label(
                hero_top,
                text=monogram(product_name or "App"),
                width=4,
                height=2,
                bg=farbe,
                fg=_on_color(farbe),
                font=context.resolve_font(tokens.font_size_headline, "bold"),
            )
            self.hero_logo_widget = logo_lbl
        logo_lbl.pack(side="left", anchor="n", padx=(0, tokens.gap_relaxed))

        hero_text = tk.Frame(hero_top, bg=card_bg)
        hero_text.pack(side="left", fill="both", expand=True, anchor="n")
        self._hero_text = hero_text

        self.hero_name_label = tk.Label(
            hero_text,
            text=product_name,
            bg=card_bg,
            fg=text_primary,
            anchor="w",
            justify="left",
            font=context.resolve_font(tokens.font_size_headline, "bold"),
        )
        self.hero_name_label.pack(fill="x")

        if resolved_tagline:
            self.hero_tagline_label = tk.Label(
                hero_text,
                text=resolved_tagline,
                bg=card_bg,
                fg=text_muted,
                anchor="w",
                justify="left",
                wraplength=520,
                font=context.resolve_font(tokens.font_size_body),
            )
            self.hero_tagline_label.pack(fill="x", pady=(2, 0))
        else:
            self.hero_tagline_label = None

        version_parts = []
        if runtime_version:
            version_parts.append(f"{self.texts['version']} {runtime_version}")
        if runtime_status and runtime_status in self.texts["status"]:
            version_parts.append(self.texts["status"][runtime_status])
        elif runtime_status:
            version_parts.append(str(runtime_status))
        if version_parts:
            self.hero_version_label = tk.Label(
                hero_text,
                text=" · ".join(version_parts),
                bg=card_bg,
                fg=accent,
                anchor="w",
                justify="left",
                wraplength=520,
                font=context.resolve_font(tokens.font_size_small, "bold"),
            )
            self.hero_version_label.pack(fill="x", pady=(gap_compact // 2, 0))
        else:
            self.hero_version_label = None

        if resolved_license:
            self.hero_license_label = tk.Label(
                hero_text,
                text=f"{self.texts['license']}: {resolved_license}",
                bg=card_bg,
                fg=text_muted,
                anchor="w",
                justify="left",
                font=context.resolve_font(tokens.font_size_caption),
            )
            self.hero_license_label.pack(fill="x", pady=(2, 0))
        else:
            self.hero_license_label = None

        if isinstance(description_title, str) and description_title.strip():
            self.hero_description_title_label = tk.Label(
                self.hero_card.body,
                text=description_title.strip(),
                bg=card_bg,
                fg=text_primary,
                anchor="w",
                justify="left",
                wraplength=640,
                font=context.resolve_font(tokens.font_size_subtitle, "bold"),
            )
            self.hero_description_title_label.pack(fill="x", pady=(tokens.gap_default, 0))
        else:
            self.hero_description_title_label = None

        if resolved_description:
            self.hero_description_label = tk.Label(
                self.hero_card.body,
                text=resolved_description,
                bg=card_bg,
                fg=text_primary,
                anchor="w",
                justify="left",
                wraplength=640,
                font=context.resolve_font(tokens.font_size_small),
            )
            top_pad = tokens.gap_compact // 2 if self.hero_description_title_label is not None else tokens.gap_default
            self.hero_description_label.pack(fill="x", pady=(top_pad, 0))
        else:
            self.hero_description_label = None

        # Host-supplied credits (strings or (title, detail) pairs)
        self.credit_labels = []
        normalized_credits = []
        for entry in (credits or ()):
            if isinstance(entry, str) and entry.strip():
                normalized_credits.append(entry.strip())
            elif isinstance(entry, (tuple, list)) and len(entry) >= 2:
                left = str(entry[0]).strip()
                right = str(entry[1]).strip()
                if left and right:
                    normalized_credits.append(f"{left} · {right}")
                elif left:
                    normalized_credits.append(left)
        if normalized_credits:
            credits_row = tk.Frame(self.hero_card.body, bg=card_bg)
            credits_row.pack(fill="x", pady=(gap_compact, 0))
            self._credits_row = credits_row
            for item in normalized_credits:
                lbl = tk.Label(
                    credits_row,
                    text=item,
                    bg=card_bg,
                    fg=text_muted,
                    anchor="w",
                    justify="left",
                    wraplength=640,
                    font=context.resolve_font(tokens.font_size_caption),
                )
                lbl.pack(fill="x", pady=(1, 0))
                self.credit_labels.append(lbl)
        else:
            self._credits_row = None

        # Validated external links (catalog links + optional host extra_links, deduplicated)
        link_pairs = []
        seen_urls = set()
        if product is not None:
            for key in software_catalog.LINK_KEYS:
                url = product.link(key)
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    link_pairs.append((self.texts["links"][key], url))
        for label, url in (extra_links or ()):
            if label and software_catalog.validate_url(url) and url not in seen_urls:
                seen_urls.add(url)
                link_pairs.append((str(label), url))
        self.hero_link_targets = [url for _label, url in link_pairs]
        if link_pairs and on_link is not None:
            self.hero_actions = BentoActions(
                self.hero_card.body,
                context,
                actions=[
                    (label, (lambda u=url: software_catalog.open_link(u, on_link)), "muted")
                    for label, url in link_pairs
                ],
                align="left",
            )
            self.hero_actions.pack(fill="x", pady=(tokens.gap_default, 0))
        else:
            self.hero_actions = None

        # --- Section B: Other Products in the Ecosystem -----------------------
        siblings = (
            catalog.products()
            if include_current_in_family
            else (catalog.others(self.current_id) if catalog is not None else [])
        )
        # Bento 0.7.0: a settings host shows the family in its own category
        # ("More projects") and switches the section off here to avoid a duplicate.
        if siblings and include_family:
            family_header = tk.Frame(self, bg=canvas_bg)
            family_header.pack(fill="x", pady=(0, gap_compact // 2))
            self._family_header = family_header
            self.family_heading = tk.Label(
                family_header,
                text=self.texts["family_heading"],
                bg=canvas_bg,
                fg=text_primary,
                anchor="w",
                justify="left",
                font=context.resolve_font(tokens.font_size_subtitle, "bold"),
            )
            self.family_heading.pack(fill="x")
            self.family_intro = tk.Label(
                family_header,
                text=self.texts["family_intro"],
                bg=canvas_bg,
                fg=text_muted,
                anchor="w",
                justify="left",
                wraplength=680,
                font=context.resolve_font(tokens.font_size_caption),
            )
            self.family_intro.pack(fill="x", pady=(2, 0))

            self.family_view = PortfolioView(
                self,
                context,
                catalog,
                current_id=self.current_id,
                language=language,
                logo_provider=self.logo_provider if self.logo_provider is not None else False,
                on_link=on_link,
                texts=self.texts,
                include_current=include_current_in_family,
                logo_size=self.card_logo_size,
                max_columns=min(2, len(siblings)),
                grid_margin=0,
                grid_gap=tokens.gap_relaxed,
            )
            self.family_view.pack(fill="x", pady=(0, gap_section))
        else:
            self._family_header = None
            self.family_heading = None
            self.family_intro = None
            self.family_view = None

        # --- Section C: Technical Information Card ----------------------------
        self.technical_rows = self._build_technical_rows(
            system_rows=system_rows,
            product_name=product_name,
            runtime_version=runtime_version,
            resolved_license=resolved_license,
        )
        self.technical_card = BentoCard(
            self,
            context=context,
            spec=BentoCardSpec("product-about-technical", title=self.texts["technical_heading"], span=2),
        )
        self.technical_card.pack(fill="x")

        self.technical_table = BentoTable(
            self.technical_card.body,
            context,
            columns=[
                ("component", self.texts["component_column"], "text"),
                ("value", self.texts["value_column"], "text"),
            ],
            rows=self.technical_rows,
        )
        self.technical_table.pack(fill="x")

        # --- Section D (Bento 0.7.0): open-source components ------------------
        # Only what the host declares: (name, licence) or (name, version, licence).
        self.components = [tuple(str(part) for part in item) for item in (components or ()) if item]
        self.components_card = None
        self.components_table = None
        if self.components:
            self.components_card = BentoCard(
                self,
                context=context,
                spec=BentoCardSpec("product-about-components", title=self.texts["components_heading"], span=2),
            )
            self.components_card.pack(fill="x", pady=(gap_section, 0))
            rows = []
            for index, item in enumerate(self.components):
                name, rest = item[0], item[1:]
                version = rest[0] if len(rest) > 1 else ""
                licence = rest[-1] if rest else ""
                rows.append({"id": f"component-{index}", "component": name, "version": version, "licence": licence})
            self.components_table = BentoTable(
                self.components_card.body,
                context,
                columns=[
                    ("component", self.texts["component_column"], "text"),
                    ("version", self.texts["version_column"], "text"),
                    ("licence", self.texts["licence_column"], "text"),
                ],
                rows=rows,
            )
            self.components_table.pack(fill="x")

        # Responsive wrapping without layout cascades
        self._last_wrap_width = 0

        def _on_hero_configure(event):
            width = int(getattr(event, "width", 0))
            if width < 160 or abs(width - self._last_wrap_width) < 4:
                return
            self._last_wrap_width = width
            body_w = max(180, width - tokens.gap_default)
            head_w = max(140, body_w - (self.hero_logo_size + tokens.gap_relaxed + 8))
            for lbl in (self.hero_tagline_label, self.hero_version_label):
                if lbl is not None and lbl.winfo_exists():
                    lbl.configure(wraplength=head_w)
            if self.hero_description_label is not None and self.hero_description_label.winfo_exists():
                self.hero_description_label.configure(wraplength=body_w)
            for lbl in self.credit_labels:
                if lbl.winfo_exists():
                    lbl.configure(wraplength=body_w)
            if self.family_intro is not None and self.family_intro.winfo_exists():
                self.family_intro.configure(wraplength=body_w)

        self.hero_card.body.bind("<Configure>", _on_hero_configure, add="+")

    def _build_technical_rows(self, *, system_rows, product_name, runtime_version, resolved_license):
        if system_rows is not None:
            return [
                {"id": f"row-{idx}", "component": str(k), "value": str(v)}
                for idx, (k, v) in enumerate(system_rows)
                if k is not None and v not in (None, "")
            ]
        info = software_catalog.system_info(self)
        rows = []
        if product_name and runtime_version:
            rows.append((product_name, runtime_version))
        if self.app_info is not None:
            for k, v in (self.app_info.frameworks or {}).items():
                if v not in (None, ""):
                    label = self.texts.get(k, k)
                    rows.append((label, str(v)))
        if info.get("glide_shell") and not any(r[0] == self.texts["glide_shell"] for r in rows):
            rows.append((self.texts["glide_shell"], str(info["glide_shell"])))
        if info.get("glide_bento") and not any(r[0] == self.texts["glide_bento"] for r in rows):
            rows.append((self.texts["glide_bento"], str(info["glide_bento"])))
        if info.get("python"):
            rows.append((self.texts["python"], str(info["python"])))
        if info.get("tk"):
            rows.append((self.texts["tk"], str(info["tk"])))
        if info.get("os"):
            rows.append((self.texts["os"], str(info["os"])))
        if resolved_license:
            rows.append((self.texts["license"], str(resolved_license)))
        if self.app_info is not None:
            for k, v in (self.app_info.extra or {}).items():
                if v not in (None, ""):
                    rows.append((str(k), str(v)))
        return [{"id": f"tech-{idx}", "component": str(k), "value": str(v)} for idx, (k, v) in enumerate(rows)]

    def update_theme(self, context):
        """Re-apply semantic host colours to all sections on theme switch."""
        self.context = context
        canvas_bg = context.resolve_color("canvas_bg")
        card_bg = context.resolve_color("card_bg")
        text_primary = context.resolve_color("text_primary")
        text_muted = context.resolve_color("text_muted")
        accent = context.resolve_color("accent")

        self.configure(bg=canvas_bg)
        self.hero_card.set_theme(context)
        for frame in (self._hero_top, self._hero_text, self._credits_row):
            if frame is not None and frame.winfo_exists():
                frame.configure(bg=card_bg)
        if self.has_hero_logo and self.hero_logo_widget.winfo_exists():
            self.hero_logo_widget.configure(bg=card_bg)
        elif self.hero_logo_widget.winfo_exists():
            farbe = (self.product.brand_color if self.product is not None and self.product.brand_color else accent)
            self.hero_logo_widget.configure(bg=farbe, fg=_on_color(farbe))
        if self.hero_name_label.winfo_exists():
            self.hero_name_label.configure(bg=card_bg, fg=text_primary)
        if self.hero_tagline_label is not None and self.hero_tagline_label.winfo_exists():
            self.hero_tagline_label.configure(bg=card_bg, fg=text_muted)
        if self.hero_version_label is not None and self.hero_version_label.winfo_exists():
            self.hero_version_label.configure(bg=card_bg, fg=accent)
        if self.hero_license_label is not None and self.hero_license_label.winfo_exists():
            self.hero_license_label.configure(bg=card_bg, fg=text_muted)
        if self.hero_description_title_label is not None and self.hero_description_title_label.winfo_exists():
            self.hero_description_title_label.configure(bg=card_bg, fg=text_primary)
        if self.hero_description_label is not None and self.hero_description_label.winfo_exists():
            self.hero_description_label.configure(bg=card_bg, fg=text_primary)
        for lbl in self.credit_labels:
            if lbl.winfo_exists():
                lbl.configure(bg=card_bg, fg=text_muted)
        if self.hero_actions is not None and hasattr(self.hero_actions, "update_theme"):
            self.hero_actions.update_theme(context)

        if self._family_header is not None and self._family_header.winfo_exists():
            self._family_header.configure(bg=canvas_bg)
        if self.family_heading is not None and self.family_heading.winfo_exists():
            self.family_heading.configure(bg=canvas_bg, fg=text_primary)
        if self.family_intro is not None and self.family_intro.winfo_exists():
            self.family_intro.configure(bg=canvas_bg, fg=text_muted)
        if self.family_view is not None and self.family_view.winfo_exists():
            self.family_view.update_theme(context)

        self.technical_card.set_theme(context)
        if self.technical_table is not None and self.technical_table.winfo_exists():
            self.technical_table.context = context
            self.technical_table.configure(bg=card_bg)
            self.technical_table.render()
        if self.components_card is not None and self.components_card.winfo_exists():
            self.components_card.set_theme(context)
            self.components_table.context = context
            self.components_table.configure(bg=card_bg)
            self.components_table.render()

    def _on_destroy_cleanup(self, event):
        if event.widget is self:
            if self._owns_hero_logo_provider and self.hero_logo_provider is not None:
                self.hero_logo_provider.clear()
            if self._owns_card_logo_provider and self.logo_provider is not None:
                self.logo_provider.clear()
