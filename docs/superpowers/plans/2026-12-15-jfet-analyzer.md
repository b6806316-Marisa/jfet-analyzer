# JFET Analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** สร้างเว็บ Flask สำหรับคำนวณ N-channel JFET Transfer Characteristic และหา Q-point ของ Self-Bias พร้อมกราฟและ Warning เมื่อแบบจำลองใช้ไม่ได้

**Architecture:** แยก pure functions ใน `jfet.py` (สมการ + solver + validation), `plotting.py` (matplotlib → base64 PNG), และ `app.py` (Flask routes) หน้าเว็บมี 2 แท็บ Transfer / Self-Bias

**Tech Stack:** Python 3.12, Flask 3, matplotlib 3.11, pytest (เฉพาะพัฒนา), HTML/CSS ไม่ใช้ JS framework

**Spec:** `docs/design.md`

## Global Constraints

- N-channel JFET เท่านั้น; ใช้ Shockley Equation; กำหนด V_P < 0
- หน่วยล็อก: กระแส mA, ความต้านทาน kΩ, แรงดัน V (ID[mA] × R[kΩ] = V)
- ต้อง reject: IDSS ≤ 0, VP ≥ 0, VDD ≤ 0, RD ≤ 0, RS ≤ 0, VGS > 0 (โหมด Transfer)
- VGS ≤ VP → cutoff, ID = 0
- Self-Bias ใช้ bisection บน VGS ∈ [VP, 0] เท่านั้น
- Region check: VDS ≥ VGS − VP; ถ้าไม่ผ่าน → warning ไม่ใช่ Q-point ที่เชื่อถือได้
- Error ต้องไม่ถูกตีความเป็นผลลัพธ์
- รันด้วย `python app.py` แล้วเปิด http://127.0.0.1:5000
- จำนวนจุดกราฟ = 101

## Review Focus

- **VGS = VP พอดี** → ต้องได้ ID = 0 (cutoff) ไม่ใช่ค่าติดลบหรือค่าจิ๋ว
- **VGS > 0** → ต้อง Error ไม่ใช่ใช้สมการกำลังสองต่อ
- **VP ≥ 0** → ต้อง Error (นอกขอบเขต N-channel)
- **RS ใหญ่ (เช่น 2 kΩ กับ IDSS=8, VP=−4)** → solver ต้องยังหา Q-point ได้ (AC-08)
- **VDD ต่ำ** → VDS < VGS−VP → Warning แต่ยังแสดงตัวเลข
- **ค่าที่ไม่ใช่ตัวเลข / ช่องว่าง / คอมมา** → Error message ไม่ crash
- **กรณี IDSS ต่ำมากจน IDQ ใกล้ 0** → ไม่หารด้วยศูนย์, ไม่ได้ค่า NaN

---

### Task 1: Scaffold + Transfer Model

**Files:**
- Create: `requirements.txt`
- Create: `jfet.py`
- Create: `tests/test_jfet.py`
- Create: `.gitignore`

**Interfaces:**
- Produces:
  - `class InputError(ValueError)`
  - `@dataclass TransferResult(id_mA: float, status: str, warning: str | None)`
  - `transfer_current(idss: float, vp: float, vgs: float) -> TransferResult`
  - `transfer_curve(idss: float, vp: float, n: int = 101) -> list[tuple[float, float]]`
  - `validate_device(idss: float, vp: float) -> None`
  - status values: `"ok"`, `"cutoff"`

- [ ] **Step 1: Install dev dependencies**

Run: `python -m pip install "Flask>=3.0" "matplotlib>=3.8" pytest`
Expected: Successfully installed ...

- [ ] **Step 2: Write `requirements.txt`**

```
Flask>=3.0
matplotlib>=3.8
```

- [ ] **Step 3: Write the failing tests in `tests/test_jfet.py`**

```python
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
```

- [ ] **Step 4: Run tests to verify they fail**

Run: `python -m pytest tests/test_jfet.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'jfet'`

- [ ] **Step 5: Implement `jfet.py`**

```python
"""N-channel JFET transfer model (Shockley) — units: mA, V."""
from dataclasses import dataclass

class InputError(ValueError):
    """Raised when an input is outside the model's valid range."""

@dataclass
class TransferResult:
    id_mA: float
    status: str          # "ok" | "cutoff"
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
```

- [ ] **Step 6: Run tests to verify they pass**

Run: `python -m pytest tests/test_jfet.py -v`
Expected: 9 passed

