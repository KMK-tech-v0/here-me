# BI Dashboard Project Analysis

## Project Overview

This project requires building a comprehensive, interactive Business Intelligence dashboard that integrates data from SQL Server and Excel sources, applies sophisticated text normalization for RFO (Reason for Outage) data, and provides advanced analytics capabilities including MTTR analysis, correlation studies, and insight reporting.

## Data Architecture

### Data Sources

#### SQL Server Database
- **Connection**: `Data Source=DESKTOP-17P73P0\SQLEXPRESS;Initial Catalog=mmp_analysis;Integrated Security=True`
- **Tables**:
  - `wo_file`: Work order data with outage information
  - `cax`: CA (Call Availability) results data
  - `swo_jun`: Site information and configuration data

#### Excel File
- **Path**: `D:\My Base\Share_Analyst\SM Daily Report\Regression Of CA.xlsx`
- **Sheets**:
  - `CAX_dt`: Supplemental CAX data (skip first row)
  - `TodayOutage`: Current outage data
  - `H_W`: Hardware/outage-like data

### Data Schema

#### swo_jun Table
```sql
Site_ID (nvarchar) - Primary identifier
Render (nvarchar) - Site status (Active/To be Active)
Sitename (nvarchar)
CDMA_450_BTS_ID, CDMA_800_BTS_ID
State_Division, Sub_Office, Township
Site_Address
Candidate_Latitude, Candidate_Longitude
Model_Site
Severity (tinyint) - 0,1,2,3
Technology, Transmission_Type, Power_Model
```

#### wo_file Table
```sql
Date, CM_ID, Alarm_Name
Create_Time (datetime2), Site_ID
DG_info, Raise_Time (datetime2), Clear_Time (datetime2)
Duration (time), Std_RFO
Auto_Recovered, Re_solution, Delay_Reason
Month_name, DurationTime, Render
```

#### cax Table
```sql
Site_ID, Date (YYYY-MM-DD), Week
CA_Result (decimal), CA_Range, WeekNumber
```

## Data Processing Pipeline

### 1. Data Extraction
- **SQL Server**: Use SQLAlchemy with Windows Authentication
- **Excel**: Use pandas.read_excel() with sheet-specific processing
- **Data Types**: Enforce proper typing during extraction

### 2. Data Cleaning & Preprocessing
- **Site_ID Normalization**: Case-insensitive, trimmed matching
- **Text Cleaning**: Strip whitespace, handle NULL/NaN values
- **Date Standardization**: Ensure consistent date formats

### 3. RFO Text Normalization Pipeline

#### Stage 1: Pattern-Based Normalization
```python
# Common patterns from normalization.txt
patterns = [
    (r'^ATS', 'ATS Related Error'),
    (r'^DG, con', 'DG, Controller Fault'),
    (r'^FLOOD', 'FLOOD ALARM'),
    (r'^grid', 'Grid Outage'),
    # ... additional patterns
]
```

#### Stage 2: Hub Site Chain Processing
- Detect hub site relationships
- Build impact chains (Site A → Site B → Root Cause)
- Resolve circular dependencies

#### Stage 3: Fuzzy Matching
- Use `exp_detect_improved.py` for canonical RFO matching
- Threshold-based matching (default: 0.8)
- Log new/unmatched RFOs for analyst review

## Dashboard Architecture

### Technology Stack
- **Backend**: FastAPI + SQLAlchemy + Pandas
- **Frontend**: React/Vue SPA
- **Visualization**: Chart.js + AG Grid/DataTables
- **Database**: SQL Server + Excel integration

### Core Components

#### 1. Global Filters (Cascading)
```javascript
filters = {
  locationGroupBy: ['All', 'Sub_Office', 'Township', 'State_Division'],
  stateDivision: [], // dependent dropdown
  subOffice: [],     // dependent dropdown
  township: [],      // dependent dropdown
  severity: ['All', 0, 1, 2, 3],
  week: [],          // from cax.WeekNumber
  month: ['All', 'Jan', 'Feb', ..., 'Dec'],
  dateRange: {from: date, to: date}
}
```

#### 2. KPI Cards
```javascript
kpis = {
  totalSites: {
    value: COUNT(DISTINCT Site_ID from swo_jun),
    subtext: AVG(CA_Result) from cax
  },
  activeSites: {
    value: COUNT(DISTINCT Site_ID WHERE Render='Active'),
    subtext: AVG(CA_Result) for active sites
  },
  toBeActiveSites: {
    value: COUNT(DISTINCT Site_ID WHERE Render='To be Active'),
    subtext: AVG(CA_Result) for to-be-active sites
  }
}
```

#### 3. Interactive Visualizations

##### Pivot Tables (Side-by-side)
- **Pivot A**: Count by (Model_Site, Render) × Severity
- **Pivot B**: AVG CA by (Model_Site, Render) × Severity
- **Action**: "Show Site_ID" modal with copyable list

