# BI Dashboard - Telecom Analytics

A comprehensive Business Intelligence dashboard for telecom network analysis, featuring interactive visualizations, advanced analytics, and RFO (Reason for Outage) text normalization.

## Features

### 🎯 Core Functionality
- **Interactive Dashboard**: Real-time filtering and data visualization
- **Multi-Source Integration**: SQL Server and Excel data sources
- **RFO Text Normalization**: Advanced fuzzy matching and standardization
- **Advanced Analytics**: MTTR analysis, correlation studies, prolonging analysis
- **Responsive Design**: Works on desktop, tablet, and mobile devices

### 📊 Visualizations
- **KPI Cards**: Total Sites, Active Sites, To Be Active Sites
- **Pivot Tables**: Count and Average CA by Model Site × Severity
- **Bar Charts**: Outage distribution analysis
- **Trend Charts**: Weekly performance trends
- **Correlation Heatmaps**: Statistical relationship analysis
- **Monthly Pivot**: Time-series analysis

### 🔍 Analytics Engine
- **MTTR Analysis**: Mean Time To Repair calculations with D.HH:MM:SS formatting
- **Correlation Analysis**: Pearson/Spearman correlations with significance testing
- **Prolonging Analysis**: Trend identification for increasing resolution times
- **Automated Insights**: AI-powered insight generation

## Technology Stack

### Backend
- **FastAPI**: Modern Python web framework
- **SQLAlchemy**: Database ORM
- **Pandas**: Data processing and analysis
- **SciPy**: Statistical analysis
- **Uvicorn**: ASGI server

### Frontend
- **HTML5/CSS3/JavaScript**: Modern web standards
- **Bootstrap 5**: Responsive UI framework
- **Chart.js**: Interactive charts and visualizations
- **jQuery**: DOM manipulation and AJAX

### Database
- **SQL Server**: Primary data source
- **Excel Integration**: Supplementary data files

## Installation

### Prerequisites
- Python 3.8 or higher
- SQL Server with ODBC Driver 17
- Access to the specified Excel file path

### 1. Clone and Setup
```bash
# Navigate to the project directory
cd bi_dashboard

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt
```

### 2. Database Configuration
Update the connection string in `backend/config.py`:
```python
SQL_SERVER_CONNECTION = "Data Source=YOUR_SERVER\\INSTANCE;Initial Catalog=mmp_analysis;Integrated Security=True"
```

### 3. Excel File Configuration
Update the Excel file path in `backend/config.py`:
```python
EXCEL_FILE_PATH = r"C:\Path\To\Your\Excel\File.xlsx"
```

### 4. Database Schema
Ensure your SQL Server database has the following tables:

#### swo_jun Table
```sql
CREATE TABLE swo_jun (
    Site_ID NVARCHAR(50) PRIMARY KEY,
    Render NVARCHAR(50),
    Sitename NVARCHAR(255),
    CDMA_450_BTS_ID NVARCHAR(50),
    CDMA_800_BTS_ID NVARCHAR(50),
    State_Division NVARCHAR(100),
    Sub_Office NVARCHAR(100),
    Township NVARCHAR(100),
    Site_Address NVARCHAR(500),
    Candidate_Latitude DECIMAL(10,6),
    Candidate_Longitude DECIMAL(10,6),
    Model_Site NVARCHAR(100),
    Severity TINYINT,
    Technology NVARCHAR(100),
    Transmission_Type NVARCHAR(100),
    Power_Model NVARCHAR(100)
);
```

#### wo_file Table
```sql
CREATE TABLE wo_file (
    id INT IDENTITY(1,1) PRIMARY KEY,
    Date NVARCHAR(50),
    CM_ID NVARCHAR(100),
    Alarm_Name NVARCHAR(255),
    Create_Time DATETIME2,
    Site_ID NVARCHAR(50),
    DG_info NVARCHAR(255),
    Raise_Time DATETIME2,
    Clear_Time DATETIME2,
    Duration TIME,
    Std_RFO NTEXT,
    Auto_Recovered NVARCHAR(10),
    Re_solution NTEXT,
    Delay_Reason NTEXT,
    Month_name NVARCHAR(20),
    DurationTime NVARCHAR(50),
    Render NVARCHAR(50)
);
```

#### cax Table
```sql
CREATE TABLE cax (
    id INT IDENTITY(1,1) PRIMARY KEY,
    Site_ID NVARCHAR(50),
    Date NVARCHAR(50),
    Week NVARCHAR(20),
    CA_Result DECIMAL(10,2),
    CA_Range NVARCHAR(50),
    WeekNumber INT
);
```

### 5. Excel File Structure
Ensure your Excel file has the following sheets:

- **CAX_dt**: Supplemental CAX data (skip first row)
- **TodayOutage**: Current outage data with columns: Site_ID, Outage_Range, Std_RFO
- **H_W**: Hardware/outage data with similar structure to TodayOutage

## Running the Application

### Development Mode
```bash
# Navigate to backend directory
cd backend

# Run the FastAPI server
python main.py
```

The application will be available at: `http://localhost:8000`

### Production Mode
```bash
# Install production server
pip install gunicorn

# Run with Gunicorn
gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:app --bind 0.0.0.0:8000
```

