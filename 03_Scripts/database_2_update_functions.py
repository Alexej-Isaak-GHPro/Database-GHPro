'''
File: database_2_update_functions.py
Project: 03_Scripts
File Created: 2024-01-14 13:17:25
Author: Alexej Isaak

Last Modified: 2026-04-21 12:53:19
Modified By: Alexej Isaak

Copyright 2024 - 2025 Alexej Isaak
'''



#%% 0. Packages
# General
import os
import time
import shutil
import warnings
import requests
import pandas as pd
from datetime import datetime
# from xbbg import blp # 2025-10-13 : needs general bloomberg API update
from pandas.tseries.offsets import BDay
warnings.simplefilter(action='ignore', category=FutureWarning)
# Custom
import database_1_sql_functions as sqlfu
import database_2_update_config as cfg
# import database_2_update_subfunctions as subfu # 2025-10-13 : needs general bloomberg API update

#%% 1. Main
def replace_timeseries_xlsx(database=cfg.DB_ASSETS, l_xlsx_update_fields=cfg.L_XLSX_UPDATE_FIELDS):
    cfg.LOGGER.info(": Starting replacement of time series data via xlsx files...")
    assets_df                                 = pd.read_sql("SELECT * FROM assets", database)
    assets_ids_list                           = assets_df['id'].tolist()
    manual_import_files_path                  = "D:/01_Projects/01_Trading_&_Investing/01_Python/Database/04_Analysis/database_2_update/xlsx_timeseries/"
    manual_import_files_list                  = [item for item in os.listdir(manual_import_files_path) if (os.path.isfile(os.path.join(manual_import_files_path, item)) and item.replace('.xlsx', '').isdigit() and int(item.replace('.xlsx', '')) in assets_ids_list)]
    sql_table_fields_list                     = list(pd.read_sql("PRAGMA table_info('timeseries')", database)['name'])
    sql_table_fields_list                     = [field for field in sql_table_fields_list if field not in ['asset_id', 'date']]
    bloomberg_continuous_futures_tickers_list = pd.read_sql("SELECT ticker_database FROM update_bloomberg_view WHERE datasource_name='Bloomberg' AND instrument_type='Future' AND instrument_name<>'Generic' AND date_last_trading IS NULL;", database)['ticker_database'].tolist()
    for time_series_file in manual_import_files_list:
        asset_id       = int(time_series_file.replace('.xlsx', ''))
        database_date  = pd.to_datetime(pd.read_sql(f"SELECT MAX(date) as database_date FROM timeseries WHERE asset_id = {asset_id}", database)['database_date'].tolist()[0])
        time_series_df = pd.read_excel(manual_import_files_path + time_series_file, index_col=0, parse_dates=True)
        time_series_df = time_series_df.dropna(how='all') # Delete empty rows if any
        try:
            ticker_database = assets_df[assets_df['id'] == asset_id]['ticker_database'][0]
        except KeyError:
            ticker_database = time_series_df.index.name if time_series_df.index.name else "?"
        if time_series_df.empty:
            cfg.LOGGER.info(f": ID {asset_id} [{ticker_database}] \tFILE IS EMPTY : No Data imported")
            continue
        else:
            '''
            Update 2025-09-09 : Vladi loaded data with Adjust=Ratio. For some reason, many futures deviate from DB values while some are consistent (especially FX futures). Therefore it is assumed, that Vladi's most recent data is correct (for Adjust=Ratio settings) and old DB data is now replaced with new data from Vladi.
            
            # Skip Bloomberg continuous futures price data at the moment and only replace 'AVERAGE_BID_ASK_SPREAD' (2025-04-23 : this is because the .xlsx price data from this day is from Vladi and it was loaded with "Adjust=None" setting from bloomberg)
            if ticker_database in bloomberg_continuous_futures_tickers_list:
                if 'AVERAGE_BID_ASK_SPREAD' in time_series_df.columns:
                    time_series_df = time_series_df[['AVERAGE_BID_ASK_SPREAD']]
                else:
                    cfg.LOGGER.info(f": ID {asset_id} [{ticker_database}] \tBloomberg continuous future file without AVERAGE_BID_ASK_SPREAD data : No Data imported")
                    shutil.move(manual_import_files_path + time_series_file, manual_import_files_path + 'archive/' + datetime.today().strftime('%Y-%m-%d') + '_' + time_series_file)
                    continue
            '''
            time_series_df.index            = pd.to_datetime(time_series_df.index).strftime('%Y-%m-%d')
            time_series_import_columns_list = [time_series_column for time_series_column in time_series_df.columns if time_series_column in sql_table_fields_list]
            time_series_df                  = time_series_df[time_series_import_columns_list]
            time_series_df['date']          = time_series_df.index
            time_series_df['asset_id']      = asset_id
            # SQL operations
            cursor = database.cursor()
            # Step 1: Check the fields present in the Excel data and set the data for those fields in the database to NULL = delete the data (reason : not every time all fields are loaded from BB, e.g. Vladi is asked to deliver only PX_LAST and PX_VOLUME -> we do not want to delete TOT_RETURN_INDEX_GROSS_DVDS because there is no data for that field in the excel so we just leave the series for this field as is) 
            update_fields = []
            for field in l_xlsx_update_fields:
                if field in time_series_df.columns:
                    update_fields.append(f"{field} = NULL")
            if update_fields:
                set_clause = ", ".join(update_fields)
                cursor.execute(f"""
                                UPDATE timeseries
                                SET {set_clause}
                                WHERE asset_id = {asset_id}
                                """)
                database.commit()
            # Step 2: Insert or Update rows with available fields
            for _, row in time_series_df.iterrows():
                fields = ['date', 'asset_id']
                placeholders = ['?', '?']
                updates = []
                values = [row['date'], row['asset_id']]
                for field in l_xlsx_update_fields:
                    if field in time_series_df.columns:
                        fields.append(field)
                        placeholders.append('?')
                        updates.append(f"{field} = excluded.{field}")
                        values.append(row[field])
                insert_stmt = f"""
                               INSERT INTO timeseries ({", ".join(fields)})
                               VALUES ({", ".join(placeholders)})
                               ON CONFLICT(date, asset_id) DO UPDATE SET
                               {", ".join(updates)}
                               """
                cursor.execute(insert_stmt, values)
            database.commit()
            # Delete rows where only NULL values remain (if for instance before a date had values but now it does not have them anymore for some reason)
            cursor.execute(f"""
                            DELETE FROM timeseries
                            WHERE asset_id = {asset_id}
                            AND {' AND '.join([f"{field} IS NULL" for field in sql_table_fields_list])}
                            """)
            database.commit()        
        # Finish
        shutil.move(manual_import_files_path + time_series_file, manual_import_files_path + 'archive/' + datetime.today().strftime('%Y-%m-%d') + '_' + time_series_file)
        s_print_date = database_date.strftime('%Y-%m-%d') if database_date else database_date
        cfg.LOGGER.info(f": ID {asset_id} [{ticker_database}] \tsuccessfully replaced : {time_series_df.index.max()} from {s_print_date} : Data replaced for [{time_series_import_columns_list}]")
    cfg.LOGGER.info(": xlsx time series replacement complete")

