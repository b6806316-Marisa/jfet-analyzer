"""Render JFET plots as base64 PNG data URIs. Units: ID (mA), VGS (V)."""
import base64
import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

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
