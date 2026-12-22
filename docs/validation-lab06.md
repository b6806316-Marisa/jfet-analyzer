# Validation — Lab 06: FET Bias & Q-Point Analyzer

หลักฐานว่าผลลัพธ์สอดคล้องกับ Engineering Electronics: ค่าตัวเลข กราฟ
Operating Status และข้อจำกัดของแบบจำลอง ทุกค่าในเอกสารนี้สร้างจากโค้ดจริง
(`fet.py`, `plotting.py`, `schematic.py`) และหน้าเว็บที่รันจริง

รันซ้ำได้ด้วย:

```bash
python -m pytest -q          # 115 tests
python make_plots.py         # กราฟ PNG ใน outputs/
python app.py                # เปิด http://127.0.0.1:5000
```

---

## 1. Coverage — EE01–EE09

ทุกกรณีเลือก Device / Bias Method บนหน้าเว็บ (หรือเปิด `/?preset=EE01` … `EE09`) หรือ POST ฟอร์ม
ผลที่สังเกตได้ (แสดงเป็น mA / V, ปัด 3 ตำแหน่ง):

| Case | Device | Bias | IDQ (mA) | VGSQ (V) | VDSQ (V) | VG (V) | VS (V) | VD (V) | Status | ผล |
|---|---|---|---|---|---|---|---|---|---|---|
| EE01 | JFET | Fixed | 2.000 | −2.000 | 11.000 | −2.000 | 0.000 | 11.000 | Saturation | PASS |
| EE02 | JFET | Self | 2.000 | −2.000 | 9.000 | 0.000 | 2.000 | 11.000 | Saturation | PASS |
| EE03 | JFET | Divider | 4.127 | −1.127 | 6.746 | 3.000 | 4.127 | 10.873 | Saturation | PASS |
| EE04 | d-MOSFET | Fixed | 12.500 | 1.000 | 8.750 | 1.000 | 0.000 | 8.750 | Saturation | PASS |
| EE05 | d-MOSFET | Self | 2.000 | −2.000 | 11.000 | 0.000 | 2.000 | 13.000 | Saturation | PASS |
| EE06 | d-MOSFET | Divider | 11.266 | 0.747 | 7.114 | 3.000 | 2.253 | 9.367 | Saturation | PASS |
| EE07 | e-MOSFET | Fixed | 4.000 | 4.000 | 7.000 | 4.000 | 0.000 | 7.000 | Saturation | PASS |
| EE08 | e-MOSFET | Divider | 2.000 | 4.000 | 10.000 | 5.000 | 1.000 | 11.000 | Saturation | PASS |
| EE09 | e-MOSFET | Feedback | 4.000 | 4.000 | 4.000 | 4.000 | 0.000 | 4.000 | Saturation | PASS |

จุดที่ใบงานเน้น:

- **EE02** ตรงกับตัวอย่างในใบงาน: Q = (−2 V, 2 mA) และ Load Line Q = (9 V, 2 mA)
- **EE03** `VG = 3.000 V` ไม่เท่ากับ `VGSQ = −1.127 V` (ต้องมี `VS = ID·RS = 4.127 V`)
  และเลือก physical root ในช่วง `VP ≤ VGS ≤ 0`
- **EE04** d-MOSFET ทำงานที่ `VGS = +1 V` ได้ (Shockley ใช้ได้ทั้ง depletion/enhancement)
- **EE07** ใช้ Square-law `ID = K(VGS − VT)²` ไม่ใช้ Shockley
- **EE09** Drain-to-Gate feedback: `VG = VD = VGSQ = VDSQ = 4.000 V`

---

## 2. Equation Consistency — 3 ตระกูล

### 2.1 JFET Self-Bias (EE02)

Input: `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=−4 V`

```
Shockley : ID = IDSS(1 − VGS/VP)² = 8(1 − VGS/(−4))²
Bias     : VGS = −ID·RS = −ID·1
```

แก้พร้อมกันได้ `IDQ = 2.000 mA`, `VGSQ = −2.000 V` ตรวจกลับ:

- `8(1 − (−2)/(−4))² = 8(1 − 0.5)² = 2.000 mA` ✓
- `−ID·RS = −2.000 × 1 = −2.000 V` ✓
- `VS = ID·RS = 2.000 V`, `VD = 15 − 2.000×2 = 11.000 V`, `VG = 0.000 V`
- `VDS = VD − VS = 9.000 V`; เงื่อนไข Saturation: `VDS ≥ VGS − VP = −2 − (−4) = 2.000 V` → `9.000 ≥ 2.000` ✓

### 2.2 d-MOSFET Voltage-Divider (EE06)

Input: `VDD=15 V, RD=0.5 kΩ, RS=0.2 kΩ, R1=400 kΩ, R2=100 kΩ, IDSS=8 mA, VP=−4 V`

```
VG  = VDD·R2/(R1+R2) = 15×100/(400+100) = 3.000 V
Bias: VGS = VG − ID·RS = 3.000 − 0.2·ID
```

แก้กับ Shockley ได้ `IDQ = 11.266 mA`, `VGSQ = 0.747 V` ตรวจกลับ:

- `8(1 − 0.7468/(−4))² = 8(1 + 0.1867)² = 11.266 mA` ✓
- `3.000 − 0.2×11.266 = 0.747 V` ✓
- `VS = 11.266×0.2 = 2.253 V`, `VD = 15 − 11.266×0.5 = 9.367 V`
- `VDS = 7.114 V ≥ VGS − VP = 0.747 + 4 = 4.747 V` ✓

### 2.3 e-MOSFET Drain Feedback (EE09)

Input: `VDD=12 V, RD=2 kΩ, VT=2 V, K=1 mA/V²`, gate ต่อจาก drain ผ่าน RG

```
Square-law: ID = K(VGS − VT)² = 1·(VGS − 2)²
Feedback  : VGS = VD = VDD − ID·RD = 12 − 2·ID
```

แทนค่า: `ID = (12 − 2ID − 2)² = (10 − 2ID)²`
→ `4ID² − 41ID + 100 = 0` → `ID = (41 ± 9)/8 = 4` หรือ `6.25`

- `ID = 4 mA` → `VGS = 12 − 8 = 4 V ≥ VT = 2 V` ✓ (physical root)
- `ID = 6.25 mA` → `VGS = 12 − 12.5 = −0.5 V < VT` ✗ (ไม่ใช่อุปกรณ์นำกระแส)

ดังนั้น `IDQ = 4.000 mA`, `VGSQ = 4.000 V`, `VDSQ = 12 − 4×2 = 4.000 V`
และ `VDS ≥ VGS − VT = 2.000 V` ✓

---

## 3. Graphical Q-point

- **กราฟ A** — Device transfer (Shockley/Square-law) กับ Bias line ในพิกัด `VGS–ID` เดียวกัน
  - Fixed bias: เส้นตั้งที่ `VGS = VG`
  - Self/Divider: เส้น `ID = (a − VGS)/b` ที่มีความชันสัมพันธ์กับ `RS`
  - Feedback: เส้น `ID = (VDD − VGS)/RD`
  - เส้นประจากแกน `VGS` และแกน `ID` มาถึงจุด Q พร้อมป้ายพิกัด `Q (VGSQ, IDQ)`
- **กราฟ B** — DC Drain Load Line จาก `(0, VDD/(RD+RS))` ถึง `(VDD, 0)` พร้อม Q `(VDSQ, IDQ)`
  และเส้นประจากแกน `VDS` และแกน `ID` มาถึงจุด Q พร้อมป้ายพิกัด `Q (VDSQ, IDQ)`
- Q บนกราฟทั้งสองคำนวณจาก `QResult` เดียวกับตารางผลลัพธ์ (ไม่มีการคำนวณซ้ำแยก)

ตรวจอัตโนมัติใน `tests/test_plotting.py`:

