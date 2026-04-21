'''
File: database_0_scratch_5_yfinance_data.py
Project: 03_Scripts
File Created: 2026-04-21 12:44:40
Author: Alexej Isaak

Last Modified: 2026-04-21 12:48:10
Modified By: Alexej Isaak

Copyright 2026 - 2026 Alexej Isaak
'''



# import quandl
# quandl.ApiConfig.api_key = 'XXX'

# data = quandl.get('CHRIS/EUREX_FDAX', start_date='2010-01-01', end_date='2014-01-01',
#                   collapse='annual', transformation='rdiff',
#                   rows=4)

# data = quandl.get('CHRIS/EUREX_FDAX1')

import yfinance as yf
import pandas as pd
import matplotlib.pyplot as plt

# data1 = yf.download("PL=F", start="2017-01-01", end="2021-12-31")
# data1 = yf.download("0P0001FKY8.F") # MAN GLG HY Opp DE
# data1 = yf.download("EURUSD=X")
# data1 = yf.download("^GDAXI")

# ticker1 = '^GSPC'
# ticker2 = 'SPY'
# ticker3 = 'ES=F'

ticker1 = 'EURUSD=X'
ticker2 = 'GC=F'
ticker3 = 'SI=F'

data_close = pd.DataFrame(index=pd.date_range(start='1900-01-01', end='2025-03-06', freq='D'))
data1 = yf.download(ticker1)['Close']
data2 = yf.download(ticker2)['Close']
data3 = yf.download(ticker3)['Close']
data1.name = ticker1
data2.name = ticker2
data3.name = ticker3

data_close = data_close.join(data1).join(data2).join(data3)
data_close = data_close.dropna()

data_close_ret = data_close.pct_change()

data_close_cumret = data_close_ret.copy()
data_close_cumret.iloc[0] = 0
data_close_cumret = data_close_cumret.add(1).cumprod()
# Set the index to a datetime type
# data.index = pd.to_datetime(data.index)
data_close_cumret.plot()
plt.show()

pass