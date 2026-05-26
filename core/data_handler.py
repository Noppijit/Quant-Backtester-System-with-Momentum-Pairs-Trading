# core/data_handler.py
import yfinance as yf
import pandas as pd

class DataHandler:
    def __init__(self):
        """คลาสสำหรับจัดการข้อมูลราคาหลักทรัพย์"""
        self.data = {}

    def fetch_yahoo_data(self, ticker: str, start_date: str, end_date: str) -> pd.DataFrame:
        """
        ดึงข้อมูลราคาจาก Yahoo Finance
        """
        print(f"กำลังดึงข้อมูล {ticker} ตั้งแต่ {start_date} ถึง {end_date}...")
        df = yf.download(ticker, start=start_date, end=end_date)
        
        if df.empty:
            raise ValueError(f"ไม่พบข้อมูลสำหรับ {ticker} ในช่วงเวลาที่กำหนด")
            
        # เลือกเฉพาะคอลัมน์ที่จำเป็นและจัดการ Missing Values
        df = df[['Open', 'High', 'Low', 'Close', 'Adj Close', 'Volume']].dropna()
        self.data[ticker] = df
        return df

    def get_data(self, ticker: str) -> pd.DataFrame:
        """คืนค่า DataFrame ของ ticker ที่โหลดมาแล้ว"""
        return self.data.get(ticker, pd.DataFrame())