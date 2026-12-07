"""Animated SVG diagrams for the lectures -- described in a few lines of Python.

Why this exists: a lecture you can *watch* sticks better than a paragraph. GitHub plays animated
SVGs when they are embedded as images, so each module README can show, say, the agent loop as a
dot travelling between boxes with a caption explaining every step. Writing that SVG by hand is
painful and inconsistent, so you describe the *idea* and this module draws it.

Four kinds of diagram (all loop forever, all share one look):

    Flow      boxes + arrows; a dot travels along each arrow in order     (pipelines, loops)
    Sequence  actors + lifelines; messages appear top to bottom           (API conversations)
    Chips     rows of small labelled chips that appear one by one         (tokens, chunks)
    Stack     layers that build up bottom to top                          (architectures)

Quick taste::

    from academy.diagrams import Flow, Go, Node

    DIAGRAMS = [
        Flow(
            name="hello-flow",
            title="A request, in two steps",
            nodes=[Node("you", "Your code", 0, 0, "sky"), Node("api", "Claude API", 1, 0, "violet")],
            steps=[
                Go("you", "api", "Your code sends a prompt.", label="request"),
                Go("api", "you", "The API sends back a reply.", label="response", bend=24),
            ],
        )
    ]

Put that list in a ``diagrams.py`` next to a module's README, run
``uv run python scripts/build_diagrams.py``, and the SVG lands in that folder's ``assets/``.

Design rules baked in (so every diagram is readable on GitHub's light AND dark themes):
  * every diagram draws its own dark card, so it never depends on the page background;
  * the *static* picture is complete without animation (SMIL-less viewers still see the diagram);
    the animation only adds highlights, travelling dots and captions on top;
  * captions are limited to two lines -- if you need more, split the step.
"""

from __future__ import annotations

import math
import textwrap
from dataclasses import dataclass, field
from xml.sax.saxutils import escape

# ----------------------------------------------------------------------------- look & feel ----
FONT = "ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

COLORS: dict[str, str] = {
    "sky": "#38bdf8",
    "teal": "#2dd4bf",
    "green": "#4ade80",
    "amber": "#fbbf24",
    "rose": "#fb7185",
    "violet": "#a78bfa",
    "slate": "#94a3b8",
}
BG = "#0b1220"
PANEL = "#16213a"
TEXT = "#e5edf8"
MUTED = "#8fa1bd"
DOT = "#fde047"
MIN_WIDTH = 760
MAX_WIDTH = 980
PAD = 28


def _c(color: str) -> str:
    """Resolve a palette name ("sky") or pass a raw ``#rrggbb`` through."""
    if color in COLORS:
        return COLORS[color]
    if color.startswith("#"):
        return color
    raise ValueError(f"unknown color {color!r}; use one of {sorted(COLORS)} or '#rrggbb'")


