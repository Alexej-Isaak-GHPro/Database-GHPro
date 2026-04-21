'''
File: database_2_update_subfunctions.py
Project: 03_Scripts
File Created: 2024-01-14 13:17:25
Author: Alexej Isaak

Last Modified: 2026-04-21 12:53:45
Modified By: Alexej Isaak

Copyright 2024 - 2025 Alexej Isaak
'''



#%% 0. Packages
# General
import time
import requests
import sqlite3 as sql
import pandas as pd
import xml.etree.ElementTree as ET
# from xbbg import blp # 2025-10-13 : needs general bloomberg API update
# Custom
import database_2_update_config as cfg

