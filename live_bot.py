# live_bot.py
import time
import pandas as pd
from core.execution import CCXTExecutionHandler
from strategies.momentum import MovingAverageCrossover

def run_crypto_bot():
    print("=== 🚀 สตาร์ท Live Crypto Trading Bot ===")
    
    # 1. ตั้งค่า API (ไปสร้าง API Key ใน Binance Testnet ได้ฟรี)
    API_KEY = "YOUR_TESTNET_API_KEY"
    API_SECRET = "YOUR_TESTNET_API_SECRET"
    SYMBOL = "BTC/USDT"
    
    # 2. เชื่อมต่อระบบ Execution
    executor = CCXTExecutionHandler(
        exchange_id='binance', 
        api_key=API_KEY, 
        api_secret=API_SECRET, 
        testnet=True # เปลี่ยนเป็น False เมื่อเทรดเงินจริง
    )
    
    # 3. โหลดกลยุทธ์ (ใช้ SMA 5 กับ 15 สำหรับ Timeframe สั้นๆ)
    strategy = MovingAverageCrossover(short_window=5, long_window=15)
    trade_size = 0.01 # ซื้อรอบละ 0.01 BTC
    
    print(f"เฝ้าระวังคู่ {SYMBOL} ด้วยกลยุทธ์ Momentum (5/15)")
    print("กด Ctrl+C เพื่อหยุดการทำงาน\n")
    
    while True:
        try:
            # ก. ดึงข้อมูลแท่งเทียน 1 นาทีล่าสุด 50 แท่ง (OHLCV)
            ohlcv = executor.exchange.fetch_ohlcv(SYMBOL, timeframe='1m', limit=50)
            
            # ข. แปลงข้อมูลเป็น Pandas DataFrame ให้กลยุทธ์อ่านเข้าใจ
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'Open', 'High', 'Low', 'Adj Close', 'Volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            
            # ค. คำนวณ Signal ล่าสุด
            signals = strategy.generate_signals(df)
            latest_signal = signals.iloc[-1]['Signal']
            current_price = df.iloc[-1]['Adj Close']
            
            print(f"[{df.iloc[-1]['timestamp']}] ราคา {SYMBOL}: {current_price} | Signal: {latest_signal}")
            
            # ง. ส่งคำสั่งซื้อขาย
            executor.execute_trade(SYMBOL, latest_signal, trade_size)
            
            # จ. รอแท่งเทียนถัดไป (สมมติว่าดึงข้อมูลทุกๆ 60 วินาที)
            time.sleep(60)
            
        except KeyboardInterrupt:
            print("\n🛑 ปิดระบบ Trading Bot อย่างปลอดภัย")
            break
        except Exception as e:
            print(f"⚠️ พบปัญหาในลูปการทำงาน: {e}")
            time.sleep(10) # พักแป๊บเดียวก่อนลองใหม่

if __name__ == "__main__":
    run_crypto_bot()