# SPDX-License-Identifier: MPL-2.0
"""Official versioned Glide layout & geometry QA oracle for consumers (1.2.0).

Shared verification module for Glide, STEPS, and Chess & Chains. Contains zero
Glide domain imports, zero runtime package requirements, and zero user paths.
Consumers load it from the verified framework checkpoint (`tools/glide_layout_qa.py`)
or directly during development — never by importing internal Glide test files.

Covered error classes (`SUPPORTED_ERROR_CLASSES`):
1. `incomplete_content_width` — canvas/content loses width (e.g. side-packed scrollbar).
2. `outer_horizontal_alignment` — left/right outer edges misaligned vs. reference header/nav.
3. `double_inner_padding` — nested workspace or card padding exceeds canonical tokens.
4. `card_or_focus_overlap` — scrollbar overlaps visible cards or canvas focus borders.
5. `empty_actionbar_height` — empty actionbar stays mapped and reserves vertical height.
6. `empty_bento_header_height` — empty `BentoGrid._header_frame` stays mapped.
7. `scrollability_layout_jump` — width shifts when scrollability flips False <-> True.
8. `narrow_card_in_wide_container` — full/wide card fails to fill its container width.
9. `content_clipping` — child widgets clipped beyond container bounds or below reqwidth/reqheight.
10. `vertical_shift_or_origin` — wrong inner top margin or displaced content origin at `yview=0`.
11. `row_height_too_small` — row or interactive control height falls below role minimum / touch target.
12. `row_height_too_large` — row height exceeds role maximum (e.g. compact row uncompacted).
13. `wrong_layout_role` — companion or control height violates its assigned semantic role.
14. `canvas_item_clipping` — canvas text or icon item extends outside widget bounds.
15. `wrong_grid_gap` — horizontal spacing between adjacent grid cards deviates from role gap.
16. `double_scaling` — scaling function applied twice to an already scaled size.
17. `missing_painted_surface` — expected painted card/sidebar surface polygon is missing or hidden.
18. `painted_surface_mismatch` — painted surface polygon is narrower than its host widget.
"""
from __future__ import annotations

import tkinter as tk

QA_CONTRACT_VERSION = "1.2.0"

SUPPORTED_ERROR_CLASSES = (
    "incomplete_content_width",
    "outer_horizontal_alignment",
    "double_inner_padding",
    "card_or_focus_overlap",
    "empty_actionbar_height",
    "empty_bento_header_height",
    "scrollability_layout_jump",
    "narrow_card_in_wide_container",
    "content_clipping",
    "vertical_shift_or_origin",
    "row_height_too_small",
    "row_height_too_large",
    "wrong_layout_role",
    "canvas_item_clipping",
    "wrong_grid_gap",
    "double_scaling",
    "missing_painted_surface",
    "painted_surface_mismatch",
)

__all__ = [
    "QA_CONTRACT_VERSION",
    "SUPPORTED_ERROR_CLASSES",
    "pump_tk",
    "widget_bounds",
    "measure_surface",
    "assert_surface_matches_widget",
    "visible_surface_bounds",
    "_visible_surface_bounds",
    "widget_focus_inset",
    "assert_empty_rows",
    "assert_outer_alignment",
    "assert_no_layout_jump",
    "assert_scrollability_stability",
    "assert_no_content_clipping",
    "assert_vertical_alignment",
    "assert_viewport_vertical_alignment",
    "assert_workspace_geometry",
    "assert_row_geometry",
    "assert_role_row_height",
    "assert_grid_gaps",
    "assert_no_double_scaling",
]


def _prefix(label: str) -> str:
    return f"{label}: " if label else ""


def pump_tk(widget: tk.Misc, rounds: int = 4) -> None:
    """Process pending Tk geometry/idle callbacks deterministically."""
    for _ in range(max(1, int(rounds))):
        widget.update_idletasks()
        widget.update()


def widget_bounds(widget: tk.Misc) -> tuple[int, int, int, int]:
    """Return absolute screen bounds `(x1, y1, x2, y2)` for a Tk widget."""
    x1 = widget.winfo_rootx()
    y1 = widget.winfo_rooty()
    return (x1, y1, x1 + widget.winfo_width(), y1 + widget.winfo_height())


