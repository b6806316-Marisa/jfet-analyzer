"""FET bias & Q-point solver for Lab 06.

Covers N-channel JFET, d-MOSFET (Shockley) and e-MOSFET (threshold
square-law) with fixed, self, voltage-divider and drain-feedback bias.

Units: current mA, voltage V, resistance kOhm, K in mA/V^2.
"""
from dataclasses import dataclass, field

DEVICES = ("jfet", "dmos", "emos")
BIASES = ("fixed", "self", "divider", "feedback")

SUPPORTED = {
    "jfet": ("fixed", "self", "divider"),
    "dmos": ("fixed", "self", "divider"),
    "emos": ("fixed", "divider", "feedback"),
}

DEVICE_LABELS = {
    "jfet": "JFET (N-channel)",
    "dmos": "d-MOSFET (depletion, N-channel)",
    "emos": "e-MOSFET (enhancement, N-channel)",
}

BIAS_LABELS = {
    "fixed": "Fixed Bias",
    "self": "Self-Bias",
    "divider": "Voltage-Divider Bias",
    "feedback": "Drain-to-Gate Feedback Bias",
}


class InputError(ValueError):
    """Raised when an input is outside the model's valid range."""


@dataclass
class QResult:
    device: str
    bias: str
    idq_mA: float
    vgsq_v: float
    vdsq_v: float
    vg_v: float
    vs_v: float
    vd_v: float
    status: str  # "saturation" | "cutoff" | "warning"
    warning: str | None = None
    relation: str = ""
    equation: str = ""
    region_note: str = ""
    notes: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------
# Device models
# --------------------------------------------------------------------------

def threshold(device: str, params: dict) -> float:
    """V_GS(off) for JFET/d-MOSFET, V_T for e-MOSFET."""
    if device in ("jfet", "dmos"):
        return params["vp"]
    return params["vt"]


def device_current(device: str, params: dict, vgs: float) -> float:
    """Drain current (mA) for a given V_GS, cutoff-aware."""
    if device in ("jfet", "dmos"):
        idss, vp = params["idss"], params["vp"]
        if vgs <= vp:
            return 0.0
        return idss * (1 - vgs / vp) ** 2
    vt, k = params["vt"], params["k"]
    if vgs <= vt:
        return 0.0
    return k * (vgs - vt) ** 2


def device_equation(device: str, params: dict) -> str:
    if device in ("jfet", "dmos"):
        return (f"I_D = I_DSS·(1 − V_GS/V_P)² = "
                f"{params['idss']:.3f}·(1 − V_GS/({params['vp']:.3f}))²")
    return (f"I_D = K·(V_GS − V_T)² = "
            f"{params['k']:.3f}·(V_GS − {params['vt']:.3f})²")


# --------------------------------------------------------------------------
# Bias relations, written as V_GS = a - b * I_D  (b >= 0)
# --------------------------------------------------------------------------

def bias_relation(device: str, bias: str, params: dict) -> tuple[float, float]:
    if bias == "fixed":
        return params["vg"], 0.0
    if bias == "self":
        return 0.0, params["rs"]
    if bias == "divider":
        vdd, r1, r2 = params["vdd"], params["r1"], params["r2"]
        return vdd * r2 / (r1 + r2), params["rs"]
    if bias == "feedback":
        return params["vdd"], params["rd"]
    raise InputError(f"ไม่รู้จักวงจรไบอัส: {bias}")


def bias_description(bias: str, params: dict) -> str:
    if bias == "fixed":
        return f"V_GS = V_G = {params['vg']:.3f} V (Source grounded, R_S = 0)"
    if bias == "self":
        return (f"V_G ≈ 0, V_GS = −I_D·R_S = −I_D·{params['rs']:.3f} kΩ")
    if bias == "divider":
        vdd, r1, r2 = params["vdd"], params["r1"], params["r2"]
        vg = vdd * r2 / (r1 + r2)
        return (f"V_G = V_DD·R2/(R1+R2) = {vdd:.3f}·{r2:.3f}/({r1:.3f}+{r2:.3f}) "
                f"= {vg:.3f} V;  V_GS = V_G − I_D·R_S "
                f"= {vg:.3f} − I_D·{params['rs']:.3f}")
    return (f"V_GS = V_D = V_DD − I_D·R_D "
            f"= {params['vdd']:.3f} − I_D·{params['rd']:.3f}")


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------

