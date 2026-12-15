# Design — JFET Analyzer

> ENG29 2121 · Lab 05 · N-channel JFET Transfer Characteristic & Self-Bias
> เอกสารนี้อ้างอิงไอเดียใน `docs/ideas.md` (ส่วน Before AI) และแนวทางที่เลือก: **เว็บแอป Flask สองโหมด** (สไตล์เดียวกับโปรเจกต์ BJT ก่อนหน้า แต่เขียนใหม่ทั้งหมด ไม่ copy repo เดิม)

## 1. Intent / Why

นักศึกษาและผู้สนใจ N-channel JFET ต้องการเห็นความเชื่อมโยงระหว่าง **Shockley Equation** กับ **วงจร Self-Bias** แบบทดลองเองได้ ไม่ใช่แค่ท่องสูตร โปรแกรมนี้จึงรับพารามิเตอร์ของ JFET ผ่านหน้าเว็บ แล้วคำนวณ/วาดกราฟให้เห็นภาพ พร้อมบอกชัดว่าเมื่อใดแบบจำลองใช้ไม่ได้ เพื่อไม่ให้เข้าใจผิดว่าเป็นผลที่ถูกต้อง

## 2. Goals / Non-goals / Anti-goals

**Goals**
- คำนวณ ID จาก Shockley Equation ที่ VGS ที่ผู้ใช้กำหนด (โหมด Transfer)
- หา Q-point ของวงจร Self-Bias ด้วยการแก้สมการที่สอดคล้องกัน (โหมด Self-Bias)
- แสดงกราฟ ID–VGS พร้อมจุดทำงานและหน่วยครบ บนหน้าเว็บ
- ตรวจขอบเขตแบบจำลองและแจ้ง Warning แทนการรายงาน Q-point ปลอม

**Non-goals (Out-of-Scope)**
- MOSFET, JFET หลายตัว, วงจร AC / ความถี่, SPICE, GUI desktop
- P-channel JFET (Lab นี้กำหนดเฉพาะ N-channel)
- การวัดค่าจริงจากฮาร์ดแวร์, ระบบ login/ฐานข้อมูล

**Anti-goals (ถือว่าล้มเหลวถ้าเกิดขึ้น)**
- แสดง Q-point ที่ผ่านเงื่อนไข Saturation ทั้งที่จริงไม่ผ่าน
- นำค่าคนละหน่วยมาคูณกันโดยไม่แปลง
- เลือกรากของสมการโดยไม่ตรวจช่วง V_P ≤ V_GS ≤ 0

## 3. Constraints

- N-channel JFET เท่านั้น, ใช้ Shockley model, กำหนด **V_P < 0**
- หน่วยทั้งระบบ: **mA, kΩ, V** (ID[mA] × R[kΩ] = V) — ล็อกหน่วย ไม่มี dropdown แปลงหน่วย
- Python 3.12, Flask + matplotlib เท่านั้น
- ต้องรันได้ใน 3 ชั่วโมง (PoC ไม่ใช่ production)

## 4. Approaches (เลือกแล้ว)

| แนวทาง | ลักษณะ | ข้อดี | ข้อเสีย |
|---|---|---|---|
| **A · เว็บ Flask สองโหมด (เลือก)** | หน้าเว็บ 2 แท็บ: Transfer / Self-Bias, ฟอร์ม + กราฟ + ผลลัพธ์ | เหมือนโปรเจกต์ก่อนหน้า, เห็นภาพชัด, ตรวจ Region บนหน้าจอได้ | ต้องมี Flask, งานมากกว่า CLI |
| B · Python CLI | รันด้วยคำสั่ง terminal | ตรงใบงานที่สุด, เบาที่สุด | ไม่มีหน้าจอกราฟแบบ interactive |
| C · Jupyter Notebook | รันในสมุดโน้ต | เห็นกราฟในเซลล์ | รันซ้ำ/ตรวจสอบยากกว่า |

**เหตุผลที่เลือก A:** เจ้าของโปรเจกต์ต้องการรูปแบบเดียวกับโปรเจกต์ BJT ก่อนหน้า (Flask + templates + static CSS) ใบงานเขียนว่า "ไม่บังคับ Flask" ซึ่งไม่ได้ห้าม การทำเว็บจึงอยู่ในขอบเขตที่เลือกได้ และทำให้เห็นจุดตัดของ Self-Bias กับเส้นโค้งชัดเจน

## 5. Functional Requirements