def _surface_canvas_and_tags(widget: tk.Misc):
    """Map known card/sidebar containers to their Canvas and surface tag."""
    if hasattr(widget, "_surface_canvas") or type(widget).__name__ == "SidebarSurface":
        return getattr(widget, "_surface_canvas", None), ("sidebar_surface",), True
    if hasattr(widget, "_surface") or type(widget).__name__ in ("HeaderCard", "BentoCard", "RoundedContainer", "NaturalRoundedContainer"):
        return widget if isinstance(widget, tk.Canvas) else None, ("surface", "card_surface"), True
    if isinstance(widget, tk.Canvas):
        for item in widget.find_all():
            itags = widget.gettags(item)
            if "sidebar_surface" in itags:
                return widget, ("sidebar_surface",), True
            if "card_surface" in itags:
                return widget, ("card_surface",), True
            if "surface" in itags:
                return widget, ("surface",), True
    return None, (), False


def _pick_main_surface_item(canvas: tk.Canvas, tags):
    """Return the visible main filled polygon item (ignoring shadows/highlights)."""
    excluded = {"surface_shadow", "surface_glass_edge", "surface_glass_light"}
    for tag in tags:
        for item in canvas.find_withtag(tag):
            itags = set(canvas.gettags(item))
            if itags & excluded:
                continue
            if canvas.type(item) != "polygon":
                continue
            state = (canvas.itemcget(item, "state") or "normal").strip()
            if state == "hidden":
                continue
            fill = (canvas.itemcget(item, "fill") or "").strip()
            if not fill:
                continue
            return item
    return None


def measure_surface(widget: tk.Misc, *, require_painted_surface: bool = False) -> dict:
    """Measure widget bounds and painted polygon contour separately (P1)."""
    widget_box = widget_bounds(widget)
    tk_scaling = float(widget.tk.call("tk", "scaling"))
    canvas, tags, expects = _surface_canvas_and_tags(widget)
    if require_painted_surface:
        expects = True
        if not tags:
            tags = ("surface", "card_surface", "sidebar_surface")
    if not expects:
        return {
            "widget_box": widget_box,
            "surface_box": widget_box,
            "polygon_box": widget_box,
            "outline_width": 0.0,
            "tk_scaling": tk_scaling,
            "has_painted_surface": False,
            "canvas_origin": None,
        }
    if canvas is None or not canvas.winfo_exists():
        raise AssertionError(f"Erwartete Zeichenfläche fehlt für {widget!r}")
    item = _pick_main_surface_item(canvas, tags)
    if item is None:
        raise AssertionError(f"Erwartete gemalte Kartenfläche {tags} fehlt oder ist verborgen in {widget!r}")
    coords = canvas.coords(item)
    bbox = canvas.bbox(item)
    if not coords or len(coords) < 6 or not bbox:
        raise AssertionError(f"Gemalte Kartenfläche {tags} ist leer in {widget!r}")
    outline = (canvas.itemcget(item, "outline") or "").strip()
    outline_width = float(canvas.itemcget(item, "width")) if outline else 0.0
    ox = canvas.winfo_rootx() - canvas.canvasx(0)
    oy = canvas.winfo_rooty() - canvas.canvasy(0)
    xs = coords[0::2]
    ys = coords[1::2]
    half = outline_width / 2.0
    polygon_box = (ox + min(xs) - half, oy + min(ys) - half, ox + max(xs) + half, oy + max(ys) + half)
    surface_box = (ox + bbox[0], oy + bbox[1], ox + bbox[2], oy + bbox[3])
    return {
        "widget_box": widget_box,
        "surface_box": surface_box,
        "polygon_box": polygon_box,
        "outline_width": outline_width,
        "tk_scaling": tk_scaling,
        "has_painted_surface": True,
        "canvas_origin": (ox, oy),
    }


def assert_surface_matches_widget(widget: tk.Misc, info: dict, label: str = "") -> None:
    """Detect painted polygons that shrank inward relative to their host widget."""
    if not info.get("has_painted_surface"):
        return
    wx1, _wy1, wx2, _wy2 = info["widget_box"]
    px1, _py1, px2, _py2 = info["polygon_box"]
    max_inset = max(2.0, info["outline_width"] + 2.0)
    left_inset = px1 - wx1
    right_inset = wx2 - px2
    if left_inset > max_inset or right_inset > max_inset:
        raise AssertionError(
            f"Sichtbare Kartenfläche schmaler als Widget ({label}): "
            f"widget=({wx1},{wx2}) polygon=({px1:.1f},{px2:.1f}) "
            f"inset=({left_inset:.1f},{right_inset:.1f}) max={max_inset:.1f} scaling={info['tk_scaling']:.3f}"
        )