- [ ] **Step 7: Add `.gitignore`**

```
__pycache__/
*.pyc
.pytest_cache/
.venv/
outputs/*.png
```

- [ ] **Step 8: Commit**

```bash
git add requirements.txt .gitignore jfet.py tests/test_jfet.py
git commit -m "feat: add JFET transfer model with validation"
```

---

### Task 2: Self-Bias Solver + Region Check

**Files:**
- Modify: `jfet.py`
- Modify: `tests/test_jfet.py`

**Interfaces:**
- Consumes: `InputError`, `validate_device`
- Produces:
  - `@dataclass QPoint(id_mA: float, vgs_v: float, vds_v: float, saturated: bool, warning: str | None)`
  - `solve_self_bias(vdd: float, rd: float, rs: float, idss: float, vp: float) -> QPoint`
  - `check_region(vds: float, vgs: float, vp: float) -> bool`

- [ ] **Step 1: Write the failing tests (append to `tests/test_jfet.py`)**

```python
from jfet import QPoint, solve_self_bias, check_region

def test_self_bias_ac04():
    q = solve_self_bias(15.0, 2.0, 1.0, 8.0, -4.0)
    assert q.id_mA == pytest.approx(2.0, abs=1e-6)
    assert q.vgs_v == pytest.approx(-2.0, abs=1e-6)
    assert q.vds_v == pytest.approx(9.0, abs=1e-6)
    assert q.saturated is True
    assert q.warning is None

def test_self_bias_low_vdd_warns_ac05():
    q = solve_self_bias(6.0, 2.0, 1.0, 8.0, -4.0)
    assert q.id_mA == pytest.approx(2.0, abs=1e-6)
    assert q.vds_v == pytest.approx(0.0, abs=1e-6)
    assert q.saturated is False
    assert q.warning is not None

def test_self_bias_large_rs_still_solves_ac08():
    q = solve_self_bias(15.0, 2.0, 2.0, 8.0, -4.0)
    assert 0.0 < q.id_mA < 8.0
    assert q.vgs_v == pytest.approx(-q.id_mA * 2.0, abs=1e-6)

def test_self_bias_rejects_bad_resistors():
    with pytest.raises(InputError):
        solve_self_bias(15.0, 0.0, 1.0, 8.0, -4.0)

def test_self_bias_rejects_bad_vdd():
    with pytest.raises(InputError):
        solve_self_bias(0.0, 2.0, 1.0, 8.0, -4.0)

def test_check_region_true_and_false():
    assert check_region(9.0, -2.0, -4.0) is True
    assert check_region(0.0, -2.0, -4.0) is False

def test_self_bias_tiny_idss_is_finite():
    q = solve_self_bias(15.0, 2.0, 1.0, 1e-9, -4.0)
    assert 0.0 <= q.id_mA < 1e-6
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_jfet.py -v`
Expected: FAIL — `ImportError: cannot import name 'solve_self_bias'`

- [ ] **Step 3: Implement solver in `jfet.py`**

เพิ่ม `QPoint` dataclass, `check_region`, `solve_self_bias` ต่อท้ายไฟล์:

```python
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

    lo, hi = vp, 0.0          # g(lo) < 0, g(hi) = IDSS > 0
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_jfet.py -v`
Expected: 16 passed

- [ ] **Step 5: Commit**

```bash
git add jfet.py tests/test_jfet.py
git commit -m "feat: add self-bias Q-point solver and region check"
```

---

### Task 3: Plotting

**Files:**
- Create: `plotting.py`
- Create: `tests/test_plotting.py`

**Interfaces:**
- Consumes: `transfer_curve`, `QPoint`
- Produces:
  - `transfer_plot_png(idss: float, vp: float, vgs: float, id_mA: float) -> str` (data URI `data:image/png;base64,...`)
  - `self_bias_plot_png(idss: float, vp: float, rs: float, q: QPoint) -> str`

- [ ] **Step 1: Write the failing test**

```python
from plotting import transfer_plot_png, self_bias_plot_png
from jfet import solve_self_bias

def test_transfer_plot_returns_png_data_uri():
    uri = transfer_plot_png(8.0, -4.0, -2.0, 2.0)
    assert uri.startswith("data:image/png;base64,")
    assert len(uri) > 1000

def test_self_bias_plot_returns_png_data_uri():
    q = solve_self_bias(15.0, 2.0, 1.0, 8.0, -4.0)
    uri = self_bias_plot_png(8.0, -4.0, 1.0, q)
    assert uri.startswith("data:image/png;base64,")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_plotting.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'plotting'`