- `transfer_bias_series` ให้ `q == (VGSQ, IDQ)` และ Q อยู่บนสมการอุปกรณ์และสมการ bias
- `load_line_series` ให้เส้นผ่าน `(0, VDD/(RD+RS))`, `(VDD, 0)` และ Q อยู่บนเส้น

ภาพหลักฐาน: `outputs/ee02_transfer_bias.png`, `outputs/ee02_load_line.png`,
`outputs/ee06_transfer_bias.png`, `outputs/ee09_transfer_bias.png`

---

## 4. Sensitivity — เปลี่ยนค่าแล้ว Q/กราฟเปลี่ยนตามสมการ

| การเปลี่ยน | IDQ (mA) | VGSQ (V) | VDSQ (V) | คำอธิบาย |
|---|---|---|---|---|
| EE02 ฐาน (RS=1) | 2.000 | −2.000 | 9.000 | — |
| RS 1 → 2 kΩ | 1.219 | −2.438 | 10.123 | เส้น bias ชันขึ้น (`ID = −VGS/RS`), จุดตัดเลื่อนไป ID ต่ำลง VGS ติดลบมากขึ้น และแรงดันตกคร่อม RS+RD ลดลง → VDS สูงขึ้น |
| RS 1 → 0.5 kΩ | 3.056 | −1.528 | 7.361 | เส้น bias แบนลง → ID สูงขึ้น VGS ใกล้ 0 มากขึ้น |
| VDD 15 → 12 V | 2.000 | −2.000 | 6.000 | ใน Saturation Q ไม่ขึ้นกับ VDD (สมการอุปกรณ์กับ bias ไม่มี VDD) แต่ VDS ลดลง 3 V |
| VP −4 → −3 V | 1.641 | −1.641 | 10.076 | |VP| เล็กลง → กระแสต่ำลงที่ VGS เดียวกัน |
| e-MOS EE07 VG 4 → 4.5 V | 4.000 → 6.250 | 4.000 → 4.500 | 7.000 → 2.500 | Square-law: `(4.5−2)² = 6.25`; `VDS = 15 − 6.25×2 = 2.5` (ยัง Saturation: `2.5 ≥ 4.5−2`) |
| e-MOS EE07 VT 2 → 2.5 V | 4.000 → 2.250 | 4.000 | 7.000 → 10.500 | `(4−2.5)² = 2.25`; VDS = 15 − 2.25×2 |

หมายเหตุ: ถ้าเพิ่ม `VG` ถึง 5 V จะได้ `ID = 9 mA`, `VDS = 15 − 9×2 = −3 V` ซึ่งออกนอก
Saturation ระบบจะรายงาน **Warning** (ดู §5) ไม่ใช่ Q-point ที่ใช้ได้

หลักฐานหน้าเว็บ: `docs/screenshots/ee02_jfet_self.jpeg` (RS=1) เทียบกับ
`docs/screenshots/sensitivity_rs2.jpeg` (RS=2 → IDQ 1.22 mA, VGSQ −2.44 V, VDSQ 10.12 V)

---

## 5. Model Limits — Cutoff / Warning / Input Invalid

| กรณี | ผลที่ระบบรายงาน | เหตุผลเชิงอิเล็กทรอนิกส์ |
|---|---|---|
| EE02 แต่ `VDD = 6 V` | Warning "Model not applicable: VDS < VGS − V_GS(off)/V_T"; IDQ=2.000, VGSQ=−2.000, VDSQ=0.000; ป้ายกราฟ "Candidate point (not a valid Q)" | `VDS = 0 V < VGS − VP = 2 V` → อุปกรณ์ไม่สามารถอยู่ใน Saturation ตามสมการ Shockley ที่ใช้คำนวณ จึงไม่ยืนยันเป็น Q-point |
| e-MOS Fixed `VG = 1 V < VT = 2 V` | Cutoff, IDQ=0.000, VGSQ=1.000, VDSQ=15.000 | `VGS ≤ VT` → ไม่มี conducting channel, `ID = 0` ไม่ใช้ Shockley แทน |
| JFET Fixed `VG = +1 V` | Input invalid (error box) | N-channel JFET `VGS > 0` จะ forward-bias gate–channel อยู่นอกแบบจำลอง (d-MOSFET จึงใช้กรณี VGS>0) |
| e-MOS + Self-Bias | ข้อความเตือนกลางจอ "e-MOSFET ... ไม่รองรับ Self-Bias" + รายการ Bias Method ที่รองรับ | ไม่ใช่คู่ Device–Bias ที่รองรับ (Self-bias gate grounded ไม่ทำให้ VGS > VT) |
| `VP ≥ 0`, `IDSS ≤ 0`, `VT ≤ 0`, `K ≤ 0`, `R ≤ 0`, `VDD ≤ 0` | Input invalid | อยู่นอกขอบเขตทางกายภาพ/แบบจำลอง |
| ค่า `nan`, `inf`, `1,000`, ตัวอักษร | Input invalid | กันค่าไม่จำกัด/รูปแบบทศนิยมผิด |