| ID | Requirement | Input | Output |
|---|---|---|---|
| FR-01 | คำนวณ ID ที่ VGS ที่กำหนดด้วย Shockley | IDSS, VP, VGS | ID (mA) + สถานะ (valid / cutoff / out-of-range) |
| FR-02 | สร้างชุดข้อมูล Transfer Curve | IDSS, VP, จำนวนจุด N=101 | ลิสต์ (VGS, ID) ตั้งแต่ VP ถึง 0 V |
| FR-03 | แสดงกราฟ ID–VGS พร้อมจุดทำงานบนหน้าเว็บ | ชุดข้อมูล + จุดทำงาน | รูป PNG (base64) แกนมีหน่วย mA/V |
| FR-04 | หา Q-point ของ Self-Bias | VDD, RD, RS, IDSS, VP | IDQ, VGSQ, VDSQ |
| FR-05 | ตรวจ Operating Region | VDSQ, VGSQ, VP | สถานะ Saturation / Warning |
| FR-06 | ตรวจความถูกต้องของ Input | ค่าทั้งหมด | ข้อความ Error บนหน้าเว็บ |
| FR-07 | แสดงผลแบบมีโครงสร้างและหน่วย | ผลคำนวณ | การ์ดผลลัพธ์ + ตารางพร้อมหน่วย |
| FR-08 | เลือกโหมดผ่านแท็บ | query `mode` | ฟอร์ม/ผลลัพธ์ของโหมดนั้น |

## 6. Non-functional Requirements

| ID | Requirement |
|---|---|
| NFR-01 | หน่วยสอดคล้องทั้งระบบ (mA, kΩ, V) และแสดงหน่วยทุกค่า |
| NFR-02 | ผลลัพธ์ deterministic — รันซ้ำได้ผลเดิม ไม่พึ่งบริการภายนอก |
| NFR-03 | ฟังก์ชันเล็ก อ่านง่าย แยกโมดูลคำนวณออกจาก Flask |
| NFR-04 | รันได้ด้วย Python 3.12 + Flask + matplotlib ตาม `requirements.txt` |
| NFR-05 | Error ต้องไม่ถูกตีความเป็นผลลัพธ์ (ไม่แสดง Q-point เมื่อแบบจำลองใช้ไม่ได้) |
| NFR-06 | ข้อความแจ้งเตือนบอกสาเหตุและค่าที่ผิด |
| NFR-07 | หน้าเว็บใช้งานได้บนจอปกติ ไม่ต้องมี JavaScript framework |

## 7. Input / Output Contract

**หน่วย:** กระแส mA, ความต้านทาน kΩ, แรงดัน V

| ชื่อ | หน่วย | ขอบเขตที่รับ | ค่าที่ผิด |
|---|---|---|---|
| IDSS | mA | > 0 | ≤ 0 → Error |
| VP | V | < 0 | ≥ 0 → Error (นอกขอบเขต N-channel model) |
| VGS (โหมด Transfer) | V | VP ≤ VGS ≤ 0 ใช้สูตรได้; VGS ≤ VP = cutoff (ID = 0); VGS > 0 → Error | — |
| VDD | V | > 0 | ≤ 0 → Error |
| RD | kΩ | > 0 | ≤ 0 → Error |
| RS | kΩ | > 0 | ≤ 0 → Error |

**Output ที่ต้องมี**
- โหมด Transfer: `ID` (mA), สถานะ, จุดบนกราฟ
- โหมด Self-Bias: `IDQ` (mA), `VGSQ` (V), `VDSQ` (V), Operating Region, Warning ถ้าไม่ผ่าน Saturation
- กราฟ: แกน X = VGS (V), แกน Y = ID (mA), มีจุดทำงานกำกับ (Self-Bias มีเส้น bias ทับ)

**การแสดง Warning (ตัดสินแล้ว):** ถ้า Region check ไม่ผ่าน จะยังแสดง IDQ/VGSQ/VDSQ แต่กำกับชัดว่า **"ไม่ใช่ Q-point ที่เชื่อถือได้ (model not applicable)"** พร้อมแถบเตือนสีส้ม — ไม่ซ่อนตัวเลข แต่ไม่เรียกว่า Q-point ที่ถูกต้อง

## 8. Equations

**Transfer (Shockley):**
```
ID = IDSS (1 − VGS / VP)²      สำหรับ VP ≤ VGS ≤ 0
ID = 0                          สำหรับ VGS ≤ VP (cutoff)
VGS > 0                         → Error (นอกขอบเขต Lab)
```

