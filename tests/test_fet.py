import pytest

from fet import (
    InputError,
    bias_relation,
    device_current,
    presets,
    solve_qpoint,
    threshold,
)

CASES = {
    "EE01": ("jfet", "fixed", dict(vdd=15, rd=2, rs=0, vg=-2, idss=8, vp=-4), (2.0, -2.0, 11.0)),
    "EE02": ("jfet", "self", dict(vdd=15, rd=2, rs=1, idss=8, vp=-4), (2.0, -2.0, 9.0)),
    "EE03": ("jfet", "divider", dict(vdd=15, rd=1, rs=1, r1=400, r2=100, idss=8, vp=-4), (4.127, -1.127, 6.746)),
    "EE04": ("dmos", "fixed", dict(vdd=15, rd=0.5, rs=0, vg=1, idss=8, vp=-4), (12.5, 1.0, 8.75)),
    "EE05": ("dmos", "self", dict(vdd=15, rd=1, rs=1, idss=8, vp=-4), (2.0, -2.0, 11.0)),
    "EE06": ("dmos", "divider", dict(vdd=15, rd=0.5, rs=0.2, r1=400, r2=100, idss=8, vp=-4), (11.266, 0.747, 7.114)),
    "EE07": ("emos", "fixed", dict(vdd=15, rd=2, rs=0, vg=4, vt=2, k=1), (4.0, 4.0, 7.0)),
    "EE08": ("emos", "divider", dict(vdd=15, rd=2, rs=0.5, r1=200, r2=100, vt=2, k=0.5), (2.0, 4.0, 10.0)),
    "EE09": ("emos", "feedback", dict(vdd=12, rd=2, rs=0, vt=2, k=1), (4.0, 4.0, 4.0)),
}


@pytest.mark.parametrize("case", CASES)
def test_reference_cases(case):
    device, bias, params, (idq, vgsq, vdsq) = CASES[case]
    q = solve_qpoint(device, bias, params)
    assert q.idq_mA == pytest.approx(idq, abs=1e-3)
    assert q.vgsq_v == pytest.approx(vgsq, abs=1e-3)
    assert q.vdsq_v == pytest.approx(vdsq, abs=1e-3)
    assert q.status == "saturation"


def test_node_voltages_consistent():
    q = solve_qpoint("jfet", "divider",
                     dict(vdd=15, rd=1, rs=1, r1=400, r2=100, idss=8, vp=-4))
    assert q.vg_v - q.vs_v == pytest.approx(q.vgsq_v, abs=1e-9)
    assert q.vd_v - q.vs_v == pytest.approx(q.vdsq_v, abs=1e-9)


def test_device_current_cutoff():
    assert device_current("jfet", dict(idss=8, vp=-4), -4) == 0.0
    assert device_current("emos", dict(vt=2, k=1), 2) == 0.0


def test_dmos_allows_positive_vgs():
    assert device_current("dmos", dict(idss=8, vp=-4), 1.0) == pytest.approx(12.5)


def test_jfet_positive_vgs_invalid():
    with pytest.raises(InputError):
        solve_qpoint("jfet", "fixed", dict(vdd=15, rd=2, rs=0, vg=1, idss=8, vp=-4))


def test_emos_below_vt_is_cutoff():
    q = solve_qpoint("emos", "fixed", dict(vdd=15, rd=2, rs=0, vg=1, vt=2, k=1))
    assert q.idq_mA == 0.0
    assert q.status == "cutoff"


def test_low_vdd_warns():
    q = solve_qpoint("jfet", "self", dict(vdd=6, rd=2, rs=1, idss=8, vp=-4))
    assert q.status == "warning"
    assert q.warning is not None


def test_rs_increase_reduces_id():
    q1 = solve_qpoint("jfet", "self", dict(vdd=15, rd=2, rs=1, idss=8, vp=-4))
    q2 = solve_qpoint("jfet", "self", dict(vdd=15, rd=2, rs=2, idss=8, vp=-4))
    assert q2.idq_mA < q1.idq_mA


