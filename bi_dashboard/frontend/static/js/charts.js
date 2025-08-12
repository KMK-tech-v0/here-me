/**
 * Chart.js Integration for BI Dashboard
 * Handles all chart creation and management
 */

// Chart instances storage
let chartInstances = {};

// Chart color palette
const chartColors = {
    primary: '#0d6efd',
    secondary: '#6c757d',
    success: '#198754',
    warning: '#ffc107',
    danger: '#dc3545',
    info: '#0dcaf0',
    light: '#f8f9fa',
    dark: '#212529'
};

// Extended color palette for multiple series
const colorPalette = [
    '#0d6efd', '#198754', '#ffc107', '#dc3545', '#0dcaf0', '#6f42c1',
    '#fd7e14', '#20c997', '#e83e8c', '#6610f2', '#d63384', '#495057'
];

/**
 * Create a bar chart
 */
function createBarChart(canvasId, data, title) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) {
        console.error(`Canvas element ${canvasId} not found`);
        return;
    }
    
    // Destroy existing chart if it exists
    if (chartInstances[canvasId]) {
        chartInstances[canvasId].destroy();
    }
    
    const chartData = {
        labels: data.map(item => item.label),
        datasets: [{
            label: 'Site Count',
            data: data.map(item => item.value),
            backgroundColor: colorPalette.slice(0, data.length),
            borderColor: colorPalette.slice(0, data.length),
            borderWidth: 1,
            borderRadius: 4,
            borderSkipped: false
        }]
    };
    
    const config = {
        type: 'bar',
        data: chartData,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                title: {
                    display: true,
                    text: title,
                    font: {
                        size: 16,
                        weight: 'bold'
                    }
                },
                legend: {
                    display: false
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return `${context.label}: ${context.parsed.y} sites`;
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        stepSize: 1
                    },
                    title: {
                        display: true,
                        text: 'Number of Sites'
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: 'Outage Range'
                    }
                }
            },
            onClick: (event, elements) => {
                if (elements.length > 0) {
                    const index = elements[0].index;
                    const label = data[index].label;
                    const dataType = canvasId.includes('today') ? 'today_outage' : 'hw';
                    const actionKey = `outage_bar:${dataType}:${label}`;
                    showSiteModal(actionKey);
                }
            }
        }
    };
    
    chartInstances[canvasId] = new Chart(ctx, config);
}

/**
 * Create a trend line chart
 */
function createTrendChart(canvasId, data, title) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) {
        console.error(`Canvas element ${canvasId} not found`);
        return;
    }
    
    // Destroy existing chart if it exists
    if (chartInstances[canvasId]) {
        chartInstances[canvasId].destroy();
    }
    
    // Prepare datasets
    const datasets = [];
    let colorIndex = 0;
    
    for (const [caRange, seriesData] of Object.entries(data)) {
        datasets.push({
            label: caRange,
            data: seriesData.data,
            borderColor: colorPalette[colorIndex % colorPalette.length],
            backgroundColor: colorPalette[colorIndex % colorPalette.length] + '20',
            borderWidth: 2,
            fill: false,
            tension: 0.1,
            pointRadius: 4,
            pointHoverRadius: 6
        });
        colorIndex++;
    }
    
    const config = {
        type: 'line',
        data: {
            datasets: datasets
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                title: {
                    display: true,
                    text: title,
                    font: {
                        size: 16,
                        weight: 'bold'
                    }
                },
                legend: {
                    display: true,
                    position: 'top'
                },
                tooltip: {
                    mode: 'index',
                    intersect: false,
                    callbacks: {
                        label: function(context) {
                            const yLabel = title.includes('Count') ? ' sites' : '%';
                            return `${context.dataset.label}: ${context.parsed.y}${yLabel}`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    type: 'linear',
                    position: 'bottom',
                    title: {
                        display: true,
                        text: 'Week Number'
                    },
                    ticks: {
                        stepSize: 1
                    }
                },
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: title.includes('Count') ? 'Number of Sites' : 'Average CA Result (%)'
                    }
                }
            },
            interaction: {
                mode: 'nearest',
                axis: 'x',
                intersect: false
            },
            onClick: (event, elements) => {
                if (elements.length > 0) {
                    const element = elements[0];
                    const datasetIndex = element.datasetIndex;
                    const dataIndex = element.index;
                    const dataset = chartInstances[canvasId].data.datasets[datasetIndex];
                    const point = dataset.data[dataIndex];
                    const caRange = dataset.label;
                    const weekNumber = point.x;
                    
                    const actionKey = `trend:${weekNumber}:${caRange}`;
                    showSiteModal(actionKey);
                }
            }
        }
    };
    
    chartInstances[canvasId] = new Chart(ctx, config);
}

/**
 * Create a correlation heatmap
 */
