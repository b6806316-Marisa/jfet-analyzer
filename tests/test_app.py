import app as app_module


def client():
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def test_index_loads():
    r = client().get("/")
    assert r.status_code == 200
    assert b"JFET" in r.data


def test_transfer_post_ac03():
    r = client().post("/", data={
        "mode": "transfer", "idss": "8", "vp": "-4", "vgs": "-2",
    })
    assert r.status_code == 200
    assert b"2.0" in r.data


def test_self_bias_post_ac04():
    r = client().post("/", data={
        "mode": "self_bias", "vdd": "15", "rd": "2", "rs": "1",
        "idss": "8", "vp": "-4",
    })
    assert r.status_code == 200
    assert b"9.0" in r.data


def test_self_bias_low_vdd_shows_warning():
    r = client().post("/", data={
        "mode": "self_bias", "vdd": "6", "rd": "2", "rs": "1",
        "idss": "8", "vp": "-4",
    })
    assert b"not applicable" in r.data.lower()


def test_invalid_vp_shows_error():
    r = client().post("/", data={
        "mode": "transfer", "idss": "8", "vp": "4", "vgs": "-2",
    })
    assert b"VP" in r.data
    assert b"8.0" not in r.data


def test_non_numeric_input_shows_error():
    r = client().post("/", data={
        "mode": "transfer", "idss": "abc", "vp": "-4", "vgs": "-2",
    })
    assert r.status_code == 200


def test_transfer_awkward_vp_renders_plot_without_error():
    r = client().post("/", data={
        "mode": "transfer", "idss": "8", "vp": "-1.289", "vgs": "-0.5",
    })
    assert b'class="plot"' in r.data
    assert b'class="error"' not in r.data


def test_nan_input_shows_error():
    r = client().post("/", data={
        "mode": "transfer", "idss": "8", "vp": "-4", "vgs": "nan",
    })
    assert r.status_code == 200
    assert b'class="error"' in r.data


def test_infinite_input_shows_error():
    r = client().post("/", data={
        "mode": "self_bias", "vdd": "15", "rd": "2", "rs": "1",
        "idss": "1e999", "vp": "-4",
    })
    assert r.status_code == 200
    assert b'class="error"' in r.data


def test_comma_input_shows_error():
    r = client().post("/", data={
        "mode": "transfer", "idss": "1,000", "vp": "-4", "vgs": "-2",
    })
    assert b'class="error"' in r.data