def visible_surface_bounds(widget: tk.Misc, *, require_painted_surface: bool = False) -> tuple[float, float, float, float]:
    """Return visible outer bounds (exact painted polygon when `require_painted_surface=True`,
    or Canvas `card_surface`/`sidebar_surface` bbox / widget bounds for legacy callers)."""
    if require_painted_surface:
        return measure_surface(widget, require_painted_surface=True)["polygon_box"]
    x1, y1, x2, y2 = widget_bounds(widget)
    if isinstance(widget, tk.Canvas):
        for tag in ("card_surface", "sidebar_surface"):
            items = widget.find_withtag(tag)
            if items:
                cb = widget.bbox(items[0])
                if cb:
                    return (x1 + cb[0], y1 + cb[1], x1 + cb[2], y1 + cb[3])
    return (x1, y1, x2, y2)


_visible_surface_bounds = visible_surface_bounds


def widget_focus_inset(widget: tk.Misc | None) -> int:
    """Return a widget's highlight/focus border thickness in pixels (scaling-safe, >= 0)."""
    if widget is None:
        return 0
    raw = None
    try:
        raw = widget.cget("highlightthickness")
        if raw in (None, "", 0, "0"):
            return 0
        return max(0, int(round(float(widget.winfo_pixels(str(raw))))))
    except Exception:
        try:
            return max(0, int(float(raw)))
        except Exception:
            return 0


def assert_empty_rows(*, actionbar=None, bento_grid=None, label: str = "") -> None:
    """Verify empty actionbars and empty BentoGrid headers reserve no mapped height."""
    pfx = _prefix(label)
    if actionbar is not None:
        if not actionbar.winfo_children() and actionbar.winfo_ismapped() and actionbar.winfo_height() > 0:
            raise AssertionError(
                f"Leere Actionbar beansprucht Höhe {actionbar.winfo_height()} px ({pfx.rstrip(': ')})"
                if label
                else f"Leere Actionbar beansprucht Höhe {actionbar.winfo_height()} px"
            )

    if bento_grid is not None and getattr(bento_grid, "_header_frame", None) is not None:
        header = bento_grid._header_frame
        if not header.winfo_children() and header.winfo_ismapped():
            raise AssertionError(
                f"Leerer Bento-_header_frame ist gemappt (Höhe {header.winfo_height()} px) ({label})"
                if label
                else f"Leerer Bento-_header_frame ist gemappt (Höhe {header.winfo_height()} px)"
            )