"""
def append_timeseries_xlsx(database=cfg.DB_ASSETS):
    cfg.LOGGER.info(": Starting appendment of time series data via xlsx files...")
    assets_df                                 = pd.read_sql("SELECT * FROM assets", database)
    assets_ids_list                           = assets_df['id'].tolist()
    manual_import_files_path                  = "D:/01_Projects/01_Trading_&_Investing/01_Python/Database/04_Analysis/database_2_update/xlsx_timeseries/"
    manual_import_files_list                  = [item for item in os.listdir(manual_import_files_path) if (os.path.isfile(os.path.join(manual_import_files_path, item)) and item.replace('.xlsx', '').isdigit() and int(item.replace('.xlsx', '')) in assets_ids_list)]
    sql_table_fields_list                     = list(pd.read_sql("PRAGMA table_info('timeseries')", database)['name'])
    bloomberg_continuous_futures_tickers_list = pd.read_sql("SELECT ticker_database FROM update_bloomberg_view WHERE datasource_name='Bloomberg' AND instrument_type='Future' AND instrument_name<>'Generic' AND date_last_trading IS NULL;", database)['ticker_database'].tolist()
    for time_series_file in manual_import_files_list:
        asset_id       = int(time_series_file.replace('.xlsx', ''))
        time_series_df = pd.read_excel(manual_import_files_path + time_series_file, index_col=0, parse_dates=True)
        time_series_df = time_series_df.dropna(how='all') # Remove empty rows
        try:
            ticker_database = assets_df[assets_df['id'] == asset_id]['ticker_database'][0]
        except KeyError:
            ticker_database = time_series_df.index.name if time_series_df.index.name else "?"
        if time_series_df.empty:
            cfg.LOGGER.info(f": ID {asset_id} [{ticker_database}] \tFILE IS EMPTY : No Data imported")
            continue
        else:
            # Delete timeseries of Bloomberg continuous futures tickers if they are not already actual as they have to be requested completely to ensure consistent returns between prices (setting in GFUT is 'Ratio'; prices will change with every request but returns will be the same)
            if ticker_database in bloomberg_continuous_futures_tickers_list:
                database_date = None
                sqlfu.delete_table_entries('timeseries', where_query=f"asset_id={asset_id}")
            else:
                # Make sure that values are only appended to the end of the time series; this will make it safer to add data to already existing assets (EXCEPT if the asset is a bloomberg generic ticker -> in that case the entire data series has to be updated)
                database_date  = pd.to_datetime(pd.read_sql(f"SELECT MAX(date) as database_date FROM timeseries WHERE asset_id = {asset_id}", database)['database_date'].tolist()[0])
                time_series_df = time_series_df[time_series_df.index > database_date] if database_date else time_series_df
            time_series_df.index = pd.to_datetime(time_series_df.index).strftime('%Y-%m-%d')
            # Create import data and import
            sql_import_df                   = pd.DataFrame(index=time_series_df.index, columns=sql_table_fields_list)
            sql_import_df['date']           = sql_import_df.index
            sql_import_df['asset_id']       = asset_id
            time_series_import_columns_list = [time_series_column for time_series_column in time_series_df.columns if time_series_column in sql_import_df.columns]
            if time_series_import_columns_list:
                for time_series_import_column in time_series_import_columns_list:
                    sql_import_df[time_series_import_column] = time_series_df[time_series_import_column]
                with database:
                    sql_import_df.to_sql('timeseries', database, index=False, if_exists='append')
            else:
                sql_import_df['PX_LAST'] = time_series_df.iloc[:, 0]
                with database:
                    sql_import_df.to_sql('timeseries', database, index=False, if_exists='append')
            shutil.move(manual_import_files_path + time_series_file, manual_import_files_path + 'archive/' + datetime.today().strftime('%Y-%m-%d') + '_' + time_series_file)
            s_print_date = database_date.strftime('%Y-%m-%d') if database_date else database_date
            cfg.LOGGER.info(f": ID {asset_id} [{ticker_database}] \tsuccessfully appended : {sql_import_df.index.max()} from {s_print_date} : Data imported for [{time_series_import_columns_list}]")
    cfg.LOGGER.info(": xlsx time series appendment complete")
"""