def _require(params: dict, names: tuple[str, ...]) -> None:
    missing = [n for n in names if n not in params]
    if missing:
        raise InputError("ขาดพารามิเตอร์: " + ", ".join(missing))


def validate(device: str, bias: str, params: dict) -> None:
    if device not in DEVICES:
        raise InputError(f"ไม่รู้จักชนิด FET: {device}")
    if bias not in BIASES:
        raise InputError(f"ไม่รู้จักวงจรไบอัส: {bias}")
    if bias not in SUPPORTED[device]:
        raise InputError(f"{DEVICE_LABELS[device]} ไม่รองรับ {BIAS_LABELS[bias]}")

    _require(params, ("vdd", "rd"))
    if params["vdd"] <= 0:
        raise InputError("VDD ต้องมากกว่า 0 V")
    if params["rd"] <= 0:
        raise InputError("RD ต้องมากกว่า 0 kΩ")

    if bias in ("self", "divider"):
        _require(params, ("rs",))
        if params["rs"] <= 0:
            raise InputError("RS ต้องมากกว่า 0 kΩ")
    if bias == "divider":
        _require(params, ("r1", "r2"))
        if params["r1"] <= 0 or params["r2"] <= 0:
            raise InputError("R1 และ R2 ต้องมากกว่า 0 kΩ")

    if device in ("jfet", "dmos"):
        _require(params, ("idss", "vp"))
        if params["idss"] <= 0:
            raise InputError("IDSS ต้องมากกว่า 0 mA")
        if params["vp"] >= 0:
            raise InputError("VP (= VGS(off)) ต้องติดลบสำหรับ N-channel JFET/d-MOSFET")
    else:
        _require(params, ("vt", "k"))
        if params["vt"] <= 0:
            raise InputError("VT ต้องมากกว่า 0 V สำหรับ e-MOSFET")
        if params["k"] <= 0:
            raise InputError("K ต้องมากกว่า 0 mA/V²")

    if bias == "fixed":
        _require(params, ("vg",))
        if device == "jfet" and params["vg"] > 0:
            raise InputError(
                "JFET N-channel: VG > 0 จะ forward-bias gate–channel "
                "อยู่นอกขอบเขตแบบจำลอง (ใช้ d-MOSFET สำหรับ VGS > 0)")


# --------------------------------------------------------------------------
# Solver
# --------------------------------------------------------------------------

