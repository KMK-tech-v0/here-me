"""
FastAPI main application for the BI Dashboard.
Provides RESTful API endpoints for data retrieval, analytics, and dashboard functionality.
"""
from fastapi import FastAPI, HTTPException, Depends, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
import pandas as pd
import numpy as np
import logging
import json
from datetime import datetime, date
import io
import os

from config import config
from database import test_connection, get_table_info
from data_processor import DataProcessor
from analytics import AnalyticsEngine
from rfo_normalizer import RFODetector, generate_rfo_report

# Configure logging
logging.basicConfig(level=getattr(logging, config.LOG_LEVEL), format=config.LOG_FORMAT)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title=config.APP_NAME,
    version=config.APP_VERSION,
    description="Interactive Business Intelligence Dashboard for Telecom Analytics"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
static_path = os.path.join(os.path.dirname(__file__), "..", "frontend", "static")
if os.path.exists(static_path):
    app.mount("/static", StaticFiles(directory=static_path), name="static")

# Initialize global components
data_processor = DataProcessor()
analytics_engine = AnalyticsEngine()
rfo_detector = RFODetector()

# Pydantic models for request/response
class FilterParams(BaseModel):
    location_group_by: Optional[str] = "All"
    state_division: Optional[str] = "All"
    sub_office: Optional[str] = "All"
    township: Optional[str] = "All"
    severity: Optional[str] = "All"
    week: Optional[List[int]] = []
    month: Optional[str] = "All"
    date_from: Optional[date] = None
    date_to: Optional[date] = None

class ExportRequest(BaseModel):
    data_type: str
    filters: FilterParams
    format: str = "csv"