def update_timeseries_datasources(database=cfg.DB_ASSETS):
    cfg.LOGGER.info(": Initializing update of time series datasource data ... ")
    # ECB
    from ecbdata import ecbdata
    # FED
    from fredapi import Fred
    fred = Fred(api_key=os.getenv("FRED_API_KEY", "XXX"))
    # FMP
    fmp_api_key = os.getenv("FMP_API_KEY", "XXX")
    # IB
    cfg.LOGGER.info(": Logging into IB ...")
    '''
    TWS          : 7496
    TWS - Paper  : 7497
    IBGW         : 4001
    IBGW - Paper : 4002
    '''
    import nest_asyncio
    from ib_insync import IB, Contract, Forex
    nest_asyncio.apply()
    ib = IB()
    ib.connect('127.0.0.1', 4002, clientId=0)
    # Yahoo Finance
    import yfinance as yf
    # Get data from db
    cfg.LOGGER.info(": Loading DB data ...")
    inputs_df                                                              = pd.read_sql("SELECT * FROM update_timeseries_datasources_view;", database, index_col='asset_id') # 'Generic' means that the asset is self-created; Bloomberg generic futures tickers in that sense are not 'Generic'
    inputs_df[['date_first_trading','date_last_trading', 'database_date']] = inputs_df[['date_first_trading','date_last_trading', 'database_date']].apply(pd.to_datetime).replace({pd.NaT: None})
    continuous_futures_tickers_list                                        = pd.read_sql("SELECT ticker_database FROM update_timeseries_datasources_view WHERE instrument_type='Future' AND instrument_name<>'Generic' AND date_last_trading IS NULL;", database)['ticker_database'].tolist()
    not_fields_list_general                                                = ['date', 'asset_id']
    fields_list                                                            = [field for field in list(pd.read_sql("PRAGMA table_info('timeseries')", database)['name']) if field not in not_fields_list_general]
    # Update
    cfg.LOGGER.info(": Starting update ...")
    for asset_id in inputs_df.index.values:
        # Start updating
        ticker_database   = inputs_df.at[asset_id, 'ticker_database']
        ticker_datasource = inputs_df.at[asset_id, 'ticker_datasource']
        currency_code     = inputs_df.at[asset_id, 'currency_code']
        name_datasource   = inputs_df.at[asset_id, 'datasource_name']
        d_col_rename      = cfg.D_RENAME_COLS #cfg.D_RENAME_COLS[name_datasource]
        # Find required dates
        today_date        = cfg.date.today()
        yesterday_date    = (today_date - BDay(1)).date()
        old_last_date     = old_last_date_print = inputs_df.at[asset_id, 'database_date'].date() if inputs_df.at[asset_id, 'database_date'] else None # old_last_date_print is for continuous futures: their time series data is deleted before the update and old_last_date later is set to None, but like this it can be seen what the actual old last date was before deletion of the time series data
        start_date        = old_last_date if old_last_date else inputs_df.at[asset_id, 'date_first_trading'].date()
        last_trading_date = inputs_df.at[asset_id, 'date_last_trading'].date() if inputs_df.at[asset_id, 'date_last_trading'] else today_date    # Only real futures contracts have a last_trading_date
        # If today_date is > last_trading_date, that means that the asset is an expired future and therefore has no PX_CLOSE_DT and the end_date is just the last_trading_date. Else check date of the last close on BB to make sure a closing price (and not a live price) is written to DB.
        end_date = yesterday_date if today_date <= last_trading_date else last_trading_date
        # If timeseries of futures tickers are not already actual they have to be requested completely to ensure consistent returns between prices (in a later step the time series is deleted before updating the futures data)
        if ticker_database in continuous_futures_tickers_list and end_date > start_date :
            old_last_date = None
            start_date    = inputs_df.at[asset_id, 'date_first_trading'].date()
        # Start request
        if end_date > start_date:
            try:
                # Sources
                match name_datasource:
                    case 'European Central Bank': # datasource_id = 5
                        df_req = ecbdata.get_series(series_key=ticker_datasource)[['TIME_PERIOD', 'OBS_VALUE']]
                        df_req = df_req.set_index('TIME_PERIOD')
                    case 'Federal Reserve System': # datasource_id = 6
                        """
                        df_req         = obb.economy.fred_series([ticker_datasource]).to_df()
                        df_req.columns = ['PX_LAST'] # values column has always ticker name and must be renamed
                        """
                        df_req = pd.DataFrame(fred.get_series(ticker_datasource), columns=['PX_LAST'])
                    case 'Interactive Brokers': # datasource_id = 3                        
                        # Create contract
                        contract = Contract()
                        contract.symbol = inputs_df.at[asset_id, 'ib_symbol_underlying'].removeprefix('ib_')
                        contract.secType = inputs_df.at[asset_id, 'ib_sectype'].removeprefix('ib_')
                        contract.currency = currency_code
                        contract.exchange = inputs_df.at[asset_id, 'ib_exchange'].removeprefix('ib_')
                        if inputs_df.at[asset_id, 'ib_exchange_prim'] and inputs_df.at[asset_id, 'ib_exchange_prim'] != '_OTC':
                            contract.primaryExchange = inputs_df.at[asset_id, 'ib_exchange_prim'].removeprefix('ib_')
                        # Request data
                        ib_data_days = (end_date - start_date).days + 1 # +1 because IB counts today
                        duration     = f"{ib_data_days} D" if ib_data_days <= 365 else '25 Y'
                        price_type   = 'MIDPOINT' if contract.secType in ['CASH', 'CMDTY'] else 'TRADES'
                        ib_data      = ib.reqHistoricalData(contract,
                                                            endDateTime='',
                                                            durationStr=duration,
                                                            barSizeSetting='1 day',
                                                            whatToShow=price_type, # 'MIDPOINT' -> possible for ETFs, but data errors; use only for CMDTY and CASH, else use 'TRADES'
                                                            useRTH=False,  # True: Regular trading hours only
                                                            formatDate=1)
                        df_req       = pd.DataFrame(ib_data)
                        df_req       = df_req.set_index('date')
                    case 'Yahoo Finance': # datasource_id = 7
                            """
                            df_req = obb.equity.price.historical(symbol=ticker_datasource, start_date=start_date, provider=cfg.D_DATASOURCES[name_datasource]).to_df()
                            """
                            df_req = yf.Ticker(ticker_datasource).history(start=start_date, repair=True)
                            # repair=True does not work if the requested start is a repaired date itself (example: if 1. data update on 2025-11-04 requests start=2025-11-03 and 2025-11-03 (new expected data) is a repaired date, then the new database date will be 2025-11-03; if now the 2. data update on 2025-11-05 wants to get 2025-11-04 data by requesting start=2025-11-03, there will be not data for 2025-11-04 if it is also a repaired date because 2025-11-03 and 2025-11-04 do not exist in this normal request -> request more data in this case so repair=True can fill gaps)
                            if df_req.index.min().tz_localize(None) > pd.Timestamp(start_date):
                                df_req = yf.Ticker(ticker_datasource).history(period='1y', repair=True)
                                df_req = df_req.loc[df_req.index.tz_localize(None) >= pd.Timestamp(start_date)]
                            # Delete timeseries of futures tickers if they are not already actual as they have to be requested completely to ensure consistent returns between prices
                            if ticker_database in continuous_futures_tickers_list:
                                sqlfu.delete_table_entries('timeseries', where_query=f"asset_id={asset_id}")
                                old_last_date = None
                    case 'Financial Modeling Prep': # datasource_id = 8
                        df_req = pd.DataFrame(requests.get(f"https://financialmodelingprep.com/stable/historical-price-eod/full?symbol={ticker_datasource}&apikey={fmp_api_key}").json()).set_index('date')
                    case 'Chicago Board Options Exchange': # datasource_id = 12
                        ticker_clean = ticker_datasource.replace("^", "")
                        df_req = pd.DataFrame(requests.get(f"https://cdn.cboe.com/api/global/delayed_quotes/charts/historical/_{ticker_clean}.json").json()['data']).set_index('date')
                    case _:
                        # df_req = obb.equity.price.historical(symbol=ticker_datasource, start_date=start_date, provider=cfg.D_DATASOURCES[name_datasource]).to_df()
                        cfg.LOGGER.info(f": ID {asset_id} [{ticker_database}] \tNO CASE DEFINED FOR DATASAOURCE [{name_datasource}]")
                        continue
            except:
                cfg.LOGGER.info(f": ID {asset_id} [{ticker_database}] \tNo data from {old_last_date_print} to {end_date}")
                continue
            # Format control and prepare SQL
            df_req.index = pd.to_datetime(df_req.index).tz_localize(None)
            sql_df       = pd.DataFrame(index=pd.date_range(start=start_date, end=end_date))
            sql_df       = sql_df.join(df_req, how='left')
            sql_df       = sql_df.rename(columns={col : d_col_rename[col] for col in sql_df.columns if col in d_col_rename.keys()}) # Rename columns for which remapping exists
            sql_df       = sql_df[[col for col in sql_df.columns if col in d_col_rename.values()]] # Keep only columns that have a renaming to ensure they also exist in database
            sql_df       = sql_df.apply(pd.to_numeric) # Currently only numeric columns in database
            sql_df       = sql_df[1:].dropna(how='all') if old_last_date else sql_df # Make sure that an existing entry will not be written again to the DB
            if sql_df.empty:
                cfg.LOGGER.info(f": ID {asset_id} [{ticker_database}] \tNo data from {start_date} to {end_date}")
                # If an empty dataframe comes back for an asset that has an expiration date, that means that the data is probably not available at all anymore. In that case the database_date should be set to date_last_trading so that in the future the asset will not be tried to update again
                # If an instrument is discontinued but has no date_last_trading (e.g. EONIA Index), the date_last_trading has to be manually entered into the database (e.g. for EONIA Index: enter 2021-12-31)
                if today_date > last_trading_date:
                    cfg.LOGGER.info(f": \t\tupdating ID {asset_id} [{ticker_database}] by closing its time series with {end_date}")
                    sql_df = pd.DataFrame(index=pd.date_range(start=end_date, end=end_date), columns=fields_list)   # Keeps only the line with the last tradeable date
                else:
                    continue
            else:
                # Clean up dataframe if it actually contains data
                sql_df = sql_df.dropna(how='all')
            # Prepare for sql import
            sql_df.index.name  = 'date'
            sql_df.reset_index(level=0, inplace=True)   # Makes a regular column out of the 'Date' index column (for later operations)
            sql_df['date']     = pd.to_datetime(sql_df['date']).dt.date
            sql_df['asset_id'] = asset_id
            new_last_date      = max(sql_df['date'])
            with database:
                sql_df.to_sql('timeseries', database, index=False, if_exists='append')
            cfg.LOGGER.info(f": ID {asset_id} [{ticker_database}] \tsuccessfully updated : {new_last_date} from {old_last_date_print}")
        else:
            cfg.LOGGER.info(f": ID {asset_id} [{ticker_database}] \tis already up-to-date : {end_date}")
    # Disconnect after fetching data
    ib.disconnect()
    cfg.LOGGER.info(": SUCCESS")

