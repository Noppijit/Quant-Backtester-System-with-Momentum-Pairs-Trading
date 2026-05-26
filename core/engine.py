# core/engine.py
import pandas as pd
import numpy as np

class BacktestEngine:
    def __init__(self, initial_capital: float = 100000.0, commission: float = 0.0015):
        """
        ระบบจำลองการเทรดที่รองรับทั้ง หุ้นเดี่ยว และ Pairs Trading
        :param initial_capital: เงินทุนเริ่มต้น
        :param commission: ค่าธรรมเนียมต่อการทำธุรกรรม (เช่น 0.0015 = 0.15%)
        """
        self.initial_capital = initial_capital
        self.commission = commission

    def run_backtest(self, signaled_data: pd.DataFrame, trade_mode: str = 'percentage', point_value: float = 1.0) -> tuple[pd.DataFrame, pd.Series]:
        """
        รันการจำลองบอร์ดการเทรด
        :param trade_mode: 'percentage' สำหรับสินทรัพย์ปกติ, 'absolute' สำหรับ Spread
        :param point_value: ตัวคูณกำไร/ขาดทุนต่อ 1 จุด (ใช้กับโหมด absolute)
        """
        df = signaled_data.copy()
        
        # 1. จัดการ Signal (สถานะการถือครอง) และการเปลี่ยนสถานะ
        # เลื่อน Signal 1 วัน เพื่อป้องกัน Look-ahead bias (ซื้อท้ายตลาดวันนี้ ได้ผลตอบแทนวันพรุ่งนี้)
        df['Held_Position'] = df['Signal'].shift(1).fillna(0)
        df['Is_Trade_Day'] = df['Signal'] != df['Held_Position'] # วันที่มีการเปลี่ยนสถานะ

        # 2. คำนวณผลตอบแทนรายวัน (Daily Return)
        if trade_mode == 'percentage':
            # โหมดปกติ: คิดผลตอบแทนเป็น %
            df['Market_Return'] = df['Adj Close'].pct_change()
            df['Strategy_Return'] = df['Held_Position'] * df['Market_Return']
            
            # หักค่าคอมมิชชั่น
            df['Trade_Cost'] = np.where(df['Is_Trade_Day'], self.commission, 0.0)
            df['Strategy_Return_Net'] = df['Strategy_Return'] - df['Trade_Cost']
            
            # คำนวณ Equity Curve
            df['Cumulative_Return'] = (1 + df['Strategy_Return_Net'].fillna(0)).cumprod()
            df['Portfolio_Value'] = self.initial_capital * df['Cumulative_Return']
            
        elif trade_mode == 'absolute':
            # โหมดส่วนต่าง: คิดกำไร/ขาดทุนจากราคาดิบ (Spread)
            df['Price_Diff'] = df['Adj Close'].diff()
            df['Daily_PnL'] = df['Held_Position'] * df['Price_Diff'] * point_value
            
            # ค่าคอมมิชชั่น (หักจากมูลค่าพอร์ตสมมติเต็มจำนวน)
            notional_value = self.initial_capital 
            df['Trade_Cost_Cash'] = np.where(df['Is_Trade_Day'], notional_value * self.commission, 0.0)
            
            df['Daily_PnL_Net'] = df['Daily_PnL'] - df['Trade_Cost_Cash']
            
            # คำนวณ Equity Curve เป็นตัวเงิน
            df['Portfolio_Value'] = self.initial_capital + df['Daily_PnL_Net'].fillna(0).cumsum()
            df['Cumulative_Return'] = df['Portfolio_Value'] / self.initial_capital
            
        else:
            raise ValueError("trade_mode ต้องเป็น 'percentage' หรือ 'absolute'")

        df['Daily_Return'] = df['Portfolio_Value'].pct_change().fillna(0)

        # 3. สกัดประวัติการเทรดรายไม้เพื่อประเมินผล
        trades_pnl = self._extract_trades(df, trade_mode, point_value)

        return df, trades_pnl

    # โค้ดส่วนนี้คือการจำลองการเพิ่ม Stop Loss เข้าไปในฟังก์ชัน _extract_trades ของ core/engine.py
    def _extract_trades(self, df: pd.DataFrame, trade_mode: str, point_value: float, stop_loss_pct: float = 0.05) -> pd.Series:
        trades = []
        entry_price = 0.0
        current_position = 0.0 
        
        for idx, row in df.iterrows():
            signal = row['Signal']
            price = row['Adj Close']
            
            # [เพิ่มใหม่] ตรวจสอบ Stop Loss ก่อนเช็ค Signal ปกติ
            if current_position == 1 and entry_price > 0:
                # ถ้าราคาตกลงมาต่ำกว่าจุด Stop Loss (เช่น 5% จากจุดเข้า)
                if price <= entry_price * (1 - stop_loss_pct):
                    signal = 0.0  # บังคับขาย (Force Exit)
                    df.at[idx, 'Signal'] = 0.0 # อัปเดตกลับไปที่ DataFrame
            
            # (ลอจิกการเปิด/ปิดไม้เดิมจากขั้นตอนก่อนหน้า...)
            if signal != current_position:
                if current_position != 0:
                    exit_price = price
                    if trade_mode == 'percentage':
                        raw_pnl = ((exit_price - entry_price) / entry_price) * current_position
                        net_pnl = raw_pnl - (self.commission * 2)
                        trades.append(net_pnl)
                
                if signal != 0:
                    entry_price = price
                    
                current_position = signal
                
        return pd.Series(trades, dtype=float)