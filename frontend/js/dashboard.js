// dashboard.js - Dashboard Page Logic
// Loads and displays all dashboard widgets and charts

// Check authentication
checkAuth();

let charts = {};

// Load dashboard on page load
document.addEventListener('DOMContentLoaded', function() {
    loadDashboard();
    
    // Setup comparison month selector
    const comparisonSelect = document.getElementById('comparisonMonth');
    if (comparisonSelect) {
        comparisonSelect.addEventListener('change', loadComparisonChart);
    }
});

// Main dashboard loader
async function loadDashboard() {
    await loadSummary();
    await loadAllCharts();
    await loadRecentTransactions();
    await loadTopCategories();
}

// Load summary card
async function loadSummary() {
    const data = await apiRequest('/dashboard/summary');
    if (data) {
        document.getElementById('netFlow').textContent = formatCurrency(data.net_flow);
        document.getElementById('totalIncome').textContent = formatCurrency(data.income);
        document.getElementById('totalExpense').textContent = formatCurrency(data.expenses);
    }
}

// Load all charts
async function loadAllCharts() {
    await loadPieChart();
    await loadBarChart();
    await loadLineChart();
    await loadComparisonChart();
}

// Pie Chart - This Month Breakdown
async function loadPieChart() {
    const data = await apiRequest('/charts/category-breakdown?include_income=true');
    if (!data || !data.categories || data.categories.length === 0) return;
    
    const ctx = document.getElementById('pieChart');
    if (!ctx) return;
    
    // Destroy existing chart
    if (charts.pie) {
        charts.pie.destroy();
    }
    
    charts.pie = new Chart(ctx, {
        type: 'pie',
        data: {
            labels: data.categories.map(c => c.name),
            datasets: [{
                data: data.categories.map(c => c.amount),
                backgroundColor: [
                    '#10b981', // Income - Green
                    '#f59e0b', // Food - Orange
                    '#3b82f6', // Travel - Blue
                    '#8b5cf6', // Shopping - Purple
                    '#ec4899', // Entertainment - Pink
                    '#14b8a6', // Other - Teal
                ]
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: { padding: 15, font: { size: 12 } }
                }
            }
        }
    });
}

// Bar Chart - Last 7 Days
async function loadBarChart() {
    const data = await apiRequest('/dashboard/last-7-days');
    if (!data || !data.days) return;
    
    const ctx = document.getElementById('barChart');
    if (!ctx) return;
    
    if (charts.bar) {
        charts.bar.destroy();
    }
    
    // Format labels with day and date
    const labels = data.days.map(d => {
        const date = new Date(d.date);
        const day = d.day;
        const dateStr = date.toLocaleDateString('en-IN', { month: 'short', day: 'numeric' });
        return `${day}, ${dateStr}`;
    });
    
    charts.bar = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Daily Expenses',
                data: data.days.map(d => d.amount),
                backgroundColor: '#3b82f6',
                borderRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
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

// Line Chart - Monthly Trend
async function loadLineChart() {
    const data = await apiRequest('/dashboard/monthly-trend');
    if (!data || !data.months) return;
    
    const ctx = document.getElementById('lineChart');
    if (!ctx) return;
    
    if (charts.line) {
        charts.line.destroy();
    }
    
    charts.line = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.months.map(m => m.month),
            datasets: [{
                label: 'Monthly Expenses',
                data: data.months.map(m => m.amount),
                borderColor: '#ef4444',
                backgroundColor: 'rgba(239, 68, 68, 0.1)',
                tension: 0.4,
                fill: true,
                borderWidth: 3,
                pointRadius: 4,
                pointHoverRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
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

// Comparison Chart
async function loadComparisonChart() {
    const data = await apiRequest('/charts/month-comparison');
    if (!data || !data.comparison) return;
    
    const ctx = document.getElementById('comparisonChart');
    if (!ctx) return;
    
    if (charts.comparison) {
        charts.comparison.destroy();
    }
    
    charts.comparison = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: data.comparison.map(c => c.category),
            datasets: [
                {
                    label: data.current_month || 'Current',
                    data: data.comparison.map(c => c.current),
                    backgroundColor: '#3b82f6'
                },
                {
                    label: data.previous_month || 'Previous',
                    data: data.comparison.map(c => c.previous),
                    backgroundColor: '#94a3b8'
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                    labels: { padding: 15 }
                }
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

// Recent Transactions
async function loadRecentTransactions() {
    const data = await apiRequest('/dashboard/recent-transactions');
    if (!data || !data.transactions) return;
    
    const container = document.getElementById('recentTransactions');
    if (!container) return;
    
    if (data.transactions.length === 0) {
        container.innerHTML = '<div class="empty-state">No transactions yet</div>';
        return;
    }
    
    container.innerHTML = data.transactions.map(t => `
        <div class="transaction-item ${t.type}">
            <div>
                <strong>${t.description}</strong>
                <br>
                <small style="color: #6b7280;">${formatDate(t.date)} • ${t.category}</small>
            </div>
            <span class="amount">${formatCurrency(t.amount)}</span>
        </div>
    `).join('');
}

// Top Categories
async function loadTopCategories() {
    const data = await apiRequest('/dashboard/top-categories');
    if (!data) return;
    
    const container = document.getElementById('topCategories');
    if (!container) return;
    
    let html = '';
    
    if (data.expenses && data.expenses.length > 0) {
        html += '<h4 style="margin-bottom: 1rem; color: #ef4444;">Top Expenses</h4>';
        html += data.expenses.map((c, i) => `
            <div class="category-item" style="margin-bottom: 0.75rem;">
                <span>${i + 1}. ${c.category}</span>
                <span style="font-weight: bold;">${formatCurrency(c.amount)}</span>
            </div>
        `).join('');
    }
    
    if (data.income && data.income.length > 0) {
        html += '<h4 style="margin: 1.5rem 0 1rem; color: #10b981;">Income Sources</h4>';
        html += data.income.map((c, i) => `
            <div class="category-item" style="margin-bottom: 0.75rem;">
                <span>${i + 1}. ${c.category}</span>
                <span style="font-weight: bold;">${formatCurrency(c.amount)}</span>
            </div>
        `).join('');
    }
    
    if (!html) {
        html = '<div class="empty-state">No data available</div>';
    }
    
    container.innerHTML = html;
}