def _f(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


def _text_w(s: str, size: float = 14, mono: bool = False) -> float:
    """Rough rendered width. SVG has no text measuring; this errs a little wide on purpose."""
    return len(s) * size * (0.62 if mono else 0.56)


# ------------------------------------------------------------------------------- animation ----
@dataclass(frozen=True)
class Clock:
    """One loop of the animation: ``lead`` seconds of calm, then the steps, then a ``hold``."""

    n_steps: int
    step: float = 2.6
    lead: float = 0.5
    hold: float = 2.6

    @property
    def total(self) -> float:
        return self.lead + self.n_steps * self.step + self.hold

    def window(self, i: int) -> tuple[float, float]:
        t0 = self.lead + i * self.step
        return t0, t0 + self.step

    def frac(self, t: float) -> float:
        return min(max(t / self.total, 0.0), 1.0)


def _keytimes(points: list[float], clk: Clock) -> str:
    """Fractions of the loop, 4 decimals (2 would blur steps on a 20-second loop)."""
    out = []
    for p in points:
        if p <= 0:
            out.append("0")
        elif p >= clk.total:
            out.append("1")
        else:
            out.append(f"{clk.frac(p):.4f}".rstrip("0").rstrip("."))
    return ";".join(out)


def pulse_anim(
    attr: str, off: str, on: str, t0: float, t1: float, clk: Clock, ramp: float = 0.18
) -> str:
    """``attr`` is ``off`` except between t0 and t1 (with a short fade either side)."""
    pts = [0, max(0.0, t0 - ramp), t0, t1, min(clk.total, t1 + ramp), clk.total]
    vals = [off, off, on, on, off, off]
    return (
        f'<animate attributeName="{attr}" values="{";".join(vals)}" '
        f'keyTimes="{_keytimes(pts, clk)}" dur="{_f(clk.total)}s" repeatCount="indefinite"/>'
    )


def reveal_anim(attr: str, off: str, on: str, t0: float, clk: Clock, ramp: float = 0.25) -> str:
    """Hidden until t0, then visible until just before the loop restarts."""
    end = clk.total - clk.hold * 0.35
    pts = [0, max(0.0, t0 - ramp), t0, end, min(clk.total, end + ramp), clk.total]
    vals = [off, off, on, on, off, off]
    return (
        f'<animate attributeName="{attr}" values="{";".join(vals)}" '
        f'keyTimes="{_keytimes(pts, clk)}" dur="{_f(clk.total)}s" repeatCount="indefinite"/>'
    )


def dot_motion(path: str, t0: float, t1: float, clk: Clock, r: float = 6.5) -> str:
    """A glowing dot that rides ``path`` from t0 to t1 and is invisible the rest of the loop."""
    move_end = t0 + (t1 - t0) * 0.8
    pts = [0, t0, move_end, clk.total]
    return (
        f'<g opacity="0"><circle r="{_f(r)}" fill="{DOT}" filter="url(#glow)"/>'
        f'<animateMotion path="{path}" dur="{_f(clk.total)}s" repeatCount="indefinite" '
        f'calcMode="linear" keyPoints="0;0;1;1" keyTimes="{_keytimes(pts, clk)}"/>'
        f"{pulse_anim('opacity', '0', '1', t0, move_end + 0.15, clk, ramp=0.08)}</g>"
    )


# ------------------------------------------------------------------------------ svg chrome ----
def _wrap_caption(text: str, width_px: float) -> list[str]:
    chars = max(20, int(width_px / (15 * 0.56)))
    lines = textwrap.wrap(text, width=chars)
    if len(lines) > 2:
        raise ValueError(
            f"caption too long ({len(lines)} lines at ~{chars} chars): {text!r} -- shorten it or split the step"
        )
    return lines


def _defs() -> str:
    markers = "".join(
        f'<marker id="arrow-{name}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="9" '
        f'markerHeight="9" markerUnits="userSpaceOnUse" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{hexv}"/></marker>'
        for name, hexv in COLORS.items()
    )
    return (
        "<defs>"
        '<filter id="glow" x="-100%" y="-100%" width="300%" height="300%">'
        '<feGaussianBlur stdDeviation="3" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        f"{markers}</defs>"
    )


def _frame(
    name: str,
    title: str,
    subtitle: str,
    width: float,
    body: str,
    caption_y: float,
    captions: list[tuple[str, str]],
    clk: Clock,
    extra_height: float = 0,
) -> str:
    """Wrap ``body`` in the card, title, caption panel and progress bar.

    ``captions`` is a list of (animation-xml, caption-text) per step, already windowed.
    """
    if width > MAX_WIDTH:
        raise ValueError(
            f"{name}: diagram is {width:.0f}px wide (max {MAX_WIDTH}). GitHub shrinks wide images and the "
            "text becomes unreadable -- use fewer columns, a smaller col_w=/gap=, or shorter labels."
        )
    cap_h = 70
    height = caption_y + cap_h + 34 + extra_height
    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_f(width)} {_f(height)}" '
        f'width="{_f(width)}" height="{_f(height)}" role="img" aria-labelledby="t d" '
        f'font-family="{FONT}">',
        f'<title id="t">{escape(title)}</title>',
        f'<desc id="d">{escape(subtitle or title)}</desc>',
        _defs(),
        f'<rect width="{_f(width)}" height="{_f(height)}" rx="16" fill="{BG}"/>',
        f'<text x="{PAD}" y="38" font-size="19" font-weight="700" fill="{TEXT}">{escape(title)}</text>',
    ]
    if subtitle:
        parts.append(
            f'<text x="{PAD}" y="58" font-size="13" fill="{MUTED}">{escape(subtitle)}</text>'
        )
    parts.append(body)
    # caption panel
    parts.append(
        f'<rect x="{PAD}" y="{_f(caption_y)}" width="{_f(width - 2 * PAD)}" height="{cap_h}" rx="10" '
        f'fill="{PANEL}" stroke="#263553"/>'
    )
    for i, (anim, text) in enumerate(captions):
        lines = _wrap_caption(text, width - 2 * PAD - 90)
        base = "1" if i == 0 else "0"  # SMIL-less viewers still show step 1
        y0 = caption_y + (28 if len(lines) == 2 else 41)
        tspans = "".join(
            f'<tspan x="{PAD + 66}" y="{_f(y0 + 21 * k)}">{escape(line)}</tspan>'
            for k, line in enumerate(lines)
        )
        badge = (
            f'<text x="{PAD + 16}" y="{_f(caption_y + 41)}" font-size="13" font-weight="700" '
            f'fill="{DOT}" font-family="{MONO}">{i + 1}/{len(captions)}</text>'
        )
        parts.append(
            f'<g opacity="{base}">{badge}<text font-size="15" fill="{TEXT}">{tspans}</text>{anim}</g>'
        )
    # progress bar
    bar_y = caption_y + cap_h + 14
    parts.append(
        f'<rect x="{PAD}" y="{_f(bar_y)}" width="{_f(width - 2 * PAD)}" height="4" rx="2" fill="#1f2d4a"/>'
    )
    parts.append(
        f'<rect x="{PAD}" y="{_f(bar_y)}" width="0" height="4" rx="2" fill="{DOT}">'
        f'<animate attributeName="width" values="0;{_f(width - 2 * PAD)};{_f(width - 2 * PAD)}" '
        f'keyTimes="0;{_f(clk.frac(clk.lead + clk.n_steps * clk.step))};1" dur="{_f(clk.total)}s" '
        f'repeatCount="indefinite"/></rect>'
    )
    parts.append("</svg>")
    return "".join(parts)


