from decimal import Decimal, ROUND_HALF_UP
import math

def cents(x):
    if not math.isfinite(float(x)) or float(x)<0: raise ValueError('Invalid cash amount')
    return int((Decimal(str(x))*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))

def replay_day(opening, planned, demand, capacity):
    o,r,n,c=map(cents,(opening,planned,demand,capacity))
    if c<=0 or o>c: raise ValueError('Invalid capacity')
    delivered=min(r,c-o); served=min(n,o+delivered)
    return dict(opening_cash=o/100,planned_refill=r/100,refill=delivered/100,demand=n/100,served=served/100,unmet=(n-served)/100,closing_cash=(o+delivered-served)/100)