function createCorrelationHeatmap(containerId, correlationData) {
    const container = document.getElementById(containerId);
    if (!container) {
        console.error(`Container element ${containerId} not found`);
        return;
    }
    
    // Clear existing content
    container.innerHTML = '';
    
    if (!correlationData || correlationData.length === 0) {
        container.innerHTML = '<p class="text-muted">No correlation data available</p>';
        return;
    }
    
    // Get unique variables
    const variables = [...new Set(correlationData.map(d => d.variable1))];
    const gridSize = variables.length;
    
    // Create heatmap container
    const heatmapDiv = document.createElement('div');
    heatmapDiv.className = 'correlation-heatmap';
    heatmapDiv.style.gridTemplateColumns = `repeat(${gridSize}, 1fr)`;
    heatmapDiv.style.gridTemplateRows = `repeat(${gridSize}, 1fr)`;
    
    // Create cells
    correlationData.forEach(item => {
        const cell = document.createElement('div');
        cell.className = 'correlation-cell';
        cell.textContent = item.correlation.toFixed(3);
        cell.title = `${item.variable1} vs ${item.variable2}: ${item.correlation.toFixed(3)}`;
        
        // Color based on correlation strength
        const absCorr = Math.abs(item.correlation);
        if (absCorr >= 0.7) {
            cell.style.backgroundColor = item.correlation > 0 ? '#198754' : '#dc3545';
        } else if (absCorr >= 0.3) {
            cell.style.backgroundColor = item.correlation > 0 ? '#20c997' : '#fd7e14';
        } else {
            cell.style.backgroundColor = '#6c757d';
        }
        
        heatmapDiv.appendChild(cell);
    });
    
    // Add variable labels
    const labelsDiv = document.createElement('div');
    labelsDiv.className = 'correlation-labels mb-3';
    variables.forEach((variable, index) => {
        const label = document.createElement('span');
        label.className = 'badge bg-secondary me-2 mb-1';
        label.textContent = `${index + 1}. ${variable}`;
        labelsDiv.appendChild(label);
    });
    
    container.appendChild(labelsDiv);
    container.appendChild(heatmapDiv);
    
    // Add legend
    const legendDiv = document.createElement('div');
    legendDiv.className = 'correlation-legend mt-3';
    legendDiv.innerHTML = `
        <small class="text-muted">
            <strong>Correlation Strength:</strong>
            <span class="badge" style="background-color: #198754;">Strong Positive (≥0.7)</span>
            <span class="badge" style="background-color: #20c997;">Moderate Positive (0.3-0.7)</span>
            <span class="badge" style="background-color: #6c757d;">Weak (-0.3 to 0.3)</span>
            <span class="badge" style="background-color: #fd7e14;">Moderate Negative (-0.7 to -0.3)</span>
            <span class="badge" style="background-color: #dc3545;">Strong Negative (≤-0.7)</span>
        </small>
    `;
    container.appendChild(legendDiv);
}

/**
 * Create a donut chart for MTTR distribution
 */
function createMTTRDonutChart(canvasId, mttrData, title) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) {
        console.error(`Canvas element ${canvasId} not found`);
        return;
    }
    
    // Destroy existing chart if it exists
    if (chartInstances[canvasId]) {
        chartInstances[canvasId].destroy();
    }
    
    // Prepare data for donut chart
    const labels = Object.keys(mttrData);
    const values = Object.values(mttrData).map(item => item.mean_seconds || 0);
    
    const config = {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: values,
                backgroundColor: colorPalette.slice(0, labels.length),
                borderColor: '#fff',
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                title: {
                    display: true,
                    text: title,
                    font: {
                        size: 16,
                        weight: 'bold'
                    }
                },
                legend: {
                    display: true,
                    position: 'right'
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const seconds = context.parsed;
                            const formatted = formatDuration(seconds);
                            return `${context.label}: ${formatted}`;
                        }
                    }
                }
            }
        }
    };
    
    chartInstances[canvasId] = new Chart(ctx, config);
}

/**
 * Create a horizontal bar chart for top RFOs
 */
function createTopRFOsChart(canvasId, rfoData, title) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) {
        console.error(`Canvas element ${canvasId} not found`);
        return;
    }
    
    // Destroy existing chart if it exists
    if (chartInstances[canvasId]) {
        chartInstances[canvasId].destroy();
    }
    
    // Prepare data
    const labels = Object.keys(rfoData);
    const values = Object.values(rfoData);
    
    const config = {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Frequency',
                data: values,
                backgroundColor: chartColors.primary,
                borderColor: chartColors.primary,
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: 'y',
            plugins: {
                title: {
                    display: true,
                    text: title,
                    font: {
                        size: 16,
                        weight: 'bold'
                    }
                },
                legend: {
                    display: false
                }
            },
            scales: {
                x: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Frequency'
                    }
                },
                y: {
                    title: {
                        display: true,
                        text: 'RFO Type'
                    }
                }
            }
        }
    };
    
    chartInstances[canvasId] = new Chart(ctx, config);
}

/**
 * Format duration from seconds to D.HH:MM:SS
 */
