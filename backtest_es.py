import databento as db
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
from datetime import timedelta

file = r"C:\Users\user\Desktop\glbx-mdp3-20160403-20260502.ohlcv-1m.dbn"

print("Loading data... (This may take a minute)")
store = db.DBNStore.from_file(file)
df = store.to_df()

print("Initial data length:", len(df))

# Filter for standard ES contracts
df = df[df['symbol'].str.startswith('ES')]
df['symbol_len'] = df['symbol'].apply(len)
df = df[df['symbol_len'] == 4]
df = df.drop(columns=['symbol_len'])

print("Converting timezone to US/Eastern...")
df = df.tz_convert('US/Eastern')
df['date'] = df.index.date

print("Finding front-month contracts...")
daily_vol = df.groupby(['date', 'symbol'])['volume'].sum().reset_index()
idx = daily_vol.groupby(['date'])['volume'].idxmax()
front_months = daily_vol.loc[idx]
front_map = dict(zip(front_months['date'], front_months['symbol']))

print("Isolating key times (15:59, 18:00, 09:30)...")
mask = (
    ((df.index.hour == 15) & (df.index.minute == 59)) |
    ((df.index.hour == 18) & (df.index.minute == 0)) |
    ((df.index.hour == 9) & (df.index.minute == 30))
)
df_key = df[mask].copy()
df_key = df_key.sort_index()

print("Building trades...")
results = []
df_1559 = df_key[(df_key.index.hour == 15) & (df_key.index.minute == 59)]

for dt, row in df_1559.iterrows():
    date_val = dt.date()
    if row['symbol'] != front_map.get(date_val):
        continue
        
    symbol = row['symbol']
    buy_price = row['close']
    
    df_key_sym = df_key[df_key['symbol'] == symbol]
    future_sym = df_key_sym.loc[dt + timedelta(minutes=1) : dt + timedelta(days=5)]
    
    sell_1800 = future_sym[(future_sym.index.hour == 18) & (future_sym.index.minute == 0)]
    sell_0930 = future_sym[(future_sym.index.hour == 9) & (future_sym.index.minute == 30)]
    sell_1559 = future_sym[(future_sym.index.hour == 15) & (future_sym.index.minute == 59)]
    
    p_1800 = sell_1800['open'].iloc[0] if not sell_1800.empty else np.nan
    p_0930 = sell_0930['open'].iloc[0] if not sell_0930.empty else np.nan
    p_1559 = sell_1559['close'].iloc[0] if not sell_1559.empty else np.nan
    
    results.append({
        'entry_time': dt,
        'symbol': symbol,
        'buy_price': buy_price,
        'sell_1800_price': p_1800,
        'sell_0930_price': p_0930,
        'sell_next_1559_price': p_1559
    })

trades_df = pd.DataFrame(results)
initial_trades = len(trades_df)
# Drop NaN for comparison
trades_df.dropna(inplace=True)
print(f"Dropped {initial_trades - len(trades_df)} trades due to missing exit prices.")

# Calculate returns in points
trades_df['strat1_points'] = trades_df['sell_1800_price'] - trades_df['buy_price']
trades_df['strat2_points'] = trades_df['sell_0930_price'] - trades_df['buy_price']
trades_df['strat3_points'] = trades_df['sell_0930_price'] - trades_df['sell_1800_price']
trades_df['strat4_points'] = trades_df['sell_next_1559_price'] - trades_df['sell_0930_price']
trades_df['bnh_points'] = trades_df['sell_next_1559_price'] - trades_df['buy_price']

multiplier = 50

# Cumulative profit in points
trades_df['strat1_cum_pts'] = trades_df['strat1_points'].cumsum()
trades_df['strat2_cum_pts'] = trades_df['strat2_points'].cumsum()
trades_df['strat3_cum_pts'] = trades_df['strat3_points'].cumsum()
trades_df['strat4_cum_pts'] = trades_df['strat4_points'].cumsum()
trades_df['bnh_cum_pts'] = trades_df['bnh_points'].cumsum()

print("\n=============================================")
print("         ES STRATEGY PERFORMANCE SUMMARY     ")
print("=============================================")
print(f"Total Valid Trades: {len(trades_df)}\n")

for strat, col in [('Strategy 1 (16:00 -> 18:00)', 'strat1_points'), 
                   ('Strategy 2 (16:00 -> 09:30)', 'strat2_points'),
                   ('Strategy 3 (18:00 -> 09:30)', 'strat3_points'),
                   ('Strategy 4 (09:30 -> 16:00)', 'strat4_points'),
                   ('Buy & Hold (24h Hold)', 'bnh_points')]:
    pts = trades_df[col]
    win_rate = (pts > 0).mean() * 100
    total_pts = pts.sum()
    avg_pts = pts.mean()
    total_usd = total_pts * multiplier
    
    print(f"{strat}:")
    print(f"  Win Rate:                   {win_rate:.2f}%")
    print(f"  Total Profit (Points):      {total_pts:.2f}")
    print(f"  Total Profit (USD/1 Cont.): ${total_usd:,.2f}")
    print(f"  Avg Trade (Points):         {avg_pts:.2f}")
    print("-" * 45)

# Plot
plt.figure(figsize=(12, 6))
plt.plot(trades_df['entry_time'].dt.tz_localize(None), trades_df['bnh_cum_pts'], label='Buy & Hold (24h)', color='green', alpha=0.7)
plt.plot(trades_df['entry_time'].dt.tz_localize(None), trades_df['strat4_cum_pts'], label='Strategy 4 (09:30 -> 16:00)', color='red')
plt.plot(trades_df['entry_time'].dt.tz_localize(None), trades_df['strat3_cum_pts'], label='Strategy 3 (18:00 -> 09:30)', color='purple')
plt.plot(trades_df['entry_time'].dt.tz_localize(None), trades_df['strat2_cum_pts'], label='Strategy 2 (16:00 -> 09:30)', color='orange')
plt.plot(trades_df['entry_time'].dt.tz_localize(None), trades_df['strat1_cum_pts'], label='Strategy 1 (16:00 -> 18:00)', color='blue')

plt.title('ES Strategies vs Buy & Hold Cumulative PnL (Points)')
plt.xlabel('Date')
plt.ylabel('Cumulative Points')
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()

artifact_dir = r"C:\Users\user\.gemini\antigravity\brain\b41ec552-5795-413b-8d20-452003801f38"
plot_path = os.path.join(artifact_dir, "es_cumulative_returns.png")
plt.savefig(plot_path, dpi=300)
print(f"\nPlot saved to {plot_path}")

csv_path = os.path.join(artifact_dir, "es_trades.csv")
trades_df.to_csv(csv_path, index=False)
