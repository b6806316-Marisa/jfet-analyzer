import app as app_module


def client():
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def test_index_loads():
    r = client().get("/lab5")
    assert r.status_code == 200
    assert b"JFET" in r.data


def test_transfer_post_ac03():
    r = client().post("/lab5", data={
        "mode": "transfer", "idss": "8", "vp": "-4", "vgs": "-2",
    })
    assert r.status_code == 200
    assert b"2.0" in r.data


def test_self_bias_post_ac04():
    r = client().post("/lab5", data={
        "mode": "self_bias", "vdd": "15", "rd": "2", "rs": "1",
        "idss": "8", "vp": "-4",
    })
    assert r.status_code == 200
    assert b"9.0" in r.data


def test_self_bias_low_vdd_shows_warning():
    r = client().post("/lab5", data={
        "mode": "self_bias", "vdd": "6", "rd": "2", "rs": "1",
        "idss": "8", "vp": "-4",
    })
    assert b"not applicable" in r.data.lower()


def test_invalid_vp_shows_error():
    r = client().post("/lab5", data={
        "mode": "transfer", "idss": "8", "vp": "4", "vgs": "-2",
    })
    assert b"VP" in r.data
    assert b"8.0" not in r.data


def test_non_numeric_input_shows_error():
    r = client().post("/lab5", data={
        "mode": "transfer", "idss": "abc", "vp": "-4", "vgs": "-2",
    })
    assert r.status_code == 200


def test_transfer_awkward_vp_renders_plot_without_error():
    r = client().post("/lab5", data={
        "mode": "transfer", "idss": "8", "vp": "-1.289", "vgs": "-0.5",
    })
    assert b'class="plot"' in r.data
    assert b'class="error"' not in r.data


def test_nan_input_shows_error():
    r = client().post("/lab5", data={
        "mode": "transfer", "idss": "8", "vp": "-4", "vgs": "nan",
    })
    assert r.status_code == 200
    assert b'class="error"' in r.data


def test_infinite_input_shows_error():
    r = client().post("/lab5", data={
        "mode": "self_bias", "vdd": "15", "rd": "2", "rs": "1",
        "idss": "1e999", "vp": "-4",
    })
    assert r.status_code == 200
    assert b'class="error"' in r.data


def test_comma_input_shows_error():
    r = client().post("/lab5", data={
        "mode": "transfer", "idss": "1,000", "vp": "-4", "vgs": "-2",
    })
    assert b'class="error"' in r.data


# --------------------------------------------------------------------------
# Lab 06 analyzer
# --------------------------------------------------------------------------

def test_lab06_index_loads():
    r = client().get("/")
    assert r.status_code == 200
    assert b"Q-Point" in r.data or b"Q-point" in r.data


def test_lab06_ee02_matches_example():
    r = client().post("/", data={
        "device": "jfet", "bias": "self", "vdd": "15", "rd": "2",
        "rs": "1", "idss": "8", "vp": "-4",
    })
    assert r.status_code == 200
    assert b"2.00" in r.data
    assert b"9.00" in r.data


def test_lab06_ee07_emos():
    r = client().post("/", data={
        "device": "emos", "bias": "fixed", "vdd": "15", "rd": "2",
        "vg": "4", "vt": "2", "k": "1",
    })
    assert r.status_code == 200
    assert b"7.00" in r.data


def test_lab06_warning_case():
    r = client().post("/", data={
        "device": "jfet", "bias": "self", "vdd": "6", "rd": "2",
        "rs": "1", "idss": "8", "vp": "-4",
    })
    assert b"not applicable" in r.data.lower()


def test_lab06_invalid_jfet_positive_vgs():
    r = client().post("/", data={
        "device": "jfet", "bias": "fixed", "vdd": "15", "rd": "2",
        "vg": "1", "idss": "8", "vp": "-4",
    })
    assert b'class="error"' in r.data


def test_lab06_unsupported_device_bias_pair_shows_error():
    r = client().post("/", data={
        "device": "emos", "bias": "self", "vdd": "15", "rd": "2",
        "rs": "1", "vt": "2", "k": "1",
    })
    assert r.status_code == 200
    assert b'class="error"' in r.data


def test_lab06_all_presets_compute():
    for code in [f"EE0{i}" for i in range(1, 10)]:
        r = client().get(f"/?preset={code}")
        assert r.status_code == 200
        assert b'class="error"' not in r.data
        assert b"<svg" in r.data


def test_lab06_ee03_shows_divider_values():
    r = client().get("/?preset=EE03")
    assert b"4.13" in r.data
    assert b"6.75" in r.data


def test_lab06_shows_both_graphs_and_schematic():
    r = client().post("/", data={
        "device": "jfet", "bias": "self", "vdd": "15", "rd": "2",
        "rs": "1", "idss": "8", "vp": "-4",
    })
    assert r.data.count(b"data:image/png;base64,") >= 2
    assert b"<svg" in r.data


