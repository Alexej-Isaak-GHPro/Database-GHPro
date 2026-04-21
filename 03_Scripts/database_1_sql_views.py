'''
File: database_1_sql_views.py
Project: 03_Scripts
File Created: 2024-01-14 13:17:25
Author: Alexej Isaak

Last Modified: 2025-05-31 20:50:23
Modified By: Alexej Isaak

Copyright 2024 - 2025 Alexej Isaak
'''



#%% 1. Queries
database_2_generic_assets_view     = """
                                     SELECT assets.id AS asset_id,
                                            asset_name,
                                            COALESCE(instrument_type, '') || COALESCE(' ' || instrument_name, '') AS instrument,
                                            currency_code AS currency,
                                            COALESCE(class, '') || COALESCE(' ' || subclassclass_1, '') || COALESCE(' ' || subclassclass_2, '') AS class,
                                            ticker_database,
                                            country_code AS country
                                     FROM assets
                                        JOIN assets_classes ON class_id = assets_classes.id
                                        JOIN assets_instruments ON instrument_id = assets_instruments.id
                                        JOIN currencies ON currency_id = currencies.id
                                        JOIN countries ON country_id = countries.id
                                     WHERE instrument_name = 'Generic'
                                     ;
                                     """
    
database_3_timeseries_view         = """
                                     SELECT date,
                                            asset_id,
                                            ticker_database,
                                            asset_name,
                                            currency_code,
                                            class_id,
                                            class,
                                            subclassclass_1,
                                            subclassclass_2,
                                            COALESCE(class, '') || COALESCE(' ' || subclassclass_1, '') || COALESCE(' ' || subclassclass_2, '') AS asset_superclass,
                                            PX_LAST,
                                            PX_OPEN,
                                            PX_HIGH,
                                            PX_LOW,
                                            TOT_RETURN_INDEX_GROSS_DVDS,
                                            TOT_RETURN_INDEX_NET_DVDS,
                                            CHG_PCT_1D,
                                            DAY_TO_DAY_TOT_RETURN_GROSS_DVDS,
                                            DAY_TO_DAY_TOT_RETURN_NET_DVDS,
                                            PX_VOLUME,
                                            AVERAGE_BID_ASK_SPREAD,
                                            EARN_YLD,
                                            CAST (1.0 / CASE WHEN EARN_YLD = 0 THEN NULL ELSE EARN_YLD / 100 END AS REAL) AS PE_RATIO,
                                            YIELD_TO_WORST,
                                            MODIFIED_DURATION
                                     FROM timeseries_assets
                                         JOIN assets ON asset_id = assets.id
                                         JOIN assets_classes ON class_id = assets_classes.id
                                         JOIN currencies ON currency_id = currencies.id
                                     ;
                                     """
                                    
database_4_generic_tickers_view    = """
                                     SELECT assets.id AS asset_id,
                                            asset_name,
                                            COALESCE(instrument_type, '') || COALESCE(' ' || instrument_name, '') AS instrument,
                                            ticker_database,
                                            date_first_trading,
                                            date_last_trading,
                                            futures_months
                                     FROM assets
                                         JOIN assets_instruments ON instrument_id = assets_instruments.id
                                     WHERE instrument = 'Future Generic'
                                         AND futures_months IS NOT NULL
                                         AND date_roll IS NULL
                                     ;
                                     """
                                 
database_4_underlying_tickers_view = """
                                     SELECT assets.id AS asset_id,
                                            ticker_database,
                                            date_first_trading,
                                            date_last_trading,
                                            date_roll
                                     FROM assets
                                     WHERE date_roll IS NOT NULL
                                         --AND ticker_database LIKE 'BO%'
                                     ;
                                     """
                                 
v_factorinvestor         = """
                                     SELECT COALESCE(class, '') || COALESCE(' ' || subclassclass_1, '') || COALESCE(' ' || subclassclass_2, '') AS asset_superclass,
                                            country_code,
                                            currency_code,
                                            date_first_trading,
                                            date_last_trading,
                                            assets.id AS asset_id,
                                            asset_name,
                                            ticker_database,
                                            ticker_underlying
                                     FROM assets
                                         JOIN assets_classes ON class_id = assets_classes.id
                                         JOIN currencies ON currency_id = currencies.id
                                         JOIN countries ON country_id = countries.id
                                     WHERE date_roll IS NULL
                                     ;
                                     """

underlying_tickers_view            = """
                                     WITH max_dates_table AS (SELECT asset_id,
                                                                     MAX(date) AS database_date
                                                              FROM timeseries_assets
                                                              GROUP BY asset_id)
                                     SELECT assets.id AS asset_id,
                                            ticker_database,
                                            instrument_type,
                                            instrument_name,
                                            class,
                                            subclassclass_1,
                                            subclassclass_2,
                                            date_first_trading,
                                            date_last_trading,
                                            date_roll,
                                            database_date
                                     FROM assets
                                      JOIN assets_instruments ON assets.instrument_id = assets_instruments.id
                                      JOIN assets_classes ON assets.class_id = assets_classes.id
                                      LEFT JOIN max_dates_table ON assets.id = max_dates_table.asset_id
                                     WHERE instrument_type <> 'Cash'
                                      AND instrument_name <> 'Generic'
                                      AND date_roll IS NOT NULL
                                      --AND ticker_database LIKE 'BB W %'
                                     ORDER BY date_last_trading DESC
                                     ;
                                     """
            
update_bloomberg_view_query        = """
                                     WITH max_dates_table AS (SELECT asset_id,
                                                                     MAX(date) AS database_date
                                                              FROM timeseries_assets
                                                              GROUP BY asset_id)
                                      SELECT assets.id AS asset_id,
                                             ticker_database,
                                             --ticker_datasource,
                                             --datasource_name,
                                             instrument_type,
                                             instrument_name,
                                             class,
                                             subclassclass_1,
                                             subclassclass_2,
                                             date_first_trading,
                                             date_last_trading,
                                             database_date
                                     FROM assets
                                        JOIN assets_instruments ON assets.instrument_id = assets_instruments.id
                                        JOIN assets_classes ON assets.class_id = assets_classes.id
                                        JOIN datasources ON assets.datasource_id = datasources.id
                                        LEFT JOIN max_dates_table ON assets.id = max_dates_table.asset_id
                                     WHERE instrument_name <> 'Generic'
                                     AND datasource_name = 'Bloomberg'
                                     AND (database_date IS NULL
                                          OR date_last_trading IS NULL
                                          OR date_last_trading IS NOT NULL
                                          AND database_date < date_last_trading)
                                     ;
                                     """
       
timeseries_view_query              = """
                                     SELECT 
                                         asset_name,                             
                                         date,
                                         ticker_database,
                                         PX_OPEN,
                                         PX_HIGH,
                                         PX_LOW,
                                         PX_LAST,
                                         TOT_RETURN_INDEX_GROSS_DVDS,
                                         TOT_RETURN_INDEX_NET_DVDS,
                                         CHG_PCT_1D,
                                         DAY_TO_DAY_TOT_RETURN_GROSS_DVDS,
                                         DAY_TO_DAY_TOT_RETURN_NET_DVDS,
                                         PX_VOLUME,
                                         AVERAGE_BID_ASK_SPREAD,
                                         EARN_YLD,
                                         YIELD_TO_WORST,
                                         MODIFIED_DURATION
                                     FROM timeseries_assets
                                         JOIN assets ON asset_id = assets.id
                                     WHERE
                                         date_roll IS NULL -- Exclude real futures contracts
                                     ;
                                     """