##### Bar Charts
- **TodayOutage**: COUNT(Site_ID) by Outage_Range
- **H_W Data**: Similar structure
- **Interaction**: Click → Site_ID modal

##### Trend Charts
- **Count Trend**: WeekNumber × CA_Range → COUNT(Site_ID)
- **Average Trend**: WeekNumber × CA_Range → AVG(CA_Result)
- **Interaction**: Data point click → Site_ID modal

##### Monthly Pivot
- **Structure**: (Model_Site, Render) × Month → COUNT(Site_ID)
- **Interaction**: Cell click → Site_ID modal

## Advanced Analytics Engine

### 1. MTTR (Mean Time To Repair) Analysis
```python
def calculate_mttr(wo_data):
    """
    Calculate MTTR metrics with multiple dimensions
    """
    mttr_metrics = {
        'per_site': wo_data.groupby('Site_ID')['Duration'].mean(),
        'per_rfo': wo_data.groupby('Final_RFO')['Duration'].mean(),
        'per_priority': wo_data.groupby('Priority')['Duration'].mean(),
        'overall': wo_data['Duration'].mean()
    }
    
    # Format as D.HH:MM:SS
    return format_duration_display(mttr_metrics)
```

### 2. Correlation Analysis
```python
def correlation_analysis(merged_data):
    """
    Analyze correlations between CA_Result and various factors
    """
    correlations = {
        'ca_vs_severity': pearson_correlation(ca_result, severity),
        'ca_vs_duration': pearson_correlation(ca_result, duration),
        'ca_vs_outage_range': spearman_correlation(ca_result, outage_range),
        'ca_vs_rfo_category': categorical_correlation(ca_result, rfo_category)
    }
    
    return {
        'correlations': correlations,
        'p_values': calculate_significance(correlations),
        'heatmap_data': prepare_heatmap_data(correlations)
    }
```

### 3. Insight Generation Engine
```python
def generate_insights(data):
    """
    Automated insight generation
    """
    insights = {
        'top_10_rfos': get_top_rfos_by_frequency(data),
        'longest_mttr_rfos': get_longest_mttr_rfos(data),
        'repeated_outage_sites': identify_repeat_offenders(data),
        'weekly_trends': analyze_weekly_trends(data),
        'monthly_trends': analyze_monthly_trends(data),
        'severity_ca_correlation': analyze_severity_impact(data)
    }
    
    return generate_narrative_insights(insights)
```

### 4. Prolonging Analysis
```python
def prolonging_analysis(wo_data):
    """
    Identify events with increasing MTTR over time
    """
    prolonging_events = []
    
    for rfo in wo_data['Final_RFO'].unique():
        rfo_data = wo_data[wo_data['Final_RFO'] == rfo]
        trend = calculate_mttr_trend(rfo_data)
        
        if trend['slope'] > threshold:
            prolonging_events.append({
                'rfo': rfo,
                'trend': trend,
                'recommendation': generate_recommendation(rfo, trend)
            })
    
    return sorted(prolonging_events, key=lambda x: x['trend']['slope'], reverse=True)[:10]
```

## API Endpoints Design

### Data Endpoints
```python
@app.get("/api/data/kpis")
async def get_kpis(filters: FilterParams):
    """Return KPI calculations based on current filters"""

@app.get("/api/data/pivot-count")
async def get_pivot_count(filters: FilterParams):
    """Return count pivot data"""

@app.get("/api/data/pivot-avg-ca")
async def get_pivot_avg_ca(filters: FilterParams):
    """Return average CA pivot data"""

@app.get("/api/data/trends")
async def get_trend_data(filters: FilterParams, chart_type: str):
    """Return trend chart data (count or average)"""

@app.get("/api/data/outage-bars")
async def get_outage_data(filters: FilterParams, data_type: str):
    """Return TodayOutage or H_W bar chart data"""
```

### Insight Endpoints
```python
@app.get("/api/insights/mttr")
async def get_mttr_analysis(filters: FilterParams):
    """Return MTTR analysis results"""

@app.get("/api/insights/correlation")
async def get_correlation_analysis(filters: FilterParams):
    """Return correlation analysis with heatmap data"""

@app.get("/api/insights/prolonging")
async def get_prolonging_report(filters: FilterParams):
    """Return prolonging analysis report"""

@app.get("/api/insights/automated")
async def get_automated_insights(filters: FilterParams):
    """Return automated insight generation"""
```

### Utility Endpoints
```python
@app.get("/api/sites/{intersection_key}")
async def get_site_list(intersection_key: str, filters: FilterParams):
    """Return site IDs for modal display"""

@app.get("/api/export/{data_type}")
async def export_data(data_type: str, filters: FilterParams):
    """Export data as CSV/Excel"""

@app.get("/api/rfo/unmatched")
async def get_unmatched_rfos():
    """Return list of new/unmatched RFOs for analyst review"""
```

## Performance Optimization

