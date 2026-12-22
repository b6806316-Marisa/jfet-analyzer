# Lab 06 — FET Bias & Q-Point Analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** ต่อยอด `jfet-analyzer` จาก Lab 5 เป็นเว็บวิเคราะห์ Q-point ของ N-channel FET 3 ตระกูล ผ่าน 9 กรณี EE01–EE09 พร้อมกราฟ Transfer×Bias, Drain Load Line และ Schematic

**Architecture:** `fet.py` รวม device model + bias relation + solver; `plotting.py` เพิ่มกราฟ 2 รูป; `schematic.py` สร้าง SVG; `app.py` หน้าใหม่ที่ `/` และเก็บ Lab 5 ไว้ที่ `/lab5`

**Tech Stack:** Python 3.12, Flask 3, matplotlib, pytest

**Spec:** `docs/design-lab06.md`

## Global Constraints

- N-channel DC ideal, หน่วย V / kΩ / mA, e-MOSFET K ใน mA/V²
- JFET/d-MOSFET: `ID = IDSS(1−VGS/VP)²`, VP<0, cutoff เมื่อ VGS≤VP
- e-MOSFET: `ID = K(VGS−VT)²`, VT>0, cutoff เมื่อ VGS≤VT
- Bias: Fixed `VGS=VG`; Self `VGS=−ID·RS`; Divider `VG=VDD·R2/(R1+R2), VGS=VG−ID·RS`; Feedback `VGS=VDD−ID·RD`
- Region: `VDS ≥ VGS−threshold` และ `VDS ≥ 0`; ไม่ผ่าน → warning
- JFET: `VGSQ > 0` → Input invalid
- ผล EE01–EE09 ต้องตรงตารางใน design §8
- Lab 5 ต้องยังใช้งานได้ที่ `/lab5` และ tests เดิมผ่าน

## Review Focus

- VGS ตรง threshold พอดี → Cutoff (ID=0) ไม่ใช่ค่าติดลบ
- e-MOSFET VG<VT → Cutoff ไม่ใช้ Shockley
- d-MOSFET VGS>0 → ต้องคำนวณได้ (ไม่ reject แบบ JFET)
- JFET VG>0 → Input invalid
- RS เปลี่ยน → Q เปลี่ยนทิศทางถูก (sensitivity)
- VDD ต่ำ → Warning ไม่ใช่ Saturation
- ค่าไม่ใช่ตัวเลข / nan / inf / คอมมา → error ไม่ crash
- Divider: VG ≠ VGSQ (ต้องมี VS)
- Feedback: VGSQ = VDSQ (source grounded)

---

### Task 1: `fet.py` — models, bias relations, solver, presets

**Files:**
- Create: `fet.py`
- Create: `tests/test_fet.py`

**Interfaces:**
- Produces:
  - `class InputError(ValueError)`
  - `DEVICES = ("jfet","dmos","emos")`, `BIASES = ("fixed","self","divider","feedback")`
  - `SUPPORTED = {"jfet": ("fixed","self","divider"), "dmos": ("fixed","self","divider"), "emos": ("fixed","divider","feedback")}`
  - `@dataclass QResult(device, bias, idq_mA, vgsq_v, vdsq_v, vg_v, vs_v, vd_v, status, warning, relation, equation)`
  - `threshold(device: str, params: dict) -> float`
  - `device_current(device: str, params: dict, vgs: float) -> float`
  - `bias_relation(device: str, bias: str, params: dict) -> tuple[float, float]` คืน `(a, b)`
  - `validate(device: str, bias: str, params: dict) -> None`
  - `solve_qpoint(device: str, bias: str, params: dict) -> QResult`
  - `presets() -> dict[str, dict]` (EE01–EE09)
  - status: `"saturation"`, `"cutoff"`, `"warning"`

- [ ] **Step 1: Write failing tests `tests/test_fet.py`**

```python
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
    q = solve_qpoint("jfet", "divider", dict(vdd=15, rd=1, rs=1, r1=400, r2=100, idss=8, vp=-4))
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
```

- [ ] **Step 2: Run to verify failure**

Run: `python -m pytest tests/test_fet.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'fet'`

- [ ] **Step 3: Implement `fet.py`**

