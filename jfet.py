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
    pts = []
    for i in range(n):
        vgs = vp + (0.0 - vp) * i / (n - 1)
        pts.append((vgs, transfer_current(idss, vp, vgs).id_mA))
    return pts