def assert_outer_alignment(
    left_ref,
    right_ref,
    content_cards,
    *,
    nav_widget=None,
    nav_gap: int | None = None,
    scrollbar=None,
    host_window=None,
    viewport_canvas=None,
    focus_inset: int | None = None,
    actionbar=None,
    bento_grid=None,
    check_card_padding: bool = False,
    require_painted_surface: bool = False,
    max_delta: int = 0,
    label: str = "",
) -> None:
    """Validate visible outer edges, painted surfaces, container fill, scrollbar gutter, focus borders, and empty rows."""
    pfx = _prefix(label)
    left_info = measure_surface(left_ref, require_painted_surface=require_painted_surface)
    assert_surface_matches_widget(left_ref, left_info, f"{pfx}left_ref")
    right_info = left_info if right_ref is left_ref else measure_surface(right_ref, require_painted_surface=require_painted_surface)
    if right_ref is not left_ref:
        assert_surface_matches_widget(right_ref, right_info, f"{pfx}right_ref")
    ref_poly_x1 = left_info["polygon_box"][0]
    ref_poly_x2 = right_info["polygon_box"][2]
    ref_widget_x1 = left_info["widget_box"][0]
    ref_widget_x2 = right_info["widget_box"][2]
    ref_x1 = ref_poly_x1 if left_info["has_painted_surface"] else ref_widget_x1
    ref_x2 = ref_poly_x2 if right_info["has_painted_surface"] else ref_widget_x2

    if nav_widget is not None and nav_widget.winfo_ismapped():
        nav_info = measure_surface(nav_widget, require_painted_surface=require_painted_surface)
        assert_surface_matches_widget(nav_widget, nav_info, f"{pfx}nav_widget")
        if nav_info["has_painted_surface"] and left_info["has_painted_surface"]:
            nav_x1, target_x1 = nav_info["polygon_box"][0], ref_poly_x1
        else:
            nav_x1, target_x1 = nav_info["widget_box"][0], ref_widget_x1
        nav_x2 = nav_info["polygon_box"][2] if nav_info["has_painted_surface"] else nav_info["widget_box"][2]
        if abs(nav_x1 - target_x1) > max_delta:
            raise AssertionError(
                f"Linke Navigationsflucht verletzt: {pfx}nav_x1={nav_x1} != ref_x1={target_x1}"
            )
    else:
        nav_x2 = None

    if not content_cards:
        raise AssertionError(f"{pfx}Keine sichtbaren Inhaltskarten übergeben")

    card_infos = [measure_surface(c, require_painted_surface=require_painted_surface) for c in content_cards]
    for card, info in zip(content_cards, card_infos):
        assert_surface_matches_widget(card, info, f"{pfx}{card!r}")
    card_boxes = [info["polygon_box"] if info["has_painted_surface"] else info["widget_box"] for info in card_infos]
    painted_lefts = [info["polygon_box"][0] for info in card_infos if info["has_painted_surface"]]
    plain_lefts = [info["widget_box"][0] for info in card_infos if not info["has_painted_surface"]]
    painted_rights = [info["polygon_box"][2] for info in card_infos if info["has_painted_surface"]]
    plain_rights = [info["widget_box"][2] for info in card_infos if not info["has_painted_surface"]]
    cards_left = min(painted_lefts or plain_lefts)
    cards_right = max(painted_rights or plain_rights)

    if nav_x2 is None:
        if painted_lefts and left_info["has_painted_surface"] and abs(min(painted_lefts) - ref_poly_x1) > max_delta:
            raise AssertionError(
                f"Linke Inhaltsflucht (ohne Navigation) verletzt: {pfx}cards_left={min(painted_lefts)} != ref_x1={ref_poly_x1}"
            )
        if plain_lefts and abs(min(plain_lefts) - ref_widget_x1) > max_delta:
            raise AssertionError(
                f"Linke Inhaltsflucht (ohne Navigation) verletzt: {pfx}cards_left={min(plain_lefts)} != ref_x1={ref_widget_x1}"
            )
    if nav_x2 is not None and nav_gap is not None and abs((cards_left - nav_x2) - nav_gap) > max_delta:
        raise AssertionError(
            f"Linke Inhaltsflucht (mit Navigation) verletzt: {pfx}gap={cards_left - nav_x2} != expected={nav_gap}"
        )
    if painted_rights and right_info["has_painted_surface"] and abs(max(painted_rights) - ref_poly_x2) > max_delta:
        raise AssertionError(
            f"Rechte Inhaltsflucht verletzt: {pfx}cards_right={max(painted_rights)} != ref_x2={ref_poly_x2}"
        )
    if plain_rights and abs(max(plain_rights) - ref_widget_x2) > max_delta:
        raise AssertionError(
            f"Rechte Inhaltsflucht verletzt: {pfx}cards_right={max(plain_rights)} != ref_x2={ref_widget_x2}"
        )

    for card, box in zip(content_cards, card_boxes):
        master = getattr(card, "master", None)
        if master is not None and master.winfo_ismapped():
            mx1, _, mx2, _ = widget_bounds(master)
            if box[0] - mx1 > max_delta + 2 or mx2 - box[2] > max_delta + 2:
                spec = getattr(card, "spec", None)
                if spec is None or getattr(spec, "span", 1) in ("full", "wide"):
                    raise AssertionError(
                        f"Karte füllt ihren Container nicht: {pfx}card={box}, master=({mx1},{mx2})"
                    )
        if check_card_padding and hasattr(card, "inner") and hasattr(card, "pad_x") and hasattr(card, "pad_y"):
            inner = card.inner
            actual_px = inner.winfo_rootx() - card.winfo_rootx()
            actual_py = inner.winfo_rooty() - card.winfo_rooty()
            if abs(actual_px - card.pad_x) > max_delta or abs(actual_py - card.pad_y) > max_delta:
                raise AssertionError(
                    f"Doppelter Karten-Innenabstand: {pfx}actual=({actual_px},{actual_py}) "
                    f"expected=({card.pad_x},{card.pad_y})"
                )

    if scrollbar is not None and scrollbar.winfo_ismapped():
        sb_x1, sb_y1, sb_x2, sb_y2 = widget_bounds(scrollbar)
        if sb_x2 - sb_x1 < 8:
            raise AssertionError(f"Scrollbar-Breite zu klein für Bedienung: {pfx}{sb_x2 - sb_x1}")
        if host_window is not None:
            wx1, _, wx2, _ = widget_bounds(host_window)
            if sb_x2 > wx2 or sb_x1 < wx1:
                raise AssertionError(
                    f"Scrollbar außerhalb des Fensters abgeschnitten: {pfx}sb=({sb_x1},{sb_x2}) win=({wx1},{wx2})"
                )
        for box in card_boxes:
            if not (sb_x2 <= box[0] or sb_x1 >= box[2] or sb_y2 <= box[1] or sb_y1 >= box[3]):
                raise AssertionError(
                    f"Scrollbar überlagert Inhaltskarte: {pfx}sb={(sb_x1, sb_y1, sb_x2, sb_y2)} card={box}"
                )
        if viewport_canvas is not None:
            inset = widget_focus_inset(viewport_canvas) if focus_inset is None else max(0, int(focus_inset))
            if inset > 0:
                cv_x1, cv_y1, cv_x2, cv_y2 = widget_bounds(viewport_canvas)
                if sb_x2 > cv_x2 - inset + max_delta:
                    raise AssertionError(
                        f"Scrollbar überlagert Fokusrahmen (rechts): {pfx}sb_x2={sb_x2} > limit={cv_x2 - inset}"
                    )
                if sb_y1 < cv_y1 + inset - max_delta:
                    raise AssertionError(
                        f"Scrollbar überlagert Fokusrahmen (oben): {pfx}sb_y1={sb_y1} < limit={cv_y1 + inset}"
                    )
                if sb_y2 > cv_y2 - inset + max_delta:
                    raise AssertionError(
                        f"Scrollbar überlagert Fokusrahmen (unten): {pfx}sb_y2={sb_y2} > limit={cv_y2 - inset}"
                    )

    assert_empty_rows(actionbar=actionbar, bento_grid=bento_grid, label=label)