- [ ] **Step 3: Implement `plotting.py`**

ใช้ `matplotlib.use("Agg")`, วาดเส้นโค้งจาก `transfer_curve`, ใส่ label `VGS (V)` / `ID (mA)`, จุดทำงานสีส้ม, และใน self-bias เพิ่มเส้น bias `ID = -VGS/RS` (คำนวณจาก VGS ช่วง [VP, 0]) ลงในกราฟเดียวกัน แล้วบันทึกด้วย `io.BytesIO` → `base64.b64encode` → คืน data URI

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_plotting.py -v`
Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add plotting.py tests/test_plotting.py
git commit -m "feat: render transfer and self-bias plots as base64 PNG"
```

---

### Task 4: Flask App + UI

**Files:**
- Create: `app.py`
- Create: `templates/index.html`
- Create: `static/style.css`
- Create: `tests/test_app.py`

**Interfaces:**
- Consumes: `transfer_current`, `solve_self_bias`, `InputError`, `transfer_plot_png`, `self_bias_plot_png`
- Produces: route `GET|POST /` with query/form `mode` ∈ {`transfer`, `self_bias`}

- [ ] **Step 1: Write the failing tests**

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_app.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'app'`

- [ ] **Step 3: Implement `app.py`**

- Flask app, `parse_float(text)` ที่ raise `InputError` เมื่อค่าว่าง/ไม่ใช่ตัวเลข
- `GET /` → แสดงฟอร์มเริ่มต้น (ค่า default: idss=8, vp=-4, vgs=-2, vdd=15, rd=2, rs=1)
- `POST /` → อ่าน `mode`, parse, เรียก model/solver, สร้าง plot URI, ส่งเข้า template
- จับ `InputError` → `errors` list, ไม่สร้างผลลัพธ์

- [ ] **Step 4: Implement `templates/index.html` + `static/style.css`**

- Header ชื่อ "JFET Analyzer"
- แท็บ Transfer / Self-Bias (link `?mode=...`)
- ฟอร์มซ้าย, การ์ดผลลัพธ์ขวา, รูปกราฟ
- แสดงหน่วยในทุกช่อง (mA, V, kΩ)
- Error banner สีแดง, Warning banner สีส้ม

- [ ] **Step 5: Run tests to verify they pass**

Run: `python -m pytest tests/test_app.py -v`
Expected: 6 passed

- [ ] **Step 6: Manual run check**

Run: `python app.py` แล้วเปิด http://127.0.0.1:5000
Expected: หน้าเว็บโหลด, ทั้งสองแท็บคำนวณได้, AC-05 แสดง warning

- [ ] **Step 7: Commit**

```bash
git add app.py templates/index.html static/style.css tests/test_app.py
git commit -m "feat: add Flask UI for transfer and self-bias analysis"
```

---

### Task 5: Docs, Validation, README, Push

**Files:**
- Create: `docs/validation.md`
- Create: `README.md`
- Modify: `docs/ideas.md` (เติม AI Review)

- [ ] **Step 1: Run the full test suite**

Run: `python -m pytest -v`
Expected: 24 passed

- [ ] **Step 2: Run each validation case and record actual output**

รันผ่าน Flask test client หรือหน้าเว็บจริง แล้วบันทึก Input → Expected → Observed → PASS/FAIL สำหรับ J1, J3, J4, J5 (และ AC-08)

- [ ] **Step 3: Write `docs/validation.md`**

ตาราง ≥ 4 cases พร้อมการแทนค่าในสมการ 1 กรณี Transfer (J3) และ 1 กรณี Self-Bias (J4) และอธิบายการเลือกราก

- [ ] **Step 4: Write `README.md`**

วิธีติดตั้ง (`pip install -r requirements.txt`), คำสั่งรัน (`python app.py`), URL, ตัวอย่าง Input/Output, โครงสร้างโปรเจกต์

- [ ] **Step 5: Fill `AI Review` in `docs/ideas.md`**

≥ 2 ข้อ พร้อมเหตุผลที่รับ/ปฏิเสธ (เช่น bisection บน VGS, การแสดง warning)

- [ ] **Step 6: Commit and push**

```bash
git add .
git commit -m "lab5: jfet design and verification"
git rev-parse HEAD
git push -u origin main
```
