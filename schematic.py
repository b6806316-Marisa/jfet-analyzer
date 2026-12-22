"""Inline SVG bias schematics for Lab 06.

Each schematic matches the selected FET family and bias network: the
device symbol, the G/D/S terminals, and the placement of RD, RS, RG,
R1 and R2 follow the circuit the solver actually uses.
"""
from html import escape

W, H = 560, 400
RAIL_Y = 50
DEV_X = 170
DRAIN_Y = 150
SOURCE_Y = 260
GATE_Y = 205
GATE_PLATE_X = 140
GATE_NODE_X = 90
RES_HALF = 22
RG_CENTER_Y = 255
R2_CENTER_Y = 265

INK = "#17344b"
WARM = "#a65a2c"
TEAL = "#07766e"

DEVICE_TEXT = {
    "jfet": "JFET (N-channel)",
    "dmos": "d-MOSFET (N-ch)",
    "emos": "e-MOSFET (N-ch)",
}


def _fmt(value) -> str:
    try:
        return f"{float(value):g}"
    except (TypeError, ValueError):
        return str(value)


def _line(x1, y1, x2, y2, color=INK, width=2.0) -> str:
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round"/>')


def _dot(x, y, color=INK) -> str:
    return f'<circle cx="{x}" cy="{y}" r="3.4" fill="{color}"/>'


def _text(x, y, s, anchor="middle", size=12, color=INK, weight="normal") -> str:
    return (f'<text x="{x}" y="{y}" font-family="Tahoma, Arial, sans-serif" '
            f'font-size="{size}" fill="{color}" text-anchor="{anchor}" '
            f'font-weight="{weight}">{escape(str(s))}</text>')


def _resistor_v(x, y_center, label, value, label_anchor="start") -> str:
    top, bottom = y_center - RES_HALF, y_center + RES_HALF
    dx = 14 if label_anchor == "start" else -14
    text = label if value is None else f"{label} {_fmt(value)}"
    return "".join([
        f'<rect x="{x - 8}" y="{top}" width="16" height="44" rx="2" '
        f'fill="#ffffff" stroke="{INK}" stroke-width="2"/>',
        _text(x + dx, y_center + 4, text, anchor=label_anchor),
    ])


def _resistor_h(x_center, y, label, value) -> str:
    left, right = x_center - 22, x_center + 22
    text = label if value is None else f"{label} {_fmt(value)}"
    return "".join([
        f'<rect x="{left}" y="{y - 8}" width="44" height="16" rx="2" '
        f'fill="#ffffff" stroke="{INK}" stroke-width="2"/>',
        _text(x_center, y - 14, text),
    ])


def _ground(x, y) -> str:
    return "".join([
        _line(x, y, x, y + 7),
        _line(x - 14, y + 7, x + 14, y + 7),
        _line(x - 9, y + 13, x + 9, y + 13),
        _line(x - 4, y + 19, x + 4, y + 19),
    ])


def _vdd_rail(vdd) -> str:
    return "".join([
        _line(40, RAIL_Y, 470, RAIL_Y),
        _text(400, RAIL_Y - 12, f"VDD = {_fmt(vdd)} V", weight="bold"),
    ])


def _device(device: str) -> str:
    parts = [_line(DEV_X, DRAIN_Y, DEV_X, SOURCE_Y, width=3.0)]
    parts.append(_line(GATE_PLATE_X, 180, GATE_PLATE_X, 230, width=3.0))
    parts.append(_line(GATE_PLATE_X, GATE_Y, GATE_NODE_X, GATE_Y))

    if device == "jfet":
        # N-channel JFET: gate arrow points into the channel.
        parts.append(_line(GATE_PLATE_X, GATE_Y, 164, GATE_Y))
        parts.append(f'<polygon points="168,{GATE_Y} 158,{GATE_Y - 5} '
                     f'158,{GATE_Y + 5}" fill="{INK}"/>')
    else:
        # MOSFET: substrate/source arrow pointing into the channel.
        parts.append(_line(DEV_X, SOURCE_Y, 205, SOURCE_Y))
        parts.append(_line(205, SOURCE_Y, 205, 225))
        parts.append(_line(205, 225, 174, 225))
        parts.append(f'<polygon points="170,225 180,220 180,230" fill="{INK}"/>')

        if device == "emos":
            # Enhancement mode: broken (normally-off) channel.
            parts[0] = "".join([
                _line(DEV_X, DRAIN_Y, DEV_X, 172, width=3.0),
                _line(DEV_X, 186, DEV_X, 218, width=3.0),
                _line(DEV_X, 232, DEV_X, SOURCE_Y, width=3.0),
            ])

    parts.append(_text(232, 196, DEVICE_TEXT[device], anchor="start",
                       weight="bold", color=TEAL))
    parts.append(_text(DEV_X + 12, DRAIN_Y + 16, "D", anchor="start", size=11))
    parts.append(_text(DEV_X + 12, SOURCE_Y + 14, "S", anchor="start", size=11))
    parts.append(_text(118, GATE_Y - 8, "G", anchor="end", size=11))
    return "".join(parts)


