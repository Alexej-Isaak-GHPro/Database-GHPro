'''
File: database_1_sql_config.py
Project: 03_Scripts
File Created: 2024-01-14 13:17:25
Author: Alexej Isaak

Last Modified: 2025-07-17 18:21:36
Modified By: Alexej Isaak

Copyright 2024 - 2025 Alexej Isaak
'''



#%% 0. Packages
# General
import sqlite3 as sql
# Custom

#%% 1. General
DB_ASSETS        = sql.connect("D:/01_Projects/01_Trading_&_Investing/01_Python/Database/assets.db")
CURSOR_ASSETS    = DB_ASSETS.cursor()