# Health check and system status endpoints
@app.get("/")
async def root():
    """Root endpoint serving the main dashboard."""
    frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend", "index.html")
    if os.path.exists(frontend_path):
        return FileResponse(frontend_path)
    return {"message": "BI Dashboard API", "version": config.APP_VERSION}

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    db_status = test_connection()
    excel_status = os.path.exists(config.get_excel_path())
    
    return {
        "status": "healthy" if db_status and excel_status else "degraded",
        "database": "connected" if db_status else "disconnected",
        "excel_file": "accessible" if excel_status else "not_found",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/api/system/info")
async def system_info():
    """Get system information and data source status."""
    try:
        table_info = get_table_info()
        validation_results = config.validate_paths()
        
        return {
            "database_tables": table_info,
            "excel_file_status": validation_results,
            "config": {
                "max_rows_client_side": config.MAX_ROWS_CLIENT_SIDE,
                "cache_ttl": config.CACHE_TTL,
                "fuzzy_match_threshold": config.FUZZY_MATCH_THRESHOLD
            }
        }
    except Exception as e:
        logger.error(f"System info error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Data loading and filter endpoints
@app.get("/api/data/filters")
async def get_filter_options():
    """Get available filter options for the dashboard."""
    try:
        processed_data = data_processor.load_and_process_all_data()
        filter_options = data_processor.get_filter_options(processed_data)
        
        return {
            "location_group_by": ["All", "Sub_Office", "Township", "State_Division"],
            "state_divisions": ["All"] + filter_options.get('state_divisions', []),
            "sub_offices": ["All"] + filter_options.get('sub_offices', []),
            "townships": ["All"] + filter_options.get('townships', []),
            "severities": ["All"] + [str(s) for s in filter_options.get('severities', [])],
            "week_numbers": filter_options.get('week_numbers', []),
            "months": ["All", "Jan", "Feb", "Mar", "Apr", "May", "Jun", 
                      "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
            "ca_ranges": filter_options.get('ca_ranges', []),
            "outage_ranges": filter_options.get('outage_ranges', []),
            "date_range": filter_options.get('date_range', {})
        }
    except Exception as e:
        logger.error(f"Filter options error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/data/kpis")
async def get_kpis(filters: FilterParams):
    """Calculate and return KPI metrics based on filters."""
    try:
        processed_data = data_processor.load_and_process_all_data()
        
        if 'swo_jun' not in processed_data:
            raise HTTPException(status_code=404, detail="Site data not available")
        
        # Apply filters
        filtered_swo = data_processor.apply_filters(processed_data['swo_jun'], filters.dict())
        
        # Calculate KPIs
        total_sites = len(filtered_swo['Site_ID'].unique())
        active_sites = len(filtered_swo[filtered_swo['Render'] == 'Active']['Site_ID'].unique())
        to_be_active_sites = len(filtered_swo[filtered_swo['Render'] == 'To be Active']['Site_ID'].unique())
        
        # Calculate average CA results
        avg_ca_all = filtered_swo['Avg_CA_Result'].mean() if 'Avg_CA_Result' in filtered_swo.columns else 0
        avg_ca_active = filtered_swo[filtered_swo['Render'] == 'Active']['Avg_CA_Result'].mean() if 'Avg_CA_Result' in filtered_swo.columns else 0
        avg_ca_to_be_active = filtered_swo[filtered_swo['Render'] == 'To be Active']['Avg_CA_Result'].mean() if 'Avg_CA_Result' in filtered_swo.columns else 0
        
        return {
            "total_sites": {
                "value": total_sites,
                "subtext": f"Avg CA: {avg_ca_all:.2f}%" if not pd.isna(avg_ca_all) else "Avg CA: N/A"
            },
            "active_sites": {
                "value": active_sites,
                "subtext": f"Avg CA: {avg_ca_active:.2f}%" if not pd.isna(avg_ca_active) else "Avg CA: N/A"
            },
            "to_be_active_sites": {
                "value": to_be_active_sites,
                "subtext": f"Avg CA: {avg_ca_to_be_active:.2f}%" if not pd.isna(avg_ca_to_be_active) else "Avg CA: N/A"
            }
        }
    except Exception as e:
        logger.error(f"KPI calculation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/data/pivot-count")
async def get_pivot_count(filters: FilterParams):
    """Get count pivot data (Model_Site, Render) × Severity."""
    try:
        processed_data = data_processor.load_and_process_all_data()
        
        if 'swo_jun' not in processed_data:
            raise HTTPException(status_code=404, detail="Site data not available")
        
        filtered_data = data_processor.apply_filters(processed_data['swo_jun'], filters.dict())
        
        # Create pivot table
        pivot_data = filtered_data.groupby(['Model_Site', 'Render', 'Severity']).size().reset_index(name='count')
        
        # Restructure for frontend consumption
        pivot_result = {}
        for _, row in pivot_data.iterrows():
            key = f"{row['Model_Site']}|{row['Render']}"
            if key not in pivot_result:
                pivot_result[key] = {
                    'model_site': row['Model_Site'],
                    'render': row['Render'],
                    'severities': {}
                }
            pivot_result[key]['severities'][str(row['Severity'])] = row['count']
        
        return {"data": list(pivot_result.values())}
    except Exception as e:
        logger.error(f"Pivot count error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/data/pivot-avg-ca")
async def get_pivot_avg_ca(filters: FilterParams):
    """Get average CA pivot data (Model_Site, Render) × Severity."""
    try:
        processed_data = data_processor.load_and_process_all_data()
        
        if 'swo_jun' not in processed_data:
            raise HTTPException(status_code=404, detail="Site data not available")
        
        filtered_data = data_processor.apply_filters(processed_data['swo_jun'], filters.dict())
        
        if 'Avg_CA_Result' not in filtered_data.columns:
            return {"data": [], "message": "CA Result data not available"}
        
        # Create pivot table for average CA
        pivot_data = filtered_data.groupby(['Model_Site', 'Render', 'Severity'])['Avg_CA_Result'].mean().reset_index()
        
        # Restructure for frontend consumption
        pivot_result = {}
        for _, row in pivot_data.iterrows():
            key = f"{row['Model_Site']}|{row['Render']}"
            if key not in pivot_result:
                pivot_result[key] = {
                    'model_site': row['Model_Site'],
                    'render': row['Render'],
                    'severities': {}
                }
            pivot_result[key]['severities'][str(row['Severity'])] = round(row['Avg_CA_Result'], 2)
        
        return {"data": list(pivot_result.values())}
    except Exception as e:
        logger.error(f"Pivot avg CA error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/data/trends")
async def get_trend_data(filters: FilterParams, chart_type: str = Query(..., description="count or average")):
    """Get trend chart data (WeekNumber × CA_Range)."""
    try:
        processed_data = data_processor.load_and_process_all_data()
        
        if 'cax' not in processed_data:
            raise HTTPException(status_code=404, detail="CAX data not available")
        
        cax_data = processed_data['cax']
        
        # Apply date filters if provided
        if filters.date_from or filters.date_to:
            if filters.date_from:
                cax_data = cax_data[cax_data['Date'] >= filters.date_from]
            if filters.date_to:
                cax_data = cax_data[cax_data['Date'] <= filters.date_to]
        
        if chart_type == "count":
            # Count of distinct sites by WeekNumber and CA_Range
            trend_data = cax_data.groupby(['WeekNumber', 'CA_Range'])['Site_ID'].nunique().reset_index()
            trend_data.columns = ['week_number', 'ca_range', 'value']
        elif chart_type == "average":
            # Average CA_Result by WeekNumber and CA_Range
            trend_data = cax_data.groupby(['WeekNumber', 'CA_Range'])['CA_Result'].mean().reset_index()
            trend_data.columns = ['week_number', 'ca_range', 'value']
            trend_data['value'] = trend_data['value'].round(2)
        else:
            raise HTTPException(status_code=400, detail="chart_type must be 'count' or 'average'")
        
        # Convert to format suitable for Chart.js
        chart_data = {}
        for ca_range in trend_data['ca_range'].unique():
            range_data = trend_data[trend_data['ca_range'] == ca_range]
            chart_data[ca_range] = {
                'label': ca_range,
                'data': [
                    {'x': int(row['week_number']), 'y': float(row['value'])}
                    for _, row in range_data.iterrows()
                ]
            }
        
        return {"data": chart_data, "chart_type": chart_type}
    except Exception as e:
        logger.error(f"Trend data error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/data/outage-bars")
async def get_outage_data(filters: FilterParams, data_type: str = Query(..., description="today_outage or hw")):
    """Get outage bar chart data (TodayOutage or H_W)."""
    try:
        processed_data = data_processor.load_and_process_all_data()
        
        data_key = 'today_outage' if data_type == 'today_outage' else 'hw'
        
        if data_key not in processed_data:
            return {"data": [], "message": f"{data_type} data not available"}
        
        outage_data = processed_data[data_key]
        
        if 'Outage_Range' not in outage_data.columns:
            return {"data": [], "message": "Outage_Range column not found"}
        
        # Count distinct sites by Outage_Range
        bar_data = outage_data.groupby('Outage_Range')['Site_ID'].nunique().reset_index()
        bar_data.columns = ['outage_range', 'site_count']
        
        return {
            "data": [
                {"label": row['outage_range'], "value": int(row['site_count'])}
                for _, row in bar_data.iterrows()
            ],
            "data_type": data_type
        }
    except Exception as e:
        logger.error(f"Outage data error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/data/monthly-pivot")
async def get_monthly_pivot(filters: FilterParams):
    """Get monthly pivot data (Model_Site, Render) × Month."""
    try:
        processed_data = data_processor.load_and_process_all_data()
        
        if 'wo_file' not in processed_data:
            raise HTTPException(status_code=404, detail="Work order data not available")
        
        wo_data = processed_data['wo_file']
        
        if 'Month_name' not in wo_data.columns:
            return {"data": [], "message": "Month_name column not found"}
        
        # Merge with site data to get Model_Site and Render
        if 'swo_jun' in processed_data:
            merged_data = wo_data.merge(
                processed_data['swo_jun'][['Site_ID', 'Model_Site', 'Render']], 
                on='Site_ID', 
                how='left'
            )
        else:
            merged_data = wo_data
        
        # Apply filters
        filtered_data = data_processor.apply_filters(merged_data, filters.dict())
        
        # Create monthly pivot
        if 'Model_Site' in filtered_data.columns and 'Render' in filtered_data.columns:
            pivot_data = filtered_data.groupby(['Model_Site', 'Render', 'Month_name'])['Site_ID'].nunique().reset_index()
        else:
            pivot_data = filtered_data.groupby('Month_name')['Site_ID'].nunique().reset_index()
            pivot_data['Model_Site'] = 'Unknown'
            pivot_data['Render'] = 'Unknown'
        
        # Restructure for frontend
        pivot_result = {}
        for _, row in pivot_data.iterrows():
            key = f"{row['Model_Site']}|{row['Render']}"
            if key not in pivot_result:
                pivot_result[key] = {
                    'model_site': row['Model_Site'],
                    'render': row['Render'],
                    'months': {}
                }
            pivot_result[key]['months'][row['Month_name']] = int(row['Site_ID'])
        
        return {"data": list(pivot_result.values())}
    except Exception as e:
        logger.error(f"Monthly pivot error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Site ID modal endpoints
@app.post("/api/sites/{intersection_key}")
async def get_site_list(intersection_key: str, filters: FilterParams):
    """Get site IDs for modal display based on intersection key."""
    try:
        processed_data = data_processor.load_and_process_all_data()
        
        # Parse intersection key (format: "table_type:key1:key2:...")
        parts = intersection_key.split(":")
        table_type = parts[0]
        
        if table_type == "pivot_count" or table_type == "pivot_avg":
            # Format: "pivot_count:model_site:render:severity"
            if len(parts) >= 4:
                model_site, render, severity = parts[1], parts[2], parts[3]
                filtered_data = data_processor.apply_filters(processed_data['swo_jun'], filters.dict())
                site_list = filtered_data[
                    (filtered_data['Model_Site'] == model_site) &
                    (filtered_data['Render'] == render) &
                    (filtered_data['Severity'] == int(severity))
                ]['Site_ID'].unique().tolist()
            else:
                site_list = []
        
        elif table_type == "outage_bar":
            # Format: "outage_bar:data_type:outage_range"
            if len(parts) >= 3:
                data_type, outage_range = parts[1], parts[2]
                data_key = 'today_outage' if data_type == 'today_outage' else 'hw'
                if data_key in processed_data:
                    site_list = processed_data[data_key][
                        processed_data[data_key]['Outage_Range'] == outage_range
                    ]['Site_ID'].unique().tolist()
                else:
                    site_list = []
            else:
                site_list = []
        
        elif table_type == "trend":
            # Format: "trend:week_number:ca_range"
            if len(parts) >= 3:
                week_number, ca_range = int(parts[1]), parts[2]
                if 'cax' in processed_data:
                    site_list = processed_data['cax'][
                        (processed_data['cax']['WeekNumber'] == week_number) &
                        (processed_data['cax']['CA_Range'] == ca_range)
                    ]['Site_ID'].unique().tolist()
                else:
                    site_list = []
            else:
                site_list = []
        
        else:
            site_list = []
        
        return {
            "site_ids": sorted(site_list),
            "count": len(site_list),
            "intersection_key": intersection_key
        }
    except Exception as e:
        logger.error(f"Site list error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Analytics endpoints
@app.post("/api/insights/mttr")
async def get_mttr_analysis(filters: FilterParams, group_by: Optional[str] = Query(None)):
    """Get MTTR analysis results."""
    try:
        processed_data = data_processor.load_and_process_all_data()
        
        if 'wo_file' not in processed_data:
            raise HTTPException(status_code=404, detail="Work order data not available")
        
        wo_data = processed_data['wo_file']
        filtered_data = data_processor.apply_filters(wo_data, filters.dict())
        
        mttr_results = analytics_engine.calculate_mttr(filtered_data, group_by)
        
        return mttr_results
    except Exception as e:
        logger.error(f"MTTR analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/insights/correlation")
async def get_correlation_analysis(filters: FilterParams):
    """Get correlation analysis with heatmap data."""
    try:
        processed_data = data_processor.load_and_process_all_data()
        merged_data = data_processor.merge_data(processed_data)
        filtered_data = data_processor.apply_filters(merged_data, filters.dict())
        
        correlation_results = analytics_engine.correlation_analysis(filtered_data)
        
        return correlation_results
    except Exception as e:
        logger.error(f"Correlation analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/insights/prolonging")
async def get_prolonging_report(filters: FilterParams):
    """Get prolonging analysis report."""
    try:
        processed_data = data_processor.load_and_process_all_data()
        
        if 'wo_file' not in processed_data:
            raise HTTPException(status_code=404, detail="Work order data not available")
        
        wo_data = processed_data['wo_file']
        filtered_data = data_processor.apply_filters(wo_data, filters.dict())
        
        prolonging_results = analytics_engine.prolonging_analysis(filtered_data)
        
        return prolonging_results
    except Exception as e:
        logger.error(f"Prolonging analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/insights/automated")
async def get_automated_insights(filters: FilterParams):
    """Get automated insight generation."""
    try:
        processed_data = data_processor.load_and_process_all_data()
        
        # Apply filters to relevant datasets
        filtered_data = {}
        for key, df in processed_data.items():
            filtered_data[key] = data_processor.apply_filters(df, filters.dict())
        
        insights = analytics_engine.generate_automated_insights(filtered_data)
        
        return insights
    except Exception as e:
        logger.error(f"Automated insights error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/analytics/rfo-prediction")
async def get_rfo_prediction_analysis(filters: FilterParams):
    """Train and return RFO prediction model analysis."""
    try:
        processed_data = data_processor.load_and_process_all_data()
        
        if 'wo_file' not in processed_data:
            raise HTTPException(status_code=404, detail="Work order data not available")
        
        wo_data = processed_data['wo_file']
        filtered_data = data_processor.apply_filters(wo_data, filters.dict())
        
        model_performance = analytics_engine.train_rfo_classification_model(filtered_data)
        
        return model_performance
    except Exception as e:
        logger.error(f"RFO prediction analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/analytics/outage-forecast")
async def get_outage_forecast_analysis(filters: FilterParams):
    """Generate and return outage forecast."""
    try:
        processed_data = data_processor.load_and_process_all_data()
        
        if 'wo_file' not in processed_data:
            raise HTTPException(status_code=404, detail="Work order data not available")
        
        wo_data = processed_data['wo_file']
        filtered_data = data_processor.apply_filters(wo_data, filters.dict())
        
        forecast_data = analytics_engine.get_outage_forecast(filtered_data)
        
        return forecast_data
    except Exception as e:
        logger.error(f"Outage forecast analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/analytics/site-clusters")
async def get_site_clusters_analysis(filters: FilterParams, n_clusters: int = Query(4, description="Number of clusters to form")):
    """Perform and return site clustering analysis."""
    try:
        processed_data = data_processor.load_and_process_all_data()
        
        if 'wo_file' not in processed_data:
            raise HTTPException(status_code=404, detail="Work order data not available")
        
        wo_data = processed_data['wo_file']
        filtered_data = data_processor.apply_filters(wo_data, filters.dict())
        
        cluster_data = analytics_engine.get_site_clusters(filtered_data, n_clusters)
        
        return cluster_data
    except Exception as e:
        logger.error(f"Site clustering analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# RFO management endpoints
@app.get("/api/rfo/unmatched")
async def get_unmatched_rfos():
    """Get list of new/unmatched RFOs for analyst review."""
    try:
        new_rfos = rfo_detector.get_new_rfos()
        rfo_report = generate_rfo_report(rfo_detector)
        
        return {
            "new_rfos": new_rfos,
            "report": rfo_report,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Unmatched RFOs error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/rfo/add")
async def add_rfo_to_canonical(rfo_text: str, priority: str = "Moderate Impact"):
    """Add a new RFO to the canonical list."""
    try:
        new_code = rfo_detector.add_rfo_to_canonical(rfo_text, priority)
        
        return {
            "success": True,
            "new_code": new_code,
            "rfo_text": rfo_text,
            "priority": priority,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Add RFO error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Export endpoints
@app.post("/api/export/{data_type}")
async def export_data(data_type: str, export_request: ExportRequest):
    """Export data as CSV or Excel."""
    try:
        processed_data = data_processor.load_and_process_all_data()
        
        # Get the requested data
        if data_type == "kpis":
            # Export KPI summary
            kpis = await get_kpis(export_request.filters)
            df = pd.DataFrame([kpis])
        elif data_type == "pivot_count":
            pivot_data = await get_pivot_count(export_request.filters)
            df = pd.json_normalize(pivot_data['data'])
        elif data_type == "pivot_avg_ca":
            pivot_data = await get_pivot_avg_ca(export_request.filters)
            df = pd.json_normalize(pivot_data['data'])
        elif data_type in processed_data:
            df = data_processor.apply_filters(processed_data[data_type], export_request.filters.dict())
        else:
            raise HTTPException(status_code=404, detail=f"Data type '{data_type}' not found")
        
        # Generate export file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{data_type}_export_{timestamp}"
        
        if export_request.format == "csv":
            output = io.StringIO()
            df.to_csv(output, index=False)
            content = output.getvalue()
            media_type = "text/csv"
            filename += ".csv"
        elif export_request.format == "excel":
            output = io.BytesIO()
            df.to_excel(output, index=False, engine='openpyxl')
            content = output.getvalue()
            media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            filename += ".xlsx"
        else:
            raise HTTPException(status_code=400, detail="Format must be 'csv' or 'excel'")
        
        return {
            "filename": filename,
            "content": content,
            "media_type": media_type,
            "row_count": len(df)
        }
    except Exception as e:
        logger.error(f"Export error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Background task for data refresh
@app.post("/api/admin/refresh-data")
async def refresh_data(background_tasks: BackgroundTasks):
    """Refresh all cached data."""
    def refresh_task():
        try:
            # Clear cache
            data_processor._cached_data.clear()
            data_processor._cache_timestamp.clear()
            
            # Reload data
            data_processor.load_and_process_all_data()
            logger.info("Data refresh completed successfully")
        except Exception as e:
            logger.error(f"Data refresh failed: {e}")
    
    background_tasks.add_task(refresh_task)
    
    return {
        "message": "Data refresh initiated",
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    import uvicorn
    
    # Test database connection on startup
    if not test_connection():
        logger.error("Database connection failed - check configuration")
    else:
        logger.info("Database connection successful")
    
    # Start the server
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=config.DEBUG,
        log_level=config.LOG_LEVEL.lower()
    )