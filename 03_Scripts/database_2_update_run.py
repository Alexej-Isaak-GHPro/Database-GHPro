'''
File: database_2_update_run.py
Project: 03_Scripts
File Created: 2024-01-14 13:17:25
Author: Alexej Isaak

Last Modified: 2026-04-21 12:52:09
Modified By: Alexej Isaak

Copyright 2024 - 2025 Alexej Isaak
'''



#%% 0. Packages
# General
# Custom
import database_2_update_functions as fu

#%% 1. Main
if __name__=='__main__':
# Manual updates
    # fu.append_timeseries_xlsx()
    # fu.replace_timeseries_xlsx()
# Bloomberg updates
    # fu.add_missing_bb_futures_tickers()
    # fu.update_timeseries_bloomberg()
# Automatic updates
    fu.update_timeseries_datasources()
    fu.update_timeseries_generic_reversefx(skip_bloomberg=True)
    fu.update_timeseries_generic_eurxrates()
    fu.update_timeseries_generic_merged()

