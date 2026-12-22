"""FET Bias & Q-Point Analyzer — Flask UI for Lab 06 (+ Lab 05 archive at /lab5)."""
import math

from flask import Flask, render_template, request

from fet import (
    BIAS_LABELS,
    DEVICE_LABELS,
    DEVICES,
    SUPPORTED,
    InputError,
    presets,
    solve_qpoint,
)
from jfet import InputError as JfetInputError
from jfet import solve_self_bias, transfer_current
from plotting import (
    load_line_plot_png,
    self_bias_plot_png,
    transfer_bias_plot_png,
    transfer_plot_png,
)
from schematic import schematic_svg

app = Flask(__name__)

# --------------------------------------------------------------------------
# Shared parsing
# --------------------------------------------------------------------------

MODES = ("transfer", "self_bias")

DEFAULTS = {
    "transfer": {"idss": "8.0", "vp": "-4.0", "vgs": "-2.0"},
    "self_bias": {"vdd": "15.0", "rd": "2.0", "rs": "1.0",
                  "idss": "8.0", "vp": "-4.0"},
}


def parse_float(text: str, name: str) -> float:
    text = (text or "").strip()
    if not text:
        raise InputError(f"กรุณากรอก {name}")
    if "," in text:
        raise InputError(f"{name}: ใช้จุด (.) เป็นทศนิยม ไม่ใช้คอมมา")
    try:
        value = float(text)
    except ValueError:
        raise InputError(f"{name} ต้องเป็นตัวเลข")
    if not math.isfinite(value):
        raise InputError(f"{name} ต้องเป็นจำนวนจำกัด")
    return value


# --------------------------------------------------------------------------
# Lab 06 — FET bias analyzer
# --------------------------------------------------------------------------

ALL_FIELDS = ("vdd", "rd", "rs", "r1", "r2", "vg", "idss", "vp", "vt", "k")

FIELD_NAMES = {
    "vdd": "VDD", "rd": "RD", "rs": "RS", "r1": "R1", "r2": "R2",
    "vg": "VG", "idss": "IDSS", "vp": "VP", "vt": "VT", "k": "K",
}

PRESETS = presets()

STATUS_LABELS = {
    "saturation": "Saturation — แบบจำลองใช้ได้ (MODEL_VALID)",
    "cutoff": "Cutoff (I_D = 0)",
    "warning": "Model not applicable — ผลยังไม่รับรอง",
}


def required_fields(device: str, bias: str) -> list[str]:
    names = ["vdd", "rd"]
    if device in ("jfet", "dmos"):
        names += ["idss", "vp"]
    else:
        names += ["vt", "k"]
    if bias == "fixed":
        names.append("vg")
    if bias in ("self", "divider"):
        names.append("rs")
    if bias == "divider":
        names += ["r1", "r2"]
    return names


def _preset_for(device: str, bias: str):
    for code, p in PRESETS.items():
        if p["device"] == device and p["bias"] == bias:
            return code
    return None


def _form_from_preset(code: str) -> tuple[str, str, dict]:
    p = PRESETS[code]
    form = {k: "" for k in ALL_FIELDS}
    for k, v in p["params"].items():
        form[k] = f"{v:g}"
    return p["device"], p["bias"], form


@app.route("/", methods=["GET", "POST"])
def index():
    errors: list[str] = []
    result = None
    plot_a = plot_b = schematic = None
    selected_preset = None

    if request.method == "POST":
        device = request.form.get("device", "jfet")
        bias = request.form.get("bias", "self")
        form = {k: request.form.get(k, "") for k in ALL_FIELDS}
    else:
        preset = request.values.get("preset")
        if preset in PRESETS:
            device, bias, form = _form_from_preset(preset)
            selected_preset = preset
        else:
            device = request.values.get("device", "jfet")
            bias = request.values.get("bias", "self")
            if device not in DEVICES:
                device = "jfet"
            if bias not in SUPPORTED[device]:
                bias = SUPPORTED[device][0]
            code = _preset_for(device, bias)
            _, _, form = _form_from_preset(code)

    if device not in DEVICES:
        errors.append("ไม่รู้จักชนิด FET ที่เลือก")
    elif bias not in SUPPORTED[device]:
        errors.append(f"{DEVICE_LABELS[device]} ไม่รองรับ "
                      f"{BIAS_LABELS.get(bias, bias)}")
    else:
        params: dict[str, float] = {}
        try:
            for name in required_fields(device, bias):
                params[name] = parse_float(form.get(name, ""), FIELD_NAMES[name])
            q = solve_qpoint(device, bias, params)
            result = q
            plot_a = transfer_bias_plot_png(device, params, q)
            plot_b = load_line_plot_png(params, q)
            schematic = schematic_svg(device, bias, params)
        except InputError as exc:
            errors.append(str(exc))
        except OverflowError:
            errors.append("ค่าที่คำนวณได้เกินขอบเขตตัวเลข (ลองใช้ค่าที่เล็กลง)")

    return render_template(
        "index.html",
        device=device,
        bias=bias,
        form=form,
        errors=errors,
        result=result,
        plot_a=plot_a,
        plot_b=plot_b,
        schematic=schematic,
        devices=[(d, DEVICE_LABELS[d]) for d in DEVICES],
        supported=SUPPORTED,
        bias_labels=BIAS_LABELS,
        device_labels=DEVICE_LABELS,
        presets=PRESETS,
        selected_preset=selected_preset,
        status_labels=STATUS_LABELS,
    )


# --------------------------------------------------------------------------
# Lab 05 — JFET transfer & self-bias (kept for reference)
# --------------------------------------------------------------------------

@app.route("/lab5", methods=["GET", "POST"])
def lab5():
    mode = request.values.get("mode", "transfer")
    if mode not in MODES:
        mode = "transfer"

    form = dict(DEFAULTS[mode])
    errors: list[str] = []
    result = None
    plot = None
    warning = None

    if request.method == "POST":
        for name in form:
            form[name] = request.form.get(name, "")
        try:
            idss = parse_float(form["idss"], "IDSS")
            vp = parse_float(form["vp"], "VP")
            if mode == "transfer":
                vgs = parse_float(form["vgs"], "VGS")
                transfer = transfer_current(idss, vp, vgs)
                result = {
                    "id_mA": transfer.id_mA,
                    "status": transfer.status,
                    "vgs_v": vgs,
                }
                plot = transfer_plot_png(idss, vp, vgs, transfer.id_mA)
            else:
                vdd = parse_float(form["vdd"], "VDD")
                rd = parse_float(form["rd"], "RD")
                rs = parse_float(form["rs"], "RS")
                q = solve_self_bias(vdd, rd, rs, idss, vp)
                result = {
                    "id_mA": q.id_mA,
                    "vgs_v": q.vgs_v,
                    "vds_v": q.vds_v,
                    "saturated": q.saturated,
                }
                warning = q.warning
                plot = self_bias_plot_png(idss, vp, rs, q)
        except (InputError, JfetInputError, OverflowError) as exc:
            errors.append(str(exc) if str(exc) else "ค่าที่คำนวณได้เกินขอบเขตตัวเลข")

    return render_template(
        "lab5.html",
        mode=mode,
        form=form,
        errors=errors,
        result=result,
        plot=plot,
        warning=warning,
    )


if __name__ == "__main__":
    app.run(debug=True)
