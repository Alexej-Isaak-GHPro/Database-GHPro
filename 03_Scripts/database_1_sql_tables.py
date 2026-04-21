'''
File: database_1_sql_tables.py
Project: 03_Scripts
File Created: 2024-01-14 13:17:25
Author: Alexej Isaak

Last Modified: 2025-05-31 20:49:03
Modified By: Alexej Isaak

Copyright 2024 - 2025 Alexej Isaak
'''



#%% 1. Queries
assets_query = """
               CREATE TABLE assets (id                                INTEGER PRIMARY KEY AUTOINCREMENT,
                                    asset_name                        TEXT,
                                    instrument_id                     INTEGER REFERENCES assets_instruments (id),
                                    currency_id                       INTEGER REFERENCES currencies (id),
                                    asset_class_id                    INTEGER REFERENCES assets_classes (id),
                                    contract_size_interactive_brokers INTEGER,
                                    contract_size_bloomberg           INTEGER,
                                    ticker_database                   TEXT    UNIQUE NOT NULL,
                                    ticker_datasource                 TEXT    NOT NULL,
                                    ticker_underlying                 TEXT,
                                    ticker_ninjatrader                TEXT,
                                    ISIN                              TEXT,
                                    country_id                        INTEGER REFERENCES countries (id),
                                    datasource_id                     INTEGER REFERENCES datasources (id) NOT NULL,
                                    date_first_trading                DATE,
                                    date_last_trading                 DATE,
                                    date_roll                         DATE,
                                    futures_months                    TEXT,
                                    issuer                            TEXT,
                                    exchange_id                       INTEGER REFERENCES exchanges (id),
                                    open_CET                          TIME,
                                    close_CET                         TIME,
                                    open_floor_CET                    TIME,
                                    close_floor_CET                   TIME,
                                    break_start_CET                   TIME,
                                    break_end_CET                     TIME,
                                    UNIQUE (ticker_datasource,
                                            datasource_id)
                                    ON CONFLICT IGNORE);
               """

classes_query = """
                CREATE TABLE classes (id                        INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                                        class               TEXT  NOT NULL,
                                        subclass_1          TEXT,
                                        subclass_2          TEXT,
                                        class_ninjatrader_1 TEXT,
                                        class_ninjatrader_2 TEXT,
                                        UNIQUE (class,
                                                subclass_1,
                                                subclass_2)
                                        ON CONFLICT IGNORE);
                """

instruments_query = """
                    CREATE TABLE instruments (id              INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                                              instrument_type TEXT                              NOT NULL,
                                              instrument_name TEXT                              NOT NULL,
                                              UNIQUE (instrument_type,
                                                      instrument_name)
                                              ON CONFLICT IGNORE);
                    """

countries_query = """
                  CREATE TABLE countries (id           INTEGER PRIMARY KEY AUTOINCREMENT,
                                          country_code TEXT    UNIQUE  ON CONFLICT IGNORE NOT NULL,
                                          country_name TEXT    UNIQUE  ON CONFLICT IGNORE NOT NULL);
                  """

currencies_query = """
                   CREATE TABLE currencies (id            INTEGER PRIMARY KEY AUTOINCREMENT,
                                            currency_code TEXT    UNIQUE ON CONFLICT IGNORE NOT NULL,
                                            currency_name TEXT    UNIQUE ON CONFLICT IGNORE NOT NULL);
                   """

datasources_query = """
                    CREATE TABLE datasources (id              INTEGER PRIMARY KEY AUTOINCREMENT,
                                              datasource_code TEXT    UNIQUE ON CONFLICT IGNORE NOT NULL,
                                              datasource_name TEXT    UNIQUE ON CONFLICT IGNORE NOT NULL);
                   """
                   
exchanges_query = """
                  CREATE TABLE exchanges (id            INTEGER PRIMARY KEY AUTOINCREMENT,
                                          exchange_code TEXT    UNIQUE ON CONFLICT IGNORE NOT NULL,
                                          exchange_name TEXT    UNIQUE                    NOT NULL);
                  """

timeseries_query = """
                          CREATE TABLE timeseries (date                             DATE    NOT NULL,
                                                   asset_id                         INTEGER NOT NULL
                                                                                            REFERENCES assets (id),
                                                   PX_OPEN                          NUMERIC,
                                                   PX_HIGH                          NUMERIC,
                                                   PX_LOW                           NUMERIC,
                                                   PX_LAST                          NUMERIC,
                                                   CHG_PCT_1D                       NUMERIC,
                                                   TOT_RETURN_INDEX_GROSS_DVDS      NUMERIC,
                                                   TOT_RETURN_INDEX_NET_DVDS        NUMERIC,
                                                   DAY_TO_DAY_TOT_pnROSS_DVDS NUMERIC,
                                                   DAY_TO_DAY_TOT_rnET_DVDS   NUMERIC,
                                                   PX_VOLUME                        NUMERIC,
                                                   AVERAGE_BID_ASK_SPREAD           NUMERIC,
                                                   PRIMARY KEY (
                                                       date,
                                                       asset_id
                                                   )
                                                   ON CONFLICT IGNORE
                                                   )
                                                   WITHOUT ROWID;
                          """