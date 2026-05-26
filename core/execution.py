# core/execution.py
import ccxt
import time

class CCXTExecutionHandler:
    def __init__(self, exchange_id: str = 'binance', api_key: str = '', api_secret: str = '', testnet: bool = True):
        """
        ระบบส่งคำสั่งซื้อขายจริงเชื่อมต่อผ่าน API เว็บเทรด
        """
        print(f"กำลังเชื่อมต่อกับ {exchange_id.upper()}...")
        
        # ดึง Class ของเว็บเทรดจาก ccxt แบบไดนามิก
        exchange_class = getattr(ccxt, exchange_id)
        self.exchange = exchange_class({
            'apiKey': api_key,
            'secret': api_secret,
            'enableRateLimit': True, # ป้องกันการโดนแบนจากการยิง API ถี่เกินไป
        })
        
        # เปิดโหมด Testnet (กระดานจำลอง)
        if testnet:
            self.exchange.set_sandbox_mode(True)
            print("🟢 เปิดใช้งานโหมด Testnet (Paper Trading)")
            
        # โหลดข้อมูลคู่เหรียญทั้งหมด
        self.exchange.load_markets()
        print("เชื่อมต่อ API และโหลดข้อมูลตลาดสำเร็จ!\n")

    def check_balance(self, symbol: str) -> float:
        """ตรวจสอบยอดคงเหลือของเหรียญที่ถืออยู่"""
        try:
            # สมมติ symbol คือ 'BTC/USDT' เราจะเช็คยอด 'BTC'
            base_currency = symbol.split('/')[0] 
            balance = self.exchange.fetch_balance()
            
            # คืนค่ายอดรวม (ทั้งที่ว่างอยู่และที่อยู่ในออเดอร์)
            return balance['total'].get(base_currency, 0.0)
        except Exception as e:
            print(f"❌ ดึงยอดเงินล้มเหลว: {e}")
            return 0.0

    def execute_trade(self, symbol: str, signal: float, amount: float):
        """ส่งคำสั่งซื้อขาย (Market Order)"""
        current_pos = self.check_balance(symbol)
        
        try:
            # สัญญาณซื้อ (Buy) และยังไม่มีของ
            if signal == 1.0 and current_pos < amount * 0.9: # เผื่อเศษทศนิยม
                print(f"[{time.strftime('%X')}] 📈 สัญญาณ BUY: กำลังส่งคำสั่งซื้อ {amount} {symbol}")
                order = self.exchange.create_market_buy_order(symbol, amount)
                print(f"✅ ซื้อสำเร็จที่ราคา: {order.get('average', order.get('price'))}")
                
            # สัญญาณขาย (Sell) และมีของถืออยู่
            elif signal == -1.0 and current_pos > 0:
                print(f"[{time.strftime('%X')}] 📉 สัญญาณ SELL: กำลังส่งคำสั่งขาย {current_pos} {symbol}")
                # ขายทิ้งทั้งหมดที่ถืออยู่
                order = self.exchange.create_market_sell_order(symbol, current_pos) 
                print(f"✅ ขายสำเร็จที่ราคา: {order.get('average', order.get('price'))}")
                
            elif signal == 0.0:
                pass # ไม่มีสัญญาณ หรือถือของครบแล้ว
                
        except ccxt.InsufficientFunds as e:
            print("❌ ยอดเงินไม่พอทำรายการ (Insufficient Funds)")
        except ccxt.NetworkError as e:
            print("❌ ปัญหาเครือข่าย (Network Error) จะลองใหม่ในรอบหน้า")
        except Exception as e:
            print(f"❌ เกิดข้อผิดพลาดในการเทรด: {e}")