def _bisect(a: float, b: float, device: str, params: dict) -> float:
    lo, hi = 0.0, (a - threshold(device, params)) / b
    for _ in range(100):
        mid = (lo + hi) / 2
        if device_current(device, params, a - b * mid) - mid > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def solve_qpoint(device: str, bias: str, params: dict) -> QResult:
    validate(device, bias, params)

    thr = threshold(device, params)
    a, b = bias_relation(device, bias, params)

    if b == 0.0:
        vgsq = a
        idq = device_current(device, params, vgsq)
    elif a <= thr:
        vgsq = a
        idq = 0.0
    else:
        idq = _bisect(a, b, device, params)
        vgsq = a - b * idq

    if device == "jfet" and vgsq > 0:
        raise InputError(
            f"VGSQ = {vgsq:.3f} V > 0: JFET N-channel จะ forward-bias "
            "gate–channel จึงไม่ใช่ขอบเขตของแบบจำลองนี้")

    rs = params.get("rs", 0.0) if bias in ("self", "divider") else 0.0
    vs = idq * rs
    vd = params["vdd"] - idq * params["rd"]
    vds = vd - vs
    vg = vgsq + vs

    notes: list[str] = []
    if bias == "self":
        notes.append("RG ไม่มีผลต่อ DC เพราะ IG ≈ 0 จึงกำหนด V_G ≈ 0")
    if bias == "divider":
        notes.append("RG ไม่มีผลต่อ DC เพราะ IG ≈ 0; V_G มาจาก R1/R2 เท่านั้น")
    if bias == "feedback":
        notes.append("Gate ต่อจาก Drain ผ่าน RG และ IG ≈ 0 → V_G = V_D, "
                     "Source grounded → V_GS = V_DS")

    warning = None
    if idq <= 0.0:
        status = "cutoff"
        region_note = (f"V_GS = {vgsq:.3f} V ≤ V_GS(off)/V_T = {thr:.3f} V "
                       "→ อุปกรณ์ Cutoff, I_D = 0")
    elif vds < 0:
        status = "warning"
        warning = ("Model not applicable: VDS < 0 V "
                   "(ไม่ใช่ Q-point ที่เชื่อถือได้)")
        region_note = f"V_DS = {vds:.3f} V < 0 V"
    elif vds < vgsq - thr:
        status = "warning"
        warning = ("Model not applicable: VDS < VGS − V_GS(off)/V_T "
                   "(อุปกรณ์อยู่ใน Ohmic/Triode ไม่ใช่ Saturation; "
                   "ไม่ใช่ Q-point ที่เชื่อถือได้)")
        region_note = (f"V_DS = {vds:.3f} V < V_GS − V_P/V_T = "
                       f"{vgsq - thr:.3f} V → ไม่ผ่านเงื่อนไข Saturation")
    else:
        status = "saturation"
        region_note = (f"V_DS = {vds:.3f} V ≥ V_GS − V_P/V_T = "
                       f"{vgsq - thr:.3f} V → Saturation (แบบจำลองใช้ได้)")

    return QResult(
        device=device,
        bias=bias,
        idq_mA=idq,
        vgsq_v=vgsq,
        vdsq_v=vds,
        vg_v=vg,
        vs_v=vs,
        vd_v=vd,
        status=status,
        warning=warning,
        relation=bias_description(bias, params),
        equation=device_equation(device, params),
        region_note=region_note,
        notes=notes,
    )


# --------------------------------------------------------------------------
# Reference cases EE01–EE09
# --------------------------------------------------------------------------

def presets() -> dict[str, dict]:
    return {
        "EE01": {"device": "jfet", "bias": "fixed",
                 "params": dict(vdd=15.0, rd=2.0, rs=0.0, vg=-2.0, idss=8.0, vp=-4.0)},
        "EE02": {"device": "jfet", "bias": "self",
                 "params": dict(vdd=15.0, rd=2.0, rs=1.0, idss=8.0, vp=-4.0)},
        "EE03": {"device": "jfet", "bias": "divider",
                 "params": dict(vdd=15.0, rd=1.0, rs=1.0, r1=400.0, r2=100.0,
                                idss=8.0, vp=-4.0)},
        "EE04": {"device": "dmos", "bias": "fixed",
                 "params": dict(vdd=15.0, rd=0.5, rs=0.0, vg=1.0, idss=8.0, vp=-4.0)},
        "EE05": {"device": "dmos", "bias": "self",
                 "params": dict(vdd=15.0, rd=1.0, rs=1.0, idss=8.0, vp=-4.0)},
        "EE06": {"device": "dmos", "bias": "divider",
                 "params": dict(vdd=15.0, rd=0.5, rs=0.2, r1=400.0, r2=100.0,
                                idss=8.0, vp=-4.0)},
        "EE07": {"device": "emos", "bias": "fixed",
                 "params": dict(vdd=15.0, rd=2.0, rs=0.0, vg=4.0, vt=2.0, k=1.0)},
        "EE08": {"device": "emos", "bias": "divider",
                 "params": dict(vdd=15.0, rd=2.0, rs=0.5, r1=200.0, r2=100.0,
                                vt=2.0, k=0.5)},
        "EE09": {"device": "emos", "bias": "feedback",
                 "params": dict(vdd=12.0, rd=2.0, rs=0.0, vt=2.0, k=1.0)},
    }
