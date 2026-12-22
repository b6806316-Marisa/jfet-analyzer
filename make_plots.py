"""Generate example plots as PNG files (outside the web UI).

Usage:
    python make_plots.py

Lab 05 (JFET transfer / self-bias) and Lab 06 (EE02, EE06, EE09, warning).
"""
import os

from fet import presets, solve_qpoint
from jfet import solve_self_bias
from plotting import (
    load_line_plot_png,
    self_bias_plot_png,
    transfer_bias_plot_png,
    transfer_plot_png,
    write_data_uri,
)

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs")


def _write(name: str, uri: str) -> None:
    write_data_uri(uri, os.path.join(OUT_DIR, name))


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    written = []

    # --- Lab 05 ---------------------------------------------------------
    _write("transfer_curve.png", transfer_plot_png(8.0, -4.0, -2.0, 2.0))
    written.append("transfer_curve.png")

    q_lab5 = solve_self_bias(15.0, 2.0, 1.0, 8.0, -4.0)
    _write("self_bias_qpoint.png", self_bias_plot_png(8.0, -4.0, 1.0, q_lab5))
    written.append("self_bias_qpoint.png")

    q_lab5_warn = solve_self_bias(6.0, 2.0, 1.0, 8.0, -4.0)
    _write("self_bias_warning.png", self_bias_plot_png(8.0, -4.0, 1.0, q_lab5_warn))
    written.append("self_bias_warning.png")

    # --- Lab 06 ---------------------------------------------------------
    p = presets()

    # EE02 JFET self-bias: both graphs
    ee02 = p["EE02"]
    q = solve_qpoint(ee02["device"], ee02["bias"], ee02["params"])
    _write("ee02_transfer_bias.png",
           transfer_bias_plot_png(ee02["device"], ee02["params"], q))
    _write("ee02_load_line.png", load_line_plot_png(ee02["params"], q))
    written += ["ee02_transfer_bias.png", "ee02_load_line.png"]

    # EE06 d-MOSFET divider
    ee06 = p["EE06"]
    q = solve_qpoint(ee06["device"], ee06["bias"], ee06["params"])
    _write("ee06_transfer_bias.png",
           transfer_bias_plot_png(ee06["device"], ee06["params"], q))
    written.append("ee06_transfer_bias.png")

    # EE09 e-MOSFET drain feedback
    ee09 = p["EE09"]
    q = solve_qpoint(ee09["device"], ee09["bias"], ee09["params"])
    _write("ee09_transfer_bias.png",
           transfer_bias_plot_png(ee09["device"], ee09["params"], q))
    written.append("ee09_transfer_bias.png")

    # EE02 with VDD=6 -> model not applicable (warning)
    warn = dict(ee02["params"], vdd=6.0)
    q = solve_qpoint(ee02["device"], ee02["bias"], warn)
    _write("ee02_vdd6_warning.png",
           transfer_bias_plot_png(ee02["device"], warn, q))
    written.append("ee02_vdd6_warning.png")

    print(f"saved {len(written)} plots to {OUT_DIR}")


if __name__ == "__main__":
    main()
