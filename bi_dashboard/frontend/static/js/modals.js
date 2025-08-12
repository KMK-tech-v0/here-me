/**
 * Modal Management for BI Dashboard
 * Handles site ID modals and analytics modals
 */

// Modal instances
let siteModal;
let currentSiteData = [];

// Initialize modals when DOM is ready
$(document).ready(function() {
    siteModal = new bootstrap.Modal(document.getElementById('siteModal'));
});

/**
 * Show site ID modal with data
 */
async function showSiteModal(intersectionKey) {
    try {
        showLoading(true);
        
        // Fetch site IDs for the intersection
        const response = await fetch(`${API_BASE}/sites/${intersectionKey}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(currentFilters)
        });
        
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        
        const data = await response.json();
        currentSiteData = data.site_ids;
        
        // Update modal content
        $('#siteIdList').val(currentSiteData.join('\n'));
        $('#siteCount').text(data.count);
        
        // Show modal
        siteModal.show();
        
    } catch (error) {
        console.error('Failed to load site data:', error);
        showError('Failed to load site data: ' + error.message);
    } finally {
        showLoading(false);
    }
}

/**
 * Copy site IDs to clipboard
 */
function copySiteIds() {
    const textarea = document.getElementById('siteIdList');
    textarea.select();
    textarea.setSelectionRange(0, 99999); // For mobile devices
    
    try {
        document.execCommand('copy');
        showSuccess('Site IDs copied to clipboard');
    } catch (err) {
        console.error('Failed to copy:', err);
        showError('Failed to copy to clipboard');
    }
}

/**
 * Export site IDs as CSV
 */
function exportSiteIds() {
    if (currentSiteData.length === 0) {
        showError('No site data to export');
        return;
    }
    
    // Create CSV content
    const csvContent = 'Site_ID\n' + currentSiteData.join('\n');
    
    // Create and download file
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `site_ids_${new Date().toISOString().slice(0, 10)}.csv`;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
    
    showSuccess(`Exported ${currentSiteData.length} site IDs`);
}

/**
 * Show MTTR analysis modal
 */
async function showMTTRAnalysis() {
    try {
        showLoading(true);
        
        const response = await fetch(`${API_BASE}/insights/mttr`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(currentFilters)
        });
        
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        
        const data = await response.json();
        displayMTTRAnalysis(data);
        
    } catch (error) {
        console.error('Failed to load MTTR analysis:', error);
        showError('Failed to load MTTR analysis: ' + error.message);
    } finally {
        showLoading(false);
    }
}

/**
 * Display MTTR analysis results
 */
function displayMTTRAnalysis(data) {
    const content = $('#analyticsContent');
    
    if (data.error) {
        content.html(`
            <div class="alert alert-warning">
                <i class="fas fa-exclamation-triangle me-2"></i>
                ${data.error}
            </div>
        `);
        return;
    }
    
    let html = `
        <div class="row">
            <div class="col-md-6">
                <h6 class="text-primary mb-3">
                    <i class="fas fa-clock me-2"></i>Overall MTTR Metrics
                </h6>
    `;
    
    if (data.overall_mttr) {
        const overall = data.overall_mttr;
        html += `
            <div class="analytics-metric">
                <div class="row">
                    <div class="col-6">
                        <strong>Mean MTTR:</strong><br>
                        <span class="h5 text-primary">${overall.mean_formatted || 'N/A'}</span>
                    </div>
                    <div class="col-6">
                        <strong>Median MTTR:</strong><br>
                        <span class="h5 text-info">${overall.median_formatted || 'N/A'}</span>
                    </div>
                </div>
                <div class="row mt-2">
                    <div class="col-6">
                        <strong>Min MTTR:</strong><br>
                        <span class="text-success">${overall.min_formatted || 'N/A'}</span>
                    </div>
                    <div class="col-6">
                        <strong>Max MTTR:</strong><br>
                        <span class="text-danger">${overall.max_formatted || 'N/A'}</span>
                    </div>
                </div>
                <div class="mt-2">
                    <strong>Total Events:</strong> ${overall.count || 0}
                </div>
            </div>
        `;
    }
    
    html += `</div><div class="col-md-6">`;
    
    // Top longest MTTR events
    if (data.top_longest_mttr && data.top_longest_mttr.length > 0) {
        html += `
            <h6 class="text-primary mb-3">
                <i class="fas fa-exclamation-triangle me-2"></i>Top Longest MTTR Events
            </h6>
            <div class="table-responsive">
                <table class="table table-sm table-hover">
                    <thead class="table-dark">
                        <tr>
                            <th>Site ID</th>
                            <th>RFO</th>
                            <th>Duration</th>
                            <th>Date</th>
                        </tr>
                    </thead>
                    <tbody>
        `;
        
        data.top_longest_mttr.slice(0, 10).forEach(event => {
            html += `
                <tr>
                    <td>${event.Site_ID || 'N/A'}</td>
                    <td class="text-truncate" style="max-width: 150px;" title="${event.Final_RFO || 'N/A'}">
                        ${event.Final_RFO || 'N/A'}
                    </td>
                    <td class="text-danger">${event.Duration_Formatted || 'N/A'}</td>
                    <td>${event.Date || 'N/A'}</td>
                </tr>
            `;
        });
        
        html += `
                    </tbody>
                </table>
            </div>
        `;
    }
    
    html += `</div></div>`;
    
    // MTTR by RFO type
    if (data.mttr_by_Final_RFO) {
        html += `
            <div class="row mt-4">
                <div class="col-12">
                    <h6 class="text-primary mb-3">
                        <i class="fas fa-chart-bar me-2"></i>MTTR by RFO Type
                    </h6>
                    <div class="table-responsive">
                        <table class="table table-sm table-hover">
                            <thead class="table-dark">
                                <tr>
                                    <th>RFO Type</th>
                                    <th>Mean MTTR</th>
                                    <th>Median MTTR</th>
                                    <th>Event Count</th>
                                    <th>Std Deviation</th>
                                </tr>
                            </thead>
                            <tbody>
        `;
        
        Object.entries(data.mttr_by_Final_RFO).forEach(([rfo, metrics]) => {
            html += `
                <tr>
                    <td class="text-truncate" style="max-width: 200px;" title="${rfo}">
                        ${rfo}
                    </td>
                    <td>${metrics.mean_formatted || 'N/A'}</td>
                    <td>${metrics.median_formatted || 'N/A'}</td>
                    <td>${metrics.count || 0}</td>
                    <td>${metrics.std ? metrics.std.toFixed(2) + 's' : 'N/A'}</td>
                </tr>
            `;
        });
        
        html += `
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        `;
    }
    
    content.html(html);
}

/**
 * Show correlation analysis modal
 */
async function showCorrelationAnalysis() {
    try {
        showLoading(true);
        
        const response = await fetch(`${API_BASE}/insights/correlation`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(currentFilters)
        });
        
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        
        const data = await response.json();
        displayCorrelationAnalysis(data);
        
    } catch (error) {
        console.error('Failed to load correlation analysis:', error);
        showError('Failed to load correlation analysis: ' + error.message);
    } finally {
        showLoading(false);
    }
}

/**
 * Display correlation analysis results
 */
function displayCorrelationAnalysis(data) {
    const content = $('#analyticsContent');
    
    if (data.error) {
        content.html(`
            <div class="alert alert-warning">
                <i class="fas fa-exclamation-triangle me-2"></i>
                ${data.error}
            </div>
        `);
        return;
    }
    
    let html = `
        <div class="row">
            <div class="col-md-8">
                <h6 class="text-primary mb-3">
                    <i class="fas fa-project-diagram me-2"></i>Correlation Heatmap
                </h6>
                <div id="correlationHeatmap"></div>
            </div>
            <div class="col-md-4">
                <h6 class="text-primary mb-3">
                    <i class="fas fa-list me-2"></i>Correlation Summary
                </h6>
    `;
    
    if (data.interpretation && data.interpretation.length > 0) {
        html += '<div class="analytics-metric">';
        data.interpretation.forEach(interpretation => {
            html += `<p class="mb-2"><small>${interpretation}</small></p>`;
        });
        html += '</div>';
    }
    
    html += `</div></div>`;
    
    // Categorical correlations
    if (data.categorical_correlations) {
        html += `
            <div class="row mt-4">
                <div class="col-12">
                    <h6 class="text-primary mb-3">
                        <i class="fas fa-tags me-2"></i>Categorical Analysis
                    </h6>
                    <div class="row">
        `;
        
        Object.entries(data.categorical_correlations).forEach(([category, categoryData]) => {
            html += `
                <div class="col-md-6 mb-3">
                    <div class="analytics-metric">
                        <h6>${category.replace('_', ' ').toUpperCase()}</h6>
                        <div class="table-responsive">
                            <table class="table table-sm">
                                <thead>
                                    <tr>
                                        <th>Category</th>
                                        <th>Avg CA</th>
                                        <th>Count</th>
                                    </tr>
                                </thead>
                                <tbody>
            `;
            
            Object.entries(categoryData).forEach(([cat, metrics]) => {
                html += `
                    <tr>
                        <td>${cat}</td>
                        <td>${metrics.mean ? metrics.mean.toFixed(2) + '%' : 'N/A'}</td>
                        <td>${metrics.count || 0}</td>
                    </tr>
                `;
            });
            
            html += `
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            `;
        });
        
        html += `</div></div>`;
    }
    
    content.html(html);
    
    // Create correlation heatmap
    if (data.heatmap_data) {
        setTimeout(() => {
            createCorrelationHeatmap('correlationHeatmap', data.heatmap_data);
        }, 100);
    }
}

/**
 * Show prolonging analysis modal
 */
async function showProlongingAnalysis() {
    try {
        showLoading(true);
        
        const response = await fetch(`${API_BASE}/insights/prolonging`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(currentFilters)
        });
        
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        
        const data = await response.json();
        displayProlongingAnalysis(data);
        
    } catch (error) {
        console.error('Failed to load prolonging analysis:', error);
        showError('Failed to load prolonging analysis: ' + error.message);
    } finally {
        showLoading(false);
    }
}

/**
 * Display prolonging analysis results
 */
function displayProlongingAnalysis(data) {
    const content = $('#analyticsContent');
    
    if (data.error) {
        content.html(`
            <div class="alert alert-warning">
                <i class="fas fa-exclamation-triangle me-2"></i>
                ${data.error}
            </div>
        `);
        return;
    }
    
    let html = `
        <div class="row">
            <div class="col-12">
                <h6 class="text-primary mb-3">
                    <i class="fas fa-trending-up me-2"></i>Prolonging Analysis Summary
                </h6>
                <div class="analytics-metric">
                    <p>${data.analysis_summary || 'No prolonging trends detected.'}</p>
                    <p><strong>Total Prolonging RFOs:</strong> ${data.total_prolonging_count || 0}</p>
                </div>
            </div>
        </div>
    `;
    
    if (data.top_prolonging_rfos && data.top_prolonging_rfos.length > 0) {
        html += `
            <div class="row mt-4">
                <div class="col-12">
                    <h6 class="text-primary mb-3">
                        <i class="fas fa-exclamation-circle me-2"></i>Top 10 Prolonging RFOs
                    </h6>
                    <div class="table-responsive">
                        <table class="table table-sm table-hover">
                            <thead class="table-dark">
                                <tr>
                                    <th>RFO Type</th>
                                    <th>Trend Slope</th>
                                    <th>R²</th>
                                    <th>P-Value</th>
                                    <th>Event Count</th>
                                    <th>Avg Duration</th>
                                    <th>Recommendation</th>
                                </tr>
                            </thead>
                            <tbody>
        `;
        
        data.top_prolonging_rfos.forEach(item => {
            const trend = item.trend;
            const slopeClass = trend.slope > 1000 ? 'text-danger' : trend.slope > 100 ? 'text-warning' : 'text-info';
            
            html += `
                <tr>
                    <td class="text-truncate" style="max-width: 200px;" title="${item.rfo}">
                        ${item.rfo}
                    </td>
                    <td class="${slopeClass}">
                        ${trend.slope ? trend.slope.toFixed(2) : 'N/A'}
                    </td>
                    <td>${trend.r_squared ? trend.r_squared.toFixed(3) : 'N/A'}</td>
                    <td>${trend.p_value ? trend.p_value.toFixed(3) : 'N/A'}</td>
                    <td>${item.event_count || 0}</td>
                    <td>${item.avg_duration ? formatDuration(item.avg_duration) : 'N/A'}</td>
                    <td class="text-truncate" style="max-width: 300px;" title="${item.recommendation}">
                        ${item.recommendation}
                    </td>
                </tr>
            `;
        });
        
        html += `
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        `;
    }
    
    content.html(html);
}

/**
 * Show automated insights modal
 */
async function showAutomatedInsights() {
    try {
        showLoading(true);
        
        const response = await fetch(`${API_BASE}/insights/automated`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(currentFilters)
        });
        
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        
        const data = await response.json();
        displayAutomatedInsights(data);
        
    } catch (error) {
        console.error('Failed to load automated insights:', error);
        showError('Failed to load automated insights: ' + error.message);
    } finally {
        showLoading(false);
    }
}

/**
 * Display automated insights results
 */
function displayAutomatedInsights(data) {
    const content = $('#analyticsContent');
    
    let html = `
        <div class="row">
            <div class="col-12">
                <h6 class="text-primary mb-3">
                    <i class="fas fa-lightbulb me-2"></i>Automated Insights
                </h6>
    `;
    
    // Narrative insights
    if (data.narrative && data.narrative.length > 0) {
        html += '<div class="analytics-metric border-start-primary">';
        data.narrative.forEach(insight => {
            html += `<p class="mb-2"><i class="fas fa-arrow-right me-2 text-primary"></i>${insight}</p>`;
        });
        html += '</div>';
    }
    
    html += `</div></div>`;
    
    // Top 10 RFOs
    if (data.top_10_rfos && data.top_10_rfos.data) {
        html += `
            <div class="row mt-4">
                <div class="col-md-6">
                    <h6 class="text-primary mb-3">
                        <i class="fas fa-chart-bar me-2"></i>Top 10 RFOs by Frequency
                    </h6>
                    <div class="analytics-metric">
                        <p><strong>Total Events:</strong> ${data.top_10_rfos.total_events || 0}</p>
                        <p><strong>Top RFO Percentage:</strong> ${data.top_10_rfos.top_rfo_percentage ? data.top_10_rfos.top_rfo_percentage.toFixed(1) + '%' : 'N/A'}</p>
                    </div>
                    <div class="table-responsive">
                        <table class="table table-sm">
                            <thead class="table-dark">
                                <tr>
                                    <th>RFO</th>
                                    <th>Count</th>
                                    <th>%</th>
                                </tr>
                            </thead>
                            <tbody>
        `;
        
        const totalEvents = data.top_10_rfos.total_events || 1;
        Object.entries(data.top_10_rfos.data).slice(0, 10).forEach(([rfo, count]) => {
            const percentage = ((count / totalEvents) * 100).toFixed(1);
            html += `
                <tr>
                    <td class="text-truncate" style="max-width: 200px;" title="${rfo}">${rfo}</td>
                    <td>${count}</td>
                    <td>${percentage}%</td>
                </tr>
            `;
        });
        
        html += `
                            </tbody>
                        </table>
                    </div>
                </div>
        `;
    }
    
    // Repeat offender sites
    if (data.repeat_offender_sites && data.repeat_offender_sites.data) {
        html += `
                <div class="col-md-6">
                    <h6 class="text-primary mb-3">
                        <i class="fas fa-exclamation-triangle me-2"></i>Repeat Offender Sites
                    </h6>
                    <div class="analytics-metric">
                        <p><strong>Total Repeat Offenders:</strong> ${data.repeat_offender_sites.total_repeat_offenders || 0}</p>
                        <p><strong>Threshold:</strong> ${data.repeat_offender_sites.threshold ? data.repeat_offender_sites.threshold.toFixed(1) : 'N/A'} outages</p>
                    </div>
                    <div class="table-responsive">
                        <table class="table table-sm">
                            <thead class="table-dark">
                                <tr>
                                    <th>Site ID</th>
                                    <th>Outage Count</th>
                                </tr>
                            </thead>
                            <tbody>
        `;
        
        Object.entries(data.repeat_offender_sites.data).slice(0, 10).forEach(([siteId, count]) => {
            html += `
                <tr>
                    <td>${siteId}</td>
                    <td class="text-danger">${count}</td>
                </tr>
            `;
        });
        
        html += `
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        `;
    }
    
    // Weekly trends
    if (data.weekly_trends && data.weekly_trends.data) {
        html += `
            <div class="row mt-4">
                <div class="col-md-6">
                    <h6 class="text-primary mb-3">
                        <i class="fas fa-chart-line me-2"></i>Weekly Trends
                    </h6>
                    <div class="analytics-metric">
                        <p><strong>Trend Direction:</strong> 
                            <span class="badge ${data.weekly_trends.trend_direction === 'improving' ? 'bg-success' : 
                                                data.weekly_trends.trend_direction === 'declining' ? 'bg-danger' : 'bg-secondary'}">
                                ${data.weekly_trends.trend_direction.replace('_', ' ').toUpperCase()}
                            </span>
                        </p>
                    </div>
                </div>
            </div>
        `;
    }
    
    content.html(html);
}

// Format duration helper function
function formatDuration(seconds) {
    if (!seconds || seconds <= 0) return "0.00:00:00";
    
    const days = Math.floor(seconds / 86400);
    const hours = Math.floor((seconds % 86400) / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = Math.floor(seconds % 60);
    
    return `${days}.${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}

// Export functions for global access
window.showSiteModal = showSiteModal;
window.copySiteIds = copySiteIds;
window.exportSiteIds = exportSiteIds;
window.showMTTRAnalysis = showMTTRAnalysis;
window.showCorrelationAnalysis = showCorrelationAnalysis;
window.showProlongingAnalysis = showProlongingAnalysis;
window.showAutomatedInsights = showAutomatedInsights;