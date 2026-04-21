'''
File: database_0_scratch_6_reformat_bb_update_data.py
Project: 03_Scripts
File Created: 2025-05-26 13:57:35
Author: Alexej Isaak

Last Modified: 2026-04-21 12:48:15
Modified By: Alexej Isaak

Copyright 2025 - 2025 Alexej Isaak
'''
import os
import sys
import logging
import warnings
import pandas as pd
import sqlite3 as sql
from datetime import date
from database_1_sql_functions import select_df_from
warnings.simplefilter(action='ignore', category=FutureWarning)

# Logging
logging.basicConfig(handlers = [logging.FileHandler(f"D:/01_Projects/01_Trading_&_Investing/01_Python/Database/05_Logs/{date.today().strftime('%Y-%m-%d')}_database_manual_update.log"),
                                logging.StreamHandler(sys.stdout)],
                    encoding = 'utf-8',
                    level    = logging.DEBUG,
                    format   = '%(asctime)s %(message)s', datefmt='%Y-%m-%d %H:%M:%S')

# Paths
s_path_files = r'D:\01_Projects\01_Trading_&_Investing\01_Python\Database\04_Analysis\database_2_update\BB_Downloads'
s_path_db = r'D:\01_Projects\01_Trading_&_Investing\01_Python\Database\assets.db'
s_path_tickerscheckfile = s_path_files + r'\consistency\tickerscheckfile.xlsx'
s_path_export_consistency_summary = s_path_files + r'\consistency\df_consistency_fails.xlsx'
s_path_export = r'D:\01_Projects\01_Trading_&_Investing\01_Python\Database\04_Analysis\database_2_update\xlsx_timeseries'
db_assets = sql.connect(s_path_db)

# Ticker data
l_files = os.listdir(s_path_files)
l_fields_files = ['PX_LAST',
                  'PX_OPEN',
                  'PX_HIGH',
                  'PX_LOW',
                  'TOT_RETURN_INDEX_GROSS_DVDS',
                  'TOT_RETURN_INDEX_NET_DVDS',
                  'PX_VOLUME',
                  'AVERAGE_BID_ASK_SPREAD',
                  'EARN_YLD',
                  'YIELD_TO_WORST',
                  'MODIFIED_DURATION']
l_fields       = [s_filename[:-5] for s_filename in l_files if ((s_filename[:-5] in l_fields_files) and ('.xlsx' in s_filename))]   # Remove ".xlsx" from s_filename
df_asset_data  = select_df_from(table='v_factorinvestor', columns='asset_id, ticker_database', database=db_assets)

# Consistency check 1
l_tickersdatabase = [ticker for ticker in df_asset_data['ticker_database'] if ticker[:3] == 'BB ']
l_tickerschecklist = list(pd.read_excel(s_path_tickerscheckfile)['ticker_database'])
l_tickersupdate = [ticker for ticker in l_tickerschecklist if ticker in l_tickerschecklist and ticker in l_tickersdatabase]
l_databasebutnotcheck = [ticker for ticker in l_tickersdatabase if ticker not in l_tickerschecklist]
l_checkbutnotdatabase = [ticker for ticker in l_tickerschecklist if ticker not in l_tickersdatabase]
logging.info(f": Tickers that are in database but not in update files: {l_databasebutnotcheck}")
logging.info(f": Tickers that are in update files but not in database: {l_checkbutnotdatabase}")

# Load data
d_field_dfs = {}
for s_field in l_fields:
    s_path_file = s_path_files + rf'\{s_field}.xlsx'
    logging.info(f": Loading data for : {s_field} ...")
    d_field_dfs[s_field] = pd.read_excel(s_path_file)
    
# Create an asset dictionary so that: "d_assets_data[s_ticker][s_field]" gives a dataframe for s_ticker-x-s_field combination
d_assets_data = {}
for s_ticker in l_tickersupdate:
    for s_field in l_fields:
        d_assets_data[s_ticker] = {s_field : None}
        
