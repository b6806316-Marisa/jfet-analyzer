import pytest
from jfet import InputError, transfer_current, transfer_curve, validate_device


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
