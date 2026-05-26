# 📈 Quantitative Trading Strategy Backtester & Live Execution

โปรเจกต์พัฒนาระบบทดสอบกลยุทธ์การเทรดเชิงปริมาณ (Algorithmic/Quantitative Trading) ที่รองรับการทำ Backtest และสามารถต่อยอดส่งคำสั่งซื้อขายจริง (Live Trading) ผ่าน API ได้

## ✨ Features (จุดเด่นของระบบ)
* **Modular Architecture:** โครงสร้างโค้ดแยกส่วน (Data, Strategy, Engine, Execution) ทำให้ง่ายต่อการเพิ่มกลยุทธ์ใหม่ๆ
* **Multiple Trading Strategies:**
    * **Trend Following:** กลยุทธ์ Momentum ด้วยเส้นค่าเฉลี่ย (SMA Crossover)
    * **Mean Reversion:** กลยุทธ์ Pairs Trading โดยใช้ทฤษฎี Cointegration และ Linear Algebra
* **Advanced Performance Metrics:** คำนวณ Sharpe Ratio, Maximum Drawdown, Win Rate, Profit Factor และ Expected Value (EV)
* **Risk Management & Optimization:** รองรับ Walk-Forward Analysis (WFA) และการคำนวณ Position Sizing ด้วย Kelly Criterion
* **Live Trading Ready:** รองรับการเชื่อมต่อกับ Cryptocurrency Exchange ผ่านไลบรารี `ccxt`

## 📂 โครงสร้างโฟลเดอร์ (Project Structure)
* `core/` - ระบบประมวลผลหลัก (Engine, Metrics, Optimizer, Execution)
* `strategies/` - โค้ดสำหรับกลยุทธ์การเทรดต่างๆ
* `main.py` - ไฟล์หลักสำหรับรัน Backtest และแสดงผลกราฟ
* `live_bot.py` - สคริปต์สำหรับรันบอทเทรดจริง (Event-Driven)

## 🚀 การติดตั้งและใช้งานเบื้องต้น
1. Clone โปรเจกต์ลงมาที่เครื่อง
2. ติดตั้งไลบรารีที่จำเป็น:
   `pip install -r requirements.txt`
3. รันระบบ Backtest:
   `python main.py`