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
// transactions.js - Transactions Page Logic
checkAuth();

let currentFilters = {
    type: 'all',
    category: '',
    fromDate: '',
    toDate: ''
};

document.addEventListener('DOMContentLoaded', function() {
    loadTransactions();
    loadCategories();
    
    const today = new Date();
    const firstDay = new Date(today.getFullYear(), today.getMonth(), 1);
    document.getElementById('filterFromDate').value = firstDay.toISOString().split('T')[0];
    document.getElementById('filterToDate').value = today.toISOString().split('T')[0];
});

async function loadTransactions() {
    const container = document.getElementById('transactionsList');
    if (!container) return;
    
    container.innerHTML = '<div class="loading"></div>';
    
    const params = new URLSearchParams();
    
    if (currentFilters.type !== 'all') {
        params.append('type', currentFilters.type);
    }
    if (currentFilters.category) {
        params.append('category', currentFilters.category);
    }
    if (currentFilters.fromDate) {
        params.append('from_date', currentFilters.fromDate);
    }
    if (currentFilters.toDate) {
        params.append('to_date', currentFilters.toDate);
    }
    
    const queryString = params.toString();
    const endpoint = '/transactions' + (queryString ? '?' + queryString : '');
    
    const data = await apiRequest(endpoint);
    
    if (!data || !data.transactions) {
        container.innerHTML = '<div class="empty-state"><h3>Error loading transactions</h3></div>';
        return;
    }
    
    if (data.transactions.length === 0) {
        container.innerHTML = '<div class="empty-state"><h3>No transactions found</h3><p>Try adjusting your filters or add a new transaction</p></div>';
        return;
    }
    
    container.innerHTML = data.transactions.map(t => `
        <div class="transaction-card ${t.type}">
            <div class="transaction-info">
                <h4>${t.description}</h4>
                <small>${t.category} • ${formatDate(t.date)}</small>
            </div>
            <div style="display: flex; align-items: center; gap: 1rem;">
                <div class="transaction-amount ${t.type}">
                    ${formatCurrency(t.amount)}
                </div>
                <div class="transaction-actions">
                    <button onclick="deleteTransaction(${t.id})" class="btn btn-sm btn-danger" title="Delete">
                        🗑️
                    </button>
                </div>
            </div>
        </div>
    `).join('');
}

function applyFilters() {
    currentFilters.type = document.querySelector('input[name="type"]:checked')?.value || 'all';
    currentFilters.category = document.getElementById('filterCategory').value;
    currentFilters.fromDate = document.getElementById('filterFromDate').value;
    currentFilters.toDate = document.getElementById('filterToDate').value;
    
    loadTransactions();
}

function clearFilters() {
    document.querySelector('input[name="type"][value="all"]').checked = true;
    document.getElementById('filterCategory').value = '';
    document.getElementById('filterFromDate').value = '';
    document.getElementById('filterToDate').value = '';
    
    currentFilters = {
        type: 'all',
        category: '',
        fromDate: '',
        toDate: ''
    };
    
    loadTransactions();
}

async function loadCategories() {
    const data = await apiRequest('/categories');
    if (data && data.categories) {
        const select = document.getElementById('filterCategory');
        if (select) {
            data.categories.forEach(cat => {
                const option = document.createElement('option');
                option.value = cat;
                option.textContent = cat;
                select.appendChild(option);
            });
        }
    }
}

async function deleteTransaction(id) {
    if (!confirm('Are you sure you want to delete this transaction?')) {
        return;
    }
    
    const data = await apiRequest(`/transactions/${id}`, {
        method: 'DELETE'
    });
    
    if (data && data.success) {
        showSuccess('Transaction deleted successfully');
        loadTransactions();
    }
}
