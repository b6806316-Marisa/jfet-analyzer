# FET Bias & Q-Point Analyzer — ENG29 2121

เว็บแอป Python (Flask) สำหรับวิเคราะห์ **DC Q-point ของ N-channel FET 3 ตระกูล**
(JFET, d-MOSFET, e-MOSFET) กับวงจรไบอัส **Fixed, Self-Bias, Voltage-Divider และ
Drain-to-Gate Feedback** ตามใบงาน Lab 06 ต่อยอดจากโปรเจกต์ JFET Analyzer ของ Lab 05

- Repository: <https://github.com/b6806316-Marisa/jfet-analyzer>

## ความสามารถ

- **เลือก Device และ Bias ได้ 9 คู่ (EE01–EE09)** ตามใบงาน Lab 06
- **คำนวณ Q-point จริงจาก Input ปัจจุบัน**: `IDQ`, `VGSQ`, `VDSQ` พร้อม Node Voltage
  `VG`, `VS`, `VD` และ `Operating Status`
- **อธิบายสมการที่ใช้**: Device transfer (Shockley / Square-law), Bias relation,
  การตรวจ Region (`VDS ≥ VGS − VP/VT`) และหมายเหตุว่า `RG` ไม่มีผลต่อ DC (`IG ≈ 0`)
- **กราฟ 2 รูป**
  - **A · Transfer Characteristic × Bias Line** — จุดตัดคือ `(VGSQ, IDQ)`
    (Fixed = เส้นตั้ง, Self/Divider = เส้นที่มีความชันตาม `RS`, Feedback = เส้นตาม `RD`)
    มีเส้นประลากจากแกน `VGS` และ `ID` มาถึงจุด Q พร้อมป้ายพิกัด `Q (VGSQ, IDQ)`
  - **B · DC Drain Load Line** — จาก `(0, VDD/(RD+RS))` ถึง `(VDD, 0)` พร้อม Q
    และเส้นประจากแกน `VDS` และ `ID` มาถึงจุด Q พร้อมป้ายพิกัด `Q (VDSQ, IDQ)`
- **Schematic SVG** ตาม Device และ Bias ที่เลือก (JFET ลูกศรเข้า channel,
  d-MOSFET channel ทึบ, e-MOSFET channel ขาด, มี RD/RS/RG/R1/R2 ตรงวงจร)
- **เลือก Device และ Bias Method จาก Dropdown 2 ช่อง** — ถ้าเลือกคู่ที่ไม่รองรับ
  (เช่น e-MOSFET + Self-Bias) จะมีข้อความแจ้งเตือนกลางจอทันที
- **Preset EE01–EE09** ยังเปิดได้ผ่าน URL `/?preset=EE01` … `/?preset=EE09`
  (เลือก Device/Bias Method แล้วระบบเติมค่าเริ่มต้นของเคสนั้น)
- **Model Limits**: รายงาน Cutoff, Warning เมื่อ Region ไม่ผ่าน, และ Input Invalid
  (เช่น JFET `VG > 0`, `VP ≥ 0`, `VT ≤ 0`, ค่า `nan/inf/คอมมา`)
- **หน้า Lab 05 เดิม** ยังใช้งานได้ที่ `/lab5`

## หน่วย

ทั้งระบบใช้ **mA, kΩ, V** (`ID[mA] × R[kΩ] = V`) และ e-MOSFET ใช้ `K` ใน **mA/V²**
ไม่มีการแปลงหน่วยหรือผสมหน่วย

## สมการที่ใช้

| Device | สมการ |
|---|---|
| JFET / d-MOSFET | `ID = IDSS(1 − VGS/VP)²` เมื่อ `VGS > VP` (Cutoff เมื่อ `VGS ≤ VP`), `IDSS > 0`, `VP < 0` |
| e-MOSFET | `ID = K(VGS − VT)²` เมื่อ `VGS > VT` (Cutoff เมื่อ `VGS ≤ VT`), `VT > 0`, `K > 0` |