ภาพหลักฐาน: `docs/screenshots/warning_vdd6.jpeg`, `docs/screenshots/cutoff_emos_vg1.jpeg`,
`docs/screenshots/invalid_jfet_vg1.jpeg`

---

## 6. Web UI Evidence (รันจริง)

หน้าเว็บ `http://127.0.0.1:5000` — เลือก **Device** และ **Bias Method** จาก dropdown
2 ช่อง (ถ้าเลือกคู่ไม่รองรับจะขึ้นข้อความเตือนกลางจอ) แก้ค่าแล้วกด Calculate Q-Point
ภาพด้านล่างเป็นหน้าเว็บจริง (full page):

| ไฟล์ | แสดงอะไร |
|---|---|
| `docs/screenshots/ee02_jfet_self.jpeg` | EE02 JFET Self-Bias: Q=(−2 V, 2 mA), VDS=9 V, กราฟ A/B, schematic JFET |
| `docs/screenshots/sensitivity_rs2.jpeg` | เปลี่ยน RS 1→2 kΩ: Q เปลี่ยนเป็น IDQ=1.22 mA, VGSQ=−2.44 V, VDSQ=10.12 V |
| `docs/screenshots/ee03_jfet_divider.jpeg` | EE03 JFET Divider: VG=3.00 V ≠ VGSQ=−1.13 V, schematic R1/R2 |
| `docs/screenshots/ee04_dmos_fixed.jpeg` | EE04 d-MOSFET Fixed: VGS=+1 V, IDQ=12.50 mA |
| `docs/screenshots/ee06_dmos_divider.jpeg` | EE06 d-MOSFET Divider: IDQ=11.27 mA, VGSQ=0.75 V |
| `docs/screenshots/ee07_emos_fixed.jpeg` | EE07 e-MOSFET Fixed: Square-law, IDQ=4.00 mA, VDSQ=7.00 V |
| `docs/screenshots/ee09_emos_feedback.jpeg` | EE09 e-MOSFET Feedback: VG=VD=VGS=4.00 V |
| `docs/screenshots/cutoff_emos_vg1.jpeg` | ลด VG ต่ำกว่า VT → Cutoff IDQ=0 |
| `docs/screenshots/warning_vdd6.jpeg` | ลด VDD → Warning + กราฟกำกับ Candidate point |
| `docs/screenshots/invalid_jfet_vg1.jpeg` | JFET VG>0 → error |
| `docs/screenshots/invalid_combo_emos_self.jpeg` | เลือก e-MOSFET + Self-Bias → ข้อความเตือนกลางจอ |

Schematic สอดคล้องกับวงจรที่คำนวณจริง: JFET มีลูกศรที่ gate ชี้เข้า channel,
d-MOSFET channel ทึบ, e-MOSFET channel ขาด (normally-off), มี RD/RS/RG/R1/R2
ตาม bias ที่เลือก และระบุว่า `IG ≈ 0` จึงไม่มีผลต่อ DC

---

## 7. Automated Tests

