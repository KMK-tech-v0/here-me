"""
Configuration settings for the BI Dashboard application.
"""
import os
from typing import Optional

class Config:
    """Application configuration class."""
    
    # Database Configuration
    
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///dashboard.db")
    
    # Excel File Configuration
    EXCEL_FILE_PATH = os.getenv("EXCEL_FILE_PATH")
    
    # Sheet Names
    EXCEL_SHEETS = {
        'CAX_DT': 'CAX_dt',
        'TODAY_OUTAGE': 'TodayOutage', 
        'H_W': 'H_W'
    }
    
    # Application Settings
    APP_NAME = "BI Dashboard"
    APP_VERSION = "1.0.0"
    DEBUG = True
    
    # API Settings
    API_PREFIX = "/api"
    CORS_ORIGINS = ["*"]
    
    # Performance Settings
    MAX_ROWS_CLIENT_SIDE = 200000
    CACHE_TTL = 300  # 5 minutes
    
    # RFO Normalization Settings
    FUZZY_MATCH_THRESHOLD = 0.8
    
    # Logging Configuration
    LOG_LEVEL = "INFO"
    LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Export Settings
    EXPORT_FORMATS = ['csv', 'excel']
    MAX_EXPORT_ROWS = 1000000
    
    @classmethod
    def get_database_url(cls) -> str:
        """Get the database URL for SQLAlchemy."""
        return cls.DATABASE_URL
    
    @classmethod
    def get_excel_path(cls) -> str:
        """Get the Excel file path."""
        return cls.EXCEL_FILE_PATH
    
    @classmethod
    def validate_paths(cls) -> dict:
        """Validate that required files and connections are accessible."""
        validation_results = {
            'excel_file_exists': os.path.exists(cls.EXCEL_FILE_PATH),
            'excel_file_path': cls.EXCEL_FILE_PATH
        }
        return validation_results

# Environment-specific configurations
class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    LOG_LEVEL = "DEBUG"

class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    LOG_LEVEL = "WARNING"
    CORS_ORIGINS = ["http://localhost:3000", "http://localhost:8080"]

class TestingConfig(Config):
    """Testing configuration."""
    DEBUG = True
    LOG_LEVEL = "DEBUG"
    # Use in-memory database for testing
    DATABASE_URL = "sqlite:///:memory:"

# Configuration factory
def get_config() -> Config:
    """Get configuration based on environment."""
    env = os.getenv('ENVIRONMENT', 'development').lower()
    
    if env == 'production':
        return ProductionConfig()
    elif env == 'testing':
        return TestingConfig()
    else:
        return DevelopmentConfig()

# Global config instance
config = get_config()