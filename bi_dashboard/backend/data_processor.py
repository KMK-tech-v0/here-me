"""
Data processing module for loading and preprocessing data from SQL Server and Excel sources.
"""
import pandas as pd
import numpy as np
from sqlalchemy.orm import Session
from sqlalchemy import text
import logging
from typing import Dict, List, Optional, Tuple
import os
from datetime import datetime, timedelta

from database import get_db, engine, SwoJun, WoFile, Cax
from config import config
from rfo_normalizer import normalize_wo_file, clean_text_columns, RFODetector

logger = logging.getLogger(__name__)

class DataProcessor:
    """Main data processing class for the BI Dashboard."""
    
    def __init__(self):
        self.rfo_detector = RFODetector()
        self._cached_data = {}
        self._cache_timestamp = {}
        
    def load_sql_data(self) -> Dict[str, pd.DataFrame]:
        """Load data from SQL Server tables."""
        logger.info("Loading data from SQL Server...")
        
        try:
            # Load swo_jun table
            swo_jun_query = """
                SELECT Site_ID, Render, Sitename, CDMA_450_BTS_ID, CDMA_800_BTS_ID,
                       State_Division, Sub_Office, Township, Site_Address,
                       Candidate_Latitude, Candidate_Longitude, Model_Site, Severity,
                       Technology, Transmission_Type, Power_Model
                FROM swo_jun
            """
            swo_jun_df = pd.read_sql(swo_jun_query, engine)
            
            # Load wo_file table
            wo_file_query = """
                SELECT Date, CM_ID, Alarm_Name, Create_Time, Site_ID, DG_info,
                       Raise_Time, Clear_Time, Duration, Std_RFO, Auto_Recovered,
                       Re_solution, Delay_Reason, Month_name, DurationTime, Render
                FROM wo_file
            """
            wo_file_df = pd.read_sql(wo_file_query, engine)
            
            # Load cax table
            cax_query = """
                SELECT Site_ID, Date, Week, CA_Result, CA_Range, WeekNumber
                FROM cax
            """
            cax_df = pd.read_sql(cax_query, engine)
            
            logger.info(f"Loaded SQL data - swo_jun: {len(swo_jun_df)}, wo_file: {len(wo_file_df)}, cax: {len(cax_df)}")
            
            return {
                'swo_jun': swo_jun_df,
                'wo_file': wo_file_df,
                'cax': cax_df
            }
            
        except Exception as e:
            logger.error(f"Failed to load SQL data: {e}")
            raise
    
    def load_excel_data(self) -> Dict[str, pd.DataFrame]:
        """Load data from Excel file."""
        logger.info("Loading data from Excel file...")
        
        try:
            excel_path = config.get_excel_path()
            
            if not os.path.exists(excel_path):
                logger.warning(f"Excel file not found: {excel_path}")
                return {}
            
            # Load CAX_dt sheet (skip first row)
            cax_dt_df = pd.read_excel(excel_path, sheet_name=config.EXCEL_SHEETS['CAX_DT'], skiprows=1)
            
            # Load TodayOutage sheet
            today_outage_df = pd.read_excel(excel_path, sheet_name=config.EXCEL_SHEETS['TODAY_OUTAGE'])
            
            # Load H_W sheet
            hw_df = pd.read_excel(excel_path, sheet_name=config.EXCEL_SHEETS['H_W'])
            
            logger.info(f"Loaded Excel data - CAX_dt: {len(cax_dt_df)}, TodayOutage: {len(today_outage_df)}, H_W: {len(hw_df)}")
            
            return {
                'cax_dt': cax_dt_df,
                'today_outage': today_outage_df,
                'hw': hw_df
            }
            
        except Exception as e:
            logger.error(f"Failed to load Excel data: {e}")
            return {}
    
    def preprocess_data(self, sql_data: Dict[str, pd.DataFrame], excel_data: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
        """Preprocess and clean all data."""
        logger.info("Starting data preprocessing...")
        
        processed_data = {}
        
        # Process SQL data
        if 'swo_jun' in sql_data:
            processed_data['swo_jun'] = self._preprocess_swo_jun(sql_data['swo_jun'])
        
        if 'wo_file' in sql_data:
            processed_data['wo_file'] = self._preprocess_wo_file(sql_data['wo_file'])
        
        if 'cax' in sql_data:
            processed_data['cax'] = self._preprocess_cax(sql_data['cax'])
        
        # Process Excel data
        if 'cax_dt' in excel_data:
            processed_data['cax_dt'] = self._preprocess_cax_dt(excel_data['cax_dt'])
        
        if 'today_outage' in excel_data:
            processed_data['today_outage'] = self._preprocess_outage_data(excel_data['today_outage'])
        
        if 'hw' in excel_data:
            processed_data['hw'] = self._preprocess_outage_data(excel_data['hw'])
        
        logger.info("Data preprocessing completed")
        return processed_data
    
    def _preprocess_swo_jun(self, df: pd.DataFrame) -> pd.DataFrame:
        """Preprocess swo_jun table."""
        df = df.copy()
        
        # Normalize Site_ID
        df['Site_ID'] = df['Site_ID'].astype(str).str.upper().str.strip()
        
        # Clean text columns
        text_columns = ['Render', 'Sitename', 'State_Division', 'Sub_Office', 'Township', 
                       'Site_Address', 'Model_Site', 'Technology', 'Transmission_Type', 'Power_Model']
        df = clean_text_columns(df, text_columns)
        
        # Handle numeric columns
        df['Severity'] = pd.to_numeric(df['Severity'], errors='coerce').fillna(0).astype(int)
        df['Candidate_Latitude'] = pd.to_numeric(df['Candidate_Latitude'], errors='coerce')
        df['Candidate_Longitude'] = pd.to_numeric(df['Candidate_Longitude'], errors='coerce')
        
        # Standardize Render values
        df['Render'] = df['Render'].replace({
            'active': 'Active',
            'ACTIVE': 'Active',
            'to be active': 'To be Active',
            'TO BE ACTIVE': 'To be Active'
        })
        
        logger.info(f"Preprocessed swo_jun: {len(df)} records")
        return df
    
    def _preprocess_wo_file(self, df: pd.DataFrame) -> pd.DataFrame:
        """Preprocess wo_file table with RFO normalization."""
        df = df.copy()
        
        # Normalize Site_ID
        df['Site_ID'] = df['Site_ID'].astype(str).str.upper().str.strip()
        
        # Clean text columns
        text_columns = ['Std_RFO', 'Auto_Recovered', 'Re_solution', 'Delay_Reason']
        df = clean_text_columns(df, text_columns)
        
        # Handle datetime columns
        datetime_columns = ['Create_Time', 'Raise_Time', 'Clear_Time']
        for col in datetime_columns:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors='coerce')
        
        # Handle date column
        if 'Date' in df.columns:
            df['Date'] = pd.to_datetime(df['Date'], errors='coerce').dt.date
        
        # Apply RFO normalization
        df = normalize_wo_file(df)
        
        # Calculate duration in seconds for analysis
        if 'Raise_Time' in df.columns and 'Clear_Time' in df.columns:
            df['Duration_Seconds'] = (df['Clear_Time'] - df['Raise_Time']).dt.total_seconds()
            df['Duration_Seconds'] = df['Duration_Seconds'].fillna(0)
        
        logger.info(f"Preprocessed wo_file: {len(df)} records")
        return df
    
    def _preprocess_cax(self, df: pd.DataFrame) -> pd.DataFrame:
        """Preprocess cax table."""
        df = df.copy()
        
        # Normalize Site_ID
        df['Site_ID'] = df['Site_ID'].astype(str).str.upper().str.strip()
        
        # Handle date column
        if 'Date' in df.columns:
            df['Date'] = pd.to_datetime(df['Date'], errors='coerce').dt.date
        
        # Handle numeric columns
        df['CA_Result'] = pd.to_numeric(df['CA_Result'], errors='coerce')
        df['WeekNumber'] = pd.to_numeric(df['WeekNumber'], errors='coerce').fillna(0).astype(int)
        
        # Clean CA_Range
        if 'CA_Range' in df.columns:
            df['CA_Range'] = df['CA_Range'].astype(str).str.strip()
        
        logger.info(f"Preprocessed cax: {len(df)} records")
        return df
    
    def _preprocess_cax_dt(self, df: pd.DataFrame) -> pd.DataFrame:
        """Preprocess CAX_dt Excel sheet."""
        df = df.copy()
        
        # Normalize Site_ID if present
        if 'Site_ID' in df.columns:
            df['Site_ID'] = df['Site_ID'].astype(str).str.upper().str.strip()
        
        # Handle date columns
        date_columns = ['Date']
        for col in date_columns:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors='coerce').dt.date
        
        # Handle numeric columns
        numeric_columns = ['CA_Result', 'WeekNumber']
        for col in numeric_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        logger.info(f"Preprocessed cax_dt: {len(df)} records")
        return df
    
    def _preprocess_outage_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Preprocess outage data (TodayOutage and H_W sheets)."""
        df = df.copy()
        
        # Normalize Site_ID
        if 'Site_ID' in df.columns:
            df['Site_ID'] = df['Site_ID'].astype(str).str.upper().str.strip()
        
        # Clean text columns
        text_columns = ['Outage_Range', 'Std_RFO']
        df = clean_text_columns(df, text_columns)
        
        # Apply RFO normalization if Std_RFO column exists
        if 'Std_RFO' in df.columns:
            # Create a temporary DataFrame for normalization
            temp_df = df[['Std_RFO']].copy()
            if 'Site_ID' in df.columns:
                temp_df['Site_ID'] = df['Site_ID']
            if 'Date' not in temp_df.columns:
                temp_df['Date'] = datetime.now().date()
            
            temp_df = normalize_wo_file(temp_df)
            df['Final_RFO'] = temp_df['Final_RFO']
        
        logger.info(f"Preprocessed outage data: {len(df)} records")
        return df
    
    def merge_data(self, processed_data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Merge all data sources into a comprehensive dataset."""
        logger.info("Merging data sources...")
        
        # Start with swo_jun as the base
        if 'swo_jun' not in processed_data:
            raise ValueError("swo_jun data is required for merging")
        
        merged_df = processed_data['swo_jun'].copy()
        
        # Merge with cax data
        if 'cax' in processed_data:
            cax_agg = processed_data['cax'].groupby('Site_ID').agg({
                'CA_Result': ['mean', 'count'],
                'WeekNumber': 'max'
            }).round(2)
            cax_agg.columns = ['Avg_CA_Result', 'CA_Count', 'Latest_Week']
            cax_agg = cax_agg.reset_index()
            
            merged_df = merged_df.merge(cax_agg, on='Site_ID', how='left')
        
        # Merge with wo_file data (aggregated)
        if 'wo_file' in processed_data:
            wo_agg = processed_data['wo_file'].groupby('Site_ID').agg({
                'Final_RFO': 'count',
                'Duration_Seconds': 'mean'
            }).round(2)
            wo_agg.columns = ['Outage_Count', 'Avg_Duration_Seconds']
            wo_agg = wo_agg.reset_index()
            
            merged_df = merged_df.merge(wo_agg, on='Site_ID', how='left')
        
        # Fill NaN values
        numeric_columns = ['Avg_CA_Result', 'CA_Count', 'Latest_Week', 'Outage_Count', 'Avg_Duration_Seconds']
        for col in numeric_columns:
            if col in merged_df.columns:
                merged_df[col] = merged_df[col].fillna(0)
        
        logger.info(f"Merged data: {len(merged_df)} records")
        return merged_df
    
    def get_filter_options(self, processed_data: Dict[str, pd.DataFrame]) -> Dict[str, List]:
        """Get unique values for filter dropdowns."""
        filter_options = {}
        
        if 'swo_jun' in processed_data:
            swo_jun = processed_data['swo_jun']
            filter_options.update({
                'state_divisions': sorted(swo_jun['State_Division'].dropna().unique().tolist()),
                'sub_offices': sorted(swo_jun['Sub_Office'].dropna().unique().tolist()),
                'townships': sorted(swo_jun['Township'].dropna().unique().tolist()),
                'severities': sorted(swo_jun['Severity'].dropna().unique().tolist()),
                'model_sites': sorted(swo_jun['Model_Site'].dropna().unique().tolist()),
                'renders': sorted(swo_jun['Render'].dropna().unique().tolist())
            })
        
        if 'cax' in processed_data:
            cax = processed_data['cax']
            filter_options.update({
                'week_numbers': sorted(cax['WeekNumber'].dropna().unique().tolist()),
                'ca_ranges': sorted(cax['CA_Range'].dropna().unique().tolist()),
                'date_range': {
                    'min_date': cax['Date'].min(),
                    'max_date': cax['Date'].max()
                }
            })
        
        if 'today_outage' in processed_data:
            today_outage = processed_data['today_outage']
            if 'Outage_Range' in today_outage.columns:
                filter_options['outage_ranges'] = sorted(today_outage['Outage_Range'].dropna().unique().tolist())
        
        return filter_options
    
    def apply_filters(self, df: pd.DataFrame, filters: Dict) -> pd.DataFrame:
        """Apply filters to a DataFrame."""
        filtered_df = df.copy()
        
        # Location filters
        if filters.get('state_division') and filters['state_division'] != 'All':
            filtered_df = filtered_df[filtered_df['State_Division'] == filters['state_division']]
        
        if filters.get('sub_office') and filters['sub_office'] != 'All':
            filtered_df = filtered_df[filtered_df['Sub_Office'] == filters['sub_office']]
        
        if filters.get('township') and filters['township'] != 'All':
            filtered_df = filtered_df[filtered_df['Township'] == filters['township']]
        
        # Severity filter
        if filters.get('severity') and filters['severity'] != 'All':
            filtered_df = filtered_df[filtered_df['Severity'] == filters['severity']]
        
        # Date range filter (if applicable)
        if filters.get('date_from') and filters.get('date_to') and 'Date' in filtered_df.columns:
            filtered_df = filtered_df[
                (filtered_df['Date'] >= filters['date_from']) &
                (filtered_df['Date'] <= filters['date_to'])
            ]
        
        return filtered_df
    
    def get_cached_data(self, cache_key: str) -> Optional[pd.DataFrame]:
        """Get cached data if still valid."""
        if cache_key in self._cached_data:
            cache_time = self._cache_timestamp.get(cache_key)
            if cache_time and (datetime.now() - cache_time).seconds < config.CACHE_TTL:
                return self._cached_data[cache_key]
        return None
    
    def set_cached_data(self, cache_key: str, data: pd.DataFrame):
        """Cache data with timestamp."""
        self._cached_data[cache_key] = data
        self._cache_timestamp[cache_key] = datetime.now()
    
    def load_and_process_all_data(self) -> Dict[str, pd.DataFrame]:
        """Load and process all data sources."""
        # Check cache first
        cached_data = self.get_cached_data('all_processed_data')
        if cached_data is not None:
            logger.info("Using cached processed data")
            return cached_data
        
        # Load raw data
        sql_data = self.load_sql_data()
        excel_data = self.load_excel_data()
        
        # Preprocess data
        processed_data = self.preprocess_data(sql_data, excel_data)
        
        # Cache the processed data
        self.set_cached_data('all_processed_data', processed_data)
        
        return processed_data

if __name__ == "__main__":
    # Test data processing
    processor = DataProcessor()
    
    try:
        # Test SQL data loading
        sql_data = processor.load_sql_data()
        print(f"✅ SQL data loaded: {list(sql_data.keys())}")
        
        # Test Excel data loading
        excel_data = processor.load_excel_data()
        print(f"✅ Excel data loaded: {list(excel_data.keys())}")
        
        # Test preprocessing
        processed_data = processor.preprocess_data(sql_data, excel_data)
        print(f"✅ Data preprocessed: {list(processed_data.keys())}")
        
        # Test filter options
        filter_options = processor.get_filter_options(processed_data)
        print(f"✅ Filter options generated: {list(filter_options.keys())}")
        
        # Test merging
        if processed_data:
            merged_data = processor.merge_data(processed_data)
            print(f"✅ Data merged: {len(merged_data)} records")
        
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()