| ไฟล์ | จำนวน | ตรวจอะไร |
|---|---|---|
| `tests/test_fet.py` | 32 | EE01–EE09, node voltages, cutoff (รวม VGS = threshold), d-MOS VGS>0, JFET VGS>0 invalid, warning, sensitivity, validation, feedback ไม่ใช้ RS |
| `tests/test_plotting.py` | 18 | Lab 05 plots + series ของกราฟ A/B ว่า Q อยู่บนสมการทั้งสอง + guide segments/ป้ายพิกัด Q + cutoff/warning label |
| `tests/test_schematic.py` | 12 | SVG ต่อขา/อุปกรณ์ครบ, ground lead, rail VDD, ขั้ว VGG ตามเครื่องหมาย VG, ไม่มีค่า RG ที่แต่งขึ้น, แตกต่างตาม device/bias |
| `tests/test_app.py` | 35 | Lab 05 `/lab5` (รวม tabs) + Lab 06 `/`: presets ทั้ง 9, EE02/EE03/EE07, warning, cutoff, error, sensitivity, กราฟ 2 รูป + schematic, dropdown + ข้อความเตือนกลางจอเมื่อเลือกคู่ไม่รองรับ, ตัวเลือก EEXX คงค่าหลังกดคำนวณ |
| `tests/test_jfet.py` | 18 | (Lab 05 เดิม) |
| **รวม** | **115** | `python -m pytest -q` → 115 passed |

---

## 8. คำถามสรุปการเรียนรู้

1. **จุดตัด Transfer Characteristic กับ Bias Line ให้ผลอะไร?**
   คือจุด `(VGSQ, IDQ)` ที่อุปกรณ์และวงจรบังคับพร้อมกัน — สมการอุปกรณ์บอกว่า FET
   จ่ายกระแสเท่าใดที่ VGS หนึ่ง ส่วน bias line บอกว่าวงจรกำหนด VGS จาก ID อย่างไร
   จุดตัดจึงเป็นคำตอบเดียวที่สอดคล้องทั้งสองสมการ
2. **ทำไม e-MOSFET ต้องพิจารณา VT และวงจร Gate Bias ต่างจาก JFET?**
   e-MOSFET เป็น normally-off: ต้องมี `VGS > VT > 0` จึงเปิดนำกระแส
   จึงต้องใช้ Fixed/Divider/Feedback ที่ทำให้ VGS เป็นบวกได้ ส่วน JFET/d-MOSFET
   ใช้ Shockley ที่ `VP < 0` และ JFET ห้าม VGS เป็นบวก (gate junction forward-bias)
3. **เปลี่ยน RS ส่งผลต่อเส้น Bias และ Q อย่างไร?**
   `VGS = −ID·RS` → RS มากขึ้น เส้น bias ชันขึ้น (ตัดแกน ID ที่ `1/RS` ต่ำลง)
   จุดตัดเลื่อนไป ID ต่ำลงและ VGS ติดลบมากขึ้น (ดู §4: RS 1→2 ทำให้ IDQ 2.00→1.22 mA)
4. **Feedback Bias ต่างจาก Self-Bias อย่างไร?**
   Self-bias ใช้ `RS` ป้อนกลับจาก source: `VGS = −ID·RS` (Gate ≈ 0)
   ส่วน Drain-to-Gate feedback ใช้ `RD` ป้อนกลับจาก drain: `VGS = VDD − ID·RD`
   (Gate ต่อจาก Drain ผ่าน RG, Source grounded) จึงเป็นบวกได้และเหมาะกับ e-MOSFET
5. **ทำไม Q จากสมการเดียวอาจไม่ใช่ Q ที่ใช้งานได้จริง?**
   เพราะสมการ Shockley/Square-law ใช้ได้เฉพาะ Saturation (`VDS ≥ VGS − VP/VT`)
   และ JFET ต้องไม่ forward-bias gate ถ้า VDS ต่ำเกินไป (เช่น VDD=6 V) อุปกรณ์อยู่ใน
   Ohmic/Triode แบบจำลองไม่ครอบคลุม ระบบจึงต้องเตือนแทนการประกาศว่า valid