def update_timeseries_generic_reversefx(skip_bloomberg=False, database=cfg.DB_ASSETS):
    cfg.LOGGER.info(": Initializing update of generic reverse-crosses time series data ... ")
    # Get data from db
    df_fx_data = pd.read_sql("SELECT * FROM update_timeseries_generic_reversefx_view;", database, index_col='asset_id') # 'Generic' means that the asset is self-created; Bloomberg generic futures tickers in that sense are not 'Generic'
    # Prepare data
    for generic_asset_id in df_fx_data.index:
        s_ticker_generic    = df_fx_data.loc[generic_asset_id, 'ticker_database']
        s_ticker_underlying = df_fx_data.loc[generic_asset_id, 'ticker_underlying']
        if skip_bloomberg and s_ticker_underlying[:2] == 'BB':
            cfg.LOGGER.info(f": ID {generic_asset_id} [{s_ticker_generic}] \t skipped (skip_bloomberg == True)")
        else:
            df_generic = pd.read_sql(sql       = f"SELECT date, PX_OPEN, PX_HIGH, PX_LOW, PX_LAST FROM database_3_timeseries_view WHERE ticker_database = '{s_ticker_generic}'",
                                     con       = cfg.DB_ASSETS,
                                     index_col = 'date')
            df_underlying = pd.read_sql(sql       = f"SELECT date, PX_OPEN, PX_HIGH, PX_LOW, PX_LAST FROM database_3_timeseries_view WHERE ticker_database = '{s_ticker_underlying}'",
                                        con       = cfg.DB_ASSETS,
                                        index_col = 'date')
            dt_date_max_generic    = None if df_generic.empty else df_generic.index.max()
            dt_date_max_underlying = None if df_underlying.empty else df_underlying.index.max()
            b_new_data_available   = True if (dt_date_max_underlying and not dt_date_max_generic) or (dt_date_max_underlying > dt_date_max_generic) else False
            # Update
            if b_new_data_available:
                sql_import_df                                              = pd.DataFrame(index=df_underlying.index, columns=['asset_id'])
                sql_import_df['asset_id']                                  = generic_asset_id
                sql_import_df                                              = sql_import_df.join(df_underlying[df_underlying.index > dt_date_max_generic]) if dt_date_max_generic else sql_import_df.join(df_underlying) # Make sure that an existing entry will not be written again to the DB
                sql_import_df[['PX_OPEN', 'PX_HIGH', 'PX_LOW', 'PX_LAST']] = [1.0, 1.0, 1.0, 1.0] if s_ticker_generic[-6:-3] == s_ticker_generic[-3:] else sql_import_df[['PX_OPEN', 'PX_HIGH', 'PX_LOW', 'PX_LAST']].pow(-1)
                # Prepare for import
                sql_import_df.reset_index(level=0, inplace=True)   # Makes a regular column out of the 'Date' index column (for later operations)
                # ticker_generic_new_df['CHG_PCT_1D'] = ticker_generic_new_df['CHG_PCT_1D'].div(100).add(1).pow(-1).sub(1).mul(100)
                with database:
                    sql_import_df.to_sql('timeseries', database, index=False, if_exists='append')
                cfg.LOGGER.info(f": ID {generic_asset_id} [{s_ticker_generic}] \tsuccessfully updated : {dt_date_max_underlying} from {dt_date_max_generic}")
            else:
                cfg.LOGGER.info(f": ID {generic_asset_id} [{s_ticker_generic}] \tis already up-to-date : {dt_date_max_generic}")
    cfg.LOGGER.info(": SUCCESS")
    
