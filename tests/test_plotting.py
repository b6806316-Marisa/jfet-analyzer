from jfet import solve_self_bias
from plotting import (
    self_bias_plot_png,
    self_bias_point_label,
    transfer_plot_png,
    write_data_uri,
)


def test_transfer_plot_returns_png_data_uri():
    uri = transfer_plot_png(8.0, -4.0, -2.0, 2.0)
    assert uri.startswith("data:image/png;base64,")
    assert len(uri) > 1000


def test_self_bias_plot_returns_png_data_uri():
    q = solve_self_bias(15.0, 2.0, 1.0, 8.0, -4.0)
    uri = self_bias_plot_png(8.0, -4.0, 1.0, q)
    assert uri.startswith("data:image/png;base64,")


def test_unsaturated_point_is_not_labelled_qpoint():
    q = solve_self_bias(6.0, 2.0, 1.0, 8.0, -4.0)
    assert "not applicable" in self_bias_point_label(q)


def test_saturated_point_is_labelled_qpoint():
    q = solve_self_bias(15.0, 2.0, 1.0, 8.0, -4.0)
    assert self_bias_point_label(q) == "Q-point"


def test_write_data_uri_saves_png(tmp_path):
    uri = transfer_plot_png(8.0, -4.0, -2.0, 2.0)
    out = tmp_path / "plot.png"
    write_data_uri(uri, out)
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
