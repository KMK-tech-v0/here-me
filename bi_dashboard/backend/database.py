"""
Database models and connection handling for the BI Dashboard.
"""
from sqlalchemy import create_engine, Column, String, Integer, DateTime, Numeric, Time, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.sql import text
from typing import Generator
import logging
from config import config

# Configure logging
logging.basicConfig(level=getattr(logging, config.LOG_LEVEL))
logger = logging.getLogger(__name__)

# Database setup
engine = create_engine(
    config.get_database_url(),
    echo=config.DEBUG,
    pool_pre_ping=True,
    pool_recycle=3600
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Database Models
class SwoJun(Base):
    """Site information table model."""
    __tablename__ = "swo_jun"
    
    Site_ID = Column(String, primary_key=True)
    Render = Column(String)
    Sitename = Column(String)
    CDMA_450_BTS_ID = Column(String)
    CDMA_800_BTS_ID = Column(String)
    State_Division = Column(String)
    Sub_Office = Column(String)
    Township = Column(String)
    Site_Address = Column(String)
    Candidate_Latitude = Column(Numeric)
    Candidate_Longitude = Column(Numeric)
    Model_Site = Column(String)
    Severity = Column(Integer)
    Technology = Column(String)
    Transmission_Type = Column(String)
    Power_Model = Column(String)

class WoFile(Base):
    """Work order file table model."""
    __tablename__ = "wo_file"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    Date = Column(String)
    CM_ID = Column(String)
    Alarm_Name = Column(String)
    Create_Time = Column(DateTime)
    Site_ID = Column(String)
    DG_info = Column(String)
    Raise_Time = Column(DateTime)
    Clear_Time = Column(DateTime)
    Duration = Column(Time)
    Std_RFO = Column(Text)
    Auto_Recovered = Column(String)
    Re_solution = Column(Text)
    Delay_Reason = Column(Text)
    Month_name = Column(String)
    DurationTime = Column(String)
    Render = Column(String)

class Cax(Base):
    """CAX results table model."""
    __tablename__ = "cax"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    Site_ID = Column(String)
    Date = Column(String)
    Week = Column(String)
    CA_Result = Column(Numeric(precision=10, scale=2))
    CA_Range = Column(String)
    WeekNumber = Column(Integer)

# Database utility functions
def get_db() -> Generator[Session, None, None]:
    """Get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def test_connection() -> bool:
    """Test database connection."""
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            return result.fetchone() is not None
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False

def get_table_info() -> dict:
    """Get information about database tables."""
    try:
        with engine.connect() as connection:
            # Get table names
            tables_query = text("""
                SELECT TABLE_NAME 
                FROM INFORMATION_SCHEMA.TABLES 
                WHERE TABLE_TYPE = 'BASE TABLE'
                AND TABLE_NAME IN ('swo_jun', 'wo_file', 'cax')
            """)
            tables = connection.execute(tables_query).fetchall()
            
            table_info = {}
            for table in tables:
                table_name = table[0]
                
                # Get column information
                columns_query = text(f"""
                    SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE
                    FROM INFORMATION_SCHEMA.COLUMNS
                    WHERE TABLE_NAME = '{table_name}'
                    ORDER BY ORDINAL_POSITION
                """)
                columns = connection.execute(columns_query).fetchall()
                
                # Get row count
                count_query = text(f"SELECT COUNT(*) FROM {table_name}")
                row_count = connection.execute(count_query).scalar()
                
                table_info[table_name] = {
                    'columns': [{'name': col[0], 'type': col[1], 'nullable': col[2]} for col in columns],
                    'row_count': row_count
                }
            
            return table_info
    except Exception as e:
        logger.error(f"Failed to get table info: {e}")
        return {}

def execute_raw_query(query: str, params: dict = None) -> list:
    """Execute raw SQL query and return results."""
    try:
        with engine.connect() as connection:
            if params:
                result = connection.execute(text(query), params)
            else:
                result = connection.execute(text(query))
            return result.fetchall()
    except Exception as e:
        logger.error(f"Query execution failed: {e}")
        raise

def get_unique_values(table_name: str, column_name: str) -> list:
    """Get unique values from a specific column."""
    try:
        query = text(f"""
            SELECT DISTINCT {column_name}
            FROM {table_name}
            WHERE {column_name} IS NOT NULL
            ORDER BY {column_name}
        """)
        with engine.connect() as connection:
            result = connection.execute(query)
            return [row[0] for row in result.fetchall()]
    except Exception as e:
        logger.error(f"Failed to get unique values: {e}")
        return []

def get_date_range(table_name: str, date_column: str) -> dict:
    """Get min and max dates from a table."""
    try:
        query = text(f"""
            SELECT MIN({date_column}) as min_date, MAX({date_column}) as max_date
            FROM {table_name}
            WHERE {date_column} IS NOT NULL
        """)
        with engine.connect() as connection:
            result = connection.execute(query).fetchone()
            return {
                'min_date': result[0] if result else None,
                'max_date': result[1] if result else None
            }
    except Exception as e:
        logger.error(f"Failed to get date range: {e}")
        return {'min_date': None, 'max_date': None}

# Initialize database (create tables if they don't exist)
def init_database():
    """Initialize database tables."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise

if __name__ == "__main__":
    # Test database connection
    if test_connection():
        print("✅ Database connection successful")
        
        # Get table information
        table_info = get_table_info()
        for table_name, info in table_info.items():
            print(f"\n📊 Table: {table_name}")
            print(f"   Rows: {info['row_count']:,}")
            print(f"   Columns: {len(info['columns'])}")
            for col in info['columns'][:5]:  # Show first 5 columns
                print(f"     - {col['name']} ({col['type']})")
            if len(info['columns']) > 5:
                print(f"     ... and {len(info['columns']) - 5} more columns")
    else:
        print("❌ Database connection failed")