def update_timeseries_generic_eurxrates(s_ticker_eurusd='FM EURUSD', database=cfg.DB_ASSETS):
    cfg.LOGGER.info(": Initializing update of generic USD-crosses-based EUR-crosses time series data ... ")
    # Get data from db
    df_fx_data = pd.read_sql("SELECT * FROM update_timeseries_generic_eurxrates_view;", database, index_col='asset_id') # 'Generic' means that the asset is self-created; Bloomberg generic futures tickers in that sense are not 'Generic'
    l_px_cols  = ['PX_OPEN', 'PX_HIGH', 'PX_LOW', 'PX_LAST']
    for generic_asset_id in df_fx_data.index:
        s_ticker_generic    = df_fx_data.loc[generic_asset_id, 'ticker_database']
        s_ticker_underlying = df_fx_data.loc[generic_asset_id, 'ticker_underlying']
        s_priceccy_generic  = s_ticker_generic[-3:]
        s_priceccy_underlying = s_ticker_underlying[-3:]
        df_generic    = pd.read_sql(sql       = f"SELECT date, PX_OPEN, PX_HIGH, PX_LOW, PX_LAST FROM database_3_timeseries_view WHERE ticker_database = '{s_ticker_generic}'",
                                    con       = cfg.DB_ASSETS,
                                    index_col = 'date')
        df_underlying = pd.read_sql(sql       = f"SELECT date, PX_OPEN, PX_HIGH, PX_LOW, PX_LAST FROM database_3_timeseries_view WHERE ticker_database = '{s_ticker_underlying}'",
                                    con       = cfg.DB_ASSETS,
                                    index_col = 'date')
        df_eurusd     = pd.read_sql(sql = f"SELECT date, PX_OPEN, PX_HIGH, PX_LOW, PX_LAST FROM database_3_timeseries_view WHERE ticker_database = '{s_ticker_eurusd}'",
                                    con       = cfg.DB_ASSETS,
                                    index_col = 'date')
        dt_date_max_generic    = None if df_generic.empty else df_generic.index.max()
        dt_date_max_underlying = None if df_underlying.empty else df_underlying.index.max()
        dt_date_max_eurusd     = None if df_eurusd.empty else df_eurusd.index.max()
        b_new_data_available   = True if (dt_date_max_underlying and dt_date_max_eurusd and not dt_date_max_generic) or (dt_date_max_underlying > dt_date_max_generic and dt_date_max_eurusd > dt_date_max_generic) else False
        # Update
        if b_new_data_available:
            sql_import_df             = pd.DataFrame(index=df_underlying.index, columns=['asset_id'])
            sql_import_df['asset_id'] = generic_asset_id
            sql_import_df             = sql_import_df.join(df_underlying[df_underlying.index > dt_date_max_generic]) if dt_date_max_generic else sql_import_df.join(df_underlying) # Make sure that an existing entry will not be written again to the DB
            match_eurusd_df           = pd.DataFrame(index=sql_import_df.index).join(df_eurusd).ffill()
            sql_import_df[l_px_cols]  = match_eurusd_df[l_px_cols].div(sql_import_df[l_px_cols]) if s_priceccy_underlying == 'USD' else match_eurusd_df[l_px_cols].mul(sql_import_df[l_px_cols]).dropna(how='all') # Dataframe with EUR-X cross rates (EURUSD / XXXUSD or EURUSD * USDXXX)
            sql_import_df[l_px_cols]  = sql_import_df[l_px_cols].pow(-1) if s_priceccy_generic == 'EUR' else sql_import_df[l_px_cols] # Before the dataframe consisted of EURXXX prices, but if the generic asset that is being updated is a XXXEUR asset, then EURXXX needs to be reversed
            # Prepare for import
            sql_import_df.reset_index(level=0, inplace=True)   # Makes a regular column out of the 'Date' index column (for later operations)
            # ticker_generic_new_df['CHG_PCT_1D'] = ticker_generic_new_df['CHG_PCT_1D'].div(100).add(1).pow(-1).sub(1).mul(100)
            with database:
                sql_import_df.to_sql('timeseries', database, index=False, if_exists='append')
            cfg.LOGGER.info(f": ID {generic_asset_id} [{s_ticker_generic}] \tsuccessfully updated : {dt_date_max_underlying} from {dt_date_max_generic}")
        else:
            cfg.LOGGER.info(f": ID {generic_asset_id} [{s_ticker_generic}] \tis already up-to-date : {dt_date_max_generic}")
    cfg.LOGGER.info(": SUCCESS")