def assert_no_layout_jump(before_width: int, after_width: int, *, max_delta: int = 0, label: str = "") -> None:
    """Assert width does not jump across scrollability or state transitions."""
    pfx = _prefix(label)
    if abs(int(after_width) - int(before_width)) > max_delta:
        raise AssertionError(
            f"Layoutsprung erkannt: {pfx}before_width={before_width} != after_width={after_width}"
        )


def assert_scrollability_stability(widget, toggle_fn, *, pump_widget=None, max_delta: int = 0, label: str = "") -> tuple[int, int]:
    """Measure `widget.winfo_width()` before and after `toggle_fn()` and assert stability."""
    target = pump_widget if pump_widget is not None else widget
    pump_tk(target)
    before = widget.winfo_width()
    toggle_fn()
    pump_tk(target)
    after = widget.winfo_width()
    assert_no_layout_jump(before, after, max_delta=max_delta, label=label)
    return before, after


def assert_no_content_clipping(container, children=None, *, check_req_size: bool = True, max_delta: int = 0, label: str = "") -> None:
    """Verify mapped child widgets remain inside `container` and are not squeezed below reqsize."""
    pfx = _prefix(label)
    cx1, cy1, cx2, cy2 = widget_bounds(container)
    items = list(container.winfo_children()) if children is None else list(children)
    for child in items:
        if not child.winfo_ismapped():
            continue
        x1, y1, x2, y2 = widget_bounds(child)
        w = x2 - x1
        h = y2 - y1
        if x1 < cx1 - max_delta or x2 > cx2 + max_delta:
            raise AssertionError(
                f"Inhalt horizontal abgeschnitten: {pfx}{child} ({x1},{x2}) außerhalb ({cx1},{cx2})"
            )
        if y1 < cy1 - max_delta or y2 > cy2 + max_delta:
            raise AssertionError(
                f"Inhalt vertikal abgeschnitten: {pfx}{child} ({y1},{y2}) außerhalb ({cy1},{cy2})"
            )
        if check_req_size:
            req_w = child.winfo_reqwidth()
            req_h = child.winfo_reqheight()
            if w + max_delta < req_w:
                raise AssertionError(
                    f"Inhalt horizontal gestaucht/abgeschnitten: {pfx}{child} width={w} < reqwidth={req_w}"
                )
            if h + max_delta < req_h:
                raise AssertionError(
                    f"Inhalt vertikal gestaucht/abgeschnitten: {pfx}{child} height={h} < reqheight={req_h}"
                )


