# SPDX-License-Identifier: MPL-2.0
"""Projektion des Shell-Gestaltungsvertrags auf die Bento-Tokennamen (D115).

Das Modul liefert nur ein Mapping fuer ``BentoTokens.from_host``. Es ersetzt
keine Bento-Standardwerte: Die Projektion ergibt dieselben Werte wie
``DEFAULT_TOKENS`` (Pruefung im Vertragstest), eine Uebernahme durch den Host
ist eine eigene, ausdrueckliche Entscheidung.
"""
from glide_shell import design_contract as _dc


def contract_values():
    """Bento-Tokennamen mit Werten aus dem Shell-Vertrag."""
    v = _dc.value
    return {
        "gap_compact": v("space.control"),
        "gap_default": v("space.group"),
        "gap_relaxed": v("space.section"),
        "grid_margin": v("space.section"),
        "card_padding_x": v("inset.card")[0],
        "card_padding_y": v("inset.card")[1],
        "card_compact_padding_x": v("inset.card_compact")[0],
        "card_compact_padding_y": v("inset.card_compact")[1],
        "card_radius": v("radius.card"),
        "field_radius": v("radius.field"),
        "badge_radius": v("radius.badge"),
        "button_radius": v("radius.button"),
        "border_width": v("border.hairline"),
        "focus_width": v("border.focus"),
        "header_gap": v("space.control"),
        "header_icon_gap": v("space.tight"),
        "footer_gap": v("space.control"),
        "icon_size": v("icon.default"),
        "action_button_height": v("control.action"),
        "dialog_button_height": v("control.dialog"),
        "card_min_width": v("width.card_min"),
        "two_column_min_width": v("breakpoint.two_column"),
        "three_column_min_width": v("breakpoint.three_column"),
        "font_size_caption": v("type.caption"),
        "font_size_small": v("type.small"),
        "font_size_body": v("type.body"),
        "font_size_subtitle": v("type.subtitle"),
        "font_size_title": v("type.section"),
        "font_size_headline": v("type.title"),
        "row_height_task": v("row.task"),
        "row_height_compact": v("row.compact"),
    }
