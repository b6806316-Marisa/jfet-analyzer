from jfet import solve_self_bias
from plotting import self_bias_plot_png, transfer_plot_png


def test_transfer_plot_returns_png_data_uri():
    uri = transfer_plot_png(8.0, -4.0, -2.0, 2.0)
    assert uri.startswith("data:image/png;base64,")
    assert len(uri) > 1000


def test_self_bias_plot_returns_png_data_uri():
    q = solve_self_bias(15.0, 2.0, 1.0, 8.0, -4.0)
    uri = self_bias_plot_png(8.0, -4.0, 1.0, q)
    assert uri.startswith("data:image/png;base64,")
