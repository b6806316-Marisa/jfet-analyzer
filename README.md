# JFET Analyzer

เว็บแอป Python (Flask) สำหรับศึกษา **N-channel JFET** ตามสมการ Shockley และวงจร **DC Self-Bias**
สร้างเป็นงาน Lab 05 วิชา ENG29 2121 — Computer Programming for Electrical Engineers

## ความสามารถ

- **โหมด Transfer Curve** — รับ `IDSS`, `VP`, `VGS` แล้วคำนวณ `ID` พร้อมวาดกราฟ ID–VGS และจุดทำงาน
- **โหมด Self-Bias Q-point** — รับ `VDD`, `RD`, `RS`, `IDSS`, `VP` แล้วหา `IDQ`, `VGSQ`, `VDSQ`
  - วาดเส้น bias `VGS = −ID·RS` ทับบนเส้นโค้ง ให้เห็นจุดตัดเป็น Q-point
  - ตรวจ Operating Region ด้วยเงื่อนไข `VDS ≥ VGS − VP`
  - แจ้ง **Warning** เมื่อแบบจำลองใช้ไม่ได้ (ไม่รายงานเป็น Q-point ที่เชื่อถือได้)
- **Input Validation** — ปฏิเสธ `IDSS ≤ 0`, `VP ≥ 0`, `VDD ≤ 0`, `RD ≤ 0`, `RS ≤ 0`, `VGS > 0`
  และค่าที่ไม่ใช่ตัวเลข

## หน่วย

ทั้งระบบใช้ **mA, kΩ, V** (ID[mA] × R[kΩ] = V) ไม่มีการผสมหน่วย

## การติดตั้ง

```bash
python -m pip install -r requirements.txt
```

## วิธีรัน

```bash
python app.py
```

แล้วเปิด <http://127.0.0.1:5000>

## ตัวอย่างการใช้งาน

### Transfer Curve

1. เลือกแท็บ **Transfer Curve**
2. ใส่ `IDSS = 8`, `VP = -4`, `VGS = -2`
3. กด **Calculate**

ผลลัพธ์: `ID = 2.00 mA`, Status = Shockley model (valid) และกราฟจุดทำงานบนเส้นโค้ง

### Self-Bias Q-point

1. เลือกแท็บ **Self-Bias Q-point**
2. ใส่ `VDD = 15`, `RD = 2`, `RS = 1`, `IDSS = 8`, `VP = -4`
3. กด **Calculate**

ผลลัพธ์: `IDQ = 2.00 mA`, `VGSQ = -2.00 V`, `VDSQ = 9.00 V`, Region = Saturation (valid)

ลองเปลี่ยน `VDD = 6` → `VDSQ = 0 V` ซึ่งไม่ผ่านเงื่อนไข Saturation โปรแกรมจะแสดง Warning

## กราฟตัวอย่าง (ไฟล์ PNG นอกเว็บ)

```bash
python make_plots.py
```

จะสร้างไฟล์ใน `outputs/`:

- `transfer_curve.png` — IDSS=8 mA, VP=−4 V, VGS=−2 V
- `self_bias_qpoint.png` — VDD=15 V, RD=2 kΩ, RS=1 kΩ (Saturation)
- `self_bias_warning.png` — VDD=6 V (Warning)

## โครงสร้างโปรเจกต์

```
jfet-analyzer/
├── app.py                  # Flask routes
├── jfet.py                 # สมการ Shockley + Self-Bias solver + validation
├── plotting.py             # สร้างกราฟเป็น base64 PNG
├── templates/index.html    # หน้าเว็บ 2 แท็บ
├── static/style.css        # หน้าตา
├── requirements.txt
├── docs/
│   ├── ideas.md            # Before AI + AI Review
│   ├── design.md           # Requirements + Architecture
│   └── validation.md       # ผลตรวจ 7 cases
└── tests/                  # pytest 33 tests
```

## การทดสอบ

```bash
python -m pip install pytest   # dev dependency (ไม่อยู่ใน requirements.txt)
python -m pytest -v
```

## ขอบเขตแบบจำลอง

- เฉพาะ N-channel JFET, ใช้ Shockley model (DC ideal)
- สมการ Shockley ใช้ได้เมื่อ `VP ≤ VGS ≤ 0` และ `VDS ≥ VGS − VP`
- ไม่ครอบคลุม MOSFET, JFET หลายตัว, วงจร AC และ SPICE
- ค่าที่ได้เป็นแบบจำลองการสอน ไม่ใช่ผลวัดอุปกรณ์จริง

## เอกสาร

- `docs/design.md` — requirements, acceptance criteria, data flow
- `docs/validation.md` — ผลตรวจ J1–J6, AC-08 พร้อมการคำนวณอ้างอิง
