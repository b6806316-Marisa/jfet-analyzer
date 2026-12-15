# Validation — JFET Analyzer

> ตรวจผลจากโปรแกรมจริงเทียบกับสมการอ้างอิง (Step 7)
> หน่วย: กระแส mA · ความต้านทาน kΩ · แรงดัน V
> รันด้วย `python -m pytest -v` (32 passed) และตรวจผลผ่านหน้าเว็บ/ฟังก์ชัน `jfet.py`

## ตารางผลการทดสอบ

| Case | Input / เงื่อนไข | Expected | Observed (จากโปรแกรม) | PASS/FAIL |
|---|---|---|---|---|
| J1 | IDSS=8 mA, VP=−4 V, VGS=0 V | ID = IDSS = 8 mA | ID = 8.0 mA, status = ok | **PASS** |
| J2 | IDSS=8 mA, VP=−4 V, VGS=−4 V | ที่ Cutoff ID ≈ 0 | ID = 0.0 mA, status = cutoff | **PASS** |
| J3 | IDSS=8 mA, VP=−4 V, VGS=−2 V | ID = 2 mA (คำนวณมือด้านล่าง) | ID = 2.0 mA, status = ok | **PASS** |
| J4 | VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=−4 V | IDQ=2 mA, VGSQ=−2 V, VDSQ=9 V, Saturation | IDQ=2.0 mA, VGSQ=−2.0 V, VDSQ=9.0 V, saturated=True, ไม่มี warning | **PASS** |
| J5 | เปลี่ยนเฉพาะ VDD=6 V จาก J4 | VDSQ=0 V < VGS−VP=2 V → Warning | IDQ=2.0 mA, VGSQ=−2.0 V, VDSQ=0.0 V, saturated=False, warning = “Model not applicable: VDS < VGS - VP” | **PASS** |
| J6 | VP=+4 V (และ VGS=+1 V) | ต้อง Error ไม่คำนวณต่อ | `InputError: VP ต้องติดลบ (N-channel JFET)` / `VGS > 0 อยู่นอกขอบเขต` | **PASS** |
| AC-08 | VDD=15 V, RD=2 kΩ, RS=2 kΩ, IDSS=8 mA, VP=−4 V | หา Q-point ได้ (กรณีที่ bisection บน ID เดิมล้มเหลว) | IDQ=1.2192 mA, VGSQ=−2.4384 V, VDSQ=10.1231 V, saturated=True | **PASS** |

## การคำนวณอ้างอิง

### กรณี Transfer (J3): IDSS=8 mA, VP=−4 V, VGS=−2 V

```
ID = IDSS (1 − VGS/VP)²
   = 8 (1 − (−2)/(−4))²
   = 8 (1 − 0.5)²
   = 8 × 0.25
   = 2 mA
```

โปรแกรมให้ ID = 2.0 mA → ตรงกับที่คำนวณมือ

### กรณี Self-Bias (J4): VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=−4 V

Self-bias: `VGS = −ID·RS = −ID(1)`

แทนใน Shockley:
```
ID = 8 (1 − VGS/(−4))²
   = 8 (1 − ID/4)²          [เพราะ VGS = −ID]
   = 8 − 4ID + 0.5ID²
0.5ID² − 5ID + 8 = 0
ID² − 10ID + 16 = 0
ID = (10 ± √(100 − 64)) / 2 = (10 ± 6) / 2
ID = 2 mA  หรือ  ID = 8 mA
```

**การเลือกรากทางฟิสิกส์:** ต้องอยู่ในช่วง VP ≤ VGS ≤ 0
- ID = 2 mA → VGS = −2 V อยู่ในช่วง [−4, 0] ✅
- ID = 8 mA → VGS = −8 V < VP = −4 V ❌ (เลย cutoff ไปแล้ว)

∴ IDQ = **2 mA**, VGSQ = **−2 V**

```
VDS = VDD − ID(RD + RS) = 15 − 2(2 + 1) = 9 V
Saturation: VDS ≥ VGS − VP → 9 ≥ (−2 − (−4)) = 2  ✅
```

โปรแกรมให้ IDQ=2.0 mA, VGSQ=−2.0 V, VDSQ=9.0 V, saturated=True → ตรงกับที่คำนวณมือ

### กรณี J5 (VDD=6 V): ทำไมต้อง Warning

```
VDS = 6 − 2(2 + 1) = 0 V
VGS − VP = −2 − (−4) = 2 V
0 V < 2 V  →  ไม่ผ่านเงื่อนไข Saturation
```

โปรแกรมจึงแสดง warning “Model not applicable” และไม่รายงานเป็น Q-point ที่เชื่อถือได้ (แต่ยังแสดงตัวเลขให้ตรวจ)

## หมายเหตุ

- ทุกกรณีรันผ่านโปรแกรมจริง ไม่ได้ใช้ค่าที่คาดเดา
- Transfer ตรวจที่ VGS=0, VGS=VP และ VGS=−2 V ครอบคลุม valid และ cutoff
- Self-Bias ตรวจทั้งกรณี Saturation ปกติ (J4) และกรณีแบบจำลองใช้ไม่ได้ (J5)
