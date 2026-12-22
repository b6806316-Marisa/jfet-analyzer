# Design — Lab 06: FET Bias & Q-Point Analyzer

> ENG29 2121 · Lab 06 · ต่อยอดจาก Lab 05 (`jfet-analyzer`)
> ครอบคลุม N-channel FET 3 ตระกูล (JFET, d-MOSFET, e-MOSFET) และวงจรไบอัส 4 แบบ ผ่าน 9 กรณี EE01–EE09

## 1. Intent / Why

ผู้เรียน Engineering Electronics ต้องเห็นว่า **Q-point เกิดจากจุดตัดของสมการอุปกรณ์ (Device Transfer) กับสมการวงจร (Bias Relation)** และตรวจต่อได้บน **Drain Load Line** ระบบเดิมของ Lab 5 ทำได้เฉพาะ JFET Self-Bias จึงต่อยอดให้ครอบคลุมทุกตระกูล FET และทุกวิธีไบอัสที่เรียน พร้อมเตือนเมื่อแบบจำลองไม่ครอบคลุมสภาวะนั้น

## 2. Goals / Non-goals / Anti-goals

**Goals**
- เลือก FET 3 ตระกูล และวงจร Fixed / Self / Voltage-Divider / Drain-Feedback ตาม EE01–EE09
- คำนวณ IDQ, VGSQ, VDSQ, VG, VS, VD และสถานะการทำงานจาก Input ปัจจุบันจริง
- แสดงกราฟ 2 รูป: (A) Transfer Curve × Bias Line และ (B) DC Drain Load Line พร้อม Q
- แสดง Schematic ที่ตรงกับ device/bias ที่เลือก
- ปรับค่าแล้ว Q/กราฟเปลี่ยนตามสมการ (sensitivity)

**Non-goals**
- P-channel, วงจร AC/ความถี่, SPICE, หลาย FET ต่อวงจร, ระบบ login/ฐานข้อมูล
- MOSFET แบบ non-ideal (body effect, channel-length modulation)

**Anti-goals**
- ประกาศ `MODEL_VALID` โดยไม่ตรวจ Operating Region
- ใช้ Shockley กับ e-MOSFET หรือใช้สมการผิดตระกูล
- แสดง Q-point เดิมซ้ำเมื่อ Input เปลี่ยน
- นำค่าคนละหน่วยมาคูณกันโดยไม่แปลง

## 3. Constraints

- N-channel DC ideal model เท่านั้น
- หน่วย: **V, kΩ, mA** และ e-MOSFET ใช้ **K (mA/V²)**
- Python 3.12 + Flask + matplotlib (ต่อจาก Lab 5)
- ต้องรันได้ใน 3 ชั่วโมง

## 4. Approaches (เลือกแล้ว)

| แนวทาง | ลักษณะ | ข้อดี | ข้อเสีย |
|---|---|---|---|
| **A · Unified solver + หน้าเดียว (เลือก)** | `fet.py` รวม device+bias, UI เดียวเลือก device/bias | ครอบคลุม 9 กรณี, โค้ดซ้ำน้อย, ตรวจสอบง่าย | ฟอร์มต้องเปลี่ยน field ตามการเลือก |
| B · แยกหน้าต่อ device | 3 หน้าแยกตามตระกูล | ฟอร์มง่ายต่อหน้า | โค้ดซ้ำ, สลับไปมาเสียบริบท |
| C · ต่อ Lab 5 แบบสองโหมด | เพิ่มเฉพาะ JFET Fixed/Divider | งานน้อยสุด | ไม่ครบ EE04–EE09 (เสียคะแนน Coverage) |

**เหตุผลที่เลือก A:** rubric ให้ 2 คะแนนที่ Device & Bias Coverage และต้องการกราฟ/สมการเดียวกันทุกกรณี การรวม solver เดียวลดโอกาสสมการไม่ตรงกัน

## 5. Device Models

**JFET / d-MOSFET (Shockley)** — `IDSS > 0`, `VP < 0`
```
ID = IDSS (1 − VGS/VP)²      เมื่อ VGS > VP
ID = 0                        เมื่อ VGS ≤ VP   (Cutoff)
```
- JFET: ใช้ได้เมื่อ `VGS ≤ 0` (ห้าม forward-bias gate) และ `VP ≤ VGS ≤ 0`
- d-MOSFET: ใช้ได้ทั้ง `VGS < 0` (depletion) และ `VGS > 0` (enhancement) ภายใต้แบบจำลอง

