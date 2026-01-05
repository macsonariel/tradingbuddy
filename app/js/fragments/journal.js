// Trade Journal JavaScript
// Integrated with Firestore for real trade data

// Load trades from Firestore on init
async function loadTradesFromFirestore() {
    if (!window.firestoreService) {
        console.warn('Firestore service not available');
        return;
    }
    
    try {
        const trades = await window.firestoreService.getTrades();
        const stats = await window.firestoreService.getJournalStats();
        
        if (trades && trades.length > 0) {
            renderTrades(trades);
            console.log(`📊 Loaded ${trades.length} trades from Firestore`);
        }
        
        if (stats) {
            updateStats(stats);
        }
    } catch (error) {
        console.error('Error loading trades:', error);
    }
}

// Render trades to the grid
function renderTrades(trades) {
    const grid = document.getElementById('journalGrid');
    if (!grid) return;
    
    grid.innerHTML = trades.map(trade => `
        <div class="trade-card ${trade.outcome}" 
             data-id="${trade.tradeId}"
             data-type="${trade.outcome}"
             data-date="${trade.entryTime?.toDate?.() || trade.entryTime}"
             data-pnl="${trade.pnlPercent}"
             data-tags="${(trade.tags || []).join(',')}">
            <div class="card-header">
                <span class="card-title">${trade.symbol}</span>
                <span class="card-pnl ${trade.pnlPercent >= 0 ? 'positive' : 'negative'}">
                    ${trade.pnlPercent >= 0 ? '+' : ''}${trade.pnlPercent?.toFixed(1)}%
                </span>
            </div>
            <div class="card-body">
                <div class="card-meta">
                    <span class="direction ${trade.direction}">${trade.direction.toUpperCase()}</span>
                    <span class="timeframe">${trade.timeframe}</span>
                    <span class="date">${formatDate(trade.entryTime)}</span>
                </div>
                <p class="card-notes">${trade.setup || trade.notes || 'No notes'}</p>
                <div class="card-tags">
                    ${(trade.tags || []).map(tag => `<span class="tag">${tag}</span>`).join('')}
                </div>
            </div>
        </div>
    `).join('');
    
    // Re-attach click handlers
    attachCardClickHandlers();
}

// Format date helper
function formatDate(date) {
    if (!date) return '';
    const d = date.toDate ? date.toDate() : new Date(date);
    return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

// Update stats display
function updateStats(stats) {
    const statsEl = document.querySelector('.journal-stats');
    if (!statsEl || !stats) return;
    
    // Update stat values if elements exist
    const totalEl = document.querySelector('[data-stat="total"]');
    const winRateEl = document.querySelector('[data-stat="winRate"]');
    const pnlEl = document.querySelector('[data-stat="pnl"]');
    
    if (totalEl) totalEl.textContent = stats.totalTrades || 0;
    if (winRateEl) winRateEl.textContent = `${stats.winRate?.toFixed(0) || 0}%`;
    if (pnlEl) pnlEl.textContent = `${stats.totalPnlPercent >= 0 ? '+' : ''}${stats.totalPnlPercent?.toFixed(1) || 0}%`;
}

// Attach click handlers to trade cards
function attachCardClickHandlers() {
    document.querySelectorAll('.trade-card').forEach(card => {
        card.addEventListener('click', function() {
            const tradeId = this.dataset.id;
            const title = this.querySelector('.card-title').textContent;
            // TODO: Navigate to trade detail page or open modal
            console.log(`Opening trade: ${tradeId}`);
            alert(`Viewing details for: ${title}\n\nTrade ID: ${tradeId}`);
        });
    });
}
function changeView(view, btn) {
    const grid = document.getElementById('journalGrid');
    const buttons = document.querySelectorAll('.view-btn');
    
    buttons.forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    
    grid.className = 'journal-grid view-' + view;
}

// Filter Trades
function filterTrades(filter, btn) {
    const cards = document.querySelectorAll('.trade-card');
    
    // Don't toggle if clicking same button
    if (btn.classList.contains('active') && filter !== 'all') {
        return;
    }
    
    // Remove active from filter group buttons
    const parentGroup = btn.parentElement;
    parentGroup.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    
    cards.forEach(card => {
        const type = card.dataset.type;
        const tags = card.dataset.tags;
        
        let show = false;
        
        if (filter === 'all') {
            show = true;
        } else if (filter === 'wins') {
            show = type === 'win';
        } else if (filter === 'losses') {
            show = type === 'loss';
        } else {
            show = tags.includes(filter);
        }
        
        card.style.display = show ? 'block' : 'none';
    });
    
    checkEmptyState();
}

// Sort Trades
function sortTrades(sortBy) {
    const grid = document.getElementById('journalGrid');
    const cards = Array.from(document.querySelectorAll('.trade-card'));
    
    cards.sort((a, b) => {
        if (sortBy === 'date-desc') {
            return new Date(b.dataset.date) - new Date(a.dataset.date);
        } else if (sortBy === 'date-asc') {
            return new Date(a.dataset.date) - new Date(b.dataset.date);
        } else if (sortBy === 'pnl-desc') {
            return parseFloat(b.dataset.pnl) - parseFloat(a.dataset.pnl);
        } else if (sortBy === 'pnl-asc') {
            return parseFloat(a.dataset.pnl) - parseFloat(b.dataset.pnl);
        }
        return 0;
    });
    
    cards.forEach(card => grid.appendChild(card));
}

// Search Trades
function searchTrades(query) {
    const cards = document.querySelectorAll('.trade-card');
    const lowerQuery = query.toLowerCase();
    
    cards.forEach(card => {
        const title = card.querySelector('.card-title').textContent.toLowerCase();
        const tags = card.dataset.tags.toLowerCase();
        const show = title.includes(lowerQuery) || tags.includes(lowerQuery);
        card.style.display = show ? 'block' : 'none';
    });
    
    checkEmptyState();
}

// Check if grid is empty
function checkEmptyState() {
    const cards = document.querySelectorAll('.trade-card');
    const visibleCards = Array.from(cards).filter(card => card.style.display !== 'none');
    const emptyState = document.getElementById('emptyState');
    const grid = document.getElementById('journalGrid');
    
    if (visibleCards.length === 0) {
        grid.style.display = 'none';
        emptyState.style.display = 'block';
    } else {
        grid.style.display = 'grid';
        emptyState.style.display = 'none';
    }
}

// Card click handler - now set up via attachCardClickHandlers()
document.addEventListener('DOMContentLoaded', function() {
    attachCardClickHandlers();
});

// Optional: Add keyboard shortcuts
document.addEventListener('keydown', function(e) {
    // Press '/' to focus search
    if (e.key === '/' && document.activeElement.tagName !== 'INPUT') {
        e.preventDefault();
        document.querySelector('.search-box input')?.focus();
    }
});

// Initialize on page load - load from Firestore
window.addEventListener('load', function() {
    console.log('Trade Journal loaded');
    // Load trades from Firestore
    loadTradesFromFirestore();
});