Implement ตาม design §5–§8:
- `device_current` cutoff-aware, JFET/dMOS ใช้ Shockley, eMOS ใช้ square-law
- `bias_relation` คืน `(a, b)` ตามตาราง
- `solve_qpoint`: Fixed ตรง, อื่น ๆ bisection บน `[0, (a−threshold)/b]` 100 รอบ
- คำนวณ `vs=ID·RS`, `vd=VDD−ID·RD`, `vg=VGS+VS`, `vds=VD−VS`
- status: cutoff ถ้า `VGSQ ≤ threshold`; JFET `VGSQ>0` → InputError; saturation ถ้า `VDS ≥ VGS−threshold and VDS ≥ 0`; ไม่งั้น warning
- `presets()` คืน 9 ชุดตาม design §8

- [ ] **Step 4: Run to verify pass**

Run: `python -m pytest tests/test_fet.py -q`
Expected: 21 passed

- [ ] **Step 5: Commit**

```bash
git add fet.py tests/test_fet.py
git commit -m "feat: add multi-family FET bias Q-point solver"
```

---

### Task 2: Graphs — Transfer×Bias and Drain Load Line

**Files:**
- Modify: `plotting.py`
- Modify: `tests/test_plotting.py`

**Interfaces:**
- Consumes: `device_current`, `bias_relation`, `threshold`, `QResult`
- Produces:
  - `transfer_bias_plot_png(device: str, params: dict, q: QResult) -> str`
  - `load_line_plot_png(params: dict, q: QResult) -> str`

- [ ] **Step 1: Write failing tests (append to `tests/test_plotting.py`)**

```python
from fet import solve_qpoint
from plotting import load_line_plot_png, transfer_bias_plot_png

def test_transfer_bias_plot_png():
    q = solve_qpoint("jfet", "self", dict(vdd=15, rd=2, rs=1, idss=8, vp=-4))
    uri = transfer_bias_plot_png("jfet", dict(idss=8, vp=-4), q)
    assert uri.startswith("data:image/png;base64,")

def test_load_line_plot_png():
    q = solve_qpoint("jfet", "self", dict(vdd=15, rd=2, rs=1, idss=8, vp=-4))
    uri = load_line_plot_png(dict(vdd=15, rd=2, rs=1), q)
    assert uri.startswith("data:image/png;base64,")
```

- [ ] **Step 2: Run to verify failure**

Run: `python -m pytest tests/test_plotting.py -q`
Expected: FAIL — ImportError

- [ ] **Step 3: Implement in `plotting.py`**

- Transfer plot: VGS range ครอบ VP/VT ถึงค่าบวกที่จำเป็น, วาด curve จาก `device_current`, bias line `ID=(a−VGS)/b` (หรือเส้นตั้งเมื่อ b=0), scatter Q, label `V_GS (V)` / `I_D (mA)`
- Load line: จาก `(VDD,0)` ถึง `(0, VDD/(RD+RS))`, scatter Q, label `V_DS (V)` / `I_D (mA)`
- คืน data URI ด้วย `_to_data_uri`

- [ ] **Step 4: Run to verify pass**

Run: `python -m pytest tests/test_plotting.py -q`
Expected: 7 passed

- [ ] **Step 5: Commit**

```bash
git add plotting.py tests/test_plotting.py
git commit -m "feat: add transfer-bias and load-line graphs"
```

---

### Task 3: Schematic SVG

**Files:**
- Create: `schematic.py`
- Create: `tests/test_schematic.py`

**Interfaces:**
- Produces: `schematic_svg(device: str, bias: str, params: dict) -> str`

- [ ] **Step 1: Write failing test**

```python
from schematic import schematic_svg

def test_schematic_contains_svg_and_labels():
    svg = schematic_svg("jfet", "self", dict(vdd=15, rd=2, rs=1))
    assert svg.startswith("<svg")
    assert "R" in svg

def test_schematic_differs_by_device():
    a = schematic_svg("jfet", "fixed", dict(vdd=15, rd=2, vg=-2))
    b = schematic_svg("emos", "fixed", dict(vdd=15, rd=2, vg=4))
    assert a != b
```

- [ ] **Step 2: Run to verify failure**

Run: `python -m pytest tests/test_schematic.py -q`
Expected: FAIL — ModuleNotFoundError

- [ ] **Step 3: Implement `schematic.py`**