def test_invalid_inputs():
    with pytest.raises(InputError):
        solve_qpoint("jfet", "self", dict(vdd=15, rd=2, rs=1, idss=8, vp=4))
    with pytest.raises(InputError):
        solve_qpoint("emos", "fixed", dict(vdd=15, rd=2, rs=0, vg=4, vt=0, k=1))


def test_bias_relation_divider():
    a, b = bias_relation("jfet", "divider", dict(vdd=15, r1=400, r2=100, rs=1))
    assert a == pytest.approx(3.0)
    assert b == pytest.approx(1.0)


def test_presets_cover_nine_cases():
    p = presets()
    assert set(p) == {f"EE0{i}" for i in range(1, 10)}


# ---- final review fixes ----

def test_feedback_ignores_rs():
    q = solve_qpoint("emos", "feedback",
                     dict(vdd=12, rd=2, rs=1, vt=2, k=1))
    assert q.vgsq_v == pytest.approx(4.0)
    assert q.vdsq_v == pytest.approx(4.0)
    assert q.vs_v == pytest.approx(0.0)


def test_cutoff_at_threshold():
    q = solve_qpoint("jfet", "fixed",
                     dict(vdd=15, rd=2, rs=0, vg=-4, idss=8, vp=-4))
    assert q.idq_mA == 0.0 and q.status == "cutoff"
    q = solve_qpoint("emos", "fixed",
                     dict(vdd=15, rd=2, rs=0, vg=2, vt=2, k=1))
    assert q.idq_mA == 0.0 and q.status == "cutoff"
    q = solve_qpoint("emos", "divider",
                     dict(vdd=15, rd=2, rs=1, r1=650, r2=100, vt=2, k=1))
    assert q.idq_mA == 0.0 and q.status == "cutoff"


def test_jfet_divider_positive_root_invalid():
    with pytest.raises(InputError):
        solve_qpoint("jfet", "divider",
                     dict(vdd=15, rd=1, rs=1, r1=100, r2=900, idss=8, vp=-4))


@pytest.mark.parametrize("case", CASES)
def test_preset_node_identities(case):
    device, bias, params, _ = CASES[case]
    q = solve_qpoint(device, bias, params)
    assert q.vg_v - q.vs_v == pytest.approx(q.vgsq_v, abs=1e-9)
    assert q.vd_v - q.vs_v == pytest.approx(q.vdsq_v, abs=1e-9)
    if bias == "feedback":
        assert q.vgsq_v == pytest.approx(q.vdsq_v, abs=1e-9)


def test_documented_sensitivity_points():
    base = dict(vdd=15.0, rd=2.0, rs=1.0, idss=8.0, vp=-4.0)
    q = solve_qpoint("jfet", "self", dict(base, rs=2.0))
    assert (q.idq_mA, q.vgsq_v, q.vdsq_v) == pytest.approx((1.219, -2.438, 10.123), abs=1e-3)
    q = solve_qpoint("jfet", "self", dict(base, rs=0.5))
    assert (q.idq_mA, q.vgsq_v, q.vdsq_v) == pytest.approx((3.056, -1.528, 7.361), abs=1e-3)
    q = solve_qpoint("jfet", "self", dict(base, vdd=12.0))
    assert (q.idq_mA, q.vgsq_v, q.vdsq_v) == pytest.approx((2.0, -2.0, 6.0), abs=1e-3)
    q = solve_qpoint("jfet", "self", dict(base, vp=-3.0))
    assert (q.idq_mA, q.vgsq_v, q.vdsq_v) == pytest.approx((1.641, -1.641, 10.076), abs=1e-3)
    q = solve_qpoint("emos", "fixed",
                     dict(vdd=15.0, rd=2.0, rs=0.0, vg=4.5, vt=2.0, k=1.0))
    assert (q.idq_mA, q.vgsq_v, q.vdsq_v) == pytest.approx((6.25, 4.5, 2.5), abs=1e-3)
    assert q.status == "saturation"
    q = solve_qpoint("emos", "fixed",
                     dict(vdd=15.0, rd=2.0, rs=0.0, vg=4.0, vt=2.5, k=1.0))
    assert (q.idq_mA, q.vgsq_v, q.vdsq_v) == pytest.approx((2.25, 4.0, 10.5), abs=1e-3)
