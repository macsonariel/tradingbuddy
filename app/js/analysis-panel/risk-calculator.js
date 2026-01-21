/**
 * Risk Calculator
 * 
 * Floating popup for position sizing calculations.
 * This is a calculation tool - NOT trading advice.
 */

const RiskCalculator = {

    _isVisible: false,

    /**
     * Initialize the Risk Calculator
     */
    init() {
        if (!document.getElementById('riskCalculatorPopup')) {
            this._createDOMStructure();
        }
        this._bindEvents();
        this._loadSettings();
    },

    /**
     * Toggle popup visibility
     */
    toggle() {
        this._isVisible = !this._isVisible;
        const popup = document.getElementById('riskCalculatorPopup');
        if (popup) {
            popup.classList.toggle('visible', this._isVisible);
        }
        // Shift buttons based on visibility
        const tools = document.querySelector('.chart-floating-tools');
        if (tools) {
            if (this._isVisible) {
                tools.style.transform = 'translateX(-340px)';
            } else if (!TradeChecklist?._isVisible) {
                tools.style.transform = '';
            }
        }
    },

    /**
     * Show popup
     */
    show() {
        this._isVisible = true;
        const popup = document.getElementById('riskCalculatorPopup');
        if (popup) popup.classList.add('visible');
        // Shift buttons left to make room for popup
        const tools = document.querySelector('.chart-floating-tools');
        if (tools) tools.style.transform = 'translateX(-340px)';
    },

    /**
     * Hide popup
     */
    hide() {
        this._isVisible = false;
        const popup = document.getElementById('riskCalculatorPopup');
        if (popup) popup.classList.remove('visible');
        // Restore buttons position if no popup visible
        if (!TradeChecklist?._isVisible) {
            const tools = document.querySelector('.chart-floating-tools');
            if (tools) tools.style.transform = '';
        }
    },

    /**
     * Create the DOM structure as floating popup
     */
    _createDOMStructure() {
        const popup = document.createElement('div');
        popup.id = 'riskCalculatorPopup';
        popup.className = 'floating-popup risk-calculator-popup';
        popup.innerHTML = `
            <div class="popup-header">
                <span class="popup-title">📊 Risk Calculator</span>
                <button class="popup-close" id="riskCalcClose">×</button>
            </div>
            <div class="popup-content">
                <!-- Account Settings -->
                <div class="calc-row">
                    <label class="calc-label">Account Size</label>
                    <div class="calc-input-group">
                        <span class="input-prefix">$</span>
                        <input type="number" id="calcAccountSize" value="10000" min="100" step="100">
                    </div>
                </div>

                <div class="calc-row">
                    <label class="calc-label">Risk %</label>
                    <div class="calc-input-group">
                        <input type="number" id="calcRiskPercent" value="2" min="0.1" max="10" step="0.5">
                        <span class="input-suffix">%</span>
                    </div>
                </div>

                <div class="calc-divider"></div>

                <!-- Trade Settings -->
                <div class="calc-row">
                    <label class="calc-label">Entry Price</label>
                    <div class="calc-input-group">
                        <input type="number" id="calcEntryPrice" placeholder="0.00" step="0.01">
                    </div>
                </div>

                <div class="calc-row">
                    <label class="calc-label">Stop Loss</label>
                    <div class="calc-input-group">
                        <input type="number" id="calcStopLoss" placeholder="0.00" step="0.01">
                    </div>
                </div>

                <div class="calc-divider"></div>

                <!-- Results -->
                <div class="calc-results">
                    <div class="result-row">
                        <span class="result-label">Max Risk:</span>
                        <span class="result-value" id="resultMaxRisk">$0.00</span>
                    </div>
                    <div class="result-row">
                        <span class="result-label">Distance:</span>
                        <span class="result-value" id="resultDistance">0 pts</span>
                    </div>
                    <div class="result-row highlight">
                        <span class="result-label">Position Size:</span>
                        <span class="result-value" id="resultPositionSize">--</span>
                    </div>
                </div>

                <!-- R:R Calculator -->
                <div class="rr-section">
                    <div class="rr-header">Potential R:R</div>
                    <div class="rr-grid">
                        <div class="rr-item" id="rr1x">
                            <span class="rr-label">1R</span>
                            <span class="rr-target">--</span>
                            <span class="rr-profit">+$0</span>
                        </div>
                        <div class="rr-item" id="rr2x">
                            <span class="rr-label">2R</span>
                            <span class="rr-target">--</span>
                            <span class="rr-profit">+$0</span>
                        </div>
                        <div class="rr-item" id="rr3x">
                            <span class="rr-label">3R</span>
                            <span class="rr-target">--</span>
                            <span class="rr-profit">+$0</span>
                        </div>
                    </div>
                </div>

                <div class="calc-disclaimer">
                    ⚠️ Calculator only - not trading advice
                </div>
            </div>
        `;

        document.body.appendChild(popup);
    },

    /**
     * Bind input events
     */
    _bindEvents() {
        // Close button
        const closeBtn = document.getElementById('riskCalcClose');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => this.hide());
        }

        // Click outside to close
        document.addEventListener('click', (e) => {
            const popup = document.getElementById('riskCalculatorPopup');
            const trigger = document.getElementById('riskCalcTrigger');
            if (popup && this._isVisible &&
                !popup.contains(e.target) &&
                (!trigger || !trigger.contains(e.target))) {
                this.hide();
            }
        });

        // Input events
        const inputs = ['calcAccountSize', 'calcRiskPercent', 'calcEntryPrice', 'calcStopLoss'];
        inputs.forEach(id => {
            const el = document.getElementById(id);
            if (el) {
                el.addEventListener('input', () => this._calculate());
                el.addEventListener('change', () => this._saveSettings());
            }
        });
    },

    /**
     * Perform calculation
     */
    _calculate() {
        const accountSize = parseFloat(document.getElementById('calcAccountSize')?.value) || 0;
        const riskPercent = parseFloat(document.getElementById('calcRiskPercent')?.value) || 0;
        const entryPrice = parseFloat(document.getElementById('calcEntryPrice')?.value) || 0;
        const stopLossPrice = parseFloat(document.getElementById('calcStopLoss')?.value) || 0;

        const maxRisk = accountSize * (riskPercent / 100);
        document.getElementById('resultMaxRisk').textContent = `$${maxRisk.toFixed(2)}`;

        if (entryPrice > 0 && stopLossPrice > 0) {
            const distance = Math.abs(entryPrice - stopLossPrice);
            const distancePct = (distance / entryPrice) * 100;
            const isLong = entryPrice > stopLossPrice;

            document.getElementById('resultDistance').textContent =
                `${distance.toFixed(2)} pts (${distancePct.toFixed(2)}%)`;

            const positionSize = maxRisk / distance;
            const positionValue = positionSize * entryPrice;

            let sizeDisplay = positionValue >= 1000
                ? `${positionSize.toFixed(4)} units ($${positionValue.toFixed(0)})`
                : `${positionSize.toFixed(4)} units`;

            document.getElementById('resultPositionSize').textContent = sizeDisplay;
            this._calculateRR(entryPrice, stopLossPrice, maxRisk, isLong);
        } else {
            document.getElementById('resultDistance').textContent = '0 pts';
            document.getElementById('resultPositionSize').textContent = 'Enter entry & SL';
            this._resetRR();
        }
    },

    _calculateRR(entry, sl, risk, isLong) {
        const distance = Math.abs(entry - sl);
        [1, 2, 3].forEach(r => {
            const target = isLong ? entry + distance * r : entry - distance * r;
            const profit = risk * r;
            const rrEl = document.getElementById(`rr${r}x`);
            if (rrEl) {
                rrEl.querySelector('.rr-target').textContent = target.toFixed(2);
                rrEl.querySelector('.rr-profit').textContent = `+$${profit.toFixed(0)}`;
                rrEl.className = `rr-item ${isLong ? 'long' : 'short'}`;
            }
        });
    },

    _resetRR() {
        [1, 2, 3].forEach(r => {
            const rrEl = document.getElementById(`rr${r}x`);
            if (rrEl) {
                rrEl.querySelector('.rr-target').textContent = '--';
                rrEl.querySelector('.rr-profit').textContent = '+$0';
                rrEl.className = 'rr-item';
            }
        });
    },

    _saveSettings() {
        const settings = {
            accountSize: document.getElementById('calcAccountSize')?.value,
            riskPercent: document.getElementById('calcRiskPercent')?.value
        };
        localStorage.setItem('tradingbuddy_risk_settings', JSON.stringify(settings));
    },

    _loadSettings() {
        try {
            const saved = localStorage.getItem('tradingbuddy_risk_settings');
            if (saved) {
                const settings = JSON.parse(saved);
                if (settings.accountSize) {
                    document.getElementById('calcAccountSize').value = settings.accountSize;
                }
                if (settings.riskPercent) {
                    document.getElementById('calcRiskPercent').value = settings.riskPercent;
                }
                this._calculate();
            }
        } catch (e) {
            console.warn('Could not load risk settings:', e);
        }
    },

    setEntryPrice(price) {
        const el = document.getElementById('calcEntryPrice');
        if (el) {
            el.value = price.toFixed(2);
            this._calculate();
        }
    },

    setStopLoss(price) {
        const el = document.getElementById('calcStopLoss');
        if (el) {
            el.value = price.toFixed(2);
            this._calculate();
        }
    },

    update(coreData) {
        const slEl = document.getElementById('calcStopLoss');
        if (coreData?.invalidation?.price && slEl && !slEl.value) {
            slEl.placeholder = coreData.invalidation.price.toFixed(2);
        }
    }
};

// Export
if (typeof window !== 'undefined') {
    window.RiskCalculator = RiskCalculator;
}