def test_lab06_shows_equations_and_node_voltages():
    r = client().post("/", data={
        "device": "emos", "bias": "divider", "vdd": "15", "rd": "2",
        "rs": "0.5", "r1": "200", "r2": "100", "vt": "2", "k": "0.5",
    })
    assert b"Square" in r.data or b"K" in r.data
    assert b"V" in r.data
    assert b"10.00" in r.data


def test_lab06_emos_cutoff_reported():
    r = client().post("/", data={
        "device": "emos", "bias": "fixed", "vdd": "15", "rd": "2",
        "vg": "1", "vt": "2", "k": "1",
    })
    assert b"Cutoff" in r.data


def test_lab06_nan_input_shows_error():
    r = client().post("/", data={
        "device": "jfet", "bias": "self", "vdd": "15", "rd": "2",
        "rs": "1", "idss": "nan", "vp": "-4",
    })
    assert b'class="error"' in r.data


def test_lab06_comma_input_shows_error():
    r = client().post("/", data={
        "device": "jfet", "bias": "self", "vdd": "15", "rd": "2",
        "rs": "1", "idss": "8", "vp": "-4,0",
    })
    assert b'class="error"' in r.data


def test_lab06_rs_sensitivity_changes_result():
    r1 = client().post("/", data={
        "device": "jfet", "bias": "self", "vdd": "15", "rd": "2",
        "rs": "1", "idss": "8", "vp": "-4",
    })
    r2 = client().post("/", data={
        "device": "jfet", "bias": "self", "vdd": "15", "rd": "2",
        "rs": "2", "idss": "8", "vp": "-4",
    })
    assert r1.data != r2.data


# ---- final review fixes ----

def test_lab5_tabs_link_to_lab5():
    r = client().get("/lab5")
    assert b'href="/lab5?mode=self_bias"' in r.data
    assert b'href="/lab5?mode=transfer"' in r.data


def test_lab5_self_bias_mode_get():
    r = client().get("/lab5?mode=self_bias")
    assert r.status_code == 200
    assert b'name="mode" value="self_bias"' in r.data


def test_lab06_huge_input_shows_error_not_crash():
    r = client().post("/", data={
        "device": "emos", "bias": "fixed", "vdd": "15", "rd": "2",
        "vg": "1e200", "vt": "2", "k": "1",
    })
    assert r.status_code == 200
    assert b'class="error"' in r.data


def test_lab06_blank_field_shows_error():
    r = client().post("/", data={
        "device": "jfet", "bias": "self", "vdd": "", "rd": "2",
        "rs": "1", "idss": "8", "vp": "-4",
    })
    assert r.status_code == 200
    assert b'class="error"' in r.data


# ---- UI adjustments: selectors, centered warning, graph guides ----

def test_lab06_selectors_offer_all_biases():
    r = client().get("/?device=emos&bias=fixed")
    assert b'name="device"' in r.data
    assert b'name="bias"' in r.data
    assert b'<option value="self"' in r.data
    assert b'<option value="feedback"' in r.data


def test_lab06_preset_chips_replaced_by_selectors():
    r = client().get("/")
    assert b'class="presets"' not in r.data
    assert b'href="/?preset=' not in r.data
    assert b'name="device"' in r.data
    assert b'name="bias"' in r.data


def test_lab06_invalid_combo_shows_centered_warning_post():
    r = client().post("/", data={
        "device": "emos", "bias": "self", "vdd": "15", "rd": "2",
        "rs": "1", "vt": "2", "k": "1",
    })
    assert r.status_code == 200
    assert b'class="modal-backdrop"' in r.data
    assert b'class="error"' in r.data
    assert b"e-MOSFET" in r.data


def test_lab06_invalid_combo_shows_warning_on_get():
    r = client().get("/?device=emos&bias=self")
    assert r.status_code == 200
    assert b'class="modal-backdrop"' in r.data
    assert b'class="error"' in r.data
    assert b"data:image/png;base64," not in r.data


# ---- EE preset picker ----

def test_lab06_preset_selector_lists_all_examples():
    r = client().get("/")
    assert b'id="preset"' in r.data
    for code in [f"EE0{i}" for i in range(1, 10)]:
        assert f'value="{code}"'.encode() in r.data


def test_lab06_preset_selector_marks_active_preset():
    r = client().get("/?preset=EE04")
    assert b'<option value="EE04" selected>' in r.data


def test_lab06_preset_stays_selected_after_calculate():
    r = client().post("/", data={
        "preset": "EE02", "device": "jfet", "bias": "self", "vdd": "15",
        "rd": "2", "rs": "1", "idss": "8", "vp": "-4",
    })
    assert r.status_code == 200
    assert b'<option value="EE02" selected>' in r.data
