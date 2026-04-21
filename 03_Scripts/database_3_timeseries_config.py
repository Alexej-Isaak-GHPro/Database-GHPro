'''
File: database_3_timeseries_config.py
Project: 03_Scripts
File Created: 2024-01-14 13:17:25
Author: Alexej Isaak

Last Modified: 2026-04-21 12:53:52
Modified By: Alexej Isaak

Copyright 2024 - 2025 Alexej Isaak
'''



#%% 0. Packages
# General
import sqlite3 as sql
import pandas as pd
# Custom
import database_1_sql_functions as sqlfu 

#%% 1. General
DB_ASSETS                     = sql.connect("D:/01_Projects/01_Trading_&_Investing/01_Python/Database/assets.db")
DB_TIMESERIES_TABLE           = "timeseries"
PATH_EXPORT_CHARTS            = "D:/01_Projects/01_Trading_&_Investing/01_Python/Charting/04_Analysis/charting_1_charts"
DB_BASE_FIELDS_LIST           = ['date', 'asset_id', 'ticker_database', 'asset_name', 'currency_code', 'asset_class_id']
PERFORMANCE_FIELDS_TYPES_DICT = {'PX_LAST'                          : 'pp',
                                 'CHG_PCT_1D'                       : 'rp',
                                 'TOT_RETURN_INDEX_GROSS_DVDS'      : 'pg',
                                 'DAY_TO_DAY_TOT_RETURN_GROSS_DVDS' : 'rg',
                                 'TOT_RETURN_INDEX_NET_DVDS'        : 'pn',
                                 'DAY_TO_DAY_TOT_RETURN_NET_DVDS'   : 'rn'}
FIELD_TYPES_DICT              = {'PX_LAST'                          : 'value',
                                 'PX_OPEN'                          : 'value',
                                 'PX_HIGH'                          : 'value',
                                 'PX_LOW'                           : 'value',
                                 'CHG_PCT_1D'                       : 'return',
                                 'TOT_RETURN_INDEX_GROSS_DVDS'      : 'value',
                                 'DAY_TO_DAY_TOT_RETURN_GROSS_DVDS' : 'return',
                                 'TOT_RETURN_INDEX_NET_DVDS'        : 'value',
                                 'DAY_TO_DAY_TOT_RETURN_NET_DVDS'   : 'return',
                                 'PX_VOLUME'                        : 'value',
                                 'AVERAGE_BID_ASK_SPREAD'           : 'value',
                                 'EARN_YLD'                         : 'rate',
                                 'PE_RATIO'                         : 'value',
                                 'YIELD_TO_WORST'                   : 'rate',
                                 'MODIFIED_DURATION'                : 'value'}
FIELD_COLORS_DICT             = {'PX_LAST'                          : '#1f77b4',
                                 'PX_OPEN'                          : '#FFE066',
                                 'PX_HIGH'                          : '#00CC00',
                                 'PX_LOW'                           : '#FF0000',
                                 'CHG_PCT_1D'                       : '#7FBEE9',
                                 'TOT_RETURN_INDEX_GROSS_DVDS'      : '#42988A',
                                 'DAY_TO_DAY_TOT_RETURN_GROSS_DVDS' : '#70C1B3',
                                 'TOT_RETURN_INDEX_NET_DVDS'        : '#E71712',
                                 'DAY_TO_DAY_TOT_RETURN_NET_DVDS'   : '#F68D8A',
                                 'PX_VOLUME'                        : '#B9AC8C',
                                 'AVERAGE_BID_ASK_SPREAD'           : '#C0C0C8',
                                 'EARN_YLD'                         : '#ED7D31',
                                 'PE_RATIO'                         : '#ED7D31',
                                 'YIELD_TO_WORST'                   : '#9900CC',
                                 'MODIFIED_DURATION'                : '#1B5C78'}
DATA_CATEGORIES_LIST          = ['Full', 'Available']
#%% 2. SQL imports
ALL_ASSETS_DF = sqlfu.select_df_from(table='assets', columns='id, ticker_database, asset_name, asset_class_id, currency_id, datasource_id', where_query='date_roll IS NULL', database=DB_ASSETS).rename(columns={'id' : 'asset_id'})
CURRENCIES_DF = sqlfu.select_df_from(table='currencies', columns='id, currency_code', database=DB_ASSETS).rename(columns={'id' : 'currency_id'})
DATASOURCES_DF = sqlfu.select_df_from(table='datasources', columns='id, datasource_code, datasource_name', database=DB_ASSETS).rename(columns={'id' : 'datasource_id'})
ALL_ASSETS_DATA_DF = ALL_ASSETS_DF.merge(CURRENCIES_DF, on='currency_id').merge(DATASOURCES_DF, on='datasource_id')
# ASSETS_TICKERS_LIST   = list(ASSETS_DATA_DF['ticker_database'])
RATE_INSTRUMENTS_LIST = list(ALL_ASSETS_DATA_DF[ALL_ASSETS_DATA_DF['asset_class_id'].isin([31, 34])]['ticker_database']) # 'Fixed Income | Rate', 'Economic Indicator | Rate'