"""Render JFET plots as base64 PNG data URIs. Units: ID (mA), VGS (V)."""
import base64
import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from fet import (  # noqa: E402
    BIAS_LABELS,
    QResult,
    bias_relation,
    device_current,
    threshold,
)
from jfet import QPoint, transfer_curve  # noqa: E402


def _to_data_uri(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def self_bias_point_label(q: QPoint) -> str:
    if q.saturated:
        return "Q-point"
    return "Candidate operating point (model not applicable)"


def self_bias_title(q: QPoint) -> str:
    if q.saturated:
        return "Self-Bias Q-point"
    return "Self-Bias operating point (model not applicable)"


def write_data_uri(uri: str, path) -> None:
    """Decode a PNG data URI and write it to a file."""
    _, encoded = uri.split(",", 1)
    with open(path, "wb") as fh:
        fh.write(base64.b64decode(encoded))


def transfer_plot_png(idss: float, vp: float, vgs: float, id_mA: float) -> str:
    pts = transfer_curve(idss, vp)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]

    fig, ax = plt.subplots(figsize=(6.2, 4.0))
    ax.plot(xs, ys, color="#07766e", linewidth=2.5, label="Shockley model")
    ax.scatter([vgs], [id_mA], color="#a65a2c", zorder=5,
               label="Operating point")
    ax.set_xlabel("V_GS (V)")
    ax.set_ylabel("I_D (mA)")
    ax.set_title("JFET Transfer Characteristic")
    ax.grid(True, alpha=0.3)
    ax.set_xlim(vp - 0.1, 0.1)
    ax.set_ylim(bottom=0)
    ax.legend()
    return _to_data_uri(fig)


def self_bias_plot_png(idss: float, vp: float, rs: float, q: QPoint) -> str:
    pts = transfer_curve(idss, vp)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]

    fig, ax = plt.subplots(figsize=(6.2, 4.0))
    ax.plot(xs, ys, color="#07766e", linewidth=2.5, label="Shockley model")
    ax.plot([vp, 0.0], [-vp / rs, 0.0], "--", color="#4d7fa9",
            linewidth=1.8, label="Self-bias: V_GS = -I_D R_S")
    ax.scatter([q.vgs_v], [q.id_mA], color="#a65a2c", zorder=5,
               label=self_bias_point_label(q))
    ax.set_xlabel("V_GS (V)")
    ax.set_ylabel("I_D (mA)")
    ax.set_title(self_bias_title(q))
    ax.grid(True, alpha=0.3)
    ax.set_xlim(vp - 0.1, 0.1)
    ax.set_ylim(bottom=0)
    ax.legend()
    return _to_data_uri(fig)


# --------------------------------------------------------------------------
# Lab 06: transfer x bias line and drain load line
# --------------------------------------------------------------------------

def _x_domain(device: str, params: dict, q: QResult) -> tuple[float, float]:
    thr = threshold(device, params)
    xmin = thr
    if device == "jfet":
        xmax = 0.0
    else:
        xmax = max(0.0, q.vgsq_v + 1.0, thr + 2.0)
    return xmin, xmax


def transfer_bias_series(device: str, params: dict, q: QResult) -> dict:
    """Curve, bias line and Q in one coordinate frame (V_GS, I_D)."""
    xmin, xmax = _x_domain(device, params, q)
    n = 121
    curve = []
    for i in range(n):
        vgs = xmin + (xmax - xmin) * i / (n - 1)
        curve.append((vgs, device_current(device, params, vgs)))

    a, b = bias_relation(device, q.bias, params)
    y_top = max([p[1] for p in curve] + [q.idq_mA]) * 1.15
    if y_top <= 0:
        y_top = 1.0

    if b == 0.0:
        bias = []
        vertical = a
    else:
        vertical = None
        bias = [(a, 0.0), (a - b * y_top, y_top)]

    return {
        "curve": curve,
        "bias": bias,
        "vertical": vertical,
        "q": (q.vgsq_v, q.idq_mA),
        "xlim": (min(xmin, a, q.vgsq_v) - 0.2,
                 max(xmax, a, q.vgsq_v) + 0.2),
        "ylim": (0.0, y_top),
    }