- Helper `_resistor(x, y, label, value)` คืน SVG rect + text
- Device symbols: JFET (gate arrow เข้า channel), d-MOSFET (gate + channel), e-MOSFET (broken channel)
- Layout ตาม bias: fixed (VGG→gate), self (RG→ground + RS), divider (R1/R2), feedback (RG จาก drain→gate)
- ใส่ label ค่า RD, RS, R1, R2, VDD ตาม params

- [ ] **Step 4: Run to verify pass**

Run: `python -m pytest tests/test_schematic.py -q`
Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add schematic.py tests/test_schematic.py
git commit -m "feat: add bias schematic SVG generator"
```

---

### Task 4: Web UI + Lab 5 route

**Files:**
- Modify: `app.py`
- Rename: `templates/index.html` → `templates/lab5.html`
- Create: `templates/index.html`
- Modify: `static/style.css`
- Modify: `tests/test_app.py`

**Interfaces:**
- `/` GET/POST — analyzer ใหม่ (device, bias, params)
- `/lab5` GET/POST — โหมดเดิมจาก Lab 5

- [ ] **Step 1: Update Lab 5 tests to `/lab5`**

เปลี่ยน `client().get("/")` → `client().get("/lab5")` และ `client().post("/", ...)` → `client().post("/lab5", ...)` ใน `tests/test_app.py` (เฉพาะเทสต์เดิม)

- [ ] **Step 2: Write failing tests for the new analyzer (append to `tests/test_app.py`)**

```python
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
```

- [ ] **Step 3: Run to verify failure**

Run: `python -m pytest tests/test_app.py -q`
Expected: FAIL — หน้า `/` ยังเป็น Lab 5, ไม่มี `Q-Point`

- [ ] **Step 4: Implement**

- ย้าย logic Lab 5 เดิมไปที่ `/lab5` และ render `lab5.html`
- `/` ใหม่: อ่าน `device`, `bias`, parse ตัวเลข, เรียก `solve_qpoint`, `transfer_bias_plot_png`, `load_line_plot_png`, `schematic_svg`
- ส่ง `result`, `plot_a`, `plot_b`, `schematic`, `errors`, `devices`, `biases`, `presets` เข้า template
- `templates/index.html`: dropdown device/bias, field ตาม device/bias, การ์ดผลลัพธ์ (IDQ, VGSQ, VDSQ, VG, VS, VD, Status), กราฟ A/B, schematic
- `static/style.css`: เพิ่ม class สำหรับ layout ใหม่

- [ ] **Step 5: Run tests**

Run: `python -m pytest tests/test_app.py -q`
Expected: 15 passed

- [ ] **Step 6: Manual check**

Run: `python app.py` → เปิด http://127.0.0.1:5000
Expected: เลือก EE02 แล้วได้ IDQ=2.00, VGSQ=−2.00, VDSQ=9.00 และกราฟ 2 รูป

- [ ] **Step 7: Commit**

```bash
git add app.py templates static tests/test_app.py
git commit -m "feat: add Lab 06 FET analyzer web UI"
```

---

### Task 5: Validation, docs, plots, push

**Files:**
- Create: `docs/validation-lab06.md`
- Modify: `README.md`
- Modify: `make_plots.py` (เพิ่มกราฟ EE02 2 รูป)
- Modify: `docs/design-lab06.md` (ถ้าจำเป็น)

- [ ] **Step 1: Run full suite**

Run: `python -m pytest -q`
Expected: all passed

- [ ] **Step 2: Generate example plots**

Run: `python make_plots.py`
Expected: มี `outputs/ee02_transfer_bias.png` และ `outputs/ee02_load_line.png`

- [ ] **Step 3: Write `docs/validation-lab06.md`**

ตาราง EE01–EE09 (Input → Expected → Observed → PASS), sensitivity (RS 1→2), model limits (VDD=6, e-MOS VG<VT, JFET VG>0), equation check 3 ตัวอย่าง (JFET/dMOS/eMOS)

- [ ] **Step 4: Update README**

เพิ่มส่วน Lab 06: device/bias ที่รองรับ, วิธีรัน, `/lab5`, ตัวอย่าง EE02, ลิงก์ validation

- [ ] **Step 5: Commit and push**

```bash
git add .
git commit -m "lab6: fet bias q-point analyzer and validation"
git push
git rev-parse HEAD
```
