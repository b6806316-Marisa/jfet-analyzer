"""N-channel JFET transfer model (Shockley). Units: mA, V."""
from dataclasses import dataclass


class InputError(ValueError):
    """Raised when an input is outside the model's valid range."""


@dataclass
class TransferResult:
    id_mA: float
    status: str  # "ok" | "cutoff"
    warning: str | None = None


def validate_device(idss: float, vp: float) -> None:
    if idss <= 0:
        raise InputError("IDSS ต้องมากกว่า 0 mA")
    if vp >= 0:
        raise InputError("VP ต้องติดลบ (N-channel JFET)")


def transfer_current(idss: float, vp: float, vgs: float) -> TransferResult:
    validate_device(idss, vp)
    if vgs > 0:
        raise InputError("VGS > 0 อยู่นอกขอบเขตของ Lab นี้")
    if vgs <= vp:
        return TransferResult(0.0, "cutoff")
    return TransferResult(idss * (1 - vgs / vp) ** 2, "ok")


def transfer_curve(idss: float, vp: float, n: int = 101) -> list[tuple[float, float]]:
    validate_device(idss, vp)
    if n < 2:
        raise InputError("จำนวนจุดกราฟต้องอย่างน้อย 2")
    span = -vp
    pts = []
    for i in range(n):
        t = i / (n - 1)
        vgs = vp + span * t
        if vgs > 0.0:
            vgs = 0.0
        elif vgs < vp:
            vgs = vp
        pts.append((vgs, transfer_current(idss, vp, vgs).id_mA))
    return pts


@dataclass
class QPoint:
    id_mA: float
    vgs_v: float
    vds_v: float
    saturated: bool
    warning: str | None = None


def check_region(vds: float, vgs: float, vp: float) -> bool:
    return vds >= (vgs - vp)


def _g(vgs: float, idss: float, vp: float, rs: float) -> float:
    return idss * (1 - vgs / vp) ** 2 + vgs / rs


def solve_self_bias(vdd: float, rd: float, rs: float,
                    idss: float, vp: float) -> QPoint:
    validate_device(idss, vp)
    if vdd <= 0:
        raise InputError("VDD ต้องมากกว่า 0 V")
    if rd <= 0:
        raise InputError("RD ต้องมากกว่า 0 kOhm")
    if rs <= 0:
        raise InputError("RS ต้องมากกว่า 0 kOhm")

    lo, hi = vp, 0.0  # g(lo) < 0, g(hi) = IDSS > 0
    for _ in range(100):
        mid = (lo + hi) / 2
        if _g(mid, idss, vp, rs) > 0:
            hi = mid
        else:
            lo = mid
    vgs = (lo + hi) / 2
    idq = -vgs / rs
    vds = vdd - idq * (rd + rs)
    saturated = check_region(vds, vgs, vp)
    warning = None
    if not saturated:
        warning = ("Model not applicable: VDS < VGS - VP "
                   "(ไม่ใช่ Q-point ที่เชื่อถือได้)")
    return QPoint(idq, vgs, vds, saturated, warning)