**e-MOSFET (Threshold Square-law)** — `VT > 0`, `K > 0` (mA/V²)
```
ID = K (VGS − VT)²           เมื่อ VGS > VT
ID = 0                        เมื่อ VGS ≤ VT   (Cutoff)
```

## 6. Bias Relations

| Bias | ความสัมพันธ์ | ตัวแปรที่ใช้ |
|---|---|---|
| Fixed | `VGS = VG` (Source grounded, RS=0) | VDD, RD, VG |
| Self | `VGS = −ID·RS` (VG≈0) | VDD, RD, RS |
| Voltage Divider | `VG = VDD·R2/(R1+R2)`, `VGS = VG − ID·RS` | VDD, RD, RS, R1, R2 |
| Drain Feedback | `VGS = VD = VDD − ID·RD` (Source grounded, RS=0) | VDD, RD |

**Node voltages**
```
VS = ID·RS
VD = VDD − ID·RD
VG = VGS + VS
VDS = VD − VS = VDD − ID(RD + RS)
```

## 7. Solver

เขียน bias relation เป็น `VGS = a − b·ID` (b ≥ 0):

| Bias | a | b |
|---|---|---|
| Fixed | VG | 0 |
| Self | 0 | RS |
| Divider | VDD·R2/(R1+R2) | RS |
| Feedback | VDD | RD |

**Fixed (b = 0):** `IDQ = device_current(a)` โดยตรง

**b > 0:**
- ถ้า `a ≤ threshold` (VP หรือ VT) → Cutoff: `IDQ = 0`, `VGSQ = a`
- ไม่งั้น bracket `[0, (a − threshold)/b]`; `h(ID) = device_current(a − b·ID) − ID` เป็นฟังก์ชันลด strictly (device current ลดเมื่อ VGS ลด และ −ID ลด) → มีรากเดียว
- Bisection 100 รอบ → `IDQ`, `VGSQ = a − b·IDQ`

**Operating Region**
```
Saturation: VDS ≥ VGS − threshold   (threshold = VP หรือ VT) และ VDS ≥ 0
```
ถ้าไม่ผ่าน → `Warning: model not applicable (ohmic)` — แสดงตัวเลขแต่ไม่ยืนยันว่าเป็น Q-point ที่ใช้ได้
JFET: ถ้า `VGSQ > 0` → Input invalid (gate forward-bias)

## 8. Reference Cases (ผลที่ต้องได้)

| Case | Device / Bias | Input | IDQ (mA) | VGSQ (V) | VDSQ (V) | Status |
|---|---|---|---|---|---|---|
| EE01 | JFET Fixed | VDD=15, RD=2, VG=−2, IDSS=8, VP=−4 | 2.000 | −2.000 | 11.000 | Saturation |
| EE02 | JFET Self | VDD=15, RD=2, RS=1, IDSS=8, VP=−4 | 2.000 | −2.000 | 9.000 | Saturation |
| EE03 | JFET Divider | VDD=15, RD=1, RS=1, IDSS=8, VP=−4, R1=400, R2=100 | 4.127 | −1.127 | 6.746 | Saturation |
| EE04 | d-MOS Fixed | VDD=15, RD=0.5, VG=+1, IDSS=8, VP=−4 | 12.500 | 1.000 | 8.750 | Saturation |
| EE05 | d-MOS Self | VDD=15, RD=1, RS=1, IDSS=8, VP=−4 | 2.000 | −2.000 | 11.000 | Saturation |
| EE06 | d-MOS Divider | VDD=15, RD=0.5, RS=0.2, IDSS=8, VP=−4, R1=400, R2=100 | 11.266 | 0.747 | 7.114 | Saturation |
| EE07 | e-MOS Fixed | VDD=15, RD=2, VG=+4, VT=2, K=1 | 4.000 | 4.000 | 7.000 | Saturation |
| EE08 | e-MOS Divider | VDD=15, RD=2, RS=0.5, VT=2, K=0.5, R1=200, R2=100 | 2.000 | 4.000 | 10.000 | Saturation |
| EE09 | e-MOS Feedback | VDD=12, RD=2, VT=2, K=1, gate→drain | 4.000 | 4.000 | 4.000 | Saturation |

