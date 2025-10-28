// --- Message display helpers ---
function showMessage(msg, type) {
    const container = document.getElementById('messageContainer');
    if (!container) return;
    container.textContent = msg;
    container.className = 'message-container ' + (type === 'error' ? 'error' : 'success');
    container.style.display = 'block';
    setTimeout(() => {
        container.style.display = 'none';
    }, 3000);
}

function showError(msg) {
    showMessage(msg, 'error');
}

function showSuccess(msg) {
    showMessage(msg, 'success');
}
// charts.js - Charts Page Logic
checkAuth();

let reportChart = null;

document.addEventListener('DOMContentLoaded', function() {
    const today = new Date();
    const firstDay = new Date(today.getFullYear(), today.getMonth(), 1);
    document.getElementById('fromDate').value = firstDay.toISOString().split('T')[0];
    document.getElementById('toDate').value = today.toISOString().split('T')[0];
    
    generateReport();
});

async function generateReport() {
    const fromDate = document.getElementById('fromDate').value;
    const toDate = document.getElementById('toDate').value;
    const includeIncome = document.getElementById('includeIncome').checked;
    const includeExpenses = document.getElementById('includeExpenses').checked;
    const comparison = document.getElementById('comparison').value;
    const chartType = document.querySelector('input[name="chartType"]:checked').value;
    
    if (!fromDate || !toDate) {
        showError('Please select date range');
        return;
    }
    
    if (comparison === 'none') {
        await generateCategoryChart(fromDate, toDate, includeIncome, chartType);
    } else if (comparison === 'prev_month') {
        await generateMonthComparison(chartType);
    } else if (comparison === 'prev_year') {
        await generateYearComparison(chartType);
    }
}

async function generateCategoryChart(fromDate, toDate, includeIncome, chartType) {
    const endpoint = `/charts/category-breakdown?from_date=${fromDate}&to_date=${toDate}&include_income=${includeIncome}`;
    const data = await apiRequest(endpoint);
    
    if (!data || !data.categories || data.categories.length === 0) {
        showError('No data available for selected period');
        return;
    }
    
    const ctx = document.getElementById('reportChart');
    if (!ctx) return;
    
    if (reportChart) {
        reportChart.destroy();
    }
    
    document.getElementById('chartTitle').textContent = `Category Breakdown (${formatDate(fromDate)} to ${formatDate(toDate)})`;
    
    const chartConfig = {
        type: chartType,
        data: {
            labels: data.categories.map(c => c.name),
            datasets: [{
                label: 'Amount',
                data: data.categories.map(c => c.amount),
                backgroundColor: chartType === 'pie' ? [
                    '#10b981', '#f59e0b', '#3b82f6', '#8b5cf6', 
                    '#ec4899', '#14b8a6', '#f97316', '#06b6d4'
                ] : '#3b82f6',
                borderRadius: chartType === 'bar' ? 6 : 0,
                borderColor: chartType === 'line' ? '#3b82f6' : undefined,
                fill: chartType === 'line' ? false : undefined,
                tension: chartType === 'line' ? 0.4 : undefined
            }]
        },
        options: {
            responsive: true,
                maintainAspectRatio: true,
                aspectRatio: chartType === 'pie' ? 1.5 : 2,
            plugins: {
                legend: {
                    display: chartType === 'pie',
                    position: 'bottom'
                }
            },
            scales: chartType !== 'pie' ? {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return '₹' + value.toLocaleString('en-IN');
                        }
                    }
                }
            } : undefined
        }
    };
    
    reportChart = new Chart(ctx, chartConfig);
}

async function generateMonthComparison(chartType) {
    const data = await apiRequest('/charts/month-comparison');
    
    if (!data || !data.comparison) {
        showError('No comparison data available');
        return;
    }
    
    const ctx = document.getElementById('reportChart');
    if (!ctx) return;
    
    if (reportChart) {
        reportChart.destroy();
    }
    
    document.getElementById('chartTitle').textContent = `${data.current_month} vs ${data.previous_month}`;
    
    if (chartType === 'pie') {
        reportChart = new Chart(ctx, {
            type: 'pie',
            data: {
                labels: data.comparison.map(c => c.category),
                datasets: [{
                    data: data.comparison.map(c => c.current),
                    backgroundColor: ['#10b981', '#f59e0b', '#3b82f6', '#8b5cf6', '#ec4899']
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: 'bottom' }
                }
            }
        });
    } else {
        reportChart = new Chart(ctx, {
            type: chartType,
            data: {
                labels: data.comparison.map(c => c.category),
                datasets: [
                    {
                        label: data.current_month,
                        data: data.comparison.map(c => c.current),
                        backgroundColor: chartType === 'bar' ? '#3b82f6' : undefined,
                        borderColor: chartType === 'line' ? '#3b82f6' : undefined,
                        fill: false,
                        tension: 0.4
                    },
                    {
                        label: data.previous_month,
                        data: data.comparison.map(c => c.previous),
                        backgroundColor: chartType === 'bar' ? '#94a3b8' : undefined,
                        borderColor: chartType === 'line' ? '#94a3b8' : undefined,
                        fill: false,
                        tension: 0.4
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: 'top' }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return '₹' + value.toLocaleString('en-IN');
                            }
                        }
                    }
                }
            }
        });
    }
}

async function generateYearComparison(chartType) {
    const data = await apiRequest('/charts/year-comparison');
    
    if (!data || !data.comparison) {
        showError('No comparison data available');
        return;
    }
    
    const ctx = document.getElementById('reportChart');
    if (!ctx) return;
    
    if (reportChart) {
        reportChart.destroy();
    }
    
    document.getElementById('chartTitle').textContent = `${data.current_year} vs ${data.previous_year}`;
    
    if (chartType === 'pie') {
        reportChart = new Chart(ctx, {
            type: 'pie',
            data: {
                labels: data.comparison.map(c => c.category),
                datasets: [{
                    data: data.comparison.map(c => c.current),
                    backgroundColor: ['#10b981', '#f59e0b', '#3b82f6', '#8b5cf6', '#ec4899']
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: 'bottom' }
                }
            }
        });
    } else {
        reportChart = new Chart(ctx, {
            type: chartType,
            data: {
                labels: data.comparison.map(c => c.category),
                datasets: [
                    {
                        label: data.current_year.toString(),
                        data: data.comparison.map(c => c.current),
                        backgroundColor: chartType === 'bar' ? '#3b82f6' : undefined,
                        borderColor: chartType === 'line' ? '#3b82f6' : undefined,
                        fill: false,
                        tension: 0.4
                    },
                    {
                        label: data.previous_year.toString(),
                        data: data.comparison.map(c => c.previous),
                        backgroundColor: chartType === 'bar' ? '#94a3b8' : undefined,
                        borderColor: chartType === 'line' ? '#94a3b8' : undefined,
                        fill: false,
                        tension: 0.4
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: 'top' }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return '₹' + value.toLocaleString('en-IN');
                            }
                        }
                    }
                }
            }
        });
    }
}
