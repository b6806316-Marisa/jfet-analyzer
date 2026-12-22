import pytest

from fet import bias_relation, device_current, solve_qpoint
from jfet import solve_self_bias
from plotting import (
    load_line_plot_png,
    load_line_series,
    self_bias_plot_png,
    self_bias_point_label,
    transfer_bias_plot_png,
    transfer_bias_series,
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


EE02 = dict(vdd=15.0, rd=2.0, rs=1.0, idss=8.0, vp=-4.0)


def test_transfer_bias_plot_png():
    q = solve_qpoint("jfet", "self", EE02)
    uri = transfer_bias_plot_png("jfet", EE02, q)
    assert uri.startswith("data:image/png;base64,")


def test_load_line_plot_png():
    q = solve_qpoint("jfet", "self", EE02)
    uri = load_line_plot_png(EE02, q)
    assert uri.startswith("data:image/png;base64,")


def test_transfer_bias_series_q_lies_on_device_and_bias_equations():
    q = solve_qpoint("jfet", "self", EE02)
    s = transfer_bias_series("jfet", EE02, q)
    assert s["q"] == pytest.approx((q.vgsq_v, q.idq_mA))
    assert device_current("jfet", EE02, q.vgsq_v) == pytest.approx(q.idq_mA, abs=1e-9)
    a, b = bias_relation("jfet", "self", EE02)
    assert (a - q.vgsq_v) / b == pytest.approx(q.idq_mA, abs=1e-9)
    assert s["curve"][0][0] == pytest.approx(-4.0)


def test_fixed_bias_series_is_vertical_line():
    params = dict(vdd=15.0, rd=2.0, rs=0.0, vg=-2.0, idss=8.0, vp=-4.0)
    q = solve_qpoint("jfet", "fixed", params)
    s = transfer_bias_series("jfet", params, q)
    assert s["vertical"] == pytest.approx(-2.0)
    assert s["bias"] == []


def test_load_line_series_contains_q():
    q = solve_qpoint("jfet", "self", EE02)
    (x0, y0), (x1, y1) = load_line_series(EE02, q)
    assert (x0, y0) == pytest.approx((0.0, 15.0 / 3.0))
    assert (x1, y1) == pytest.approx((15.0, 0.0))
    slope = (y1 - y0) / (x1 - x0)
    assert y0 + slope * q.vdsq_v == pytest.approx(q.idq_mA)


def test_emos_transfer_series_uses_square_law_domain():
    params = dict(vdd=15.0, rd=2.0, rs=0.0, vg=4.0, vt=2.0, k=1.0)
    q = solve_qpoint("emos", "fixed", params)
    s = transfer_bias_series("emos", params, q)
    xs = [p[0] for p in s["curve"]]
    assert min(xs) == pytest.approx(2.0)
    assert max(xs) > 4.0


# ---- final review fixes ----

from fet import solve_qpoint as _sq
from plotting import load_line_limits, load_line_series as _lls, qpoint_label


def test_load_line_series_ignores_rs_for_fixed():
    params = dict(vdd=15.0, rd=2.0, rs=5.0, vg=-2.0, idss=8.0, vp=-4.0)
    q = _sq("jfet", "fixed", params)
    (x0, y0), (x1, y1) = _lls(params, q)
    assert (x0, y0) == pytest.approx((0.0, 7.5))
    assert (x1, y1) == pytest.approx((15.0, 0.0))


def test_qpoint_label_distinguishes_cutoff_and_warning():
    cut = _sq("emos", "fixed", dict(vdd=15.0, rd=2.0, rs=0.0, vg=1.0, vt=2.0, k=1.0))
    warn = _sq("jfet", "self", dict(vdd=6.0, rd=2.0, rs=1.0, idss=8.0, vp=-4.0))
    sat = _sq("jfet", "self", EE02)
    assert "Cutoff" in qpoint_label(cut)
    assert "not applicable" in qpoint_label(warn)
    assert qpoint_label(sat) == "Q-point"


def test_load_line_limits_include_negative_vdsq():
    params = dict(vdd=5.0, rd=2.0, rs=0.0, vg=4.0, vt=2.0, k=1.0)
    q = _sq("emos", "fixed", params)
    assert q.vdsq_v < 0
    (xmin, xmax), _ = load_line_limits(params, q)
    assert xmin <= q.vdsq_v


# ---- UI adjustments: Q annotation + guide lines ----

from plotting import guide_segments, qpoint_annotation


def test_qpoint_annotation_format():
    q = solve_qpoint("jfet", "self", EE02)
    assert qpoint_annotation(q, "vgs") == "Q (-2.00 V, 2.00 mA)"
    assert qpoint_annotation(q, "vds") == "Q (9.00 V, 2.00 mA)"


def test_cutoff_and_warning_annotation_prefix():
    cut = solve_qpoint("emos", "fixed", dict(vdd=15.0, rd=2.0, rs=0.0, vg=1.0, vt=2.0, k=1.0))
    warn = solve_qpoint("jfet", "self", dict(vdd=6.0, rd=2.0, rs=1.0, idss=8.0, vp=-4.0))
    assert qpoint_annotation(cut, "vgs").startswith("Cutoff")
    assert qpoint_annotation(warn, "vds").startswith("Candidate")


def test_guide_segments_end_at_q():
    segs = guide_segments((-4.2, 0.2), (0.0, 9.2), -2.0, 2.0)
    assert len(segs) == 2
    assert segs[0][0] == pytest.approx((-2.0, 0.0))
    assert segs[0][1] == pytest.approx((-2.0, 2.0))
    assert segs[1][0] == pytest.approx((-4.2, 2.0))
    assert segs[1][1] == pytest.approx((-2.0, 2.0))


def test_guide_segments_right_starts_at_right_axis():
    segs = guide_segments((-4.2, 0.2), (0.0, 9.2), -2.0, 2.0, side="right")
    assert segs[1][0] == pytest.approx((0.2, 2.0))
    assert segs[1][1] == pytest.approx((-2.0, 2.0))
