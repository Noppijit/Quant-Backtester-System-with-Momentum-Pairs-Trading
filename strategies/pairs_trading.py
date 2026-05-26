# strategies/pairs_trading.py
import pandas as pd
import numpy as np

class PairsTradingStrategy:
    def __init__(self, z_entry: float = 2.0, z_exit: float = 0.5, window: int = 20):
        """
        กลยุทธ์ Pairs Trading (Mean Reversion)
        :param z_entry: ระดับ Z-Score สำหรับเปิดออเดอร์ (เช่น 2.0 หรือ -2.0)
        :param z_exit: ระดับ Z-Score สำหรับปิดออเดอร์ (เข้าใกล้ค่าเฉลี่ย)
        :param window: จำนวนวันสำหรับคำนวณเส้นค่าเฉลี่ยและความผันผวนของ Spread
        """
        self.z_entry = z_entry
        self.z_exit = z_exit
        self.window = window

    def generate_signals(self, df_y: pd.DataFrame, df_x: pd.DataFrame) -> pd.DataFrame:
        """
        สร้างสัญญาณซื้อขายจาก Spread ของ 2 สินทรัพย์
        """
        # 1. ใช้ Linear Algebra หา Hedge Ratio (Beta)
        Y = df_y['Adj Close'].values
        # เติมคอลัมน์ 1s เข้าไปใน X เพื่อคำนวณหาจุดตัดแกน (Intercept)
        X = np.vstack([df_x['Adj Close'].values, np.ones(len(df_x))]).T
        
        # คำนวณ (X^T X)^-1 X^T Y ด้วย numpy.linalg.lstsq
        beta, intercept = np.linalg.lstsq(X, Y, rcond=None)[0]
        
        # 2. สร้างสินทรัพย์สังเคราะห์ (Spread)
        data = pd.DataFrame(index=df_y.index)
        data['Price_Y'] = df_y['Adj Close']
        data['Price_X'] = df_x['Adj Close']
        data['Spread'] = data['Price_Y'] - (beta * data['Price_X'])
        
        # ให้ Spread เป็นเสมือนราคาสินทรัพย์ที่เราจะเทรด
        data['Adj Close'] = data['Spread']
        
        # 3. คำนวณ Z-Score
        data['Spread_Mean'] = data['Spread'].rolling(window=self.window).mean()
        data['Spread_Std'] = data['Spread'].rolling(window=self.window).std()
        data['Z_Score'] = (data['Spread'] - data['Spread_Mean']) / data['Spread_Std']
        
        # 4. สร้าง Signal
        # Z-Score ทะลุ -z_entry (Spread ต่ำผิดปกติ) -> Buy Spread (Buy Y, Sell X)
        # Z-Score ทะลุ +z_entry (Spread สูงผิดปกติ) -> Sell Spread (Sell Y, Buy X)
        data['Signal'] = 0.0
        data['Signal'] = np.where(data['Z_Score'] < -self.z_entry, 1.0, data['Signal'])
        data['Signal'] = np.where(data['Z_Score'] > self.z_entry, -1.0, data['Signal'])
        
        # 5. การถือสถานะ (Holding) และจุดออก (Exit)
        # ถ้า Z-Score กลับมาในกรอบ z_exit ให้ออกจากการเทรด (Signal = 0)
        # ใช้เทคนิค Forward Fill ของ Pandas เพื่อจำลองการถือสถานะ
        data['Signal'] = data['Signal'].replace(0.0, np.nan)
        data['Signal'] = data['Signal'].ffill().fillna(0.0)
        
        # ล้าง Signal เป็น 0 เมื่อถึงจุด Exit
        data['Signal'] = np.where(abs(data['Z_Score']) < self.z_exit, 0.0, data['Signal'])
        
        # 6. สร้าง Position
        data['Position'] = data['Signal'].diff().fillna(0.0)
        
        return data