import pandas as pd
import numpy as np

def print_drawdowns(csv_file, multiplier):
    df = pd.read_csv(csv_file)
    strategies = [
        ('Strategy 1 (16:00 -> 18:00)', 'strat1_points'),
        ('Strategy 2 (16:00 -> 09:30)', 'strat2_points'),
        ('Strategy 3 (18:00 -> 09:30)', 'strat3_points'),
        ('Strategy 4 (09:30 -> 16:00)', 'strat4_points'),
        ('Buy & Hold', 'bnh_points')
    ]
    
    print(f"\nAnalyzing {csv_file}")
    for name, col in strategies:
        cum_pts = df[col].cumsum()
        running_max = cum_pts.cummax()
        drawdown = cum_pts - running_max
        max_dd_pts = drawdown.min()
        max_dd_usd = max_dd_pts * multiplier
        
        # Win rate and total pts
        win_rate = (df[col] > 0).mean() * 100
        total_pts = df[col].sum()
        
        print(f"{name}:")
        print(f"  Total Pts: {total_pts:.2f}")
        print(f"  Win Rate:  {win_rate:.2f}%")
        print(f"  Max DD (Pts): {max_dd_pts:.2f}")
        print(f"  Max DD (USD): ${max_dd_usd:,.2f}")

artifact_dir = r"C:\Users\user\.gemini\antigravity\brain\b41ec552-5795-413b-8d20-452003801f38"
print_drawdowns(rf"{artifact_dir}\trades.csv", 20)
print_drawdowns(rf"{artifact_dir}\es_trades.csv", 50)
