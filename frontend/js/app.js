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
// app.js - Common Functions & API Helpers
const API_BASE_URL = 'http://localhost:5000/api';

function getToken() {
    return localStorage.getItem('token');
}

function setToken(token) {
    localStorage.setItem('token', token);
}

function removeToken() {
    localStorage.removeItem('token');
}

function logout() {
    removeToken();
    window.location.href = '/login.html';
}

function checkAuth() {
    const token = getToken();
    if (!token) {
        window.location.href = '/login.html';
        return false;
    }
    return true;
}

async function apiRequest(endpoint, options = {}) {
    const token = getToken();
    const headers = {
        'Content-Type': 'application/json',
        ...(token && { 'Authorization': `Bearer ${token}` })
    };

    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
            ...options,
            headers: { ...headers, ...options.headers }
        });

        if (response.status === 401) {
            logout();
            return null;
        }

        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || 'Request failed');
        }

        return data;
    } catch (error) {
        console.error('API Error:', error);
        showError(error.message);
        return null;
    }
}

function formatCurrency(amount) {
    return `₹${Number(amount).toLocaleString('en-IN', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    })}`;
}

function formatDate(dateStr) {
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-IN', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    });
}

function getTodayDate() {
    return new Date().toISOString().split('T')[0];
}

// showError and showSuccess are already defined at the top of this file using message container
// Removed duplicate alert-based functions here

function showAddModal() {
    const modal = document.getElementById('addModal');
    if (modal) {
        modal.classList.add('show');
        modal.style.display = 'flex';
        
        const dateInput = document.getElementById('date');
        if (dateInput && !dateInput.value) {
            dateInput.value = getTodayDate();
        }
    }
}

function closeAddModal() {
    const modal = document.getElementById('addModal');
    if (modal) {
        modal.classList.remove('show');
        modal.style.display = 'none';
        
        const form = document.getElementById('addTransactionForm');
        if (form) {
            form.reset();
        }
    }
}

async function parseSMS() {
    const smsInput = document.getElementById('smsInput');
    const smsText = smsInput?.value?.trim();
    
    if (!smsText) {
        showError('Please enter SMS text');
        return;
    }

    const data = await apiRequest('/transactions/parse-sms', {
        method: 'POST',
        body: JSON.stringify({ sms: smsText })
    });

    if (data) {
        if (data.amount) {
            document.getElementById('amount').value = data.amount;
        }
        if (data.description) {
            document.getElementById('description').value = data.description;
        }
        if (data.category) {
            document.getElementById('category').value = data.category;
        }
        if (data.date) {
            document.getElementById('date').value = data.date;
        }
        
        showSuccess('SMS parsed successfully!');
    }
}

document.addEventListener('DOMContentLoaded', function() {
    loadUsername();
    
    const addForm = document.getElementById('addTransactionForm');
    if (addForm) {
        addForm.addEventListener('submit', handleAddTransaction);
    }
    
    const modal = document.getElementById('addModal');
    if (modal) {
        modal.addEventListener('click', function(e) {
            if (e.target === modal) {
                closeAddModal();
            }
        });
    }
});

async function handleAddTransaction(e) {
    e.preventDefault();
    
    const description = document.getElementById('description').value.trim();
    const amount = parseFloat(document.getElementById('amount').value);
    const category = document.getElementById('category').value.trim();
    const date = document.getElementById('date').value;
    
    if (!description || !amount || !date) {
        showError('Please fill all required fields');
        return;
    }
    
    const data = await apiRequest('/transactions', {
        method: 'POST',
        body: JSON.stringify({
            description,
            amount,
            category: category || undefined,
            date
        })
    });
    
    if (data && data.success) {
        showSuccess('Transaction added successfully!');
        closeAddModal();
        
        if (typeof loadDashboard === 'function') {
            loadDashboard();
        } else if (typeof loadTransactions === 'function') {
            loadTransactions();
        }
    }
}

async function loadUsername() {
    const data = await apiRequest('/auth/me');
    if (data && data.user) {
        const usernameElements = document.querySelectorAll('#username');
        usernameElements.forEach(el => {
            el.textContent = data.user.username;
        });
    }
}

document.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') {
        closeAddModal();
    }
});