def transfer_bias_plot_png(device: str, params: dict, q: QResult) -> str:
    s = transfer_bias_series(device, params, q)
    fig, ax = plt.subplots(figsize=(6.2, 4.0))

    ax.plot([p[0] for p in s["curve"]], [p[1] for p in s["curve"]],
            color="#07766e", linewidth=2.5, label="Device transfer")
    if s["bias"]:
        ax.plot([p[0] for p in s["bias"]], [p[1] for p in s["bias"]],
                "--", color="#a65a2c", linewidth=1.8,
                label=BIAS_LABELS[q.bias] + " line")
    else:
        ax.axvline(s["vertical"], linestyle="--", color="#a65a2c",
                   linewidth=1.8, label=BIAS_LABELS[q.bias] + " line")

    ax.scatter([s["q"][0]], [s["q"][1]], color="#103658", zorder=5, s=55,
               label=qpoint_label(q))
    _draw_guides(ax, s["xlim"], s["ylim"], s["q"][0], s["q"][1], side="right")
    _annotate_q(ax, qpoint_annotation(q, "vgs"), s["q"][0], s["q"][1])

    ax.set_xlabel("$V_{GS}$ (V)")
    ax.set_ylabel("$I_D$ (mA)")
    ax.yaxis.tick_right()
    ax.yaxis.set_label_position("right")
    ax.set_title("Transfer Characteristic × Bias Line")
    ax.grid(True, alpha=0.3)
    ax.set_xlim(*s["xlim"])
    ax.set_ylim(*s["ylim"])
    ax.legend(fontsize=8)
    return _to_data_uri(fig)


def qpoint_label(q: QResult) -> str:
    if q.status == "saturation":
        return "Q-point"
    if q.status == "cutoff":
        return "Cutoff point (I_D = 0)"
    return "Candidate point (model not applicable)"


def _qpoint_prefix(q: QResult) -> str:
    if q.status == "saturation":
        return "Q"
    if q.status == "cutoff":
        return "Cutoff"
    return "Candidate"


def qpoint_annotation(q: QResult, axis: str) -> str:
    """Coordinate label next to Q: axis is 'vgs' (graph A) or 'vds' (graph B)."""
    x = q.vgsq_v if axis == "vgs" else q.vdsq_v
    return f"{_qpoint_prefix(q)} ({x:.2f} V, {q.idq_mA:.2f} mA)"


def guide_segments(xlim, ylim, xq, yq, side="left"):
    """Dashed guides from each axis to the Q-point.

    side='left' starts the horizontal guide at the left axis (default);
    side='right' starts it at the right-hand y-axis.
    """
    x_start = xlim[0] if side == "left" else xlim[1]
    return [
        ((xq, ylim[0]), (xq, yq)),
        ((x_start, yq), (xq, yq)),
    ]


def _draw_guides(ax, xlim, ylim, xq, yq, side="left") -> None:
    for (gx1, gy1), (gx2, gy2) in guide_segments(xlim, ylim, xq, yq, side=side):
        ax.plot([gx1, gx2], [gy1, gy2], "--", color="#8aa4b8", linewidth=1.2,
                zorder=2)


def _annotate_q(ax, text: str, xq: float, yq: float) -> None:
    ax.annotate(text, (xq, yq), textcoords="offset points", xytext=(8, 8),
                fontsize=9, color="#103658", zorder=6,
                bbox=dict(boxstyle="round,pad=0.25", fc="white",
                          ec="#cedde7", alpha=0.92))


def load_line_series(params: dict, q: QResult) -> tuple[tuple[float, float],
                                                       tuple[float, float]]:
    """Drain load line endpoints: (0, VDD/(RD+RS)) and (VDD, 0)."""
    rs = params.get("rs", 0.0) if q.bias in ("self", "divider") else 0.0
    total = params["rd"] + rs
    return (0.0, params["vdd"] / total), (params["vdd"], 0.0)


def load_line_limits(params: dict, q: QResult) -> tuple[tuple[float, float],
                                                         tuple[float, float]]:
    (_, y0), _ = load_line_series(params, q)
    xlim = (min(0.0, q.vdsq_v * 1.05), params["vdd"] * 1.02)
    ylim = (min(0.0, q.idq_mA * 1.1), max(y0, q.idq_mA) * 1.15)
    return xlim, ylim


def load_line_plot_png(params: dict, q: QResult) -> str:
    (x0, y0), (x1, y1) = load_line_series(params, q)
    fig, ax = plt.subplots(figsize=(6.2, 4.0))

    ax.plot([x0, x1], [y0, y1], color="#4d7fa9", linewidth=2.2,
            label="DC drain load line")
    ax.scatter([q.vdsq_v], [q.idq_mA], color="#103658", zorder=5, s=55,
               label=qpoint_label(q))
    xlim, ylim = load_line_limits(params, q)
    _draw_guides(ax, xlim, ylim, q.vdsq_v, q.idq_mA)
    _annotate_q(ax, qpoint_annotation(q, "vds"), q.vdsq_v, q.idq_mA)

    ax.set_xlabel("$V_{DS}$ (V)")
    ax.set_ylabel("$I_D$ (mA)")
    ax.set_title("DC Drain Load Line")
    ax.grid(True, alpha=0.3)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.legend(fontsize=8)
    return _to_data_uri(fig)
