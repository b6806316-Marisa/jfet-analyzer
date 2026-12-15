"""Generate example JFET plots as PNG files (outside the web UI).

Usage:
    python make_plots.py
"""
import os

from jfet import solve_self_bias
from plotting import self_bias_plot_png, transfer_plot_png, write_data_uri

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs")

CASES = [
    ("transfer_curve.png", None),
    ("self_bias_qpoint.png", (15.0, 2.0, 1.0, 8.0, -4.0)),
    ("self_bias_warning.png", (6.0, 2.0, 1.0, 8.0, -4.0)),
]


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)

    write_data_uri(
        transfer_plot_png(8.0, -4.0, -2.0, 2.0),
        os.path.join(OUT_DIR, "transfer_curve.png"),
    )

    for name, case in CASES[1:]:
        vdd, rd, rs, idss, vp = case
        q = solve_self_bias(vdd, rd, rs, idss, vp)
        write_data_uri(
            self_bias_plot_png(idss, vp, rs, q),
            os.path.join(OUT_DIR, name),
        )

    print(f"saved {len(CASES)} plots to {OUT_DIR}")


if __name__ == "__main__":
    main()