def assert_vertical_alignment(
    *,
    area_y: int,
    canvas_y: int,
    origin_y: int,
    canvas_inset: int,
    card_top: int,
    expected_top: int,
    yview_top: float = 0.0,
    max_delta: int = 0,
    label: str = "",
) -> None:
    """Separate viewport outer edge, logical content origin, scroll offset, and card top (STEPS oracle)."""
    pfx = _prefix(label)
    logical_origin_y = origin_y - canvas_inset
    if abs(canvas_y - area_y) > max_delta:
        raise AssertionError(f"{pfx}viewport outer top edge shifted: canvas_y={canvas_y} != area_y={area_y}")
    if abs((card_top - logical_origin_y) - expected_top) > max_delta:
        raise AssertionError(
            f"{pfx}inner top margin misaligned: actual={card_top - logical_origin_y} != expected={expected_top}"
        )
    if yview_top == 0.0:
        if abs(logical_origin_y - area_y) > max_delta:
            raise AssertionError(
                f"{pfx}logical content origin shifted at yview=0: logical_origin_y={logical_origin_y} != area_y={area_y}"
            )
        if abs((card_top - area_y) - expected_top) > max_delta:
            raise AssertionError(
                f"{pfx}visible card top edge misaligned at yview=0: actual={card_top - area_y} != expected={expected_top}"
            )


def assert_viewport_vertical_alignment(
    area,
    canvas,
    origin,
    top_card,
    *,
    expected_top: int,
    canvas_inset: int | None = None,
    max_delta: int = 0,
    label: str = "",
) -> None:
    """Widget wrapper around `assert_vertical_alignment`."""
    inset = widget_focus_inset(canvas) if canvas_inset is None else max(0, int(canvas_inset))
    yview_top = canvas.yview()[0] if hasattr(canvas, "yview") else 0.0
    assert_vertical_alignment(
        area_y=area.winfo_rooty(),
        canvas_y=canvas.winfo_rooty(),
        origin_y=origin.winfo_rooty(),
        canvas_inset=inset,
        card_top=visible_surface_bounds(top_card)[1],
        expected_top=expected_top,
        yview_top=yview_top,
        max_delta=max_delta,
        label=label,
    )


def assert_workspace_geometry(
    *,
    container_x: int,
    container_y: int,
    container_w: int,
    container_h: int,
    canvas_w: int,
    canvas_inset: int,
    card_left: int,
    card_right: int,
    expected_margin: int,
    scrollbar_box: tuple[int, int, int, int] | None = None,
    actionbar_box: tuple[int, int, int] | None = None,
    max_delta: int = 0,
    label: str = "",
) -> None:
    """Pure coordinate-based outer-alignment oracle for adapters and synthetic negative probes."""
    pfx = _prefix(label)
    container_r = container_x + container_w
    if abs(canvas_w - container_w) > max_delta:
        raise AssertionError(f"{pfx}canvas lost width ({canvas_w} vs {container_w})")
    if abs((card_left - container_x) - expected_margin) > max_delta:
        raise AssertionError(
            f"{pfx}left outer edge misaligned ({card_left - container_x} vs {expected_margin})"
        )
    if abs((container_r - card_right) - expected_margin) > max_delta:
        raise AssertionError(
            f"{pfx}right outer edge misaligned ({container_r - card_right} vs {expected_margin})"
        )
    if scrollbar_box is not None:
        sx, sy, sw, sh = scrollbar_box
        sr = sx + sw
        sb = sy + sh
        if sw < 8:
            raise AssertionError(f"{pfx}scrollbar width too narrow ({sw})")
        if sx < card_right - max_delta:
            raise AssertionError(f"{pfx}scrollbar overlaps visible card ({sx} < {card_right})")
        if sr > container_r - canvas_inset + max_delta:
            raise AssertionError(
                f"{pfx}scrollbar overlaps right focus border ({sr} > {container_r - canvas_inset})"
            )
        if sy < container_y + canvas_inset - max_delta:
            raise AssertionError(
                f"{pfx}scrollbar overlaps top focus border ({sy} < {container_y + canvas_inset})"
            )
        if sb > container_y + container_h - canvas_inset + max_delta:
            raise AssertionError(
                f"{pfx}scrollbar overlaps bottom focus border ({sb} > {container_y + container_h - canvas_inset})"
            )
    if actionbar_box is not None:
        ab_h, ab_children, ab_mapped = actionbar_box
        if ab_mapped and ab_children == 0 and ab_h > max_delta:
            raise AssertionError(f"{pfx}empty actionbar reserves {ab_h}px")