**Self-Bias:**
```
VGS = −ID · RS
VDS = VDD − ID (RD + RS)
```
แก้ด้วย **Bisection บน VGS** ในช่วง [VP, 0] โดย
```
g(VGS) = IDSS (1 − VGS/VP)² + VGS/RS
g(VP) = VP/RS < 0 ,  g(0) = IDSS > 0
```
g เป็นฟังก์ชันเพิ่ม strictly (g'(VGS) > 0) → มีรากเดียว และ bracket รับประกันได้ทุกค่า RS > 0
จากราก VGSQ คำนวณ IDQ = −VGSQ/RS แล้ว VDSQ = VDD − IDQ(RD + RS)

**Region check (Saturation):**
```
VDS ≥ VGS − VP
```
ถ้าไม่ผ่าน → `WARNING: model not applicable (ohmic/cutoff)` และไม่รายงานเป็น Q-point ที่เชื่อถือได้

## 9. Architecture / Data Flow

```mermaid
flowchart LR
    U[Browser Form] --> F[Flask app.py]
    F --> V[Validate Inputs]
    V -->|Transfer mode| T[Transfer Model<br/>ID = IDSS(1 - VGS/VP)^2]
    V -->|Self-bias mode| S[Self-Bias Solver<br/>bisection on VGS in VP..0]
    T --> R[Result + Status]
    S --> G[Region Check<br/>VDS >= VGS - VP]
    G --> R
    R --> P[plotting.py<br/>PNG base64]
    R --> H[index.html<br/>result cards]
    V -->|invalid| E[Error banner]
```

**Module boundaries**

| ไฟล์ | หน้าที่ | รับ | คืน |
|---|---|---|---|
| `jfet.py` | `transfer_current(idss, vp, vgs)`, `transfer_curve(idss, vp, n)`, `solve_self_bias(...)`, `check_region(...)`, validation | ค่า JFET | ID / Q-point / สถานะ |
| `plotting.py` | `plot_transfer(...)`, `plot_self_bias(...)` | ชุดข้อมูล + จุดทำงาน | base64 PNG |
| `app.py` | Flask routes `/` (GET/POST), เลือกโหมด, ประกอบผลลัพธ์ | form | HTML |
| `templates/index.html` | หน้าเว็บ 2 แท็บ + ฟอร์ม + ผลลัพธ์ + กราฟ | context | HTML |
| `static/style.css` | หน้าตาแบบการ์ด สไตล์เดียวกับโปรเจกต์ก่อนหน้า | — | CSS |

## 10. Acceptance Criteria

| ID | Input / เงื่อนไข | Expected |
|---|---|---|
| AC-01 | IDSS=8 mA, VP=−4 V, VGS=0 V | ID = 8 mA |
| AC-02 | IDSS=8 mA, VP=−4 V, VGS=−4 V | ID ≈ 0 mA (cutoff) |
| AC-03 | IDSS=8 mA, VP=−4 V, VGS=−2 V | ID = 2 mA (8×(1−0.5)²) |
| AC-04 | VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=−4 V | IDQ=2 mA, VGSQ=−2 V, VDSQ=9 V, Saturation |
| AC-05 | เปลี่ยน VDD=6 V จาก AC-04 | VDSQ=0 V < VGS−VP=2 V → Warning (แสดงตัวเลขแต่ไม่เรียกว่า Q-point ที่เชื่อถือได้) |
| AC-06 | VP ≥ 0 หรือ IDSS ≤ 0 หรือ R ≤ 0 | Error message ไม่คำนวณต่อ |
| AC-07 | VGS > 0 V | Error (นอกขอบเขตแบบจำลอง) |
| AC-08 | RS = 2 kΩ (กรณีที่ ID-bisection เดิมล้มเหลว) | ยังหา Q-point ได้ (ID≈1.22 mA) — พิสูจน์ว่า VGS-bisection ใช้ได้ |

## 11. Design Decisions (ของนักศึกษา)

- เลือก **Bisection บน VGS** เพราะ bracket รับประกันได้ทุกค่า RS และมีรากเดียว (g เพิ่ม strictly) — ตรวจพบว่า bisection บน ID ใช้ไม่ได้เมื่อ RS ≥ 2|VP|/IDSS
- ตรวจ **V_DS ≥ V_GS − V_P** ก่อนรายงาน Q-point เพื่อไม่ให้เข้าใจผิด
- ใช้หน่วย **mA/kΩ/V** ล็อกทั้งระบบ และแสดงหน่วยทุกช่อง
- แยกโหมด Transfer กับ Self-Bias เป็นคนละแท็บ เพื่อให้ Input/Output ของแต่ละโหมดตรงกับโจทย์
- เลือกเว็บ Flask ตามรูปแบบโปรเจกต์ก่อนหน้า แต่เขียนโค้ดใหม่ทั้งหมด

## 12. What's left to the builder

- ชื่อ field ในฟอร์มและรูปแบบข้อความ (ตกลงตอน implement)
- จำนวนจุดกราฟ (เริ่มที่ 101 จุด)
- สี/ฟอนต์ของ CSS (อิงสไตล์โปรเจกต์ก่อนหน้า)

---

**Design reviewed and approved by me** — อนุมัติเพราะแยกโหมด Transfer กับ Self-Bias ชัดเจน ตรวจ Region ก่อนรายงาน Q-point และใช้ VGS-bisection ที่รับประกันรากได้ทุกค่า RS