## API Endpoints

### Data Endpoints
- `GET /api/data/filters` - Get filter options
- `POST /api/data/kpis` - Get KPI metrics
- `POST /api/data/pivot-count` - Get count pivot data
- `POST /api/data/pivot-avg-ca` - Get average CA pivot data
- `POST /api/data/trends` - Get trend chart data
- `POST /api/data/outage-bars` - Get outage bar chart data
- `POST /api/data/monthly-pivot` - Get monthly pivot data

### Analytics Endpoints
- `POST /api/insights/mttr` - MTTR analysis
- `POST /api/insights/correlation` - Correlation analysis
- `POST /api/insights/prolonging` - Prolonging analysis
- `POST /api/insights/automated` - Automated insights

### Utility Endpoints
- `POST /api/sites/{intersection_key}` - Get site IDs for modals
- `POST /api/export/{data_type}` - Export data as CSV/Excel
- `GET /api/rfo/unmatched` - Get unmatched RFOs
- `POST /api/admin/refresh-data` - Refresh cached data

## Configuration

### Environment Variables
```bash
# Set environment
export ENVIRONMENT=production  # or development, testing

# Database configuration (optional, overrides config.py)
export DATABASE_URL="mssql+pyodbc://..."
export EXCEL_FILE_PATH="/path/to/excel/file.xlsx"
```

### Performance Tuning
- **Cache TTL**: Adjust `CACHE_TTL` in config.py (default: 300 seconds)
- **Max Rows**: Set `MAX_ROWS_CLIENT_SIDE` for client-side processing limit
- **Fuzzy Threshold**: Tune `FUZZY_MATCH_THRESHOLD` for RFO matching accuracy

## Usage Guide

### 1. Dashboard Navigation
- Use the top navigation filters to refine data
- Filters are cascading and dependent on location grouping
- Click "Apply Filters" to update all visualizations

### 2. Interactive Features
- **Pivot Tables**: Click "Show Site_ID" buttons to view detailed site lists
- **Charts**: Click on chart elements to drill down to site details
- **Modals**: Copy site IDs or export as CSV from modal dialogs

### 3. Advanced Analytics
- **MTTR Analysis**: View mean time to repair metrics by various dimensions
- **Correlation Analysis**: Explore relationships between variables
- **Prolonging Analysis**: Identify trends with increasing resolution times
- **Automated Insights**: Get AI-generated insights and recommendations

### 4. Data Export
- Export any dataset as CSV or Excel format
- Use the export buttons in modals for site-specific data
- All exports include applied filters

## RFO Normalization

The system includes a sophisticated RFO (Reason for Outage) text normalization pipeline:

### 1. Pattern-Based Normalization
- Regex patterns for common RFO types
- Hub site relationship processing
- Standardized terminology mapping

### 2. Fuzzy Matching
- Similarity threshold-based matching (default: 0.8)
- Exact, fuzzy, and substring matching strategies
- New RFO detection and logging

### 3. Hub Site Chain Processing
- Automatic detection of site dependencies
- Chain resolution for root cause analysis
- Circular dependency handling

## Troubleshooting

### Common Issues

#### Database Connection Failed
```bash
# Check SQL Server connection
python -c "from backend.database import test_connection; print(test_connection())"

# Verify ODBC driver installation
odbcinst -q -d
```

#### Excel File Not Found
```bash
# Verify file path and permissions
python -c "import os; print(os.path.exists('path/to/excel/file.xlsx'))"
```

#### Performance Issues
- Increase cache TTL for slower data sources
- Reduce MAX_ROWS_CLIENT_SIDE for large datasets
- Enable server-side aggregation for heavy queries

### Logging
Logs are configured in `config.py`. Adjust `LOG_LEVEL` for debugging:
- `DEBUG`: Detailed information
- `INFO`: General information (default)
- `WARNING`: Warning messages only
- `ERROR`: Error messages only

## Development

### Project Structure
```
bi_dashboard/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration settings
│   ├── database.py          # Database models and connections
│   ├── data_processor.py    # Data loading and preprocessing
│   ├── rfo_normalizer.py    # RFO text normalization
│   ├── analytics.py         # Advanced analytics engine
│   └── requirements.txt     # Python dependencies
├── frontend/
│   ├── index.html          # Main dashboard interface
│   └── static/
│       ├── css/
│       │   └── dashboard.css    # Custom styles
│       └── js/
│           ├── dashboard.js     # Main JavaScript
│           ├── charts.js        # Chart.js integration
│           └── modals.js        # Modal management
└── README.md
```

### Adding New Features
1. **Backend**: Add new endpoints in `main.py`
2. **Analytics**: Extend `analytics.py` for new analysis types
3. **Frontend**: Update JavaScript files for new UI components
4. **Database**: Modify models in `database.py` for schema changes

### Testing
```bash
# Run backend tests
cd backend
python -m pytest

# Test database connection
python database.py

# Test data processing
python data_processor.py

# Test RFO normalization
python rfo_normalizer.py
```

## License

This project is proprietary software developed for telecom network analysis.

## Support

For technical support or feature requests, please contact the development team.

---

**Version**: 1.0.0  
**Last Updated**: 2024-01-15