# main.py
import matplotlib.pyplot as plt
import pandas as pd

# นำเข้าคลาสต่างๆ ที่เราเขียนไว้
from core.data_handler import DataHandler
from core.engine import BacktestEngine
from core.metrics import PerformanceMetrics
from strategies.momentum import MovingAverageCrossover
from strategies.pairs_trading import PairsTradingStrategy
from core.optimizer import StrategyOptimizer

def main():
    print("=== เริ่มต้นระบบ Quantitative Backtester ===\n")
    
    # 1. โหลดข้อมูล (Data Ingestion)
    handler = DataHandler()
    start_date = "2020-01-01"
    end_date = "2023-12-31"
    
    df_aapl = handler.fetch_yahoo_data("AAPL", start_date, end_date)
    df_pep = handler.fetch_yahoo_data("PEP", start_date, end_date)
    df_ko = handler.fetch_yahoo_data("KO", start_date, end_date)

    # เตรียม Engine และ Metrics
    engine = BacktestEngine(initial_capital=100000.0, commission=0.0015)
    metrics = PerformanceMetrics(risk_free_rate=0.02) # สมมติ Risk-free rate ที่ 2%
    optimizer = StrategyOptimizer(engine, metrics)
    param_grid = {
        'short_window': [10, 20, 30],
        'long_window': [50, 100, 200]
    }
    
    # รัน WFA ด้วยข้อมูล AAPL
    df_wfa_results = optimizer.walk_forward_optimization(
        df=df_aapl,
        strategy_class=MovingAverageCrossover,
        param_grid=param_grid,
        train_size_days=252, # In-Sample 1 ปี
        test_size_days=63    # Out-of-Sample 3 เดือน
    )

    print("\n--- รันกลยุทธ์ที่ 1: Momentum (AAPL) ---")
    mom_strategy = MovingAverageCrossover(short_window=50, long_window=200)
    mom_signals = mom_strategy.generate_signals(df_aapl)
    mom_results, mom_trades = engine.run_backtest(mom_signals, trade_mode='percentage')
    mom_report = metrics.generate_report(mom_results['Daily_Return'], mom_trades)
    
    print("\n--- รันกลยุทธ์ที่ 2: Pairs Trading (PEP vs KO) ---")
    # สมมติฐาน: ให้ PEP เป็นสินทรัพย์หลัก (Y) และ KO เป็นสินทรัพย์อ้างอิง (X)
    pair_strategy = PairsTradingStrategy(z_entry=2.0, z_exit=0.5, window=20)
    pair_signals = pair_strategy.generate_signals(df_y=df_pep, df_x=df_ko)
    pair_results, pair_trades = engine.run_backtest(pair_signals, trade_mode='absolute', point_value=1.0)
    pair_report = metrics.generate_report(pair_results['Daily_Return'], pair_trades)

    # แสดงผลสรุป (Report)
    print("\n[สรุปผลประเมิน Momentum - AAPL]")
    for k, v in mom_report.items():
        print(f"{k}: {v}")
        
    print("\n[สรุปผลประเมิน Pairs Trading - PEP vs KO]")
    for k, v in pair_report.items():
        print(f"{k}: {v}")

    # --- การแสดงผลกราฟ (Visualization) ---
    plt.style.use('seaborn-v0_8-darkgrid')
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))

    # กราฟที่ 1: Momentum Equity Curve
    # สร้างเส้น Buy & Hold สำหรับเปรียบเทียบ
    buy_hold_aapl = 100000 * (1 + df_aapl['Adj Close'].pct_change().fillna(0)).cumprod()
    
    ax1.plot(mom_results.index, mom_results['Portfolio_Value'], label='Momentum Strategy', color='blue', linewidth=1.5)
    ax1.plot(mom_results.index, buy_hold_aapl, label='Buy & Hold (AAPL)', color='grey', alpha=0.6, linestyle='--')
    ax1.set_title('Momentum Strategy (SMA 50/200) on AAPL')
    ax1.set_ylabel('Portfolio Value ($)')
    ax1.legend()

    # กราฟที่ 2: Pairs Trading Equity Curve
    ax2.plot(pair_results.index, pair_results['Portfolio_Value'], label='Pairs Trading (PEP/KO)', color='purple', linewidth=1.5)
    ax2.set_title('Mean Reversion (Pairs Trading) on PEP & KO')
    ax2.set_ylabel('Portfolio Value ($)')
    ax2.legend()

    plt.tight_layout()
    print("\nกำลังเปิดกราฟแสดงผล...")
    plt.show()

if __name__ == "__main__":
    main()