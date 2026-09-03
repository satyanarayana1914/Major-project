// Phishing Detection System - Frontend JavaScript

const API_BASE = '';

function switchTab(tabName) {
    // Hide all tabs
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // Remove active class from all buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    
    // Show selected tab
    document.getElementById(`${tabName}-tab`).classList.add('active');
    
    // Activate selected button
    event.target.classList.add('active');
    
    // Load blacklist if switching to blacklist tab
    if (tabName === 'blacklist') {
        loadBlacklist();
    }
}

async function checkSingleUrl() {
    const urlInput = document.getElementById('url-input');
    const url = urlInput.value.trim();
    const resultContainer = document.getElementById('single-result');
    
    if (!url) {
        resultContainer.innerHTML = '<div class="alert alert-warning">Please enter a URL</div>';
        return;
    }
    
    // Show loading
    resultContainer.innerHTML = '<div class="loading"><div class="spinner"></div>Checking URL...</div>';
    
    try {
        const response = await fetch(`${API_BASE}/check`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ url: url })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            displaySingleResult(data);
        } else {
            resultContainer.innerHTML = `<div class="alert alert-warning">Error: ${data.error || 'Unknown error'}</div>`;
        }
    } catch (error) {
        resultContainer.innerHTML = `<div class="alert alert-warning">Error: ${error.message}</div>`;
    }
}

function displaySingleResult(result) {
    const resultContainer = document.getElementById('single-result');
    const isPhishing = result.is_phishing;
    const confidence = (result.confidence * 100).toFixed(1);
    const probability = (result.probability * 100).toFixed(1);
    
    const resultHTML = `
        <div class="result-item ${isPhishing ? 'phishing' : 'safe'}">
            <div class="result-header">
                <div class="result-url">${escapeHtml(result.url)}</div>
                <span class="result-badge ${isPhishing ? 'badge-phishing' : 'badge-safe'}">
                    ${isPhishing ? '⚠️ Phishing' : '✓ Safe'}
                </span>
            </div>
            <div class="result-details">
                <div class="detail-item">
                    <span class="detail-label">Confidence</span>
                    <span class="detail-value">${confidence}%</span>
                </div>
                <div class="detail-item">
                    <span class="detail-label">Probability</span>
                    <span class="detail-value">${probability}%</span>
                </div>
                <div class="detail-item">
                    <span class="detail-label">Status</span>
                    <span class="detail-value">${result.blocked ? 'Blocked' : 'Not Blocked'}</span>
                </div>
            </div>
            <div class="confidence-bar">
                <div class="confidence-fill ${isPhishing ? 'phishing' : 'safe'}" 
                     style="width: ${confidence}%"></div>
            </div>
            <p style="margin-top: 15px; color: var(--text-secondary);">${result.message || ''}</p>
        </div>
    `;
    
    resultContainer.innerHTML = resultHTML;
}

async function checkBatchUrls() {
    const urlsTextarea = document.getElementById('batch-urls');
    const urlsText = urlsTextarea.value.trim();
    const resultContainer = document.getElementById('batch-result');
    
    if (!urlsText) {
        resultContainer.innerHTML = '<div class="alert alert-warning">Please enter URLs</div>';
        return;
    }
    
    // Parse URLs (one per line)
    const urls = urlsText.split('\n')
        .map(url => url.trim())
        .filter(url => url.length > 0);
    
    if (urls.length === 0) {
        resultContainer.innerHTML = '<div class="alert alert-warning">No valid URLs found</div>';
        return;
    }
    
    // Show loading
    resultContainer.innerHTML = `<div class="loading"><div class="spinner"></div>Checking ${urls.length} URLs...</div>`;
    
    try {
        const response = await fetch(`${API_BASE}/check_batch`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ urls: urls })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            displayBatchResults(data);
        } else {
            resultContainer.innerHTML = `<div class="alert alert-warning">Error: ${data.error || 'Unknown error'}</div>`;
        }
    } catch (error) {
        resultContainer.innerHTML = `<div class="alert alert-warning">Error: ${error.message}</div>`;
    }
}

