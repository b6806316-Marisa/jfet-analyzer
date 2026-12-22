from schematic import schematic_svg


def test_schematic_contains_svg_and_labels():
    svg = schematic_svg("jfet", "self", dict(vdd=15, rd=2, rs=1))
    assert svg.startswith("<svg")
    assert "R" in svg


def test_schematic_differs_by_device():
    a = schematic_svg("jfet", "fixed", dict(vdd=15, rd=2, vg=-2))
    b = schematic_svg("emos", "fixed", dict(vdd=15, rd=2, vg=4))
    assert a != b


def test_schematic_device_labels():
    assert "JFET" in schematic_svg("jfet", "self", dict(vdd=15, rd=2, rs=1))
    assert "d-MOSFET" in schematic_svg("dmos", "self", dict(vdd=15, rd=1, rs=1))
    assert "e-MOSFET" in schematic_svg("emos", "fixed", dict(vdd=15, rd=2, vg=4))


def test_schematic_bias_components():
    self_svg = schematic_svg("jfet", "self", dict(vdd=15, rd=2, rs=1))
    assert "RS" in self_svg and "RG" in self_svg
    div = schematic_svg("jfet", "divider",
                        dict(vdd=15, rd=1, rs=1, r1=400, r2=100))
    assert "R1" in div and "R2" in div
    fb = schematic_svg("emos", "feedback", dict(vdd=12, rd=2))
    assert "RG" in fb


def test_schematic_shows_component_values():
    svg = schematic_svg("jfet", "self", dict(vdd=15, rd=2, rs=1))
    assert "15" in svg
    assert "RD" in svg and "RS" in svg


def test_schematic_gate_source_drain_terminals_present():
    svg = schematic_svg("jfet", "self", dict(vdd=15, rd=2, rs=1))
    assert "G" in svg and "D" in svg and "S" in svg


def test_self_bias_rg_ground_lead_touches_resistor():
    import schematic
    svg = schematic_svg("jfet", "self", dict(vdd=15, rd=2, rs=1))
    bottom = schematic.RG_CENTER_Y + schematic.RES_HALF
    assert f'x1="{schematic.GATE_NODE_X}" y1="{bottom}"' in svg


def test_divider_r2_ground_lead_touches_resistor():
    import schematic
    svg = schematic_svg("jfet", "divider",
                        dict(vdd=15, rd=1, rs=1, r1=400, r2=100))
    bottom = schematic.R2_CENTER_Y + schematic.RES_HALF
    assert f'x1="{schematic.GATE_NODE_X}" y1="{bottom}"' in svg


def test_divider_r1_connects_to_vdd_rail():
    import schematic
    svg = schematic_svg("jfet", "divider",
                        dict(vdd=15, rd=1, rs=1, r1=400, r2=100))
    assert (f'x1="40" y1="{schematic.RAIL_Y}" '
            f'x2="470" y2="{schematic.RAIL_Y}"') in svg


# ---- final review fixes ----

def test_negative_vg_battery_polarity():
    svg = schematic_svg("jfet", "fixed", dict(vdd=15, rd=2, vg=-2))
    assert 'x1="33" y1="249" x2="77" y2="249"' in svg
    assert 'x1="43" y1="240" x2="67" y2="240"' in svg


def test_positive_vg_battery_polarity():
    svg = schematic_svg("emos", "fixed", dict(vdd=15, rd=2, vg=4))
    assert 'x1="33" y1="240" x2="77" y2="240"' in svg
    assert 'x1="43" y1="249" x2="67" y2="249"' in svg


def test_rg_label_has_no_invented_value():
    svg = schematic_svg("jfet", "self", dict(vdd=15, rd=2, rs=1))
    assert "RG 1000" not in svg
    assert "RG" in svg