# Loop through the aggregate field data dataframes and segregate data by asset and fill d_assets_data
for s_field, df_field in d_field_dfs.items():
    logging.info(f": Collecting data for : {s_field} ...")
    i_ticker = 1
    c_ticker = 1
    n_tickers = len(l_tickerschecklist)
    df_field.columns = list(df_field.iloc[3, :])
    df_field = df_field.iloc[4:, 1:]
    for s_ticker in l_tickerschecklist:
        print(f"\t[{c_ticker}/{n_tickers}] | {s_field} | {s_ticker}")
        df_asset_fld = df_field.iloc[0:, i_ticker-1:i_ticker+1]
        df_asset_fld = df_asset_fld.set_index(df_asset_fld.columns[0])
        l_index = df_asset_fld.index.to_list()
        df_asset_fld.index = pd.Index(l_index)
        df_asset_fld.columns = [s_field]
        df_asset_fld = df_asset_fld.dropna()        
        d_assets_data[s_ticker][s_field] = df_asset_fld     
        i_ticker += 2
        c_ticker += 1
        
# Create aggregate dataframe for each asset and export it to .xlsx so it can be uploaded via database_2_update_functions.replace_timeseries_xlsx() / database_2_update_functions.append_timeseries_xlsx()
i = 1
i_check_assets = len(l_tickersupdate)
l_df_consistency_idx = range(i, i_check_assets+1)
l_df_consistency_cols = ['asset_id', 'ticker_database'] + l_fields
df_consistency_fails = pd.DataFrame(index=l_df_consistency_idx, columns=l_df_consistency_cols)
bloomberg_generic_tickers_list = pd.read_sql("SELECT ticker_database FROM update_bloomberg_view WHERE instrument_type='Future' AND instrument_name<>'Generic' AND date_last_trading IS NULL;", db_assets)['ticker_database'].tolist()
for s_ticker in l_tickersupdate:
    logging.info(f": {i} / {i_check_assets} Creating aggregate data for : {s_ticker} ...")
    i_asset_id = df_asset_data.loc[df_asset_data['ticker_database'] == s_ticker, 'asset_id'].values[0]
    df_consistency_fails.loc[i, ['asset_id', 'ticker_database']] = [i_asset_id, s_ticker]
    df_export = pd.DataFrame()
    for s_field in l_fields:
        df_export = df_export.join(d_assets_data[s_ticker][s_field], how='outer')
    df_export = df_export.dropna(axis=1, how='all')
    df_export = df_export.reset_index().rename(columns={'index': s_ticker})
    
    # Consistency check 2
    df_asset_db_data = select_df_from(database    = db_assets,
                                      columns     = """ 
                                                    asset_id,
                                                    date,
                                                    PX_LAST,
                                                    PX_OPEN,
                                                    PX_HIGH,
                                                    PX_LOW,
                                                    TOT_RETURN_INDEX_GROSS_DVDS,
                                                    TOT_RETURN_INDEX_NET_DVDS,
                                                    PX_VOLUME,
                                                    AVERAGE_BID_ASK_SPREAD,
                                                    EARN_YLD,
                                                    YIELD_TO_WORST,
                                                    MODIFIED_DURATION
                                                    """,
                                      table       = 'database_3_timeseries_view',
                                      where_query = f'asset_id = {i_asset_id}')
    # Consistent start and end dates
    df_xl_data_check = df_export.copy().set_index(s_ticker)
    df_xl_data_check.index = pd.to_datetime(df_xl_data_check.index)
    df_asset_db_data.loc[:, 'date'] = pd.to_datetime(df_asset_db_data['date'])
    df_asset_db_data = df_asset_db_data.set_index('date')[df_xl_data_check.columns]
    dtt_date_start = max(df_asset_db_data.index.min(), df_xl_data_check.index.min())
    dtt_date_end = min(df_asset_db_data.index.max(), df_xl_data_check.index.max())
    df_asset_db_data     = df_asset_db_data.loc[dtt_date_start:dtt_date_end, :]
    df_xl_data_check = df_xl_data_check.loc[dtt_date_start:dtt_date_end, :]
    
    # Start check
    for s_field in df_xl_data_check.columns:
        l_field_consistency_fails = []
        # VALUE check
        if s_ticker in bloomberg_generic_tickers_list:
            logging.info(f":\t{s_field} | Consistency VALUE  | SKIP")
        else:
            f_check_sum_db = round(df_asset_db_data[s_field].sum(), 8)
            f_check_sum_xl = round(df_xl_data_check[s_field].sum(), 8)
            if f_check_sum_db == f_check_sum_xl:
                logging.info(f":\t{s_field} | Consistency VALUE  | PASS")
            elif f_check_sum_db == 0 or f_check_sum_xl == 0:
                logging.info(f":\t{s_field} | Consistency VALUE  | ZERO SUM FAIL | sum_db={f_check_sum_db:.4f}, sum_xl={f_check_sum_xl:.4f}")
                l_field_consistency_fails.append(f'V=Z (DB={f_check_sum_db:.4f}, XL={f_check_sum_xl:.4f})')
            else:
                f_pct_delta_sum = abs(f_check_sum_db / f_check_sum_xl - 1)
                if f_pct_delta_sum > 0.01:
                    logging.info(f":\t{s_field} | Consistency VALUE  | FAIL | pct_deviation={f_pct_delta_sum:.2%}")
                    l_field_consistency_fails.append(f'V=P ({f_pct_delta_sum:.2%})')
                else:
                    logging.info(f":\t{s_field} | Consistency VALUE  | TOLERANCE | pct_deviation={f_pct_delta_sum:.2%}")
                    l_field_consistency_fails.append('V=T')
        # RETURN check
        srs_check_cumprod_db = df_asset_db_data[s_field].pct_change().add(1).cumprod().sub(1)
        srs_check_cumprod_xl = df_xl_data_check[s_field].pct_change().add(1).cumprod().sub(1)
        f_check_cumprod_db = round(srs_check_cumprod_db.iloc[-1], 8)
        f_check_cumprod_xl =  round(srs_check_cumprod_xl.iloc[-1], 8)
        if f_check_cumprod_db == f_check_cumprod_xl:
            logging.info(f":\t{s_field} | Consistency RETURN | PASS")
        elif f_check_cumprod_db == 0 or f_check_cumprod_xl == 0:
            logging.info(f":\t{s_field} | Consistency RETURN | ZERO RETURN FAIL | cumprod_db={f_check_cumprod_db:.2%}, cumprod_xl={f_check_cumprod_xl:.2%}")
            l_field_consistency_fails.append(f'R=Z (DB={f_check_cumprod_db:.2%}, XL={f_check_cumprod_xl:.2%})')
        else:
            f_pct_deviation_cumprod = abs(f_check_cumprod_db / f_check_cumprod_xl - 1)
            if f_pct_deviation_cumprod > 0.01:
                logging.info(f":\t{s_field} | Consistency RETURN | FAIL | pct_deviation={f_pct_deviation_cumprod:.2%}")
                l_field_consistency_fails.append(f'R=P ({f_pct_deviation_cumprod:.2%})')
            else:
                logging.info(f":\t{s_field} | Consistency RETURN | TOLERANCE | pct_deviation={f_pct_deviation_cumprod:.2%}")
                l_field_consistency_fails.append('R=T')
        df_consistency_fails.loc[i, s_field] = l_field_consistency_fails
    i += 1
    # Export
    if df_export.empty: # Do not create empty excel files as this will crash the later data import
        continue
    else:
        df_export.to_excel(s_path_export + rf'\{i_asset_id}.xlsx', index=False)

logging.info(f": Exporting df_consistency_fails ({s_path_export_consistency_summary}) ...")
df_consistency_fails.to_excel(s_path_export_consistency_summary)
logging.info(": SUCCESS")