# ===================================================================================== Flow ====
@dataclass
class Node:
    """A box on the grid. ``col``/``row`` are grid positions (fractions are fine)."""

    id: str
    label: str
    col: float
    row: float
    color: str = "sky"
    sub: str = ""  # small monospace line under the label, e.g. "messages.create()"
    shape: str = "box"  # box | pill | db

    @property
    def lines(self) -> list[str]:
        return self.label.split("\n")

    @property
    def w(self) -> float:
        widest = max(_text_w(line, 15) for line in self.lines)
        if self.sub:
            widest = max(widest, _text_w(self.sub, 12, mono=True))
        return max(112.0, widest + 36)

    @property
    def h(self) -> float:
        return 26 + 20 * len(self.lines) + (17 if self.sub else 0)


@dataclass
class Go:
    """A step: a dot travels ``src`` -> ``dst`` along an arrow."""

    src: str
    dst: str
    caption: str
    label: str = ""  # short text printed on the arrow
    bend: float = 0.0  # curve the arrow (px). Use the same sign on A->B and B->A to separate them.
    dashed: bool = False  # dashed arrows read as "returns" / "optional"


@dataclass
class Pulse:
    """A step with no movement: a node lights up (e.g. "Claude decides...")."""

    node: str
    caption: str


@dataclass
class Link:
    """A permanent arrow that is not part of the story (structure only)."""

    src: str
    dst: str
    label: str = ""
    bend: float = 0.0
    dashed: bool = False


Step = Go | Pulse