def _gate_network(device: str, bias: str, params: dict) -> str:
    parts = []
    if bias == "fixed":
        vg = params.get("vg", 0.0)
        parts.append(_line(GATE_NODE_X, GATE_Y, 55, GATE_Y))
        parts.append(_line(55, GATE_Y, 55, 240))
        if vg >= 0:
            long_y, short_y = 240, 249
        else:
            long_y, short_y = 249, 240
        parts.append(_line(33, long_y, 77, long_y, width=2.6))
        parts.append(_line(43, short_y, 67, short_y, width=2.6))
        parts.append(_text(27, long_y + 4, "+", anchor="end", size=12, color=WARM))
        parts.append(_text(27, short_y + 4, "−", anchor="end", size=12, color=WARM))
        parts.append(_line(55, 249, 55, 275))
        parts.append(_ground(55, 275))
        parts.append(_text(55, 226, f"VGG = {_fmt(vg)} V", size=11))
    elif bias == "self":
        parts.append(_resistor_v(GATE_NODE_X, RG_CENTER_Y, "RG", None))
        parts.append(_ground(GATE_NODE_X, RG_CENTER_Y + RES_HALF))
    elif bias == "divider":
        parts.append(_line(GATE_NODE_X, RAIL_Y, GATE_NODE_X, 108))
        parts.append(_resistor_v(GATE_NODE_X, 130, "R1", params.get("r1", 0)))
        parts.append(_line(GATE_NODE_X, 152, GATE_NODE_X, GATE_Y))
        parts.append(_dot(GATE_NODE_X, GATE_Y))
        parts.append(_line(GATE_NODE_X, GATE_Y, GATE_NODE_X, 243))
        parts.append(_resistor_v(GATE_NODE_X, R2_CENTER_Y, "R2", params.get("r2", 0)))
        parts.append(_ground(GATE_NODE_X, R2_CENTER_Y + RES_HALF))
        parts.append(_text(GATE_NODE_X - 16, GATE_Y + 4, "VG",
                           anchor="end", size=11, color=WARM))
    elif bias == "feedback":
        parts.append(_line(GATE_NODE_X, GATE_Y, 40, GATE_Y))
        parts.append(_line(40, GATE_Y, 40, DRAIN_Y))
        parts.append(_line(40, DRAIN_Y, 83, DRAIN_Y))
        parts.append(_resistor_h(105, DRAIN_Y, "RG", None))
        parts.append(_line(127, DRAIN_Y, DEV_X, DRAIN_Y))
        parts.append(_dot(DEV_X, DRAIN_Y))
        parts.append(_text(105, DRAIN_Y + 26, "IG ≈ 0 → VG = VD",
                           size=10, color=WARM))
    return "".join(parts)


def _drain_network(params: dict) -> str:
    rd = params.get("rd", 0)
    return "".join([
        _line(DEV_X, RAIL_Y, DEV_X, 103),
        _resistor_v(DEV_X, 125, "RD", rd),
        _line(DEV_X, 147, DEV_X, DRAIN_Y),
        _dot(DEV_X, DRAIN_Y),
    ])


def _source_network(bias: str, params: dict) -> str:
    if bias in ("self", "divider"):
        return "".join([
            _line(DEV_X, SOURCE_Y, DEV_X, 278),
            _resistor_v(DEV_X, 300, "RS", params.get("rs", 0)),
            _ground(DEV_X, 300 + RES_HALF),
        ])
    return "".join([
        _line(DEV_X, SOURCE_Y, DEV_X, 330),
        _ground(DEV_X, 330),
    ])


def schematic_svg(device: str, bias: str, params: dict) -> str:
    """Return an inline SVG schematic for the selected device and bias."""
    body = [
        _vdd_rail(params.get("vdd", 0)),
        _drain_network(params),
        _device(device),
        _gate_network(device, bias, params),
        _source_network(bias, params),
        _text(W - 14, H - 12, "IG ≈ 0 (DC input current is negligible)",
              anchor="end", size=10, color="#486275"),
    ]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
            f'role="img" aria-label="{escape(DEVICE_TEXT[device])}, {escape(bias)} bias">'
            f'<rect width="{W}" height="{H}" fill="#fbfdfe"/>'
            + "".join(body) + "</svg>")
