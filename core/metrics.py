# core/metrics.py
import numpy as np
import pandas as pd

class PerformanceMetrics:
    def __init__(self, risk_free_rate: float = 0.0):
        """
        ระบบคำนวณตัวชี้วัดประสิทธิภาพของกลยุทธ์
        :param risk_free_rate: อัตราผลตอบแทนที่ไม่มีความเสี่ยง (เช่น 0.02 สำหรับ 2%)
        """
        self.risk_free_rate = risk_free_rate
        self.trading_days = 252 # จำนวนวันทำการใน 1 ปี

    def calculate_sharpe_ratio(self, daily_returns: pd.Series) -> float:
        """คำนวณ Annualized Sharpe Ratio จาก Daily Returns"""
        if daily_returns.std() == 0:
            return 0.0
        
        # ปรับค่า Risk Free Rate เป็นรายวัน
        daily_rf = self.risk_free_rate / self.trading_days
        excess_returns = daily_returns - daily_rf
        
        annualized_sharpe = np.sqrt(self.trading_days) * (excess_returns.mean() / excess_returns.std())
        return round(annualized_sharpe, 4)

    def calculate_max_drawdown(self, cumulative_returns: pd.Series) -> float:
        """คำนวณ Maximum Drawdown จาก Equity Curve (Cumulative Returns)"""
        # หาจุดสูงสุด (Peak) นับตั้งแต่เริ่มต้น
        rolling_max = cumulative_returns.cummax()
        
        # คำนวณการร่วงลงจากจุดสูงสุด
        drawdown = (cumulative_returns - rolling_max) / rolling_max
        max_dd = drawdown.min()
        return round(max_dd, 4)

    def calculate_expected_value(self, trades_pnl: pd.Series) -> float:
        """
        คำนวณ Expected Value ต่อการเทรด 1 ครั้ง 
        :param trades_pnl: Series ของกำไร/ขาดทุนสุทธิแต่ละไม้ (Closed Trades)
        """
        if trades_pnl.empty:
            return 0.0

        wins = trades_pnl[trades_pnl > 0]
        losses = trades_pnl[trades_pnl <= 0]

        win_rate = len(wins) / len(trades_pnl)
        loss_rate = 1.0 - win_rate

        avg_win = wins.mean() if not wins.empty else 0.0
        avg_loss = abs(losses.mean()) if not losses.empty else 0.0

        ev = (win_rate * avg_win) - (loss_rate * avg_loss)
        return round(ev, 4)

    def calculate_win_rate(self, trades_pnl: pd.Series) -> float:
        """คำนวณ Win Rate (%)"""
        if trades_pnl.empty:
            return 0.0
        win_rate = (trades_pnl > 0).mean()
        return round(win_rate * 100, 2)

    def calculate_profit_factor(self, trades_pnl: pd.Series) -> float:
        """คำนวณ Profit Factor (ผลรวมกำไร / ผลรวมขาดทุน)"""
        gross_profit = trades_pnl[trades_pnl > 0].sum()
        gross_loss = abs(trades_pnl[trades_pnl < 0].sum())
        
        if gross_loss == 0:
            return float('inf') if gross_profit > 0 else 0.0
            
        return round(gross_profit / gross_loss, 4)

    def generate_report(self, daily_returns: pd.Series, trades_pnl: pd.Series) -> dict:
        """สร้างรายงานสรุปผล Metrics ทั้งหมด"""
        cumulative_returns = (1 + daily_returns).cumprod()
        
        return {
            "Total Return (%)": round((cumulative_returns.iloc[-1] - 1) * 100, 2),
            "Sharpe Ratio": self.calculate_sharpe_ratio(daily_returns),
            "Max Drawdown (%)": self.calculate_max_drawdown(cumulative_returns) * 100,
            "Win Rate (%)": self.calculate_win_rate(trades_pnl),
            "Profit Factor": self.calculate_profit_factor(trades_pnl),
            "Expected Value": self.calculate_expected_value(trades_pnl),
            "Total Trades": len(trades_pnl)
        }
    
    def calculate_kelly_fraction(self, trades_pnl: pd.Series) -> float:
        """คำนวณ Kelly Criterion (%) ที่เหมาะสมสำหรับกลยุทธ์นี้"""
        if trades_pnl.empty:
            return 0.0
            
        win_rate = self.calculate_win_rate(trades_pnl) / 100
        profit_factor = self.calculate_profit_factor(trades_pnl)
        
        if profit_factor == 0 or profit_factor == float('inf'):
            return 0.0
            
        # สูตร Kelly: p - ( (1-p) / b )
        kelly_pct = win_rate - ((1 - win_rate) / profit_factor)
        
        # ป้องกันไม่ให้ระบบแนะนำให้ใช้เงินเกิน 100% หรือติดลบ (Half-Kelly นิยมใช้เพื่อลดความเสี่ยง)
        safe_kelly = max(0.0, min(kelly_pct, 1.0)) * 0.5 
        return round(safe_kelly * 100, 2)