import pytest
from jfet import (
    InputError,
    check_region,
    solve_self_bias,
    transfer_current,
    transfer_curve,
    validate_device,
)


def test_transfer_at_zero_is_idss():
    r = transfer_current(8.0, -4.0, 0.0)
    assert r.id_mA == pytest.approx(8.0)
    assert r.status == "ok"


def test_transfer_at_vp_is_cutoff():
    r = transfer_current(8.0, -4.0, -4.0)
    assert r.id_mA == pytest.approx(0.0)
    assert r.status == "cutoff"


def test_transfer_midpoint_ac03():
    r = transfer_current(8.0, -4.0, -2.0)
    assert r.id_mA == pytest.approx(2.0)


def test_transfer_below_vp_is_cutoff():
    r = transfer_current(8.0, -4.0, -5.0)
    assert r.id_mA == 0.0
    assert r.status == "cutoff"


def test_transfer_positive_vgs_raises():
    with pytest.raises(InputError):
        transfer_current(8.0, -4.0, 0.5)


def test_validate_rejects_positive_vp():
    with pytest.raises(InputError):
        validate_device(8.0, 4.0)


def test_validate_rejects_zero_vp():
    with pytest.raises(InputError):
        validate_device(8.0, 0.0)


def test_validate_rejects_nonpositive_idss():
    with pytest.raises(InputError):
        validate_device(0.0, -4.0)


def test_curve_starts_at_vp_and_ends_at_zero():
    pts = transfer_curve(8.0, -4.0)
    assert len(pts) == 101
    assert pts[0] == pytest.approx((-4.0, 0.0))
    assert pts[-1] == pytest.approx((0.0, 8.0))


def test_self_bias_ac04():
    q = solve_self_bias(15.0, 2.0, 1.0, 8.0, -4.0)
    assert q.id_mA == pytest.approx(2.0, abs=1e-6)
    assert q.vgs_v == pytest.approx(-2.0, abs=1e-6)
    assert q.vds_v == pytest.approx(9.0, abs=1e-6)
    assert q.saturated is True
    assert q.warning is None


def test_self_bias_low_vdd_warns_ac05():
    q = solve_self_bias(6.0, 2.0, 1.0, 8.0, -4.0)
    assert q.id_mA == pytest.approx(2.0, abs=1e-6)
    assert q.vds_v == pytest.approx(0.0, abs=1e-6)
    assert q.saturated is False
    assert q.warning is not None


def test_self_bias_large_rs_still_solves_ac08():
    q = solve_self_bias(15.0, 2.0, 2.0, 8.0, -4.0)
    assert 0.0 < q.id_mA < 8.0
    assert q.vgs_v == pytest.approx(-q.id_mA * 2.0, abs=1e-6)


def test_self_bias_rejects_bad_resistors():
    with pytest.raises(InputError):
        solve_self_bias(15.0, 0.0, 1.0, 8.0, -4.0)


def test_self_bias_rejects_bad_vdd():
    with pytest.raises(InputError):
        solve_self_bias(0.0, 2.0, 1.0, 8.0, -4.0)


def test_check_region_true_and_false():
    assert check_region(9.0, -2.0, -4.0) is True
    assert check_region(0.0, -2.0, -4.0) is False


def test_self_bias_tiny_idss_is_finite():
    q = solve_self_bias(15.0, 2.0, 1.0, 1e-9, -4.0)
    assert 0.0 <= q.id_mA < 1e-6


def test_curve_awkward_vp_has_exact_endpoints():
    pts = transfer_curve(8.0, -1.289)
    assert len(pts) == 101
    assert pts[0][0] == -1.289
    assert pts[-1][0] == 0.0
    assert all(vgs <= 0.0 for vgs, _ in pts)


def test_curve_rejects_single_point():
    with pytest.raises(InputError):
        transfer_curve(8.0, -4.0, n=1)
