# strategies/momentum.py
import pandas as pd
import numpy as np

class MovingAverageCrossover:
    def __init__(self, short_window: int = 50, long_window: int = 200):
        """
        กลยุทธ์ Momentum ด้วยเส้นค่าเฉลี่ยเคลื่อนที่
        :param short_window: ช่วงเวลาสำหรับเส้นค่าเฉลี่ยระยะสั้น
        :param long_window: ช่วงเวลาสำหรับเส้นค่าเฉลี่ยระยะยาว
        """
        self.short_window = short_window
        self.long_window = long_window

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        สร้างสัญญาณซื้อขาย (Buy/Sell Signals)
        :param df: DataFrame ที่มีคอลัมน์ 'Adj Close' หรือ 'Close'
        :return: DataFrame ที่เพิ่มคอลัมน์ Signal และ Position
        """
        data = df.copy()
        
        # คำนวณ Simple Moving Average
        data['SMA_Short'] = data['Adj Close'].rolling(window=self.short_window, min_periods=1).mean()
        data['SMA_Long'] = data['Adj Close'].rolling(window=self.long_window, min_periods=1).mean()

        # สร้าง Signal (1 = สัญญาณขาขึ้น, 0 = สัญญาณขาลง/ไม่มีสัญญาณ)
        # สัญญาณจะเกิดขึ้นเมื่อเส้นสั้นอยู่เหนือเส้นยาว
        data['Signal'] = 0.0
        data['Signal'] = np.where(data['SMA_Short'] > data['SMA_Long'], 1.0, 0.0)

        # สร้าง Position (สัญญาณการซื้อขายที่เปลี่ยนไป)
        # Position = 1 คือสัญญาณเข้าซื้อ (Buy Entry)
        # Position = -1 คือสัญญาณขายออก (Sell Exit)
        data['Position'] = data['Signal'].diff()

        return data