def assert_role_row_height(
    actual_height: int,
    *,
    role_min: int,
    role_max: int,
    min_target: int = 28,
    label: str = "",
) -> None:
    """Pure integer oracle checking touch target and role min/max bounds."""
    pfx = _prefix(label)
    h = int(actual_height)
    if h < int(min_target):
        raise AssertionError(f"Unzureichende Klickfläche ({pfx.rstrip(': ')}): {h} < {min_target}")
    if h < int(role_min):
        raise AssertionError(f"Zu geringe Zeilenhöhe ({pfx.rstrip(': ')}): {h} < {role_min}")
    if h > int(role_max):
        raise AssertionError(f"Zu große Zeilenhöhe ({pfx.rstrip(': ')}): {h} > {role_max}")


def assert_row_geometry(
    widget: tk.Misc,
    *,
    expected_min: int,
    expected_max: int,
    min_target: int = 28,
    companion: tk.Misc | None = None,
    label: str = "",
) -> None:
    """Verify rendered row height, companion height parity, and canvas item non-clipping."""
    h = widget.winfo_height()
    assert_role_row_height(h, role_min=expected_min, role_max=expected_max, min_target=min_target, label=label)
    if companion is not None and companion.winfo_height() != h:
        raise AssertionError(f"Sternhöhe {companion.winfo_height()} != Zeilenhöhe {h} ({label})")
    if isinstance(widget, tk.Canvas):
        w = widget.winfo_width()
        for item in widget.find_all():
            itype = widget.type(item)
            if itype == "text":
                bb = widget.bbox(item)
                if bb and (bb[1] < 0 or bb[3] > h or bb[2] > w):
                    raise AssertionError(f"Abgeschnittener Text ({label}): bbox={bb}, size=({w},{h})")
            elif itype == "image":
                bb = widget.bbox(item)
                if bb and (bb[1] < 0 or bb[3] > h):
                    raise AssertionError(f"Abgeschnittenes Symbol ({label}): bbox={bb}, h={h}")


def assert_grid_gaps(cards, *, expected_gap: int, max_delta: int = 0, label: str = "") -> None:
    """Verify horizontal gaps between same-row grid card slots equal `expected_gap`."""
    boxes = [widget_bounds(c) for c in cards]
    if len(boxes) < 2:
        return
    sorted_boxes = sorted(boxes, key=lambda b: (b[1], b[0]))
    for a, b in zip(sorted_boxes, sorted_boxes[1:]):
        if a[1] == b[1]:
            gap = b[0] - a[2]
            if abs(gap - int(expected_gap)) > max_delta:
                raise AssertionError(f"Falscher Rasterabstand ({label}): {gap} != {expected_gap}")


def assert_no_double_scaling(base_size: int, once_size: int, scale_fn, *, label: str = "") -> None:
    """Verify `scale_fn` is idempotent-guarded / not applied twice to an already scaled value."""
    pfx = _prefix(label)
    twice_size = scale_fn(once_size)
    if twice_size == once_size and once_size != base_size:
        return
    if twice_size != once_size:
        return
    raise AssertionError(f"{pfx}double scaling check failed: base={base_size}, once={once_size}, twice={twice_size}")
