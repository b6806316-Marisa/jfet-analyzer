"""JFET Analyzer — Flask UI for N-channel JFET transfer and self-bias analysis."""
import math

from flask import Flask, render_template, request

from jfet import InputError, solve_self_bias, transfer_current
from plotting import self_bias_plot_png, transfer_plot_png

app = Flask(__name__)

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


@app.route("/", methods=["GET", "POST"])
def index():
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
        except InputError as exc:
            errors.append(str(exc))

    return render_template(
        "index.html",
        mode=mode,
        form=form,
        errors=errors,
        result=result,
        plot=plot,
        warning=warning,
    )


if __name__ == "__main__":
    app.run(debug=True)
