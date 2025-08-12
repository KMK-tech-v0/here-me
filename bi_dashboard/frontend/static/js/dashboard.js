

/**
 * Show site clustering analysis
 */
async function showSiteClusteringAnalysis() {
    try {
        showLoading(true);
        const data = await loadSiteClusteringAnalysis();
        updateSiteClusteringAnalysis(data);
    } catch (error) {
        console.error('Failed to show site clustering analysis:', error);
        showError('Failed to load site clustering analysis: ' + error.message);
    } finally {
        showLoading(false);
    }
}

/**
 * Load site clustering analysis data
 */
async function loadSiteClusteringAnalysis() {
    const response = await fetch(`${API_BASE}/analytics/site-clusters`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(currentFilters)
    });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    return await response.json();
}

/**
 * Update site clustering analysis view
 */
function updateSiteClusteringAnalysis(data) {
    const container = $('#analyticsContent');
    container.empty();

    if (data.error) {
        container.html(`<div class="alert alert-warning">${data.error}</div>`);
        return;
    }

    const summary = data.summary;
    const clusters = data.clusters;

    let html = '<div class="row">';

    // Cluster Summary Table
    html += '<div class="col-md-6">';
    html += '<h5>Cluster Summary</h5>';
    html += '<table class="table table-sm table-bordered">';
    html += '<thead class="table-dark"><tr><th>Cluster</th><th>Site Count</th><th>Avg. Outage Count</th><th>Avg. Duration (hours)</th></tr></thead>';
    html += '<tbody>';
    summary.forEach(cluster => {
        html += `<tr>
            <td>${cluster.cluster}</td>
            <td>${cluster.site_count}</td>
            <td>${cluster.avg_outage_count.toFixed(2)}</td>
            <td>${(cluster.avg_duration / 3600).toFixed(2)}</td>
        </tr>`;
    });
    html += '</tbody></table>';
    html += '</div>';

    // Cluster Scatter Plot
    html += '<div class="col-md-6">';
    html += '<h5>Cluster Visualization</h5>';
    html += '<canvas id="clusterChart" height="300"></canvas>';
    html += '</div>';

    html += '</div>'; // end row

    container.html(html);

    createClusterChart('clusterChart', clusters);
}

window.showSiteClusteringAnalysis = showSiteClusteringAnalysis;
