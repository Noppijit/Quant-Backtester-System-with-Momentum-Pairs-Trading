# core/optimizer.py
import itertools
import pandas as pd

class StrategyOptimizer:
    def __init__(self, engine, metrics):
        """
        ระบบค้นหาพารามิเตอร์ที่ดีที่สุด (Grid Search Optimization)
        :param engine: Instance ของ BacktestEngine
        :param metrics: Instance ของ PerformanceMetrics
        """
        self.engine = engine
        self.metrics = metrics

    def optimize_momentum(self, df: pd.DataFrame, strategy_class, param_grid: dict, target_metric: str = 'Sharpe Ratio') -> tuple[dict, pd.DataFrame]:
        """
        รัน Grid Search สำหรับกลยุทธ์ Momentum
        :param param_grid: Dictionary ของพารามิเตอร์ เช่น {'short_window': [10, 20, 50], 'long_window': [100, 200]}
        """
        # สร้างคู่อันดับของพารามิเตอร์ทั้งหมดที่เป็นไปได้
        keys = param_grid.keys()
        values = (param_grid[key] for key in keys)
        combinations = [dict(zip(keys, combination)) for combination in itertools.product(*values)]
        
        results = []
        best_param = None
        best_score = -float('inf')

        print(f"กำลัง Optimize ทั้งหมด {len(combinations)} รูปแบบ...")
        
        for params in combinations:
            # ข้ามกรณีที่เส้นสั้นยาวกว่าหรือเท่ากับเส้นยาว (ลอจิกไม่ถูกต้อง)
            if params.get('short_window', 0) >= params.get('long_window', 1):
                continue
                
            # 1. โหลดกลยุทธ์ด้วยพารามิเตอร์ชุดปัจจุบัน
            strategy = strategy_class(**params)
            signals = strategy.generate_signals(df)
            
            # 2. รัน Backtest
            df_result, trades = self.engine.run_backtest(signals, trade_mode='percentage')
            
            # 3. ประเมินผล
            report = self.metrics.generate_report(df_result['Daily_Return'], trades)
            score = report.get(target_metric, -float('inf'))
            
            # 4. บันทึกผลลัพธ์
            params_str = f"{params['short_window']}/{params['long_window']}"
            results.append({'Parameters': params_str, target_metric: score, 'Total Return (%)': report['Total Return (%)']})
            
            if score > best_score:
                best_score = score
                best_param = params

        # สรุปผลเป็น DataFrame เพื่อให้ดูง่าย
        df_results = pd.DataFrame(results).sort_values(by=target_metric, ascending=False).reset_index(drop=True)
        return best_param, df_results

    def walk_forward_optimization(self, df: pd.DataFrame, strategy_class, param_grid: dict, 
                                  train_size_days: int = 252, test_size_days: int = 63, 
                                  target_metric: str = 'Sharpe Ratio') -> pd.DataFrame:
        """
        รันระบบ Walk-Forward Analysis (WFA)
        :param train_size_days: ขนาดของหน้าต่าง In-Sample (เช่น 252 วัน = 1 ปีทำการ)
        :param test_size_days: ขนาดของหน้าต่าง Out-of-Sample (เช่น 63 วัน = 1 ไตรมาส)
        """
        total_days = len(df)
        step = 1
        oos_results_list = []
        
        print(f"\nเริ่มกระบวนการ Walk-Forward Analysis (IS={train_size_days} วัน, OOS={test_size_days} วัน)")
        
        # เลื่อนหน้าต่าง (Sliding Window) ไปทีละ test_size_days
        for start_idx in range(0, total_days - train_size_days - test_size_days + 1, test_size_days):
            train_end = start_idx + train_size_days
            test_end = train_end + test_size_days
            
            # 1. แบ่งข้อมูล (Data Splitting)
            df_train = df.iloc[start_idx:train_end].copy() # In-Sample
            df_test = df.iloc[train_end:test_end].copy()   # Out-of-Sample
            
            # 2. ค้นหาพารามิเตอร์ที่ดีที่สุดใน In-Sample
            print(f"  > Step {step}: Optimize บนข้อมูล {df_train.index[0].date()} ถึง {df_train.index[-1].date()}...")
            best_param, _ = self.optimize_momentum(df_train, strategy_class, param_grid, target_metric)
            
            if not best_param:
                continue
                
            # 3. นำพารามิเตอร์ที่ชนะ ไปเทรดทดสอบใน Out-of-Sample
            strategy = strategy_class(**best_param)
            signals = strategy.generate_signals(df_test)
            df_oos_result, trades = self.engine.run_backtest(signals, trade_mode='percentage')
            
            # 4. บันทึกผลลัพธ์ของช่วง OOS
            report = self.metrics.generate_report(df_oos_result['Daily_Return'], trades)
            oos_results_list.append({
                'Step': step,
                'OOS Start': df_test.index[0].date(),
                'OOS End': df_test.index[-1].date(),
                'Best Params': f"{best_param['short_window']}/{best_param['long_window']}",
                'OOS Return (%)': report['Total Return (%)'],
                'OOS Sharpe': report['Sharpe Ratio']
            })
            
            step += 1
            
        # สรุปผลการเทรด Out-of-Sample ทั้งหมด
        df_oos_summary = pd.DataFrame(oos_results_list)
        
        print("\n=== สรุปผล Walk-Forward Analysis (Out-of-Sample Performance) ===")
        print(df_oos_summary.to_string(index=False))
        
        total_oos_return = df_oos_summary['OOS Return (%)'].sum()
        print(f"\nผลตอบแทนสะสม OOS ทั้งหมด: {round(total_oos_return, 2)}%")
        
        return df_oos_summary