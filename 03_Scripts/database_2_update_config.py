'''
File: database_2_update_config.py
Project: 03_Scripts
File Created: 2024-01-14 13:17:25
Author: Alexej Isaak

Last Modified: 2025-11-07 15:19:07
Modified By: Alexej Isaak

Copyright 2024 - 2025 Alexej Isaak
'''



#%% 0. Packages
# General
import sys
import logging
import sqlite3 as sql
from datetime import date
# Custom

#%% 1. Logger
LOGGER         = logging.getLogger('LOGGER_DATABASE')
LOGGER.setLevel(logging.DEBUG)
formatter      = logging.Formatter('%(asctime)s %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
file_handler   = logging.FileHandler(f"D:/01_Projects/01_Trading_&_Investing/01_Python/Database/05_Logs/{date.today().strftime('%Y-%m-%d')}_database_2_update.log", encoding='utf-8')
stream_handler = logging.StreamHandler(sys.stdout)
file_handler.setFormatter(formatter)
stream_handler.setFormatter(formatter)
LOGGER.addHandler(file_handler)
LOGGER.addHandler(stream_handler)

#%% 2. General
DB_ASSETS           = sql.connect("D:/01_Projects/01_Trading_&_Investing/01_Python/Database/assets.db")

#%% 3. Specific
L_XLSX_UPDATE_FIELDS = ['AVERAGE_BID_ASK_SPREAD',
                        'PX_OPEN',
                        'PX_HIGH',
                        'PX_LOW',
                        'PX_LAST',
                        'PX_VOLUME',
                        'TOT_RETURN_INDEX_GROSS_DVDS'] #, 'TOT_RETURN_INDEX_NET_DVDS'] -> 2025-09-09 : for example on this date there was no TOT_RETURN_INDEX_NET_DVDS data coming from Vladi, so no need to delete that data
D_DATASOURCES        = {'Yahoo Finance'                  : 'yfinance',
                        'Financial Modeling Prep'        : 'fmp',
                        'Chicago Board Options Exchange' : 'cboe'
                        }
D_RENAME_COLS        = {'open'        : 'PX_OPEN',
                        'high'        : 'PX_HIGH',
                        'low'         : 'PX_LOW',
                        'close'       : 'PX_LAST',
                        'volume'      : 'PX_VOLUME',
                        'dividend'    : 'DIV_AMOUNT',
                        'OBS_VALUE'   : 'PX_LAST',
                        'Open'        : 'PX_OPEN',
                        'High'        : 'PX_HIGH',
                        'Low'         : 'PX_LOW',
                        'Close'       : 'PX_LAST',
                        'Volume'      : 'PX_VOLUME',
                        'Dividends'   : 'DIV_AMOUNT',}
