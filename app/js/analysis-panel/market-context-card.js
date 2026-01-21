/**
 * Market Context Card
 * 
 * Displays objective market context as observations and guiding questions.
 * Focuses on guidance, not signals - helps traders assess the market themselves.
 */

const MarketContextCard = {

    // State
    _currentContext: null,

    /**
     * Initialize the Market Context Card
     * Creates the DOM structure if not present
     */
    init() {
        if (!document.getElementById('marketContextCard')) {
            this._createDOMStructure();
        }
    },

    /**
     * Create the DOM structure for the Market Context Card
     */
    _createDOMStructure() {
        const corePanel = document.getElementById('corePanel');
        if (!corePanel) return;

        const card = document.createElement('section');
        card.id = 'marketContextCard';
        card.className = 'panel-section market-context-card';
        card.innerHTML = `
            <div class="section-header">
                <span>📋 MARKET CONTEXT</span>
                <span class="section-question">What do I need to know?</span>
            </div>
            <div class="section-content">
                <!-- Context Observations -->
                <div class="context-observations" id="contextObservations">
                    <div class="context-item" id="ctxTrend">
                        <span class="ctx-bullet">•</span>
                        <span class="ctx-text">Trend: <span class="ctx-value">Analyzing...</span></span>
                    </div>
                    <div class="context-item" id="ctxZone">
                        <span class="ctx-bullet">•</span>
                        <span class="ctx-text">Price Zone: <span class="ctx-value">Analyzing...</span></span>
                    </div>
                    <div class="context-item" id="ctxNearLevel">
                        <span class="ctx-bullet">•</span>
                        <span class="ctx-text">Nearest Level: <span class="ctx-value">Analyzing...</span></span>
                    </div>
                    <div class="context-item" id="ctxLastEvent">
                        <span class="ctx-bullet">•</span>
                        <span class="ctx-text">Last Event: <span class="ctx-value">Analyzing...</span></span>
                    </div>
                </div>

                <!-- Guiding Questions -->
                <div class="context-divider"></div>
                <div class="guiding-questions">
                    <div class="questions-header">
                        <span class="questions-icon">💭</span>
                        <span class="questions-title">Questions to Consider</span>
                    </div>
                    <ul class="questions-list" id="guidingQuestions">
                        <li>Loading context...</li>
                    </ul>
                </div>
            </div>
        `;

        // Insert at the beginning of the core panel content
        const panelHeader = corePanel.querySelector('.panel-header');
        if (panelHeader && panelHeader.nextSibling) {
            panelHeader.parentNode.insertBefore(card, panelHeader.nextSibling);
        } else {
            corePanel.appendChild(card);
        }
    },

    /**
     * Update Market Context with new data
     * @param {Object} data - Context data from analysis engine
     */
    update(data) {
        if (!data) return;
        this._currentContext = data;

        this._updateObservations(data);
        this._updateGuidingQuestions(data);
    },

    /**
     * Update the context observations section
     */
    _updateObservations(data) {
        // Trend
        const trendEl = document.querySelector('#ctxTrend .ctx-value');
        if (trendEl && data.structure) {
            const direction = data.structure.direction || 'neutral';
            const phase = data.structure.state || '';
            trendEl.textContent = `Currently in ${direction.toUpperCase()} phase${phase ? ` (${phase})` : ''}`;
            trendEl.className = `ctx-value ctx-${direction.toLowerCase()}`;
        }

        // Price Zone (Premium/Discount/Equilibrium)
        const zoneEl = document.querySelector('#ctxZone .ctx-value');
        if (zoneEl && data.rangePosition) {
            const percent = data.rangePosition.percentage || 50;
            let zone = 'Equilibrium';
            let zoneClass = 'neutral';

            if (percent >= 70) {
                zone = 'Premium';
                zoneClass = 'premium';
            } else if (percent <= 30) {
                zone = 'Discount';
                zoneClass = 'discount';
            }

            zoneEl.textContent = `In ${zone} zone (${percent.toFixed(0)}%)`;
            zoneEl.className = `ctx-value ctx-${zoneClass}`;
        }

        // Nearest Level
        const levelEl = document.querySelector('#ctxNearLevel .ctx-value');
        if (levelEl && data.levels) {
            const nearestLevel = this._findNearestLevel(data);
            if (nearestLevel) {
                levelEl.textContent = `${nearestLevel.type} @ ${this._formatPrice(nearestLevel.price)}`;
                levelEl.className = `ctx-value ctx-${nearestLevel.type === 'Resistance' ? 'bearish' : 'bullish'}`;
            }
        }

        // Last Event
        const eventEl = document.querySelector('#ctxLastEvent .ctx-value');
        if (eventEl && data.lastEvent) {
            const event = data.lastEvent;
            const eventText = event.type ? `${event.type}${event.direction ? ` (${event.direction})` : ''}` : 'None recently';
            eventEl.textContent = eventText;
            eventEl.className = `ctx-value ctx-${(event.direction || 'neutral').toLowerCase()}`;
        }
    },

    /**
     * Update guiding questions based on market context
     */
    _updateGuidingQuestions(data) {
        const questionsEl = document.getElementById('guidingQuestions');
        if (!questionsEl) return;

        const questions = this._generateContextQuestions(data);

        questionsEl.innerHTML = questions.map(q => `<li>${q}</li>`).join('');
    },

    /**
     * Generate relevant questions based on current context
     */
    _generateContextQuestions(data) {
        const questions = [];

        const direction = data.structure?.direction?.toLowerCase() || 'neutral';
        const percent = data.rangePosition?.percentage || 50;

        // Trend-based questions
        if (direction === 'bullish') {
            questions.push('Is there HTF confluence supporting this uptrend?');
            if (percent >= 70) {
                questions.push('Price is in premium - any discount entry zones below?');
            }
        } else if (direction === 'bearish') {
            questions.push('Is there HTF confluence supporting this downtrend?');
            if (percent <= 30) {
                questions.push('Price is in discount - potential for reversal?');
            }
        } else {
            questions.push('Is the market ranging or transitioning?');
            questions.push('Which direction is more likely to break?');
        }

        // Level-based questions
        if (data.levels?.high || data.levels?.low) {
            questions.push('What happens if price reaches the protected level?');
        }

        // FVG-based questions
        if (data.fvgs && data.fvgs.length > 0) {
            questions.push('Are there unfilled gaps that may act as magnets?');
        }

        // Last event-based questions
        if (data.lastEvent?.type === 'CHoCH') {
            questions.push('CHoCH detected - is this a reversal or a trap?');
        } else if (data.lastEvent?.type === 'BOS') {
            questions.push('BOS confirmed - is the move extending or exhausting?');
        }

        // Always add this fundamental question
        questions.push('Where is my invalidation if I enter here?');

        return questions.slice(0, 4); // Limit to 4 questions
    },

    /**
     * Find the nearest significant level to current price
     */
    _findNearestLevel(data) {
        const currentPrice = data.currentPrice;
        if (!currentPrice) return null;

        let nearest = null;
        let minDistance = Infinity;

        // Check protected levels
        if (data.levels?.high) {
            const dist = Math.abs(data.levels.high - currentPrice);
            if (dist < minDistance) {
                minDistance = dist;
                nearest = { type: 'Resistance', price: data.levels.high };
            }
        }

        if (data.levels?.low) {
            const dist = Math.abs(data.levels.low - currentPrice);
            if (dist < minDistance) {
                minDistance = dist;
                nearest = { type: 'Support', price: data.levels.low };
            }
        }

        return nearest;
    },

    /**
     * Format price for display
     */
    _formatPrice(price) {
        if (typeof price !== 'number') return '--';
        return price.toLocaleString(undefined, {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
    }
};

// Export for global access
if (typeof window !== 'undefined') {
    window.MarketContextCard = MarketContextCard;
}