@dataclass
class Flow:
    name: str
    title: str
    nodes: list[Node]
    steps: list[Step]
    links: list[Link] = field(default_factory=list)
    subtitle: str = ""
    col_w: float = 230.0
    row_h: float = 118.0
    step_seconds: float = 2.6

    def captions(self) -> list[str]:
        return [s.caption for s in self.steps]

    # -- geometry -------------------------------------------------------------------------
    def _centers(self) -> dict[str, tuple[float, float]]:
        return {n.id: (n.col * self.col_w, n.row * self.row_h) for n in self.nodes}

    @staticmethod
    def _edge_point(
        node: Node, c: tuple[float, float], toward: tuple[float, float], gap: float
    ) -> tuple[float, float]:
        dx, dy = toward[0] - c[0], toward[1] - c[1]
        if dx == 0 and dy == 0:
            return c
        hw, hh = node.w / 2 + gap, node.h / 2 + gap
        t = min(hw / abs(dx) if dx else math.inf, hh / abs(dy) if dy else math.inf)
        return c[0] + dx * t, c[1] + dy * t

    def _edge_path(
        self, src: Node, dst: Node, cs: dict[str, tuple[float, float]], bend: float
    ) -> tuple[str, tuple[float, float], list[tuple[float, float]]]:
        """SVG path, label anchor, and sample points along the arrow (for collision checks)."""
        a, b = cs[src.id], cs[dst.id]
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        length = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
        nx, ny = -(b[1] - a[1]) / length, (b[0] - a[0]) / length
        ctrl = (mid[0] + nx * bend * 2, mid[1] + ny * bend * 2) if bend else mid
        p0 = self._edge_point(src, a, ctrl, 3)
        p1 = self._edge_point(dst, b, ctrl, 6)
        ts = [i / 12 for i in range(13)]
        if bend:
            path = f"M{_f(p0[0])} {_f(p0[1])} Q{_f(ctrl[0])} {_f(ctrl[1])} {_f(p1[0])} {_f(p1[1])}"
            lab = (
                0.25 * p0[0] + 0.5 * ctrl[0] + 0.25 * p1[0],
                0.25 * p0[1] + 0.5 * ctrl[1] + 0.25 * p1[1],
            )
            pts = [
                (
                    (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * ctrl[0] + t**2 * p1[0],
                    (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * ctrl[1] + t**2 * p1[1],
                )
                for t in ts
            ]
        else:
            path = f"M{_f(p0[0])} {_f(p0[1])} L{_f(p1[0])} {_f(p1[1])}"
            lab = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
            pts = [(p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t) for t in ts]
        return path, lab, pts

    # -- drawing --------------------------------------------------------------------------
    @staticmethod
    def _draw_node(n: Node, cx: float, cy: float) -> str:
        col = _c(n.color)
        x, y = cx - n.w / 2, cy - n.h / 2
        if n.shape == "db":
            ry = 9
            shape = (
                f'<path d="M{_f(x)} {_f(y + ry)} v{_f(n.h - 2 * ry)} a{_f(n.w / 2)} {ry} 0 0 0 {_f(n.w)} 0 '
                f'v{_f(-(n.h - 2 * ry))} a{_f(n.w / 2)} {ry} 0 0 0 {_f(-n.w)} z" fill="{PANEL}" stroke="{col}" stroke-width="2"/>'
                f'<ellipse cx="{_f(cx)}" cy="{_f(y + ry)}" rx="{_f(n.w / 2)}" ry="{ry}" fill="#1d2b4a" stroke="{col}" stroke-width="2"/>'
            )
        else:
            rx = n.h / 2 if n.shape == "pill" else 12
            shape = (
                f'<rect x="{_f(x)}" y="{_f(y)}" width="{_f(n.w)}" height="{_f(n.h)}" rx="{_f(rx)}" '
                f'fill="{PANEL}" stroke="{col}" stroke-width="2"/>'
            )
        total_lines = len(n.lines)
        top = cy - (total_lines * 20 + (17 if n.sub else 0)) / 2 + 15
        texts = "".join(
            f'<text x="{_f(cx)}" y="{_f(top + 20 * i)}" text-anchor="middle" font-size="15" font-weight="600" fill="{TEXT}">{escape(line)}</text>'
            for i, line in enumerate(n.lines)
        )
        if n.sub:
            texts += (
                f'<text x="{_f(cx)}" y="{_f(top + 20 * total_lines + 2)}" text-anchor="middle" font-size="12" '
                f'fill="{col}" font-family="{MONO}">{escape(n.sub)}</text>'
            )
        return shape + texts

    @staticmethod
    def _highlight(n: Node, cx: float, cy: float, anim: str) -> str:
        col = _c(n.color)
        x, y = cx - n.w / 2 - 4, cy - n.h / 2 - 4
        rx = (n.h + 8) / 2 if n.shape == "pill" else 15
        return (
            f'<rect x="{_f(x)}" y="{_f(y)}" width="{_f(n.w + 8)}" height="{_f(n.h + 8)}" rx="{_f(rx)}" '
            f'fill="{col}" fill-opacity="0.16" stroke="{col}" stroke-width="3.5" opacity="0" filter="url(#glow)">{anim}</rect>'
        )

    def render(self) -> str:
        by_id = {n.id: n for n in self.nodes}
        for s in self.steps:
            refs = [s.src, s.dst] if isinstance(s, Go) else [s.node]
            for r in refs:
                if r not in by_id:
                    raise ValueError(f"{self.name}: step refers to unknown node {r!r}")
        clk = Clock(len(self.steps), step=self.step_seconds)
        cs = self._centers()
        # shift everything so the left-most box sits at PAD and the picture is centred if narrow
        left = min(cs[n.id][0] - n.w / 2 for n in self.nodes)
        right = max(cs[n.id][0] + n.w / 2 for n in self.nodes)
        top = min(cs[n.id][1] - n.h / 2 for n in self.nodes)
        bottom = max(cs[n.id][1] + n.h / 2 for n in self.nodes)
        content_w = right - left
        width = max(MIN_WIDTH, content_w + 2 * PAD + 20)
        dx = (width - content_w) / 2 - left
        dy = 92 - top
        cs = {k: (x + dx, y + dy) for k, (x, y) in cs.items()}
        caption_y = bottom + dy + 40

        body: list[str] = []

        # --- resolve each distinct arrow once -------------------------------------------------
        # Parallel arrows between the same two boxes (a request AND its response) are spread into
        # lanes automatically, unless the author set `bend` by hand.
        edges: dict[tuple[str, str, str], dict] = {}
        for lk in self.links:
            edges.setdefault((lk.src, lk.dst, lk.label), {"bend": lk.bend, "dashed": lk.dashed})
        for s_ in self.steps:
            if isinstance(s_, Go):
                edges.setdefault((s_.src, s_.dst, s_.label), {"bend": s_.bend, "dashed": s_.dashed})
        pairs: dict[frozenset[str], list[tuple[str, str, str]]] = {}
        for key in edges:
            pairs.setdefault(frozenset((key[0], key[1])), []).append(key)
        for keys in pairs.values():
            if len(keys) < 2:
                continue
            for i, key in enumerate(keys):
                if edges[key]["bend"]:
                    continue
                offset = (i - (len(keys) - 1) / 2) * 34
                edges[key]["bend"] = offset if key[0] == min(key[0], key[1]) else -offset

        geo: dict[
            tuple[str, str, str], tuple[str, tuple[float, float], list[tuple[float, float]]]
        ] = {}
        label_boxes: list[tuple[str, tuple[float, float, float, float]]] = []
        for key, spec in edges.items():
            geo[key] = self._edge_path(by_id[key[0]], by_id[key[1]], cs, spec["bend"])
            path, lab, pts = geo[key]
            for n in self.nodes:
                if n.id in key[:2]:
                    continue
                cx, cy = cs[n.id]
                if any(abs(x - cx) < n.w / 2 + 4 and abs(y - cy) < n.h / 2 + 4 for x, y in pts):
                    raise ValueError(
                        f"{self.name}: the arrow {key[0]} -> {key[1]} runs through the box {n.id!r}. "
                        f"Move {n.id!r} off that line (change its col/row) or give the step a bend=."
                    )
            if key[2]:
                w = _text_w(key[2], 12, mono=True) + 14
                label_boxes.append((f"{key[0]}->{key[1]}", (lab[0] - w / 2, lab[1] - 11, w, 20)))
        rects = [
            (n.id, (cs[n.id][0] - n.w / 2, cs[n.id][1] - n.h / 2, n.w, n.h)) for n in self.nodes
        ]

        def overlaps(
            a: tuple[float, float, float, float], b: tuple[float, float, float, float]
        ) -> bool:
            return (
                a[0] < b[0] + b[2]
                and b[0] < a[0] + a[2]
                and a[1] < b[1] + b[3]
                and b[1] < a[1] + a[3]
            )

        for i, (name_a, ra) in enumerate(label_boxes):
            for name_b, rb in label_boxes[i + 1 :]:
                if overlaps(ra, rb):
                    raise ValueError(
                        f"{self.name}: the labels on {name_a} and {name_b} overlap. "
                        "Shorten a label, or set a different bend= on one of the arrows."
                    )
            for node_id, rn in rects:
                if overlaps(ra, rn):
                    raise ValueError(
                        f"{self.name}: the label on {name_a} sits on top of the box {node_id!r}. "
                        "Move the boxes further apart (col_w=) or shorten the label."
                    )

        drawn: list[str] = []
        for key, spec in edges.items():
            path, lab, _ = geo[key]
            col = by_id[key[0]].color
            dash = ' stroke-dasharray="7 6"' if spec["dashed"] else ""
            svg = (
                f'<path d="{path}" fill="none" stroke="{_c(col)}" stroke-opacity="0.55" stroke-width="2.2"{dash} '
                f'marker-end="url(#arrow-{col if col in COLORS else "slate"})"/>'
            )
            if key[2]:
                w = _text_w(key[2], 12, mono=True) + 14
                svg += (
                    f'<rect x="{_f(lab[0] - w / 2)}" y="{_f(lab[1] - 11)}" width="{_f(w)}" height="20" rx="6" '
                    f'fill="{BG}" fill-opacity="0.92"/>'
                    f'<text x="{_f(lab[0])}" y="{_f(lab[1] + 4)}" text-anchor="middle" font-size="12" '
                    f'font-family="{MONO}" fill="{MUTED}">{escape(key[2])}</text>'
                )
            drawn.append(svg)
        step_paths: list[str | None] = [
            geo[(s_.src, s_.dst, s_.label)][0] if isinstance(s_, Go) else None for s_ in self.steps
        ]
        body.extend(drawn)
        for n in self.nodes:
            body.append(self._draw_node(n, *cs[n.id]))

        captions: list[tuple[str, str]] = []
        overlays: list[str] = []
        for i, s in enumerate(self.steps):
            t0, t1 = clk.window(i)
            captions.append(
                (pulse_anim("opacity", "0", "1", t0 - 0.05, t1 - 0.05, clk, ramp=0.2), s.caption)
            )
            if isinstance(s, Go):
                path = step_paths[i]
                assert path is not None
                col = by_id[s.src].color
                overlays.append(
                    f'<path d="{path}" fill="none" stroke="{_c(col)}" stroke-width="4" stroke-linecap="round" '
                    f'opacity="0" filter="url(#glow)">{pulse_anim("opacity", "0", "1", t0, t1, clk)}</path>'
                )
                mid = t0 + (t1 - t0) * 0.45
                overlays.append(
                    self._highlight(
                        by_id[s.src], *cs[s.src], pulse_anim("opacity", "0", "1", t0, mid, clk)
                    )
                )
                overlays.append(
                    self._highlight(
                        by_id[s.dst], *cs[s.dst], pulse_anim("opacity", "0", "1", mid, t1, clk)
                    )
                )
                overlays.append(dot_motion(path, t0, t1, clk))
            else:
                overlays.append(
                    self._highlight(
                        by_id[s.node], *cs[s.node], pulse_anim("opacity", "0", "1", t0, t1, clk)
                    )
                )
        body.extend(overlays)
        return _frame(
            self.name, self.title, self.subtitle, width, "".join(body), caption_y, captions, clk
        )


# ================================================================================= Sequence ====
@dataclass
class Actor:
    id: str
    label: str
    color: str = "sky"
    sub: str = ""


@dataclass
class Msg:
    """A message arrow between two actors (``src == dst`` draws a self-loop)."""

    src: str
    dst: str
    text: str
    caption: str
    dashed: bool = False  # returns / responses


@dataclass
class Note:
    """A note box sitting on an actor (or spanning two actors)."""

    actor: str
    text: str
    caption: str
    to: str | None = None
    color: str = "amber"


@dataclass
class Sequence:
    name: str
    title: str
    actors: list[Actor]
    steps: list[Msg | Note]
    subtitle: str = ""
    gap: float = 220.0
    row_h: float = 62.0
    step_seconds: float = 2.6

    def captions(self) -> list[str]:
        return [s.caption for s in self.steps]

    def render(self) -> str:
        ids = [a.id for a in self.actors]
        for s in self.steps:
            refs = [s.src, s.dst] if isinstance(s, Msg) else [s.actor] + ([s.to] if s.to else [])
            for r in refs:
                if r not in ids:
                    raise ValueError(f"{self.name}: step refers to unknown actor {r!r}")
        clk = Clock(len(self.steps), step=self.step_seconds)
        content_w = (len(self.actors) - 1) * self.gap + 150
        width = max(MIN_WIDTH, content_w + 2 * PAD + 20)
        x0 = (width - (len(self.actors) - 1) * self.gap) / 2
        ax = {a.id: x0 + i * self.gap for i, a in enumerate(self.actors)}
        head_y = 84.0
        head_h = 52.0
        first_row = head_y + head_h + 44
        last_row = first_row + (len(self.steps) - 1) * self.row_h
        life_end = last_row + 34
        body: list[str] = []
        for a in self.actors:
            col = _c(a.color)
            body.append(
                f'<line x1="{_f(ax[a.id])}" y1="{_f(head_y + head_h)}" x2="{_f(ax[a.id])}" y2="{_f(life_end)}" '
                f'stroke="{col}" stroke-opacity="0.35" stroke-dasharray="5 6" stroke-width="1.6"/>'
            )
        for a in self.actors:
            col = _c(a.color)
            w = max(
                120.0, _text_w(a.label, 15) + 34, _text_w(a.sub, 12, mono=True) + 30 if a.sub else 0
            )
            h = head_h
            body.append(
                f'<rect x="{_f(ax[a.id] - w / 2)}" y="{_f(head_y)}" width="{_f(w)}" height="{h}" rx="12" '
                f'fill="{PANEL}" stroke="{col}" stroke-width="2"/>'
                f'<text x="{_f(ax[a.id])}" y="{_f(head_y + (22 if a.sub else 31))}" text-anchor="middle" font-size="15" '
                f'font-weight="600" fill="{TEXT}">{escape(a.label)}</text>'
            )
            if a.sub:
                body.append(
                    f'<text x="{_f(ax[a.id])}" y="{_f(head_y + 41)}" text-anchor="middle" font-size="11.5" '
                    f'font-family="{MONO}" fill="{col}">{escape(a.sub)}</text>'
                )
        captions: list[tuple[str, str]] = []
        color_of = {a.id: a.color for a in self.actors}
        for i, s in enumerate(self.steps):
            t0, t1 = clk.window(i)
            y = first_row + i * self.row_h
            captions.append(
                (pulse_anim("opacity", "0", "1", t0 - 0.05, t1 - 0.05, clk, ramp=0.2), s.caption)
            )
            if isinstance(s, Msg):
                col = _c(color_of[s.src])
                mark = f"arrow-{color_of[s.src] if color_of[s.src] in COLORS else 'slate'}"
                dash = ' stroke-dasharray="7 6"' if s.dashed else ""
                if s.src == s.dst:
                    x = ax[s.src]
                    path = f"M{_f(x)} {_f(y - 12)} h44 v28 h-44"
                    label_xy, anchor = (x + 54, y + 4), "start"
                else:
                    a, b = ax[s.src], ax[s.dst]
                    if _text_w(s.text, 13, mono=True) > abs(b - a) - 10:
                        raise ValueError(
                            f"{self.name}: message {s.text!r} is wider than its arrow. "
                            "Shorten it or raise gap= on the Sequence."
                        )
                    sign = 1 if b > a else -1
                    path = f"M{_f(a)} {_f(y)} L{_f(b - sign * 7)} {_f(y)}"
                    label_xy, anchor = ((a + b) / 2, y - 9), "middle"
                label = (
                    f'<text x="{_f(label_xy[0])}" y="{_f(label_xy[1])}" text-anchor="{anchor}" font-size="13" '
                    f'font-family="{MONO}" fill="{TEXT}">{escape(s.text)}</text>'
                )
                body.append(
                    f'<g opacity="1"><path d="{path}" fill="none" stroke="{col}" stroke-width="2.2"{dash} '
                    f'marker-end="url(#{mark})"/>{label}{reveal_anim("opacity", "0", "1", t0, clk)}</g>'
                )
                body.append(
                    f'<path d="{path}" fill="none" stroke="{col}" stroke-width="4.5" stroke-linecap="round" '
                    f'opacity="0" filter="url(#glow)">{pulse_anim("opacity", "0", "1", t0, t1, clk)}</path>'
                )
                body.append(dot_motion(path, t0, t1, clk, r=6))
            else:
                a = ax[s.actor]
                b = ax[s.to] if s.to else a
                lo, hi = min(a, b), max(a, b)
                w = max(_text_w(s.text, 13, mono=True) + 28, hi - lo + 60)
                cx = (lo + hi) / 2
                col = _c(s.color)
                body.append(
                    f'<g opacity="1"><rect x="{_f(cx - w / 2)}" y="{_f(y - 15)}" width="{_f(w)}" height="30" rx="8" '
                    f'fill="{col}" fill-opacity="0.14" stroke="{col}" stroke-width="1.6"/>'
                    f'<text x="{_f(cx)}" y="{_f(y + 5)}" text-anchor="middle" font-size="13" font-family="{MONO}" '
                    f'fill="{TEXT}">{escape(s.text)}</text>{reveal_anim("opacity", "0", "1", t0, clk)}</g>'
                )
                body.append(
                    f'<rect x="{_f(cx - w / 2 - 3)}" y="{_f(y - 18)}" width="{_f(w + 6)}" height="36" rx="10" fill="none" '
                    f'stroke="{col}" stroke-width="3.5" opacity="0" filter="url(#glow)">'
                    f"{pulse_anim('opacity', '0', '1', t0, t1, clk)}</rect>"
                )
        return _frame(
            self.name, self.title, self.subtitle, width, "".join(body), life_end + 26, captions, clk
        )


# ===================================================================================== Chips ====
@dataclass
class Chip:
    text: str
    color: str = "sky"


@dataclass
class Row:
    label: str
    chips: list[Chip]
    caption: str


@dataclass
class Chips:
    """Rows of chips that pop in one at a time -- for tokens, chunks, fields, list items."""

    name: str
    title: str
    rows: list[Row]
    subtitle: str = ""
    dt: float = 0.42  # seconds between chips

    def captions(self) -> list[str]:
        return [r.caption for r in self.rows]

    def render(self) -> str:
        label_w = max(_text_w(r.label, 13) for r in self.rows) + 24
        chip_gap = 7.0
        line_h = 40.0

        def chip_w(c: Chip) -> float:
            return _text_w(c.text, 14, mono=True) + 22

        # Wrap each row's chips onto as many lines as needed to stay under ~900px.
        avail = 900 - 2 * PAD - label_w
        wrapped: list[list[list[Chip]]] = []
        for r in self.rows:
            lines: list[list[Chip]] = [[]]
            used = 0.0
            for c in r.chips:
                w = chip_w(c) + chip_gap
                if used + w > avail and lines[-1]:
                    lines.append([])
                    used = 0.0
                lines[-1].append(c)
                used += w
            wrapped.append(lines)
        widest = max(sum(chip_w(c) + chip_gap for c in line) for lines in wrapped for line in lines)
        width = max(MIN_WIDTH, PAD * 2 + label_w + widest + 10)

        # Each row gets a time slot: long enough for its chips to pop in AND for the caption to be read.
        slots = [max(len(r.chips) * self.dt + 0.9, 2.6) for r in self.rows]
        lead, hold = 0.5, 2.8
        clk = Clock(
            n_steps=1, step=sum(slots), lead=lead, hold=hold
        )  # one "step" spanning every row
        y = 100.0
        body: list[str] = []
        captions: list[tuple[str, str]] = []
        row_start = lead
        for r, lines, slot in zip(self.rows, wrapped, slots, strict=True):
            body.append(
                f'<text x="{PAD}" y="{_f(y + 22)}" font-size="13" font-weight="600" fill="{MUTED}">{escape(r.label)}</text>'
            )
            j = 0
            for li, line in enumerate(lines):
                x = PAD + label_w
                for c in line:
                    w = chip_w(c)
                    col = _c(c.color)
                    cy = y + li * line_h
                    body.append(
                        f'<g opacity="1"><rect x="{_f(x)}" y="{_f(cy)}" width="{_f(w)}" height="32" rx="8" fill="{col}" '
                        f'fill-opacity="0.16" stroke="{col}" stroke-width="1.8"/>'
                        f'<text x="{_f(x + w / 2)}" y="{_f(cy + 21)}" text-anchor="middle" font-size="14" '
                        f'font-family="{MONO}" fill="{TEXT}">{escape(c.text)}</text>'
                        f"{reveal_anim('opacity', '0', '1', row_start + j * self.dt, clk, ramp=0.2)}</g>"
                    )
                    x += w + chip_gap
                    j += 1
            is_last = r is self.rows[-1]
            end = row_start + slot + (hold * 0.6 if is_last else 0)
            captions.append(
                (pulse_anim("opacity", "0", "1", row_start - 0.05, end, clk, ramp=0.2), r.caption)
            )
            row_start += slot
            y += len(lines) * line_h + 16
        return _frame(
            self.name, self.title, self.subtitle, width, "".join(body), y + 8, captions, clk
        )


# ===================================================================================== Stack ====
@dataclass
class Layer:
    label: str
    sub: str = ""
    color: str = "sky"
    caption: str = ""


@dataclass
class Stack:
    """Layers that build up from the bottom -- for architectures ("what sits on what")."""

    name: str
    title: str
    layers: list[Layer]  # listed TOP to BOTTOM, as you would draw them; they animate bottom-up
    subtitle: str = ""
    step_seconds: float = 2.4

    def captions(self) -> list[str]:
        return [layer.caption or layer.label for layer in reversed(self.layers)]

    def render(self) -> str:
        n = len(self.layers)
        clk = Clock(n, step=self.step_seconds)
        width = MIN_WIDTH
        lh, gap = 58.0, 10.0
        y_top = 88.0
        body: list[str] = []
        captions: list[tuple[str, str]] = []
        for pos, layer in enumerate(self.layers):  # pos 0 = top
            order = n - 1 - pos  # bottom layer appears first
            t0, t1 = clk.window(order)
            y = y_top + pos * (lh + gap)
            col = _c(layer.color)
            sub = (
                f'<text x="{width / 2}" y="{_f(y + 43)}" text-anchor="middle" font-size="12.5" font-family="{MONO}" '
                f'fill="{col}">{escape(layer.sub)}</text>'
                if layer.sub
                else ""
            )
            body.append(
                f'<g opacity="1"><rect x="{PAD + 20}" y="{_f(y)}" width="{_f(width - 2 * PAD - 40)}" height="{lh}" rx="12" '
                f'fill="{PANEL}" stroke="{col}" stroke-width="2"/>'
                f'<text x="{width / 2}" y="{_f(y + (28 if layer.sub else 36))}" text-anchor="middle" font-size="16" '
                f'font-weight="600" fill="{TEXT}">{escape(layer.label)}</text>{sub}'
                f"{reveal_anim('opacity', '0', '1', t0, clk)}</g>"
            )
            body.append(
                f'<rect x="{PAD + 17}" y="{_f(y - 3)}" width="{_f(width - 2 * PAD - 34)}" height="{lh + 6}" rx="14" fill="none" '
                f'stroke="{col}" stroke-width="3.5" opacity="0" filter="url(#glow)">{pulse_anim("opacity", "0", "1", t0, t1, clk)}</rect>'
            )
        # captions run bottom-up (step order)
        for order, layer in enumerate(reversed(self.layers)):
            t0, t1 = clk.window(order)
            captions.append(
                (
                    pulse_anim("opacity", "0", "1", t0 - 0.05, t1 - 0.05, clk, ramp=0.2),
                    layer.caption or layer.label,
                )
            )
        caption_y = y_top + n * (lh + gap) + 8
        return _frame(
            self.name, self.title, self.subtitle, width, "".join(body), caption_y, captions, clk
        )


Diagram = Flow | Sequence | Chips | Stack