function displayBatchResults(data) {
    const resultContainer = document.getElementById('batch-result');
    
    let html = `
        <div class="stats">
            <div class="stat-card">
                <div class="stat-value">${data.total}</div>
                <div class="stat-label">Total URLs</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" style="color: var(--danger-color);">${data.phishing_count}</div>
                <div class="stat-label">Phishing</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" style="color: var(--success-color);">${data.safe_count}</div>
                <div class="stat-label">Safe</div>
            </div>
        </div>
    `;
    
    data.results.forEach(result => {
        const isPhishing = result.is_phishing;
        const confidence = (result.confidence * 100).toFixed(1);
        
        html += `
            <div class="result-item ${isPhishing ? 'phishing' : 'safe'}">
                <div class="result-header">
                    <div class="result-url">${escapeHtml(result.url)}</div>
                    <span class="result-badge ${isPhishing ? 'badge-phishing' : 'badge-safe'}">
                        ${isPhishing ? '⚠️ Phishing' : '✓ Safe'}
                    </span>
                </div>
                <div class="result-details">
                    <div class="detail-item">
                        <span class="detail-label">Confidence</span>
                        <span class="detail-value">${confidence}%</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Status</span>
                        <span class="detail-value">${result.blocked ? 'Blocked' : 'Not Blocked'}</span>
                    </div>
                </div>
                <div class="confidence-bar">
                    <div class="confidence-fill ${isPhishing ? 'phishing' : 'safe'}" 
                         style="width: ${confidence}%"></div>
                </div>
            </div>
        `;
    });
    
    resultContainer.innerHTML = html;
}

async function loadBlacklist() {
    const resultContainer = document.getElementById('blacklist-result');
    
    resultContainer.innerHTML = '<div class="loading"><div class="spinner"></div>Loading blacklist...</div>';
    
    try {
        const response = await fetch(`${API_BASE}/blacklist`);
        const data = await response.json();
        
        if (response.ok) {
            displayBlacklist(data.blacklist);
        } else {
            resultContainer.innerHTML = `<div class="alert alert-warning">Error: ${data.error || 'Unknown error'}</div>`;
        }
    } catch (error) {
        resultContainer.innerHTML = `<div class="alert alert-warning">Error: ${error.message}</div>`;
    }
}

function displayBlacklist(blacklist) {
    const resultContainer = document.getElementById('blacklist-result');
    
    if (blacklist.length === 0) {
        resultContainer.innerHTML = '<div class="alert alert-warning">No blacklisted domains</div>';
        return;
    }
    
    let html = `
        <div class="table-container">
            <table>
                <thead>
                    <tr>
                        <th>Domain</th>
                        <th>URL</th>
                        <th>Detected At</th>
                        <th>Reason</th>
                    </tr>
                </thead>
                <tbody>
    `;
    
    blacklist.forEach(item => {
        html += `
            <tr>
                <td><strong>${escapeHtml(item.domain)}</strong></td>
                <td>${escapeHtml(item.url || '-')}</td>
                <td>${formatDate(item.detected_at)}</td>
                <td>${escapeHtml(item.reason || '-')}</td>
            </tr>
        `;
    });
    
    html += `
                </tbody>
            </table>
        </div>
    `;
    
    resultContainer.innerHTML = html;
}

function handleCSVUpload(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    const reader = new FileReader();
    reader.onload = function(e) {
        const text = e.target.result;
        const lines = text.split('\n').filter(line => line.trim());
        const urls = lines.map(line => {
            // Try to extract URL from CSV (assuming first column or URL column)
            const parts = line.split(',');
            return parts[0].trim().replace(/^"|"$/g, ''); // Remove quotes if present
        }).filter(url => url.length > 0);
        
        document.getElementById('batch-urls').value = urls.join('\n');
    };
    reader.readAsText(file);
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatDate(dateString) {
    if (!dateString) return '-';
    const date = new Date(dateString);
    return date.toLocaleString();
}

// Allow Enter key to submit in single URL input
document.addEventListener('DOMContentLoaded', function() {
    const urlInput = document.getElementById('url-input');
    if (urlInput) {
        urlInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                checkSingleUrl();
            }
        });
    }
});