### 1. Data Loading Strategy
- **Small datasets (<200k rows)**: Client-side processing
- **Large datasets (>200k rows)**: Server-side aggregation with pagination
- **Caching**: Redis for frequently accessed aggregations

### 2. Query Optimization
```python
# Efficient Site_ID joins
def optimize_site_joins(query):
    return query.filter(
        func.upper(func.trim(table.Site_ID)) == 
        func.upper(func.trim(filter_site_id))
    )

# Indexed aggregations
def create_performance_indexes():
    indexes = [
        'idx_site_id_date',
        'idx_severity_render',
        'idx_week_ca_range',
        'idx_rfo_normalized'
    ]
```

### 3. Frontend Optimization
- **Virtual scrolling** for large tables
- **Debounced filtering** to prevent excessive API calls
- **Progressive loading** for charts and visualizations
- **Memoization** for expensive calculations

## Quality Assurance

### 1. Data Validation
```python
def validate_data_quality(df):
    """
    Comprehensive data quality checks
    """
    checks = {
        'site_id_format': validate_site_id_format(df['Site_ID']),
        'date_consistency': validate_date_ranges(df['Date']),
        'severity_values': validate_severity_range(df['Severity']),
        'ca_result_bounds': validate_ca_bounds(df['CA_Result']),
        'duration_logic': validate_duration_logic(df)
    }
    
    return generate_quality_report(checks)
```

### 2. Testing Strategy
```python
# Unit tests for normalization
def test_rfo_normalization():
    test_cases = [
        ("ATS failure", "ATS Related Error"),
        ("DG controller issue", "DG, Controller Fault"),
        ("grid power outage", "Grid Outage")
    ]
    
    for input_rfo, expected in test_cases:
        assert normalize_rfo(input_rfo) == expected

# Integration tests for API endpoints
def test_kpi_calculations():
    mock_data = create_test_dataset()
    result = calculate_kpis(mock_data, default_filters)
    assert result['total_sites'] > 0
    assert 0 <= result['avg_ca'] <= 100
```

## Deployment & Monitoring

### 1. Environment Setup
```bash
# Requirements
pip install fastapi sqlalchemy pandas openpyxl
pip install uvicorn redis python-multipart
pip install pytest pytest-asyncio

# Database connection test
python -c "from sqlalchemy import create_engine; 
           engine = create_engine('mssql+pyodbc://...'); 
           print('Connection successful')"
```

### 2. Audit Logging
```python
def log_rfo_changes(original_rfo, normalized_rfo, match_score):
    """Log all RFO normalization changes for audit trail"""
    
def log_new_rfo_additions(new_rfo, similarity_scores):
    """Log when new RFOs are added to the canonical list"""
    
def log_data_transformations(transformation_type, affected_rows):
    """Log all data cleaning and transformation operations"""
```

### 3. Error Handling
```python
@app.exception_handler(DatabaseConnectionError)
async def handle_db_error(request, exc):
    return JSONResponse(
        status_code=503,
        content={"error": "Database connection failed", "retry_after": 30}
    )

@app.exception_handler(ExcelFileNotFoundError)
async def handle_excel_error(request, exc):
    return JSONResponse(
        status_code=404,
        content={"error": "Excel file not accessible", "path": exc.file_path}
    )
```

## Success Metrics

### 1. Performance Targets
- **Page Load Time**: < 3 seconds for initial dashboard
- **Filter Response**: < 1 second for filter updates
- **Export Generation**: < 30 seconds for full dataset exports
- **Data Refresh**: < 5 minutes for complete data pipeline

### 2. Accuracy Metrics
- **RFO Match Rate**: > 85% successful fuzzy matches
- **Data Quality Score**: > 95% clean data after processing
- **Correlation Significance**: p-values < 0.05 for meaningful correlations

### 3. User Experience
- **Responsive Design**: Works on desktop, tablet, mobile
- **Accessibility**: WCAG 2.1 AA compliance
- **Export Functionality**: CSV/Excel for all visualizations
- **Modal Interactions**: Smooth, keyboard-accessible

## Risk Mitigation

### 1. Data Risks
- **Connection Failures**: Implement retry logic and fallback data sources
- **Schema Changes**: Version control for database schema expectations
- **Data Quality Issues**: Comprehensive validation with user alerts

### 2. Performance Risks
- **Large Dataset Handling**: Implement pagination and server-side processing
- **Memory Management**: Efficient data structures and garbage collection
- **Concurrent Users**: Load balancing and connection pooling

### 3. Business Continuity
- **Backup Data Sources**: Alternative Excel file locations
- **Graceful Degradation**: Core functionality available even with partial data
- **User Communication**: Clear error messages and status indicators

## Conclusion

This comprehensive BI dashboard project represents a sophisticated data integration and analytics solution. The multi-stage approach ensures data quality, the modular architecture supports scalability, and the advanced analytics provide actionable insights for business decision-making.

The implementation prioritizes performance, user experience, and maintainability while providing the flexibility to adapt to changing business requirements and data sources.