| Bias | ความสัมพันธ์ |
|---|---|
| Fixed | `VGS = VG` (Source grounded) |
| Self-Bias | `VGS = −ID·RS` (Gate ≈ 0) |
| Voltage Divider | `VG = VDD·R2/(R1+R2)`, `VGS = VG − ID·RS` |
| Drain Feedback | `VGS = VD = VDD − ID·RD` (Gate ต่อ Drain ผ่าน RG, Source grounded) |

Node voltage: `VS = ID·RS`, `VD = VDD − ID·RD`, `VDS = VD − VS`
Operating Region: Saturation เมื่อ `VDS ≥ VGS − VP` (JFET/d-MOSFET) หรือ
`VDS ≥ VGS − VT` (e-MOSFET) และ `VDS ≥ 0`; ไม่ผ่าน → Warning

## การติดตั้ง

```bash
python -m pip install -r requirements.txt
```

## วิธีรัน

```bash
python app.py
```

แล้วเปิด <http://127.0.0.1:5000> (หน้า Lab 05 เดิมอยู่ที่ <http://127.0.0.1:5000/lab5>)

## ตัวอย่างการใช้งาน (Lab 06)

1. เปิดหน้าเว็บ → เลือก **Device = JFET (N-channel)** และ **Bias Method = Self-Bias**
   (หรือเปิด `/?preset=EE02`) → กด **Calculate Q-Point**
   - ได้ `IDQ = 2.00 mA`, `VGSQ = -2.00 V`, `VDSQ = 9.00 V`, Saturation
   - กราฟ A ตัดที่ (−2 V, 2 mA) และกราฟ B มี Q ที่ (9 V, 2 mA)
   - ทั้งสองกราฟมีเส้นประจากแกนถึงจุด Q และป้ายพิกัด Q กำกับ
2. แก้ `RS = 1 → 2` แล้วกด **Calculate Q-Point**
   - ได้ `IDQ = 1.22 mA`, `VGSQ = -2.44 V`, `VDSQ = 10.12 V` (กราฟเปลี่ยนตาม)
3. ลอง **Device = JFET, Bias Method = Voltage-Divider Bias** (`/?preset=EE03`)
   → `VG = 3.00 V` แต่ `VGSQ = -1.13 V` เพราะมี `VS = 4.13 V`
4. ลอง **Device = d-MOSFET, Bias Method = Fixed Bias** (`/?preset=EE04`, `VG = +1`)
   → ทำงานได้ที่ VGS บวก
5. ลอง **Device = e-MOSFET, Bias Method = Drain-to-Gate Feedback Bias** (`/?preset=EE09`)
   → `VG = VD = VGSQ = VDSQ = 4.00 V`
6. ลอง **Device = e-MOSFET, Bias Method = Self-Bias** → มีข้อความเตือนกลางจอว่า
   e-MOSFET ไม่รองรับ Self-Bias พร้อมรายการ Bias Method ที่รองรับ
7. ลอง **JFET Self-Bias แล้วตั้ง VDD = 6** → ระบบแสดง Warning ว่าแบบจำลองไม่ครอบคลุม
   (VDS < VGS − VP) และกราฟกำกับว่า Candidate point ไม่ใช่ Q-point ที่ยืนยันได้
8. ลอง **e-MOSFET Fixed Bias แล้วตั้ง VG = 1 (< VT = 2)** → Cutoff, `IDQ = 0`
9. ลอง **JFET Fixed Bias VG = 1** → Input invalid (gate forward-bias)

## Reference cases EE01–EE09