def update_timeseries_generic_merged(database=cfg.DB_ASSETS):
    cfg.LOGGER.info(": Initializing update of generic merged time series data ... ")
    # Get data from db
    df_data = pd.read_sql("SELECT * FROM update_timeseries_generic_merged_view;", database, index_col='asset_id') # 'Generic' means that the asset is self-created; Bloomberg generic futures tickers in that sense are not 'Generic'
    for generic_asset_id in df_data.index:
        s_ticker_base   = df_data.loc[generic_asset_id, 'ticker_underlying']
        s_ticker_act    = df_data.loc[generic_asset_id, 'ticker_datasource']
        s_ticker_merged = df_data.loc[generic_asset_id, 'ticker_database']
        df_base = pd.read_sql(sql       = f"SELECT date, PX_OPEN, PX_HIGH, PX_LOW, PX_LAST FROM database_3_timeseries_view WHERE ticker_database = '{s_ticker_base}'",
                              con       = cfg.DB_ASSETS,
                              index_col = 'date')
        df_act  = pd.read_sql(sql       = f"SELECT date, PX_OPEN, PX_HIGH, PX_LOW, PX_LAST FROM database_3_timeseries_view WHERE ticker_database = '{s_ticker_act}'",
                              con       = cfg.DB_ASSETS,
                              index_col = 'date')
        df_merged = pd.read_sql(sql       = f"SELECT date, PX_OPEN, PX_HIGH, PX_LOW, PX_LAST FROM database_3_timeseries_view WHERE ticker_database = '{s_ticker_merged}'",
                                con       = cfg.DB_ASSETS,
                                index_col = 'date')
        dt_date_max_base = None if df_base.empty else df_base.index.max()
        dt_date_max_act  = None if df_act.empty else df_act.index.max()
        dt_date_max_merged = None if df_merged.empty else df_merged.index.max()
        b_new_data_available = True if ((dt_date_max_base and dt_date_max_merged) and dt_date_max_base > dt_date_max_merged) or ((dt_date_max_act and dt_date_max_merged) and dt_date_max_act > dt_date_max_merged) or ((dt_date_max_act or dt_date_max_base) and not dt_date_max_merged) else False
        # Update
        if b_new_data_available:
            sql_import_df             = pd.DataFrame(index=df_base.index, columns=['asset_id']).join(df_base)
            sql_import_df             = pd.concat([sql_import_df, df_act[df_act.index > dt_date_max_base]]).dropna(how='all')
            sql_import_df['asset_id'] = generic_asset_id
            # Prepare for import
            sql_import_df.reset_index(level=0, inplace=True)   # Makes a regular column out of the 'Date' index column (for later operations)
            with database:
                sql_import_df.to_sql('timeseries', database, index=False, if_exists='append')
            cfg.LOGGER.info(f": ID {generic_asset_id} [{s_ticker_merged}] \tsuccessfully updated : {dt_date_max_act} from {dt_date_max_merged}")
        else:
            cfg.LOGGER.info(f": ID {generic_asset_id} [{s_ticker_merged}] \tis already up-to-date : {dt_date_max_merged}")
    cfg.LOGGER.info(": SUCCESS")
# %%
