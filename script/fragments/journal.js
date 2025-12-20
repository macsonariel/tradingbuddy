// Trade Journal JavaScript

// View Toggle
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

// Card click handler
document.addEventListener('DOMContentLoaded', function() {
    document.querySelectorAll('.trade-card').forEach(card => {
        card.addEventListener('click', function() {
            const title = this.querySelector('.card-title').textContent;
            // Replace this alert with actual navigation to trade detail page
            alert(`Viewing details for: ${title}\n\n(This would navigate to a detailed trade view page)`);
            
            // Example navigation (uncomment and modify as needed):
            // window.location.href = `trade-detail.html?id=${this.dataset.id}`;
        });
    });
});

// Optional: Add keyboard shortcuts
document.addEventListener('keydown', function(e) {
    // Press '/' to focus search
    if (e.key === '/' && document.activeElement.tagName !== 'INPUT') {
        e.preventDefault();
        document.querySelector('.search-box input').focus();
    }
});

// Optional: Initialize on page load
window.addEventListener('load', function() {
    // You can add any initialization code here
    // For example, load trades from localStorage or an API
    console.log('Trade Journal loaded');
});