function formatDuration(seconds) {
    if (!seconds || seconds <= 0) return "0.00:00:00";
    
    const days = Math.floor(seconds / 86400);
    const hours = Math.floor((seconds % 86400) / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = Math.floor(seconds % 60);
    
    return `${days}.${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}

/**
 * Update chart theme (for dark/light mode switching)
 */
function updateChartTheme(isDark = false) {
    const textColor = isDark ? '#ffffff' : '#212529';
    const gridColor = isDark ? '#495057' : '#dee2e6';
    
    Chart.defaults.color = textColor;
    Chart.defaults.borderColor = gridColor;
    Chart.defaults.backgroundColor = isDark ? '#495057' : '#ffffff';
    
    // Update existing charts
    Object.values(chartInstances).forEach(chart => {
        chart.options.scales.x.ticks.color = textColor;
        chart.options.scales.y.ticks.color = textColor;
        chart.options.scales.x.grid.color = gridColor;
        chart.options.scales.y.grid.color = gridColor;
        chart.update();
    });
}

/**
 * Destroy all chart instances
 */
function destroyAllCharts() {
    Object.values(chartInstances).forEach(chart => {
        chart.destroy();
    });
    chartInstances = {};
}

/**
 * Resize all charts (useful for responsive design)
 */
function resizeAllCharts() {
    Object.values(chartInstances).forEach(chart => {
        chart.resize();
    });
}

// Export functions for global access
window.createBarChart = createBarChart;
window.createTrendChart = createTrendChart;
window.createCorrelationHeatmap = createCorrelationHeatmap;
window.createMTTRDonutChart = createMTTRDonutChart;
window.createTopRFOsChart = createTopRFOsChart;
window.updateChartTheme = updateChartTheme;
window.destroyAllCharts = destroyAllCharts;
window.resizeAllCharts = resizeAllCharts;

// Handle window resize
window.addEventListener('resize', () => {
    setTimeout(resizeAllCharts, 100);
});

/**
 * Create a forecast chart using Prophet data
 */
function createForecastChart(canvasId, forecastData) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) {
        console.error(`Canvas element ${canvasId} not found`);
        return;
    }

    // Destroy existing chart if it exists
    if (chartInstances[canvasId]) {
        chartInstances[canvasId].destroy();
    }

    const labels = forecastData.map(d => d.ds);
    const historicalData = forecastData.map(d => d.yhat);
    const forecastLine = forecastData.map(d => d.yhat);
    const lowerBound = forecastData.map(d => d.yhat_lower);
    const upperBound = forecastData.map(d => d.yhat_upper);

    const config = {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Historical Data',
                    data: historicalData,
                    borderColor: chartColors.primary,
                    backgroundColor: chartColors.primary + '20',
                    fill: false,
                },
                {
                    label: 'Forecast',
                    data: forecastLine,
                    borderColor: chartColors.success,
                    borderDash: [5, 5],
                    fill: false,
                },
                {
                    label: 'Confidence Interval',
                    data: upperBound,
                    fill: '-1', // Fill to the previous dataset
                    backgroundColor: chartColors.warning + '40',
                    borderColor: 'transparent',
                    pointRadius: 0,
                },
                {
                    label: 'Lower Confidence Interval',
                    data: lowerBound,
                    fill: '-2', // Fill to two datasets ago
                    backgroundColor: chartColors.warning + '40',
                    borderColor: 'transparent',
                    pointRadius: 0,
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                title: {
                    display: true,
                    text: 'Outage Forecast (Next 30 Days)',
                    font: {
                        size: 16,
                        weight: 'bold'
                    }
                },
                legend: {
                    display: true,
                    position: 'top'
                }
            },
            scales: {
                x: {
                    type: 'time',
                    time: {
                        unit: 'day'
                    },
                    title: {
                        display: true,
                        text: 'Date'
                    }
                },
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Number of Outages'
                    }
                }
            }
        }
    };

    chartInstances[canvasId] = new Chart(ctx, config);
}

/**
 * Create a scatter plot for site clusters
 */
function createClusterChart(canvasId, clusterData) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) {
        console.error(`Canvas element ${canvasId} not found`);
        return;
    }

    // Destroy existing chart if it exists
    if (chartInstances[canvasId]) {
        chartInstances[canvasId].destroy();
    }

    const datasets = {};
    clusterData.forEach(site => {
        const cluster = site.cluster;
        if (!datasets[cluster]) {
            datasets[cluster] = {
                label: `Cluster ${cluster}`,
                data: [],
                backgroundColor: colorPalette[cluster % colorPalette.length]
            };
        }
        datasets[cluster].data.push({ x: site.avg_duration / 3600, y: site.outage_count, siteId: site.Site_ID });
    });

    const config = {
        type: 'scatter',
        data: {
            datasets: Object.values(datasets)
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                title: {
                    display: true,
                    text: 'Site Clusters',
                    font: {
                        size: 16,
                        weight: 'bold'
                    }
                },
                legend: {
                    display: true,
                    position: 'top'
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const siteId = context.raw.siteId;
                            return `${siteId}: (${context.parsed.x.toFixed(2)}, ${context.parsed.y})`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    type: 'linear',
                    position: 'bottom',
                    title: {
                        display: true,
                        text: 'Average Outage Duration (hours)'
                    }
                },
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Number of Outages'
                    }
                }
            }
        }
    };

    chartInstances[canvasId] = new Chart(ctx, config);
}

window.createForecastChart = createForecastChart;
window.createClusterChart = createClusterChart;