| Case | Device | Bias | IDQ (mA) | VGSQ (V) | VDSQ (V) |
|---|---|---|---|---|---|
| EE01 | JFET | Fixed | 2.000 | −2.000 | 11.000 |
| EE02 | JFET | Self | 2.000 | −2.000 | 9.000 |
| EE03 | JFET | Divider | 4.127 | −1.127 | 6.746 |
| EE04 | d-MOSFET | Fixed | 12.500 | 1.000 | 8.750 |
| EE05 | d-MOSFET | Self | 2.000 | −2.000 | 11.000 |
| EE06 | d-MOSFET | Divider | 11.266 | 0.747 | 7.114 |
| EE07 | e-MOSFET | Fixed | 4.000 | 4.000 | 7.000 |
| EE08 | e-MOSFET | Divider | 2.000 | 4.000 | 10.000 |
| EE09 | e-MOSFET | Feedback | 4.000 | 4.000 | 4.000 |

## กราฟตัวอย่าง (ไฟล์ PNG นอกเว็บ)

```bash
python make_plots.py
```

สร้างไฟล์ใน `outputs/`: `ee02_transfer_bias.png`, `ee02_load_line.png`,
`ee06_transfer_bias.png`, `ee09_transfer_bias.png`, `ee02_vdd6_warning.png`
และกราฟ Lab 05 (`transfer_curve.png`, `self_bias_qpoint.png`, `self_bias_warning.png`)

## โครงสร้างโปรเจกต์

```
jfet-analyzer/
├── app.py                  # Flask: / (Lab 06) และ /lab5 (Lab 05)
├── fet.py                  # 3 device models + 4 bias relations + solver + presets EE01-EE09
├── jfet.py                 # Lab 05: Shockley transfer + self-bias solver
├── plotting.py             # กราฟ Transfer×Bias, Drain Load Line (+ กราฟ Lab 05)
├── schematic.py            # Inline SVG schematic ตาม device/bias
├── make_plots.py           # สร้าง PNG ตัวอย่างใน outputs/
├── templates/
│   ├── index.html          # หน้า Lab 06
│   └── lab5.html           # หน้า Lab 05 เดิม
├── static/style.css
├── docs/
│   ├── design-lab06.md     # Design ที่อนุมัติแล้ว (Lab 06)
│   ├── validation-lab06.md # หลักฐาน Coverage/Equations/Graphs/Sensitivity/Limits (Lab 06)
│   ├── screenshots/        # ภาพหน้าเว็บจริง (EE02, EE03, EE04, EE06, EE07, EE09 + warning/cutoff/invalid/คู่ไม่รองรับ)
│   ├── ideas.md            # Before AI + AI Review (Lab 05)
│   ├── design.md           # Design (Lab 05)
│   └── validation.md       # Validation (Lab 05)
├── outputs/                # กราฟ PNG ตัวอย่าง
├── tests/                  # pytest 111 tests
└── requirements.txt
```

## การทดสอบ

```bash
python -m pip install pytest   # dev dependency
python -m pytest -q
```

ผลปัจจุบัน: **111 passed** — `test_fet.py` (32), `test_app.py` (32),
`test_jfet.py` (18), `test_plotting.py` (17), `test_schematic.py` (12)

## ขอบเขตแบบจำลอง

- N-channel FET, DC ideal model เท่านั้น; ไม่มี P-channel, AC, SPICE, หลาย FET
- JFET: ใช้ได้เมื่อ `VP ≤ VGS ≤ 0`; ห้าม `VGS > 0`
- d-MOSFET: ใช้ Shockley ได้ทั้ง `VGS` ลบและบวกภายใต้แบบจำลอง
- e-MOSFET: Square-law ใช้เมื่อ `VGS > VT`
- ทุกกรณีตรวจ `VDS ≥ VGS − VP/VT` ก่อนยืนยัน Saturation; ถ้าไม่ผ่านจะรายงาน Warning
- ไม่รวม body effect / channel-length modulation; ค่าที่ได้เป็นแบบจำลองการสอน

## เอกสาร

- `docs/design-lab06.md` — design, acceptance criteria, architecture (Lab 06)
- `docs/validation-lab06.md` — EE01–EE09, equation checks, sensitivity, model limits, screenshots (Lab 06)
- `docs/design.md`, `docs/validation.md`, `docs/ideas.md` — Lab 05
