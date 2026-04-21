import pandas as pd
import database_3_timeseries_config as cfg

PATH_EXPORT        = "D:/01_Projects/01_Trading_&_Investing/01_Python/Database/04_Analysis/database_2_update/generic_timeseries/"
CURRENCIES_DICT    = {'BB EURAUD BGN Curncy'  : 'G BB AUDEUR BGN Curncy',
                      'BB EURBRL BGN Curncy'  : 'G BB BRLEUR BGN Curncy',
                      'BB EURCAD BGN Curncy'  : 'G BB CADEUR BGN Curncy',
                      'BB EURCHF BGN Curncy'  : 'G BB CHFEUR BGN Curncy',
                      'BB EURCNY BGN Curncy'  : 'G BB CNYEUR BGN Curncy',
                      'BB EURCZK BGN Curncy'  : 'G BB CZKEUR BGN Curncy',
                      'BB EURDKK BGN Curncy'  : 'G BB DKKEUR BGN Curncy',
                      'BB EURGBP BGN Curncy'  : 'G BB GBPEUR BGN Curncy',
                      'BB EURHKD BGN Curncy'  : 'G BB HKDEUR BGN Curncy',
                      'BB EURHUF BGN Curncy'  : 'G BB HUFEUR BGN Curncy',
                      'BB EURILS BGN Curncy'  : 'G BB ILSEUR BGN Curncy',
                      'BB EURINR BGN Curncy'  : 'G BB INREUR BGN Curncy',
                      'BB EURJPY BGN Curncy'  : 'G BB JPYEUR BGN Curncy',
                      'BB EURKRW BGN Curncy'  : 'G BB KRWEUR BGN Curncy',
                      'BB EURMXN BGN Curncy'  : 'G BB MXNEUR BGN Curncy',
                      'BB EURNOK BGN Curncy'  : 'G BB NOKEUR BGN Curncy',
                      'BB EURNZD BGN Curncy'  : 'G BB NZDEUR BGN Curncy',
                      'BB EURPLN BGN Curncy'  : 'G BB PLNEUR BGN Curncy',
                      'BB EURRUB BGN Curncy'  : 'G BB RUBEUR BGN Curncy',
                      'BB EURSEK BGN Curncy'  : 'G BB SEKEUR BGN Curncy',
                      'BB EURSGD BGN Curncy'  : 'G BB SGDEUR BGN Curncy',
                      'BB EURTRY BGN Curncy'  : 'G BB TRYEUR BGN Curncy',
                      'BB EURUSD BGN Curncy'  : 'G BB USDEUR BGN Curncy',
                      'BB EURXAG CMPN Curncy' : 'G BB XAGEUR CMPN Curncy',
                      'BB EURXAU CMPN Curncy' : 'G BB XAUEUR CMPN Curncy',
                      'BB EURXPD CMPN Curncy' : 'G BB XPDEUR CMPN Curncy',
                      'BB EURXPT CMPN Curncy' : 'G BB XPTEUR CMPN Curncy',
                      'BB EURZAR BGN Curncy'  : 'G BB ZAREUR BGN Curncy',
                      'BB EURCLP BGN Curncy'  : 'G BB CLPEUR BGN Curncy',
                      'BB EURCOP BGN Curncy'  : 'G BB COPEUR BGN Curncy',
                      'BB EUREGP BGN Curncy'  : 'G BB EGPEUR BGN Curncy',
                      'BB EURIDR BGN Curncy'  : 'G BB IDREUR BGN Curncy',
                      'BB EURKWD BGN Curncy'  : 'G BB KWDEUR BGN Curncy',
                      'BB EURMYR BGN Curncy'  : 'G BB MYREUR BGN Curncy',
                      'BB EURPKR BGN Curncy'  : 'G BB PKREUR BGN Curncy',
                      'BB EURPEN BGN Curncy'  : 'G BB PENEUR BGN Curncy',
                      'BB EURPHP BGN Curncy'  : 'G BB PHPEUR BGN Curncy',
                      'BB EURQAR BGN Curncy'  : 'G BB QAREUR BGN Curncy',
                      'BB EURTWD BGN Curncy'  : 'G BB TWDEUR BGN Curncy',
                      'BB EURTHB BGN Curncy'  : 'G BB THBEUR BGN Curncy',
                      'BB EURAED BGN Curncy'  : 'G BB AEDEUR BGN Curncy'
                      }

generic_asset_id = 1000065
i                = 1
i_all            = len(CURRENCIES_DICT.keys())
for ticker_database, ticker_generic in CURRENCIES_DICT.items():
     print(f"\n{i} / {i_all}")
     print(f"{ticker_database} X {ticker_generic}")
     ticker_generic_old_df = pd.read_sql(sql       = f"SELECT date,  PX_OPEN, PX_HIGH, PX_LOW, PX_LAST FROM database_3_timeseries_view WHERE ticker_database = '{ticker_generic}'",
                                         con       = cfg.DATABASE,
                                         index_col = 'date')
     ticker_database_df = pd.read_sql(sql       = f"SELECT date,  PX_OPEN, PX_HIGH, PX_LOW, PX_LAST FROM database_3_timeseries_view WHERE ticker_database = '{ticker_database}'",
                                       con       = cfg.DATABASE,
                                       index_col = 'date')
     dt_date_max_generic_old = ticker_generic_old_df.index.max()
     dt_date_max_generic_new = ticker_database_df.index.max()
     print(f"\tGeneric Old Max Date : {dt_date_max_generic_old}")
     print(f"\tGeneric New Max Date : {dt_date_max_generic_new}")
     if dt_date_max_generic_old < dt_date_max_generic_new:
          ticker_generic_new_df                                              = ticker_database_df.copy()
          ticker_generic_new_df[['PX_OPEN', 'PX_HIGH', 'PX_LOW', 'PX_LAST']] = ticker_generic_new_df[['PX_OPEN', 'PX_HIGH', 'PX_LOW', 'PX_LAST']].pow(-1)
          # ticker_generic_new_df['CHG_PCT_1D']                                = ticker_generic_new_df['CHG_PCT_1D'].div(100).add(1).pow(-1).sub(1).mul(100)
          ticker_generic_new_df.index.rename(ticker_generic, inplace=True)
          ticker_generic_new_df.to_excel(f"{PATH_EXPORT}{generic_asset_id}.xlsx")
     else:
          ticker_generic_new_df = ticker_generic_old_df.copy()
     generic_asset_id += 1

     # Logic Check : if keys are multiplied with values in CURRENCIES_DICT, all prices should be 1 and all returns should be 0
     mult_PX_df  = ticker_database_df[['PX_OPEN', 'PX_HIGH', 'PX_LOW', 'PX_LAST']].mul(ticker_generic_new_df[['PX_OPEN', 'PX_HIGH', 'PX_LOW', 'PX_LAST']])
     # mult_RET_df = ticker_database_df['CHG_PCT_1D'].div(100).add(1).mul(ticker_generic_new_df['CHG_PCT_1D'].div(100).add(1)).sub(1)
     # Print analysis
     print(f"\tPX_min  : {round(mult_PX_df.min().min(), 2)}\n\tPX_max  : {round(mult_PX_df.max().max(), 2)}")
     # print(f"\tRET_min : {round(mult_RET_df.min().min(), 2)}\n\tRET_max : {round(mult_RET_df.max().max(), 2)}")
     i += 1
print("\nSUCCESS\n")
pass