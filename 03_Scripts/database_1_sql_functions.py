'''
File: database_1_sql_functions.py
Project: 03_Scripts
File Created: 2024-01-14 13:17:25
Author: Alexej Isaak

Last Modified: 2025-07-30 17:08:01
Modified By: Alexej Isaak

Copyright 2024 - 2025 Alexej Isaak
'''



#%% 0. Packages
# General
import pandas as pd
#Custom
import database_1_sql_config as dbsqlcfg


#%% 1. SQL functions
def create_table(table_query, database=dbsqlcfg.DB_ASSETS, cursor=dbsqlcfg.CURSOR_ASSETS):
      from database_1_sql_tables import table_query
      cursor.executescript(table_query)
      database.commit()

def import_table_data_from_xlsx(table, database=dbsqlcfg.DB_ASSETS):
      path_io_db = "D:/01_Projects/01_Trading_&_Investing/01_Python/Database/04_Analysis/database_1_sql/"
      df = pd.read_excel(path_io_db + f"import_{table}.xlsx")
      with database:
          df.to_sql(table, database, index=False, if_exists='append')
      # PERHAPS NOT SO GOOD TO IMPORT ENTIRE XLSX; BETTER WRITE cursor.execute("""QUERY""") FOR SINGLE ENTRIES FROM XLSX FILE WITH INSERT OR IGNORE AND THEN A PRINT MESSAGE, IF IGNORED
    
def delete_table_entries(table, where_query=None, database=dbsqlcfg.DB_ASSETS, cursor=dbsqlcfg.CURSOR_ASSETS):
      sql = f"DELETE FROM {table}"
      sql += f" WHERE {where_query};" if where_query else ";"
      if 'timeseries' not in table:
            sql += f"DELETE FROM sqlite_sequence where name='{table}';"
      cursor.executescript(sql)
      database.commit()

def select_from(table, columns='*', cursor=dbsqlcfg.CURSOR_ASSETS):
      sql = f"SELECT {columns} FROM {table};"
      cursor.execute(sql)
      print(cursor.fetchall())

def select_df_from(table, columns='*', where_query=None, index_col=None, date_columns=None, database=dbsqlcfg.DB_ASSETS):
      sql  = f"SELECT {columns} FROM {table}"
      sql += f" WHERE {where_query};" if where_query else ";"
      df   = pd.read_sql(sql, database, index_col=index_col, parse_dates=date_columns)
      return df

def update_table_columns(table, df, database):
      cursor        = database.cursor()
      existing_cols = [row[1] for row in cursor.execute(f"PRAGMA table_info({table});")]
      missing_cols  = [col for col in df.columns if col not in existing_cols]
      for col in missing_cols:
            database.execute(f"ALTER TABLE {table} ADD COLUMN '{col}'")
