import pandas as pd

def frame(rows, numeric=()):
    df = pd.DataFrame(rows)
    for col in numeric:
        if col in df:
            df[col] = pd.to_numeric(df[col], errors='raise')
    return df

def inr(value):
    if value is None or pd.isna(value): return 'N/A'
    value = float(value)
    if abs(value) >= 1e7: return f'₹{value/1e7:,.2f} Cr'
    if abs(value) >= 1e5: return f'₹{value/1e5:,.2f} L'
    return f'₹{value:,.2f}'

def percent(value):
    return 'N/A' if value is None or pd.isna(value) else f'{float(value)*100:.2f}%'

def simulation_frame(rows):
    return pd.DataFrame([{**r['metrics_json'], 'scenario':r['scenario'], 'budget':float(r['budget']), 'start_date':r['start_date'], 'end_date':r['end_date']} for r in rows])
