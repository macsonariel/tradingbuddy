/**
 * Trade Readiness Checklist
 * 
 * Floating popup for pre-trade validation.
 * Helps traders assess readiness - does not provide signals.
 * Persists state to localStorage.
 */

const TradeChecklist = {

    _isVisible: false,

    _items: [
        { id: 'htf-trend', label: 'HTF trend identified', checked: false },
        { id: 'ltf-entry', label: 'LTF entry confirmation', checked: false },
        { id: 'stop-loss', label: 'Stop loss defined', checked: false },
        { id: 'targets', label: 'Target levels marked', checked: false },
        { id: 'risk-reward', label: 'R:R acceptable (min 1:2)', checked: false },
        { id: 'news-check', label: 'No major news nearby', checked: false },
        { id: 'risk-budget', label: 'Within daily risk budget', checked: false }
    ],

    _storageKey: 'tradingbuddy_trade_checklist',

    /**
     * Initialize
     */
    init() {
        this._loadState();
        if (!document.getElementById('tradeChecklistPopup')) {
            this._createDOMStructure();
        }
        this._bindEvents();
        this._updateProgress();
    },

    /**
     * Toggle visibility
     */
    toggle() {
        this._isVisible = !this._isVisible;
        const popup = document.getElementById('tradeChecklistPopup');
        if (popup) popup.classList.toggle('visible', this._isVisible);
        // Shift buttons based on visibility
        const tools = document.querySelector('.chart-floating-tools');
        if (tools) {
            if (this._isVisible) {
                tools.style.transform = 'translateX(-340px)';
            } else if (!RiskCalculator?._isVisible) {
                tools.style.transform = '';
            }
        }
    },

    show() {
        this._isVisible = true;
        const popup = document.getElementById('tradeChecklistPopup');
        if (popup) popup.classList.add('visible');
        // Shift buttons left to make room for popup
        const tools = document.querySelector('.chart-floating-tools');
        if (tools) tools.style.transform = 'translateX(-340px)';
    },

    hide() {
        this._isVisible = false;
        const popup = document.getElementById('tradeChecklistPopup');
        if (popup) popup.classList.remove('visible');
        // Restore buttons position if no popup visible
        if (!RiskCalculator?._isVisible) {
            const tools = document.querySelector('.chart-floating-tools');
            if (tools) tools.style.transform = '';
        }
    },

    /**
     * Create floating popup DOM
     */
    _createDOMStructure() {
        const itemsHtml = this._items.map(item => `
            <label class="checklist-item" data-id="${item.id}">
                <input type="checkbox" ${item.checked ? 'checked' : ''}>
                <span class="checkmark"></span>
                <span class="item-label">${item.label}</span>
            </label>
        `).join('');

        const popup = document.createElement('div');
        popup.id = 'tradeChecklistPopup';
        popup.className = 'floating-popup trade-checklist-popup';
        popup.innerHTML = `
            <div class="popup-header checklist-header">
                <span class="popup-title">✅ Trade Checklist</span>
                <button class="popup-close" id="checklistClose">×</button>
            </div>
            <div class="popup-content">
                <div class="checklist-items" id="checklistItems">
                    ${itemsHtml}
                </div>

                <div class="checklist-progress">
                    <div class="progress-bar">
                        <div class="progress-fill" id="checklistProgressFill"></div>
                    </div>
                    <div class="progress-text">
                        <span id="checklistProgressText">0/7</span>
                        <button class="reset-btn" id="resetChecklist">Reset</button>
                    </div>
                </div>

                <div class="checklist-wisdom" id="checklistWisdom">
                    💭 "Patience is a trading edge"
                </div>
            </div>
        `;

        document.body.appendChild(popup);
    },

    _bindEvents() {
        // Close button
        const closeBtn = document.getElementById('checklistClose');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => this.hide());
        }

        // Click outside to close
        document.addEventListener('click', (e) => {
            const popup = document.getElementById('tradeChecklistPopup');
            const trigger = document.getElementById('checklistTrigger');
            if (popup && this._isVisible &&
                !popup.contains(e.target) &&
                (!trigger || !trigger.contains(e.target))) {
                this.hide();
            }
        });

        // Checkbox events
        const items = document.getElementById('checklistItems');
        if (items) {
            items.addEventListener('change', (e) => {
                if (e.target.type === 'checkbox') {
                    const item = e.target.closest('.checklist-item');
                    if (item) {
                        this._toggleItem(item.dataset.id, e.target.checked);
                    }
                }
            });
        }

        // Reset button
        const resetBtn = document.getElementById('resetChecklist');
        if (resetBtn) {
            resetBtn.addEventListener('click', () => this.reset());
        }
    },

    _toggleItem(id, checked) {
        const item = this._items.find(i => i.id === id);
        if (item) {
            item.checked = checked;
            this._saveState();
            this._updateProgress();
        }
    },

    _updateProgress() {
        const total = this._items.length;
        const checked = this._items.filter(i => i.checked).length;
        const percentage = (checked / total) * 100;

        const fill = document.getElementById('checklistProgressFill');
        const text = document.getElementById('checklistProgressText');
        const wisdom = document.getElementById('checklistWisdom');

        if (fill) {
            fill.style.width = `${percentage}%`;
            fill.className = 'progress-fill ' + (
                percentage >= 85 ? 'complete' :
                    percentage >= 50 ? 'partial' : 'low'
            );
        }

        if (text) text.textContent = `${checked}/${total}`;

        if (wisdom) {
            if (percentage >= 100) wisdom.textContent = '✨ Ready - review your analysis';
            else if (percentage >= 70) wisdom.textContent = '🎯 Almost there';
            else if (percentage >= 40) wisdom.textContent = '⚠️ More prep needed';
            else if (percentage > 0) wisdom.textContent = '📋 Work through items';
            else wisdom.textContent = '💭 "Patience is a trading edge"';
        }
    },

    reset() {
        this._items.forEach(item => item.checked = false);
        document.querySelectorAll('.checklist-item input[type="checkbox"]').forEach(cb => {
            cb.checked = false;
        });
        this._saveState();
        this._updateProgress();
    },

    _saveState() {
        const state = {};
        this._items.forEach(item => state[item.id] = item.checked);
        localStorage.setItem(this._storageKey, JSON.stringify(state));
    },

    _loadState() {
        try {
            const saved = localStorage.getItem(this._storageKey);
            if (saved) {
                const state = JSON.parse(saved);
                this._items.forEach(item => {
                    if (state.hasOwnProperty(item.id)) item.checked = state[item.id];
                });
            }
        } catch (e) {
            console.warn('Could not load checklist state:', e);
        }
    },

    getReadinessScore() {
        const total = this._items.length;
        const checked = this._items.filter(i => i.checked).length;
        return Math.round((checked / total) * 100);
    }
};

if (typeof window !== 'undefined') {
    window.TradeChecklist = TradeChecklist;
}
