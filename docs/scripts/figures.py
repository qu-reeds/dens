"""Pieces for an essay's inline SVG figures, from lmmx/mibz2's figure scripts.

A figure that is computed gets a script beside this one, `figures_<post>.py`, which imports these
and prints the <svg>. It reads the committed data, so that the figure can be redrawn when the data
changes. The classes and their colours are in docs/site/assets/stylesheets/blog.css.
"""

from html import escape

EASE = 'calcMode="spline" keyTimes="0;1" keySplines="0.4 0 0.2 1"'


def heads(prefix):
    """The arrowhead markers PREFIX-arrow, PREFIX-hi and PREFIX-open, once in each <svg> that uses arrows.

    IDs are shared by the whole page, so each figure needs its own prefix."""
    return "<defs>" + "".join(
        f'<marker id="{prefix}-{name}" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" '
        f'orient="auto"><path class="{cls}" d="M0 0L8 4L0 8z"/></marker>'
        for name, cls in (("arrow", "bf-head"), ("hi", "bf-head-hi"), ("open", "bf-head-open"))) + "</defs>"


def card(x, y, w, h, lines, cls="bf-card", text="bf-t"):
    """A rounded box with its lines of text centred in it."""
    top = y + h / 2 - 8 * (len(lines) - 1) + 4.5
    return f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="7"/>' + "".join(
        f'<text class="{text}" x="{x + w / 2:g}" y="{top + 16 * i:g}" text-anchor="middle">{escape(line)}</text>'
        for i, line in enumerate(lines))


def fade(content, begin, dur=0.45):
    """Content that fades in at BEGIN seconds, for a stepper's frame."""
    return (f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{begin:.2f}s" '
            f'dur="{dur}s" fill="freeze"/>{content}</g>')


def drawn(cls, d, begin, dur=0.55, head=None):
    """A path that draws itself from its start; its arrowhead appears as the line arrives.

    A missing link (bf-arrow-open) fades in instead, because drawing would replace its dashes."""
    if cls == "bf-arrow-open":
        end = f' marker-end="url(#{head})"' if head else ""
        return fade(f'<path class="{cls}" d="{d}"{end}/>', begin, dur)
    out = (f'<path class="{cls}" d="{d}" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1">'
           f'<animate attributeName="stroke-dashoffset" from="1" to="0" begin="{begin:.2f}s" dur="{dur}s" '
           f'fill="freeze" {EASE}/>')
    if head:
        out += f'<set attributeName="marker-end" to="url(#{head})" begin="{begin + dur:.2f}s" fill="freeze"/>'
    return out + "</path>"
