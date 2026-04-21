'''
File: database_3_timeseries_class.py
Project: 03_Scripts
File Created: 2024-02-22 22:15:56
Author: Alexej Isaak

Last Modified: 2026-04-21 12:52:20
Modified By: Alexej Isaak

Copyright 2024 - 2025 Alexej Isaak
'''



#%% 0. Packages
# General
import os
import re
import pandas as pd
import matplotlib.pyplot as plt
from math import sqrt
from datetime import datetime
from dateutil.relativedelta import relativedelta
# Custom
import database_1_sql_functions as sqlfu
import database_3_timeseries_config as cfg
#%% 1. Class
class Time_Series:
    """
    Analyses instrument field information, plots
    """
    def __init__(self,
                 field,
                 ticker_database               = None,
                 asset_id                      = None,
                 date_start                    = None,
                 date_end                      = None,
                 currency                      = None,
                 values_only                   = False,
                 calculate_rolling_returns     = True,
                 print_status                  = True,
                 database                      = cfg.DB_ASSETS,
                 all_assets_data_df            = cfg.ALL_ASSETS_DATA_DF,
                 path_export_charts            = cfg.PATH_EXPORT_CHARTS,
                 db_timeseries_table           = cfg.DB_TIMESERIES_TABLE,
                 db_base_fields_list           = cfg.DB_BASE_FIELDS_LIST,
                 performance_fields_types_dict = cfg.PERFORMANCE_FIELDS_TYPES_DICT,
                 field_types_dict              = cfg.FIELD_TYPES_DICT,
                 rate_instruments_list         = cfg.RATE_INSTRUMENTS_LIST,
                 field_colors_dict             = cfg.FIELD_COLORS_DICT):
        # Input check
        if not ticker_database and not asset_id:
            raise ValueError("You must provide either 'ticker_database' or 'asset_id'.")
        # Inputs
        self.asset_id                      = asset_id if asset_id else all_assets_data_df[all_assets_data_df['ticker_database']==ticker_database]['asset_id'].iloc[0]
        self.ticker_database               = ticker_database if ticker_database else all_assets_data_df[all_assets_data_df['asset_id']==asset_id]['ticker_database'].iloc[0]
        self.field                         = field
        self.date_start_input              = datetime.strptime(date_start, "%Y-%m-%d") if isinstance(date_start, str) else date_start
        self.date_end_input                = datetime.strptime(date_end, "%Y-%m-%d") if isinstance(date_end, str) else date_end
        self.currency                      = currency
        self.values_only                   = values_only
        self.calculate_rolling_returns     = False if values_only else calculate_rolling_returns
        self.print_status                  = print_status
        self.database                      = database
        self.all_assets_data_df            = all_assets_data_df
        self.asset_data_df                 = all_assets_data_df[all_assets_data_df['asset_id']==self.asset_id]
        self.path_export_charts            = path_export_charts
        self.db_timeseries_table           = db_timeseries_table
        self.db_base_fields_list           = db_base_fields_list
        self.field_types_dict              = field_types_dict
        self.performance_fields_types_dict = performance_fields_types_dict
        self.rate_instruments_list         = rate_instruments_list
        self.field_colors_dict             = field_colors_dict
        # Infos
        self.exists                 = True
        self.series_type            = self.field_types_dict[self.field] if self.ticker_database not in self.rate_instruments_list else 'rate'
        self.performance_field_type = self.performance_fields_types_dict[self.field] if self.field in self.performance_fields_types_dict.keys() else f"{self.field} not in PERFORMANCE_FIELDS_TYPES_DICT!"
        self.msg_data_df_empty      = f"No data (ticker_database={self.ticker_database}, field={self.field}, date_start={self.date_start_input.strftime('%Y-%m-%d') if self.date_start_input else None}, date_end={self.date_end_input.strftime('%Y-%m-%d') if self.date_end_input else None})"
        self.msg_fx_df_empty        = f"No data to convert {self.ticker_database} | {self.field} to '{currency}'. Proceeding without FX conversion...)"
        self.msg_variable           = "Variable not yet calculated -> run: self.VARIABLE()"
        self.min                    = self.msg_variable
        self.max                    = self.msg_variable
        self.median                 = self.msg_variable
        self.mean                   = self.msg_variable
        self.var                    = self.msg_variable
        self.std                    = self.msg_variable
        # Return based infos
        if self.values_only:
            self.msg_variable                 = "Returns not calculated -> set 'values_only = False'"
            self.returns_srs                  = self.msg_variable
            self.returns_cumulative_index_srs = self.msg_variable
        self.retcum        = self.msg_variable
        self.retmin        = self.msg_variable
        self.retmax        = self.msg_variable
        self.retmedian     = self.msg_variable
        self.retamean      = self.msg_variable
        self.retgmean      = self.msg_variable
        self.retgmeanest   = self.msg_variable
        self.retameand     = self.msg_variable
        self.retgmeand     = self.msg_variable
        self.retgmeandest  = self.msg_variable
        self.retameanpa    = self.msg_variable
        self.retgmeanpa    = self.msg_variable
        self.retgmeanpaest = self.msg_variable
        self.retpctpos     = self.msg_variable
        self.retpctneg     = self.msg_variable
        self.retvar        = self.msg_variable
        self.retstd        = self.msg_variable
        self.retvard       = self.msg_variable
        self.retstdd       = self.msg_variable
        self.retvarpa      = self.msg_variable
        self.retstdpa      = self.msg_variable
        self.sr            = self.msg_variable
        self.srd           = self.msg_variable
        self.srpa          = self.msg_variable
        self.mdd           = self.msg_variable
        # Rolling return based infos
        if not self.calculate_rolling_returns:
            self.msg_variable           = "Rolling returns not calculated -> set 'values_only = False' and 'calculate_rolling_returns = True'"
            self.returns_rolling_1y_srs = self.msg_variable
        self.expretminpa    = self.msg_variable
        self.expretmaxpa    = self.msg_variable
        self.expretmedianpa = self.msg_variable
        self.expretameanpa  = self.msg_variable
        self.expretpctpospa = self.msg_variable
        self.expretpctnegpa = self.msg_variable
        self.expretvarpa    = self.msg_variable
        self.expretstdpa    = self.msg_variable
        self.expsrpa        = self.msg_variable
        self.ts_data_df     = cfg.sqlfu.select_df_from(table=self.db_timeseries_table, columns=f"date, {self.field}", where_query=f"asset_id = {self.asset_id}", index_col = 'date', database=database)
        self.ts_data_df.index = pd.to_datetime(self.ts_data_df.index)
        self.ts_data_df.dropna(inplace=True)
        self.date_min   = self.ts_data_df.index.min()
        self.date_max   = self.ts_data_df.index.max()
        self.ts_data_df = self.ts_data_df[(self.ts_data_df.index >= self.date_start_input)] if self.date_start_input else self.ts_data_df
        self.ts_data_df = self.ts_data_df[(self.ts_data_df.index <= self.date_end_input)] if self.date_end_input else self.ts_data_df
        if self.ts_data_df.empty or (self.series_type == 'rate' and self.field in ['CHG_PCT_1D', 'DAY_TO_DAY_TOT_RETURN_GROSS_DVDS', 'DAY_TO_DAY_TOT_RETURN_NET_DVDS']):
            self.exists = False
            if self.print_status:
                print(self.msg_data_df_empty)
        else:
            # Data base values
            self.asset_class_id = self.asset_data_df['asset_class_id'].iloc[0]
            self.currency_code  = self.asset_data_df['currency_code'].iloc[0]
            self.datasource_code = self.asset_data_df['datasource_code'].iloc[0]
            self.datasource_name = self.asset_data_df['datasource_name'].iloc[0]
            self.asset_name      = re.sub(r'[<>:"/\\|?*]', '-', self.asset_data_df['asset_name'].iloc[0])
            self.date_start      = self.ts_data_df.index.min()
            self.date_end        = self.ts_data_df.index.max()
            self.data_observations = len(self.ts_data_df) + 1 if self.series_type == 'return' else len(self.ts_data_df)
            self.data_days         = (self.date_end - self.date_start).days
            self.data_years        = self.data_days / 365.2425
            # Data FX conversion
            if self.currency_code == 'GBp':
                self.pence_conversion    = True
                self.currency_code       = 'GBP'
                self.ts_data_df[self.field] = self.ts_data_df[self.field].div(100)
            else:
                self.pence_conversion = False
            # NOTE : 2025-11-14: EUR-cross rate has to come either from Bloomberg, FMP or IB where for FMP only 10 EUR-cross-rates are available of which EURUSD is native and all others are generic (conversion works both directions EUR-X and X-EUR)
            if (self.currency
             and (self.currency != self.currency_code)
             and (self.currency_code != 'NaN')
             and (self.series_type != 'rate')):
                match self.datasource_code:
                    # Bloomberg
                    case 'BB':
                        self.ticker_fx = f"G BB {self.currency}{self.currency_code} BGN Curncy" if self.currency_code == 'EUR' else f"BB {self.currency}{self.currency_code} BGN Curncy"
                    # IB
                    case 'IB':
                        self.ticker_fx = f"G IB {self.currency}{self.currency_code}" if self.currency_code == 'EUR' else f"IB {self.currency}{self.currency_code}"
                    # FMP for all others
                    case _:
                        if self.currency == 'EUR':
                            self.ticker_fx = f'FM EURUSD' if self.currency_code == 'USD' else f'G FM UX EUR{self.currency_code}' # NOTE : 2025-11-14: With current FMP subscription the only native EUR-cross is EURUSD; all others are generic rates derived from EURUSD and USD-crosses ('UX')
                        else:
                            self.ticker_fx = f'FM {self.currency}{self.currency_code}'
                self.fx_asset_id = self.all_assets_data_df[self.all_assets_data_df['ticker_database']==self.ticker_fx]['asset_id'].iloc[0]
                self.field_fx    = 'CHG_PCT_1D' if self.series_type == 'return' else 'PX_LAST'  # Currency time series have only those two fields
                self.fx_df       = sqlfu.select_df_from(table=self.db_timeseries_table, columns=f"date, {self.field_fx}", where_query=f"asset_id = {self.fx_asset_id} AND date >= '{self.date_min.date()}'", index_col = 'date', database=database)
                self.fx_df       = self.fx_df.add_suffix('_FX', axis=1)
                self.fx_df.index = pd.to_datetime(self.fx_df.index)
                self.fx_df.dropna(inplace=True)
                if self.fx_df.empty:
                    print(self.msg_fx_df_empty)
                    self.ts_data_df[f"{self.field_fx}_FX"] = 0 if self.series_type == 'return' else 1
                # FX conversion
                self.ts_data_df = self.ts_data_df.join(self.fx_df)
                self.ts_data_df[f"{self.field_fx}_FX"] = self.ts_data_df[f"{self.field_fx}_FX"].fillna(0) if self.series_type == 'return' else self.ts_data_df[f"{self.field_fx}_FX"].ffill().bfill()
                self.values_srs                        = self.ts_data_df[self.field].div(100).add(1).mul(self.ts_data_df[f"{self.field_fx}_FX"].div(100).add(1).pow(-1)).sub(1).mul(100) if self.series_type == 'return' else self.ts_data_df[self.field].div(self.ts_data_df[f"{self.field_fx}_FX"])
            else:
                self.fx_df      = pd.DataFrame() # Create empty data frame if no FX conversion
                self.values_srs = self.ts_data_df[self.field]
            self.values_srs.name = self.field
            # Create daily returns series
            if self.series_type == 'return':
                self.values_srs = self.values_srs.div(100)
                if not self.values_only:
                    self.returns_srs                                                   = self.values_srs.copy()
                    self.returns_srs.loc[self.date_start - pd.tseries.offsets.BDay(1)] = 0
                    self.returns_srs.sort_index(inplace=True)
            elif self.series_type == 'rate':
                self.values_srs  = self.values_srs.div(100)
                if not self.values_only:
                    self.returns_srs = self.values_srs.div(360)
            else:
                self.values_srs = self.values_srs[self.values_srs != 0]
                if not self.values_only:
                    self.returns_srs = self.values_srs.pct_change()
                    self.returns_srs = self.returns_srs.fillna(0)
            if not self.values_only:
                self.returns_srs.name = 'RETURN'
                # Create cumulative daily returns series
                self.returns_cumulative_index_srs = self.returns_srs.add(1).cumprod()
                self.returns_cumulative_index_srs.name = 'CUMULATED_RETURN_INDEX'
                # Create daily rolling 1 year return series
                if self.calculate_rolling_returns:
                    self.returns_rolling_1y_srs = pd.Series(index=self.returns_cumulative_index_srs.index)
                    self.returns_rolling_1y_srs.name = '1_YEAR_RETURN'
                    date_rolling_end_index = -1
                    date_rolling_end       = self.returns_cumulative_index_srs.index[date_rolling_end_index]
                    date_rolling_start     = date_rolling_end - relativedelta(years=1)
                    date_rolling_min       = self.returns_cumulative_index_srs.index[0]
                    while date_rolling_start >= date_rolling_min:
                        cumulated_returns_window_srs                       = self.returns_cumulative_index_srs.loc[date_rolling_start:date_rolling_end]
                        self.returns_rolling_1y_srs.loc[date_rolling_end]  = (cumulated_returns_window_srs.iat[-1] / cumulated_returns_window_srs.iat[0]) - 1
                        date_rolling_end_index                            -= 1
                        date_rolling_end                                   = self.returns_cumulative_index_srs.index[date_rolling_end_index]
                        date_rolling_start                                 = date_rolling_end - relativedelta(years=1)
                    self.returns_rolling_1y_srs.dropna(inplace=True)
    
    ############################################
    # Values
    ############################################
    
    # Minimum value (time series step frequency, entire time frame)
    def MIN(self):
        self.min = self.values_srs.min()
        return self.min

    # Maximum value (time series step frequency, entire time frame)        
    def MAX(self):
        self.max = self.values_srs.max()
        return self.max

    # Median return (time series step frequency, entire time frame)   
    def MEDIAN(self):
        self.median = self.values_srs.median()
        return self.median

    # Mean return arithmetic (time series step frequency, entire time frame)
    def MEAN(self):
        self.mean = self.values_srs.mean()
        return self.mean

    # Variance of values (time series step frequency, entire time frame)
    def VAR(self):
        self.var = self.values_srs.var()
        return self.var

    # Standard deviation of values (time series step frequency, entire time frame)
    def STD(self):
        self.std = self.values_srs.std()
        return self.std       
            
    ############################################
    # Returns
    ############################################
    
    # Cumulated return (entire time frame)
    def RETCUM(self):
        if not self.values_only:
            self.retcum = self.returns_cumulative_index_srs.iat[-1] - 1
        return self.retcum
        
    # Minimum return (time series step frequency, entire time frame)
    def RETMIN(self):
        if not self.values_only:
            self.retmin = self.returns_srs.min()
        return self.retmin
        
    # Maximum return (time series step frequency, entire time frame)        
    def RETMAX(self):
        if not self.values_only:
            self.retmax = self.returns_srs.max()
        return self.retmax
    
    # Median return (time series step frequency, entire time frame)   
    def RETMEDIAN(self):
        if not self.values_only:
            self.retmedian = self.returns_srs.median()
        return self.retmedian
        
    # Mean return arithmetic (time series step frequency, entire time frame)
    def RETAMEAN(self):
        if not self.values_only:
            self.retamean = self.returns_srs.mean()
        return self.retamean
    
    # Mean return geometric (time series step frequency, entire time frame)
    def RETGMEAN(self):
        if not self.values_only:
            self.retgmean = self.returns_cumulative_index_srs.iat[-1] ** (1 / (self.data_observations - 1)) - 1 if self.data_observations > 1 else None
        return self.retgmean
   
    # Mean estimated return geometric (time series step frequency, entire time frame)
    def RETGMEANEST(self):
        if not self.values_only:
            self.retgmeanest = self.returns_srs.mean() - 0.5 * self.returns_srs.var()
        return self.retgmeanest
    
    # Mean return arithmetic (scaled to 1 day, entire time frame)
    def RETAMEAND(self):
        if not self.values_only:
            self.retameand = self.returns_srs.mean() * self.data_observations / self.data_days if self.data_days > 0 else None
        return self.retameand
    
    # Mean return geometric (scaled to 1 day, entire time frame)
    def RETGMEAND(self):
        if not self.values_only:
            self.retgmeand = self.returns_cumulative_index_srs.iat[-1] ** (1 / self.data_days) - 1 if self.data_days > 0 else None
        return self.retgmeand
    
    # Mean estimated return geometric (scaled to 1 day, entire time frame)
    def RETGMEANDEST(self):
        if not self.values_only:
            self.retgmeandest = (1 + self.returns_srs.mean() - 0.5 * self.returns_srs.var()) ** (self.data_observations / self.data_days) - 1 if self.data_days > 0 else None
        return self.retgmeandest
    
    # Mean return arithmetic (scaled to 1 year = 365.2425 days, entire time frame)   
    def RETAMEANPA(self):
        if not self.values_only:
            self.retameanpa = self.RETAMEAND() * 365.2425 if self.RETAMEAND() else None
        return self.retameanpa
    
    # Mean return geometric (scaled to 1 year = 365.2425 days, entire time frame)   
    def RETGMEANPA(self):
        if not self.values_only:
            self.retgmeanpa = self.returns_cumulative_index_srs.iat[-1] ** (1 / self.data_years) - 1 if self.data_years > 0 else None
        return self.retgmeanpa
    
    # Mean estimated return geometric (scaled to 1 day, entire time frame)
    def RETGMEANPAEST(self):
        if not self.values_only:
            self.retgmeanpaest = (1 + self.returns_srs.mean() - 0.5 * self.returns_srs.var()) ** (self.data_observations / self.data_days * 365.2425) - 1 if self.data_days > 0 else None
        return self.retgmeanpaest
    
    # Expected minimum return (1Y frequency, rolling daily)
    def EXPRETMINPA(self):
        if self.calculate_rolling_returns:
            self.expretminpa = self.returns_rolling_1y_srs.min()
        return self.expretminpa
    
    # Expected maximum return (1Y frequency, rolling daily)
    def EXPRETMAXPA(self):
        if self.calculate_rolling_returns:
            self.expretmaxpa = self.returns_rolling_1y_srs.max()
        return self.expretmaxpa
    
    # Expected median return (1Y frequency, rolling daily)
    def EXPRETMEDIANPA(self):
        if self.calculate_rolling_returns:
            self.expretmedianpa = self.returns_rolling_1y_srs.median()
        return self.expretmedianpa
    
    # Expected mean return arithmetic (1Y frequency, rolling daily)
    def EXPRETAMEANPA(self):
        if self.calculate_rolling_returns:
            self.expretameanpa = self.returns_rolling_1y_srs.mean()
        return self.expretameanpa
    
    # % Positive returns (time series step frequency, entire time frame)
    def RETPCTPOS(self):
        if not self.values_only:
            self.retpctpos = len(self.returns_srs.loc[self.returns_srs > 0]) / len(self.returns_srs) if len(self.returns_srs) > 0 else None
        return self.retpctpos
    
    # % Negative returns(time series step frequency, entire time frame) 
    def RETPCTNEG(self):
        if not self.values_only:
            self.retpctneg = len(self.returns_srs.loc[self.returns_srs < 0]) / len(self.returns_srs) if len(self.returns_srs) > 0 else None
        return self.retpctneg
    
    # % Positive returns (1Y frequency, rolling daily)
    def EXPRETPCTPOSPA(self):
        if self.calculate_rolling_returns:
            self.expretpctpospa = len(self.returns_rolling_1y_srs.loc[self.returns_rolling_1y_srs > 0]) / len(self.returns_rolling_1y_srs) if len(self.returns_rolling_1y_srs) > 0 else None
        return self.expretpctpospa
    
    # % Negative returns (1Y frequency, rolling daily)
    def EXPRETPCTNEGPA(self):
        if self.calculate_rolling_returns:
            self.expretpctnegpa = len(self.returns_rolling_1y_srs.loc[self.returns_rolling_1y_srs < 0]) / len(self.returns_rolling_1y_srs) if len(self.returns_rolling_1y_srs) > 0 else None
        return self.expretpctnegpa
    
    ############################################
    # Volatilities
    ############################################
    
    # Variance of returns (time series step frequency, entire time frame)
    def RETVAR(self):
        if not self.values_only:
            self.retvar = self.returns_srs.var()
        return self.retvar
        
    # Standard deviation of returns (time series step frequency, entire time frame)
    def RETSTD(self):
        if not self.values_only:
            self.retstd = self.returns_srs.std()
        return self.retstd
    
    # Variance of returns (scaled to 1 day, entire time frame)
    def RETVARD(self):
        if not self.values_only:
            self.retvard = self.returns_srs.var() * self.data_observations / self.data_days if self.data_days > 0 else None
        return self.retvard
    
    # Standard deviation of returns (scaled to 1 day, entire time frame)
    def RETSTDD(self):
        if not self.values_only:
            self.retstdd = self.returns_srs.std() * sqrt(self.data_observations / self.data_days) if self.data_days > 0 else None
        return self.retstdd
    
    # Variance of returns (scaled to 1 year = 365.2425 days, entire time frame)
    def RETVARPA(self):
        if not self.values_only:
            self.retvarpa = self.RETVARD() * 365.2425 if self.RETVARD() else None
        return self.retvarpa
    
    # Standard deviation of returns (scaled to 1 year = 365.2425 days, entire time frame)
    def RETSTDPA(self):
        if not self.values_only:
            self.retstdpa = self.RETSTDD() * sqrt(365.2425) if self.RETSTDD() else None
        return self.retstdpa
    
    # Expected variance of returns (based on daily series of 1 year rolling returns, entire time frame)
    def EXPRETVARPA(self):
        if self.calculate_rolling_returns:
            self.expretvarpa = self.returns_rolling_1y_srs.var()
        return self.expretvarpa
    
    # Expected standard deviation of returns (based on daily series of 1 year rolling returns, entire time frame)
    def EXPRETSTDPA(self):
        if self.calculate_rolling_returns:
            self.expretstdpa = self.returns_rolling_1y_srs.std()
        return self.expretstdpa
    
    ############################################
    # Sharpe Ratios
    ############################################
    '''
    Assumption: rf = 0, interpretation = "How many STDs is the asset away from making 0% return in the given time period?"
    '''
    # Sharpe Ratio (time series step frequency, entire time frame)
    def SR(self):
        if not self.values_only:
            self.sr = self.RETAMEAN() / self.RETSTD() if self.RETSTD() and self.RETSTD() > 0 else None
        return self.sr
    
    # Sharpe Ratio (scaled to 1 day, entire time frame)
    def SRD(self):
        if not self.values_only:
            self.srd = self.RETAMEAND() / self.RETSTDD() if self.RETSTDD() and self.RETSTDD() > 0 else None
        return self.srd
    
    # Sharpe Ratio (scaled to 1 year = 365.2425 days, entire time frame)
    def SRPA(self):
        if not self.values_only:
            self.srpa = self.RETAMEANPA() / self.RETSTDPA() if self.RETSTDPA() and self.RETSTDPA() > 0 else None
        return self.srpa
    
    # Expected Sharpe Ratio (based on daily series of 1 year rolling returns, entire time frame)
    def EXPSRPA(self):
        if self.calculate_rolling_returns:
            self.expsrpa = self.EXPRETAMEANPA() / self.EXPRETSTDPA() if self.EXPRETSTDPA() and self.EXPRETSTDPA() > 0 else None
        return self.expsrpa
    
    ############################################
    # Drawdowns
    ############################################
    
    # Maximum drawdown   
    def MDD(self):
        if not self.values_only:
            self.drawdowns_srs = self.returns_cumulative_index_srs.div(self.returns_cumulative_index_srs.cummax()).sub(1)
            self.mdd           = self.drawdowns_srs.min()
        return self.mdd
    
    ############################################
    # Plotting
    ############################################
    
    # Plot return distribution (time series step frequency) 
    def PLOT_RETHIST(self):
        if not self.values_only:
            self.returns_srs.plot.hist(bins=100, alpha=0.5)
            plt.show()
        else:
            print("Returns not calculated -> set 'values_only = False'")
    
     # Plot return distribution (1Y frequency, rolling daily) 
    def PLOT_EXPRETPAHIST(self):
        if self.calculate_rolling_returns:
            self.returns_rolling_1y_srs.plot.hist(bins=100, alpha=0.5)
            plt.show()
        else:
            print("Rolling returns not calculated -> set 'values_only = False' and 'calculate_rolling_returns = True'")
            
    # Plot time series 
    def PLOT(self):
        if not self.exists:
            print(f"Plotting not possible due to missing data (ticker_database={self.ticker_database}, field={self.field}, date_start={self.date_start_input.strftime('%Y-%m-%d') if self.date_start_input else None}, date_end={self.date_end_input.strftime('%Y-%m-%d') if self.date_end_input else None})")
        else:    
            #%%##############################################################################################################################################################################################################################################################
            # 0. PACKAGES
            #################################################################################################################################################################################################################################################################
            import webbrowser
            from bokeh.layouts import column
            from bokeh.models import ColumnDataSource, RangeTool, HoverTool, BoxEditTool, Label, NumeralTickFormatter, DatetimeTickFormatter, PointDrawTool, FreehandDrawTool
            from bokeh.models.widgets import DataTable, TableColumn, DateFormatter, NumberFormatter, StringFormatter
            from bokeh.plotting import figure, save
            #%%##############################################################################################################################################################################################################################################################
            # 1. VALUES
            #################################################################################################################################################################################################################################################################
            if self.values_only or (not self.values_only and not self.calculate_rolling_returns):
                if not self.values_only and not self.calculate_rolling_returns:
                    print("Parameter 'values_only = False' but rolling returns not calculated -> set 'values_only = False' and 'calculate_rolling_returns = True' to plot performance. Plotting values...")
                # VALUES - PARAMETERS #######################################################################################################################################################################################################################################
                # Settings for size 28" Samsung monitor in MSEdge so that 3 charts are filling the screen and table is below: width = 2100, height = 1080
                width_charts_column_1 = 2100
                width_tables_column_1 = 1225
                height_row_1          = 625
                height_row_2          = 225
                height_row_3          = 200
                # VALUES - DATA #############################################################################################################################################################################################################################################
                # VALUES - DATA : General
                glyph_color           = self.field_colors_dict[self.field]
                # chart_title           = f"[{self.asset_id}]\n[{self.asset_superclass}]\n[{self.ticker_database}]\n[{self.field}]\n{self.asset_name}"
                chart_title           = f"[{self.asset_id}]\n[{self.ticker_database}]\n[{self.field}]\n{self.asset_name}"
                file_title            = f"{datetime.today().strftime('%Y-%m-%d')}_Single_Timeseries_{self.ticker_database}_{self.field}"
                chart_instrument_name = f"{self.ticker_database} [{self.field}]"
                values_data_df        = pd.DataFrame(self.values_srs)
                # VALUES - DATA : Chart Value
                chart_distance_maxmin_y = values_data_df.max().max() - values_data_df.min().min()
                chart_data              = ColumnDataSource(data=values_data_df)
                chart_y_min             = values_data_df.min().min() - 0.25 * chart_distance_maxmin_y 
                chart_y_max             = values_data_df.max().max() + 0.25 * chart_distance_maxmin_y
                # VALUES - DATA : Chart Table
                chart_table_df                                         = pd.DataFrame(index=[chart_instrument_name])
                chart_table_df.index.name                              = 'Instrument'
                chart_table_df.at[chart_instrument_name, 'DATE_START'] = self.date_start.date()
                chart_table_df.at[chart_instrument_name, 'DATE_END']   = self.date_end.date()
                chart_table_df.at[chart_instrument_name, 'MIN']        = self.MIN()
                chart_table_df.at[chart_instrument_name, 'MAX']        = self.MAX()
                chart_table_df.at[chart_instrument_name, 'MEDIAN']     = self.MEDIAN()
                chart_table_df.at[chart_instrument_name, 'MEAN']       = self.MEAN()
                chart_table_df.at[chart_instrument_name, 'STD']        = self.STD()
                chart_table_df.at[chart_instrument_name, 'DATE_MIN']   = self.date_min.date()
                chart_table_df.at[chart_instrument_name, 'DATE_MAX']   = self.date_max.date()
                chart_table_df                                         = chart_table_df.reset_index()
                chart_table_data                                       = ColumnDataSource(chart_table_df)
                chart_table_columns                                    = [TableColumn(field="Instrument", title="Instrument", formatter=StringFormatter(font_style='bold', text_align='center')),
                                                                        TableColumn(field="DATE_START", title="DATE_START", formatter=DateFormatter(text_align='center')),
                                                                        TableColumn(field="DATE_END", title="DATE_END", formatter=DateFormatter(text_align='center')),
                                                                        TableColumn(field="MIN", title="MIN", formatter=NumberFormatter(format=",.00", text_align='center') if self.series_type == 'value' else NumberFormatter(format=",.00%", text_align='center')),
                                                                        TableColumn(field="MAX", title="MAX", formatter=NumberFormatter(format=",.00", text_align='center') if self.series_type == 'value' else NumberFormatter(format=",.00%", text_align='center')),
                                                                        TableColumn(field="MEDIAN", title="MEDIAN", formatter=NumberFormatter(format=",.00", text_align='center') if self.series_type == 'value' else NumberFormatter(format=",.00%", text_align='center')),
                                                                        TableColumn(field="MEAN", title="MEAN", formatter=NumberFormatter(format=",.00", text_align='center') if self.series_type == 'value' else NumberFormatter(format=",.00%", text_align='center')),
                                                                        TableColumn(field="STD", title="STD", formatter=NumberFormatter(format=",.00", text_align='center') if self.series_type == 'value' else NumberFormatter(format=",.00%", text_align='center')),
                                                                        TableColumn(field="DATE_MIN", title="DATE_MIN", formatter=DateFormatter(text_align='center')),
                                                                        TableColumn(field="DATE_MAX", title="DATE_MAX", formatter=DateFormatter(text_align='center'))]
                # VALUES - FIGURES ##########################################################################################################################################################################################################################################
                # VALUES - FIGURES : Chart Main
                chart_main = figure(width            = width_charts_column_1,
                                    height           = height_row_1,
                                    sizing_mode      = 'fixed',
                                    title            = chart_title,
                                    y_axis_label     = self.field,
                                    x_axis_type      = 'datetime',
                                    x_range          = (self.values_srs.index[0], self.values_srs.index[-1]),
                                    y_range          = (chart_y_min, chart_y_max),
                                    tools            = "pan, crosshair, wheel_zoom, ywheel_zoom, reset, save",
                                    active_drag      = 'pan',
                                    active_scroll    = 'wheel_zoom',
                                    active_tap       = None,
                                    active_inspect   = 'auto',
                                    active_multi     = None,
                                    toolbar_location = 'left')
                # VALUES - FIGURES : Chart Secondary
                chart_secondary = figure(width            = width_charts_column_1,
                                        height           = height_row_2,
                                        sizing_mode      = 'fixed',
                                        y_axis_label     =  self.field,
                                        x_axis_type      = 'datetime',
                                        y_range          = (chart_y_min, chart_y_max),
                                        tools            = "pan, wheel_zoom, ywheel_zoom, reset, save",
                                        active_drag      = None,
                                        active_scroll    = None,
                                        active_tap       = None,
                                        active_inspect   = 'auto',
                                        active_multi     = None,
                                        toolbar_location = 'left')
                # VALUES - FIGURES : Chart Table
                chart_table = DataTable(source         = chart_table_data,
                                        columns        = chart_table_columns,
                                        width          = width_tables_column_1,
                                        height         = height_row_3,
                                        sizing_mode    = 'fixed',
                                        index_header   = 'Instrument',
                                        index_position = None)
                # VALUES - FORMAT ###########################################################################################################################################################################################################################################
                # VALUES - FORMAT : Chart Main
                chart_main.xaxis.formatter                 = DatetimeTickFormatter(days = '%Y-%m-%d', months = '%Y-%m')
                chart_main.yaxis.formatter                 = NumeralTickFormatter(format=',.00') if self.series_type == 'value' else NumeralTickFormatter(format=',.00%')
                chart_main.title.text_color                = glyph_color
                chart_main.title.text_font_size            = '15px'
                chart_main.yaxis.axis_label_text_font_size = '9px'
                # VALUES - FORMAT : Chart Secondary
                chart_secondary.xaxis.formatter                 = DatetimeTickFormatter(days = '%Y-%m-%d', months = '%Y-%m')
                chart_secondary.yaxis.formatter                 = NumeralTickFormatter(format=',.00') if self.series_type == 'value' else NumeralTickFormatter(format=',.00%')
                chart_secondary.yaxis.axis_label_text_font_size = '9px'
                # VALUES - GLYPHS ###########################################################################################################################################################################################################################################
                # VALUES - GLYPHS : Chart Main
                chart_main_line = chart_main.line(x='date', y=self.field, source=chart_data, line_width=2, line_alpha=1, color=glyph_color, legend_label=f"{chart_instrument_name}") if self.exists else None
                # VALUES - GLYPHS : Chart Secondary
                chart_secondary_line = chart_secondary.line(x='date', y=self.field, source=chart_data, line_width=2, line_alpha=1, color=glyph_color) if self.exists else None
                # VALUES - ANNOTATIONS ######################################################################################################################################################################################################################################
                # VALUES - ANNOTATIONS : Chart Value
                chart_main_annotation = Label(x=self.values_srs.index.max(), y=self.values_srs.iat[-1], text=f"{self.values_srs.iat[-1]:,.2f}" if self.series_type == 'value' else f"{self.values_srs.iat[-1]:,.2%}", x_offset=3, text_font_style='bold', text_font_size='10pt', text_color=glyph_color) if self.exists else None
                chart_main.add_layout(chart_main_annotation, 'right') if self.exists else None
                # VALUES - ANNOTATIONS : Chart Secondary
                chart_secondary_annotation_max  = Label(x=values_data_df[self.field].idxmax(), y=values_data_df[self.field].max(), text=f"{values_data_df[self.field].max():,.2f}" if self.series_type == 'value' else f"{values_data_df[self.field].max():,.2%}", x_offset=3, y_offset=10, text_font_style='normal', text_font_size='8pt', text_color='green')
                chart_secondary_annotation_min  = Label(x=values_data_df[self.field].idxmin(), y=values_data_df[self.field].min(), text=f"{values_data_df[self.field].min():,.2f}" if self.series_type == 'value' else f"{values_data_df[self.field].min():,.2%}", x_offset=3, y_offset=-10, text_font_style='normal', text_font_size='8pt', text_color='red')
                chart_secondary_annotation_last = Label(x=values_data_df[self.field].index[-1], y=values_data_df[self.field].iat[-1], text=f"{values_data_df[self.field].iat[-1]:,.2f}" if self.series_type == 'value' else f"{values_data_df[self.field].iat[-1]:,.2%}", x_offset=3, text_font_style='normal', text_font_size='8pt', text_color=glyph_color)
                chart_secondary.add_layout(chart_secondary_annotation_max, 'above')
                chart_secondary.add_layout(chart_secondary_annotation_min, 'below')
                chart_secondary.add_layout(chart_secondary_annotation_last, 'right')
                # VALUES - LEGEND ###########################################################################################################################################################################################################################################
                # VALUES - LEGEND : Chart Main
                chart_main.legend.location              = 'top_left'
                chart_main.legend.click_policy          = 'hide'
                chart_main.legend.glyph_width           = 75
                chart_main.legend.label_text_font_size  = '12px'
                chart_main.legend.label_text_font_style = 'bold'
                chart_main.legend.background_fill_color = glyph_color
                chart_main.legend.background_fill_alpha = 0.05
                # VALUES - TOOLS ############################################################################################################################################################################################################################################
                # VALUES - TOOLS : Chart Main
                chart_main_hovertool                     = HoverTool(tooltips   = [('Date', '@date{%F}'),
                                                                                (f"{self.ticker_database} [{self.field}]", f"@{self.field}"+"{,.00}" if self.series_type == 'value' else f"@{self.field}"+"{,.00%}")],
                                                                    formatters = {'@date': 'datetime'},
                                                                    renderers  = [chart_main_line],
                                                                    mode       = 'vline') if self.exists else None
                chart_main_freehand_renderer             = chart_main.multi_line(line_width=4, color=glyph_color, alpha=0.5)
                chart_main_freehanddrawtool              = FreehandDrawTool(renderers=[chart_main_freehand_renderer], num_objects=20)
                chart_main_point_renderer                = chart_main.scatter(color=glyph_color)
                chart_main_pointdrawtool                 = PointDrawTool(renderers=[chart_main_point_renderer], empty_value='black')
                chart_main_box_renderer                  = chart_main.rect(line_color=glyph_color, line_width=1, fill_color=glyph_color, fill_alpha=0.05)
                chart_main_boxedittool                   = BoxEditTool(renderers=[chart_main_box_renderer])
                chart_main_range_tool                    = RangeTool(x_range=chart_main.x_range)
                chart_main_range_tool.overlay.fill_color = glyph_color
                chart_main_range_tool.overlay.fill_alpha = 0.05
                for tool in [chart_main_hovertool, chart_main_boxedittool, chart_main_pointdrawtool, chart_main_freehanddrawtool]:
                    if tool:
                        chart_main.add_tools(tool)
                # VALUES - TOOLS : Chart Secondary
                chart_secondary_hovertool = HoverTool(tooltips   = [('Date', '@date{%F}'),
                                                                    (f"{chart_instrument_name}", f"@{self.field}"+"{,.00}" if self.series_type == 'value' else f"@{self.field}"+"{,.00%}")],
                                                      formatters = {'@date': 'datetime'},
                                                      renderers  = [chart_secondary_line],
                                                      mode       = 'vline')
                chart_secondary.add_tools(chart_main_range_tool, chart_secondary_hovertool)
                # VALUES - EXECUTE ##########################################################################################################################################################################################################################################
                self.path_file_export = self.path_export_charts + ''
                if not os.path.isdir(self.path_file_export):
                    os.makedirs(self.path_file_export)
                save(column(chart_main, chart_secondary, chart_table), filename=f"{self.path_file_export}/{file_title}.html", title=f"{file_title}", resources="cdn")
                webbrowser.open_new_tab(f"{self.path_file_export}/{file_title}.html")
            #%%##############################################################################################################################################################################################################################################################
            # 2. PERFORMANCE
            #################################################################################################################################################################################################################################################################
            else:
                # PERFORMANCE - PACKAGES ####################################################################################################################################################################################################################################
                import math
                # PERFORMANCE - PARAMETERS ##################################################################################################################################################################################################################################
                # Settings for size 28" Samsung monitor in MSEdge so that 3 charts are filling the screen and table is below: width = 2100, height = 1080
                width_charts_column_1 = 2100
                width_tables_column_1 = 2100
                height_row_1          = 625
                height_row_2          = 225
                height_row_3          = 225
                height_row_4          = 200
                # PERFORMANCE - FUNCTIONS ###################################################################################################################################################################################################################################
                def find_chart_index_yc_min_log(chart_index_y_min):
                    if chart_index_y_min == 0:
                        chart_index_yc_min_log = 0
                    else:
                        zero_count = 0
                        while int(chart_index_y_min) == 0:
                            zero_count += 1
                            chart_index_y_min *= 10
                        chart_index_yc_min_log = 10 ** (-zero_count)
                    return chart_index_yc_min_log
                # PERFORMANCE - DATA #######################################################################################################################################################################################################################################
                # PERFORMANCE - DATA : General
                glyph_color           = self.field_colors_dict[self.field]
                # chart_title           = f"[{self.asset_id}]\n[{self.asset_superclass}]\n[{self.ticker_database}]\n[{self.field}]\n{self.asset_name}"
                chart_title           = f"[{self.asset_id}]\n[{self.ticker_database}]\n[{self.field}]\n{self.asset_name}"
                file_title            = f"{datetime.today().strftime('%Y-%m-%d')}_Single_Performance_{self.ticker_database}_{self.field}"
                chart_instrument_name = f"{self.ticker_database} [{self.field}]"
                index_data_df         = pd.DataFrame(self.returns_cumulative_index_srs)
                value_data_df         = pd.DataFrame(self.values_srs)
                return_data_df        = pd.DataFrame(self.returns_srs)
                # PERFORMANCE - DATA : Chart Index
                chart_index_data       = ColumnDataSource(data=index_data_df)
                chart_index_y_min      = self.returns_cumulative_index_srs.min()
                chart_index_y_max      = self.returns_cumulative_index_srs.max()
                chart_index_yc_min_log = find_chart_index_yc_min_log(chart_index_y_min)
                chart_index_yc_max_log = 10 ** max(1, math.floor(math.log10(chart_index_y_max)) + 1)
                # PERFORMANCE - DATA : Chart Value
                if self.series_type != 'return':
                    chart_value_distance_maxmin_y = value_data_df.max().max() - value_data_df.min().min()
                    chart_value_data              = ColumnDataSource(data=value_data_df)
                    chart_value_y_min             = value_data_df.min().min() - 0.25 * chart_value_distance_maxmin_y 
                    chart_value_y_max             = value_data_df.max().max() + 0.25 * chart_value_distance_maxmin_y
                # PERFORMANCE - DATA : Chart Returns
                chart_value_returns_distance_maxmin_y = self.returns_srs.max() - self.returns_srs.min()
                chart_value_returns_data              = ColumnDataSource(data=return_data_df)
                chart_value_returns_y_min             = self.returns_srs.min() - 0.25 * chart_value_returns_distance_maxmin_y 
                chart_value_returns_y_max             = self.returns_srs.max() + 0.25 * chart_value_returns_distance_maxmin_y
                # PERFORMANCE - DATA : Chart Table
                chart_table_df                                             = pd.DataFrame(index=[chart_instrument_name])
                chart_table_df.index.name                                  = 'Instrument'
                chart_table_df.at[chart_instrument_name, 'DATE_START']     = self.date_start.date()
                chart_table_df.at[chart_instrument_name, 'DATE_END']       = self.date_end.date()
                chart_table_df.at[chart_instrument_name, 'RETCUM']         = self.RETCUM()
                chart_table_df.at[chart_instrument_name, 'MDD']            = self.MDD()
                chart_table_df.at[chart_instrument_name, 'RETGMEANPA']     = self.RETGMEANPA()
                chart_table_df.at[chart_instrument_name, 'EXPRETAMEANPA']  = self.EXPRETAMEANPA()
                chart_table_df.at[chart_instrument_name, 'EXPRETSTDPA']    = self.EXPRETSTDPA()
                chart_table_df.at[chart_instrument_name, 'EXPSRPA']        = self.EXPSRPA()
                chart_table_df.at[chart_instrument_name, 'SRPA']           = self.SRPA()
                chart_table_df.at[chart_instrument_name, 'RETMIN']         = self.RETMIN()
                chart_table_df.at[chart_instrument_name, 'RETMAX']         = self.RETMAX()
                chart_table_df.at[chart_instrument_name, 'RETPCTPOS']      = self.RETPCTPOS()
                chart_table_df.at[chart_instrument_name, 'RETPCTNEG']      = self.RETPCTNEG()
                chart_table_df.at[chart_instrument_name, 'EXPRETPCTPOSPA'] = self.EXPRETPCTPOSPA()
                chart_table_df.at[chart_instrument_name, 'EXPRETPCTNEGPA'] = self.EXPRETPCTNEGPA()
                chart_table_df.at[chart_instrument_name, 'DATE_MIN']       = self.date_min.date()
                chart_table_df.at[chart_instrument_name, 'DATE_MAX']       = self.date_max.date()
                chart_table_df                                             = chart_table_df.reset_index()
                chart_table_data                                           = ColumnDataSource(chart_table_df)
                chart_table_columns                                        = [TableColumn(field='Instrument', title='Instrument', formatter=StringFormatter(font_style='bold', text_align='center')),
                                                                             TableColumn(field='DATE_START', title='DATE_START', formatter=DateFormatter(text_align='center')),
                                                                             TableColumn(field='DATE_END', title='DATE_END', formatter=DateFormatter(text_align='center')),
                                                                             TableColumn(field='RETCUM', title='RETCUM', formatter=NumberFormatter(format=',.00%', text_align='center')),
                                                                             TableColumn(field='MDD', title='MDD', formatter=NumberFormatter(format=',.00%', text_align='center')),
                                                                             TableColumn(field='RETGMEANPA', title='RETGMEANPA', formatter=NumberFormatter(format=',.00%', text_align='center')),
                                                                             TableColumn(field='EXPRETAMEANPA', title='EXPRETAMEANPA', formatter=NumberFormatter(format=',.00%', text_align='center')),
                                                                             TableColumn(field='EXPRETSTDPA', title='EXPRETSTDPA', formatter=NumberFormatter(format=',.00%', text_align='center')),
                                                                             TableColumn(field='EXPSRPA', title='EXPSRPA', formatter=NumberFormatter(format=',.00', text_align='center')),
                                                                             TableColumn(field='SRPA', title='SRPA', formatter=NumberFormatter(format=',.00', text_align='center')),
                                                                             TableColumn(field='RETMIN', title='RETMIN', formatter=NumberFormatter(format=',.00%', text_align='center')),
                                                                             TableColumn(field='RETMAX', title='RETMAX', formatter=NumberFormatter(format=',.00%', text_align='center')),
                                                                             TableColumn(field='RETPCTPOS', title='RETPCTPOS', formatter=NumberFormatter(format='0%', text_align='center')),
                                                                             TableColumn(field='RETPCTNEG', title='RETPCTNEG', formatter=NumberFormatter(format='0%', text_align='center')),
                                                                             TableColumn(field='EXPRETPCTPOSPA', title='EXPRETPCTPOSPA', formatter=NumberFormatter(format='0%', text_align='center')),
                                                                             TableColumn(field='EXPRETPCTNEGPA', title='EXPRETPCTNEGPA', formatter=NumberFormatter(format='0%', text_align='center')),
                                                                             TableColumn(field='DATE_MIN', title='DATE_MIN', formatter=DateFormatter(text_align='center')),
                                                                             TableColumn(field='DATE_MAX', title='DATE_MAX', formatter=DateFormatter(text_align='center'))]
                # PERFORMANCE - FIGURES ####################################################################################################################################################################################################################################
                # PERFORMANCE - FIGURES : Chart Index
                chart_index = figure(width           = width_charts_column_1,
                                    height           = height_row_1,
                                    sizing_mode      = 'fixed',
                                    title            = chart_title,
                                    y_axis_label     = 'Cumulated Return Index',
                                    x_axis_type      = 'datetime',
                                    y_axis_type      = 'log',
                                    x_range          = (self.returns_cumulative_index_srs.index[0], self.returns_cumulative_index_srs.index[-1]),
                                    y_range          = (chart_index_yc_min_log, chart_index_yc_max_log),
                                    tools            = "pan, crosshair, wheel_zoom, ywheel_zoom, reset, save",
                                    active_drag      = 'pan',
                                    active_scroll    = 'wheel_zoom',
                                    active_tap       = None,
                                    active_inspect   = 'auto',
                                    active_multi     = None,
                                    toolbar_location = 'left')
                # PERFORMANCE - FIGURES : Chart Value
                if self.series_type != 'return':
                    chart_value = figure(width            = width_charts_column_1,
                                        height           = height_row_2,
                                        sizing_mode      = 'fixed',
                                        y_axis_label     =  self.field,
                                        x_axis_type      = 'datetime',
                                        y_range          = (chart_value_y_min, chart_value_y_max),
                                        tools            = "pan, wheel_zoom, ywheel_zoom, reset, save",
                                        active_drag      = None,
                                        active_scroll    = None,
                                        active_tap       = None,
                                        active_inspect   = 'auto',
                                        active_multi     = None,
                                        toolbar_location = 'left')
                # PERFORMANCE - FIGURES : Chart Returns
                chart_returns = figure(width            = width_charts_column_1,
                                    height           = height_row_3,
                                    sizing_mode      = 'fixed',
                                    y_axis_label     = 'Return',
                                    x_axis_type      = 'datetime',
                                    y_range          = (chart_value_returns_y_min, chart_value_returns_y_max),
                                    tools            = "pan, wheel_zoom, ywheel_zoom, reset, save",
                                    active_drag      = None,
                                    active_scroll    = None,
                                    active_tap       = None,
                                    active_inspect   = 'auto',
                                    active_multi     = None,
                                    toolbar_location = 'left')
                # PERFORMANCE - FIGURES : Chart Table
                chart_table = DataTable(source         = chart_table_data,
                                        columns        = chart_table_columns,
                                        width          = width_tables_column_1,
                                        height         = height_row_4,
                                        sizing_mode    = 'fixed',
                                        index_header   = 'Instrument',
                                        index_position = None)
                # PERFORMANCE - FORMAT #####################################################################################################################################################################################################################################
                # PERFORMANCE - FORMAT : Chart Index
                chart_index.xaxis.formatter                 = DatetimeTickFormatter(days = '%Y-%m-%d', months = '%Y-%m')
                chart_index.yaxis.formatter                 = NumeralTickFormatter(format=',.00')
                chart_index.title.text_color                = glyph_color
                chart_index.title.text_font_size            = '15px'
                chart_index.yaxis.axis_label_text_font_size = '9px'
                # PERFORMANCE - FORMAT : Chart Value
                if self.series_type != 'return':
                    chart_value.xaxis.formatter                 = DatetimeTickFormatter(days = '%Y-%m-%d', months = '%Y-%m')
                    chart_value.yaxis.formatter                 = NumeralTickFormatter(format=',.00%') if self.series_type == 'rate' else NumeralTickFormatter(format=',.00')
                    chart_value.yaxis.axis_label_text_font_size = '9px'
                # PERFORMANCE - FORMAT : Chart Returns
                chart_returns.xaxis.formatter                 = DatetimeTickFormatter(days = '%Y-%m-%d', months = '%Y-%m')
                chart_returns.yaxis.formatter                 = NumeralTickFormatter(format=',.00%')
                chart_returns.yaxis.axis_label_text_font_size = '9px'
                # PERFORMANCE - GLYPHS #####################################################################################################################################################################################################################################
                # PERFORMANCE - GLYPHS : Chart Index
                chart_index_line = chart_index.line(x='date', y='CUMULATED_RETURN_INDEX', source=chart_index_data, line_width=2, line_alpha=1, color=glyph_color, legend_label=f"{chart_instrument_name}") if self.exists else None
                # PERFORMANCE - GLYPHS : Chart Value
                if self.series_type != 'return':
                    chart_value_line = chart_value.line(x='date', y=self.field, source=chart_value_data, line_width=2, line_alpha=1, color=glyph_color)
                # PERFORMANCE - GLYPHS : Chart Returns
                chart_returns_retbars = chart_returns.vbar(x='date', top='RETURN', width=2, source=chart_value_returns_data, color=glyph_color)
                chart_returns_retline = chart_returns.line(x='date', y='RETURN', source=chart_value_returns_data, color=glyph_color, line_alpha=0)
                # PERFORMANCE - ANNOTATIONS ################################################################################################################################################################################################################################
                # PERFORMANCE - ANNOTATIONS : Chart Index
                chart_index_annotation = Label(x=self.returns_cumulative_index_srs.index.max(), y=self.returns_cumulative_index_srs.iat[-1], text=f"{self.returns_cumulative_index_srs.iat[-1]:,.2f}", x_offset=3, text_font_style='bold', text_font_size='10pt', text_color=glyph_color) if self.exists else None
                chart_index.add_layout(chart_index_annotation, 'right') if self.exists else None
                # PERFORMANCE - ANNOTATIONS : Chart Value
                if self.series_type != 'return':
                    chart_value_annotation_max  = Label(x=value_data_df[self.field].idxmax(), y=value_data_df[self.field].max(), text=f"{value_data_df[self.field].max():,.2%}" if self.series_type == 'rate' else f"{value_data_df[self.field].max():,.2f}", x_offset=3, y_offset=10, text_font_style='normal', text_font_size='8pt', text_color='green')
                    chart_value_annotation_min  = Label(x=value_data_df[self.field].idxmin(), y=value_data_df[self.field].min(), text=f"{value_data_df[self.field].min():,.2%}" if self.series_type == 'rate' else f"{value_data_df[self.field].min():,.2f}", x_offset=3, y_offset=-10, text_font_style='normal', text_font_size='8pt', text_color='red')
                    chart_value_annotation_last = Label(x=value_data_df[self.field].index[-1], y=value_data_df[self.field].iat[-1], text=f"{value_data_df[self.field].iat[-1]:,.2%}" if self.series_type == 'rate' else f"{value_data_df[self.field].iat[-1]:,.2f}", x_offset=3, text_font_style='normal', text_font_size='8pt', text_color=glyph_color)
                    chart_value.add_layout(chart_value_annotation_max, 'above')
                    chart_value.add_layout(chart_value_annotation_min, 'below')
                    chart_value.add_layout(chart_value_annotation_last, 'right')
                # PERFORMANCE - ANNOTATIONS : Chart Returns
                chart_returns_annotation_max = Label(x=self.returns_srs.idxmax(), y=self.returns_srs.max(), text=f"{self.returns_srs.max():+,.2%}", x_offset=-13, y_offset=3, text_font_size='8pt', text_color='green')
                chart_returns_annotation_min = Label(x=self.returns_srs.idxmin(), y=self.returns_srs.min(), text=f"{self.returns_srs.min():,.2%}", x_offset=-13, y_offset=-13, text_font_size='8pt', text_color='red')
                chart_returns.add_layout(chart_returns_annotation_max)
                chart_returns.add_layout(chart_returns_annotation_min)
                # PERFORMANCE - LEGEND #####################################################################################################################################################################################################################################
                # PERFORMANCE - LEGEND  : Chart Index
                chart_index.legend.location              = 'top_left'
                chart_index.legend.click_policy          = 'hide'
                chart_index.legend.glyph_width           = 75
                chart_index.legend.label_text_font_size  = '12px'
                chart_index.legend.label_text_font_style = 'bold'
                chart_index.legend.background_fill_color = glyph_color
                chart_index.legend.background_fill_alpha = 0.05
                # PERFORMANCE - TOOLS ######################################################################################################################################################################################################################################
                # PERFORMANCE - TOOLS : Chart Index
                chart_index_hovertool                     = HoverTool(tooltips   = [('Date', '@date{%F}'),
                                                                                    (f"{self.ticker_database} [CUMRET INDEX | {self.field}]", "@CUMULATED_RETURN_INDEX{,.00}")],
                                                                    formatters = {'@date': 'datetime'},
                                                                    renderers  = [chart_index_line],
                                                                    mode       = 'vline') if self.exists else None
                chart_index_freehand_renderer             = chart_index.multi_line(line_width=4, color=glyph_color, alpha=0.5)
                chart_index_freehanddrawtool              = FreehandDrawTool(renderers=[chart_index_freehand_renderer], num_objects=20)
                chart_index_point_renderer                = chart_index.scatter(color=glyph_color)
                chart_index_pointdrawtool                 = PointDrawTool(renderers=[chart_index_point_renderer], empty_value='black')
                chart_index_box_renderer                  = chart_index.rect(line_color=glyph_color, line_width=1, fill_color=glyph_color, fill_alpha=0.05)
                chart_index_boxedittool                   = BoxEditTool(renderers=[chart_index_box_renderer])
                chart_index_range_tool                    = RangeTool(x_range=chart_index.x_range)
                chart_index_range_tool.overlay.fill_color = glyph_color
                chart_index_range_tool.overlay.fill_alpha = 0.05
                for tool in [chart_index_hovertool, chart_index_boxedittool, chart_index_pointdrawtool, chart_index_freehanddrawtool]:
                    if tool:
                        chart_index.add_tools(tool)
                # PERFORMANCE - TOOLS : Chart Value
                if self.series_type != 'return':
                    chart_value_hovertool = HoverTool(tooltips   = [('Date', '@date{%F}'),
                                                                    (f"{chart_instrument_name}", f"@{self.field}"+"{,.00%}" if self.series_type == 'rate' else f"@{self.field}"+"{,.00}")],
                                                    formatters = {'@date': 'datetime'},
                                                    renderers  = [chart_value_line],
                                                    mode       = 'vline')
                    chart_value.add_tools(chart_index_range_tool, chart_value_hovertool)
                # PERFORMANCE - TOOLS : Chart Returns
                chart_returns_hovertool = HoverTool(tooltips   = [('Date', '@date{%F}'),
                                                                (f"{self.ticker_database} [RETURN | {self.field}]", "@RETURN{,.00%}")],
                                                    formatters = {'@date': 'datetime'},
                                                    renderers  = [chart_returns_retline],
                                                    mode       = 'vline')
                chart_returns.add_tools(chart_index_range_tool, chart_returns_hovertool)
                # PERFORMANCE - EXECUTE ####################################################################################################################################################################################################################################
                self.path_file_export = self.path_export_charts + ''
                if not os.path.isdir(self.path_file_export):
                    os.makedirs(self.path_file_export)
                if self.series_type != 'return':
                    save(column(chart_index, chart_value, chart_returns, chart_table), filename=f"{self.path_file_export}/{file_title}.html", title=f"{file_title}", resources="cdn")
                else:
                    save(column(chart_index, chart_returns, chart_table), filename=f"{self.path_file_export}/{file_title}.html", title=f"{file_title}", resources="cdn")
                webbrowser.open_new_tab(f"{self.path_file_export}/{file_title}.html")