EE02 ต้องตรงกับตัวอย่างในใบงาน: Q = (−2 V, 2 mA) และ Load Line Q = (9 V, 2 mA)

## 9. Architecture / Data Flow

```mermaid
flowchart LR
    U[Browser: device + bias + params] --> V[Validate Inputs]
    V --> S[Solve Q-point<br/>device model x bias relation]
    S --> R[Results<br/>IDQ, VGSQ, VDSQ, VG, VS, VD, Status]
    R --> G1[Graph A: Transfer x Bias Line]
    R --> G2[Graph B: Drain Load Line]
    S --> W[Warning / Cutoff / Invalid]
    U --> SCH[Schematic SVG]
```

**Modules**

| ไฟล์ | หน้าที่ |
|---|---|
| `fet.py` | device models, bias relations, solver, region check, validation, 9-case presets |
| `plotting.py` | เพิ่ม `transfer_bias_plot_png(...)` และ `load_line_plot_png(...)` |
| `schematic.py` | สร้าง SVG วงจรตาม device/bias |
| `app.py` | routes, form, ประกอบผลลัพธ์ |
| `templates/index.html` | UI: device/bias selectors, dynamic fields, results, 2 graphs, schematic |
| `jfet.py` | คงไว้จาก Lab 5 (tests เดิมยังผ่าน) |

## 10. Web UI

- Dropdown **Device** (JFET / d-MOSFET / e-MOSFET) และ **Bias** (เฉพาะที่รองรับ)
- Field เปลี่ยนตามคู่ที่เลือก: VDD, RD, RS, R1, R2, VG หรือ IDSS/VP หรือ VT/K
- การ์ดผลลัพธ์: IDQ, VGSQ, VDSQ, VG, VS, VD, Device, Bias, Status/Warning
- กราฟ A: Transfer + Bias line + Q (แกน VGS–ID)
- กราฟ B: Drain Load Line + Q (แกน VDS–ID)
- Schematic SVG ตาม device/bias
- เปลี่ยนค่าแล้วกด Calculate → ผลและกราฟอัปเดตจาก Input ปัจจุบัน

## 11. Acceptance Criteria

| ID | เงื่อนไข | Expected |
|---|---|---|
| AC-L6-01 | EE01–EE09 ตามตาราง §8 | ค่าตรงทุกกรณี (±0.001) |
| AC-L6-02 | EE02 | IDQ=2, VGSQ=−2, VDSQ=9 และ Q อยู่บน load line |
| AC-L6-03 | เปลี่ยน RS ของ EE02 จาก 1 → 2 | Q เปลี่ยนตามสมการ (IDQ ลดลง) |
| AC-L6-04 | EE02 แต่ VDD=6 | Warning (Region ไม่ผ่าน) |
| AC-L6-05 | EE07 แต่ VG=1 (<VT=2) | Cutoff, IDQ=0 |
| AC-L6-06 | VP≥0, IDSS≤0, VT≤0, K≤0, R≤0, VDD≤0 | Input invalid |
| AC-L6-07 | ทุกกรณี | VG−VS=VGSQ และ VD−VS=VDSQ |
| AC-L6-08 | ทุกกรณี | กราฟ A และ B มี Q ตรงกับผลคำนวณ |
| AC-L6-09 | JFET Fixed ด้วย VG>0 | Input invalid (gate forward) |

## 12. Design Decisions (ของนักศึกษา)

- ใช้ solver เดียว (bisection บน ID) กับทุก bias ที่มี RS/RD feedback เพราะ monotonic และ bracket รับประกันได้
- Fixed bias คำนวณตรงจาก device model (ไม่ต้อง bisection)
- แยก `fet.py` ออกจาก `jfet.py` เพื่อไม่ทำ Lab 5 tests พัง
- ตรวจ Region ทุกครั้งก่อนแสดงสถานะ Saturation
- ใช้หน่วย V/kΩ/mA และ K ใน mA/V² ตามใบงาน

---

**Design reviewed and approved by me** — อนุมัติแนวทาง unified solver + หน้าเดียว เพราะครอบคลุม EE01–EE09 ครบและรักษาโค้ด/tests ของ Lab 5 ไว้
