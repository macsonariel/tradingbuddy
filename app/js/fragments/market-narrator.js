/**
 * Market Narrator Panel Controller
 * Consumes data from window.lastMarketWarnings and window.deepPhaseAnalysisData
 * Displays:
 * - Structure Overview (Phase, Events, HTF/LTF Context)
 * - Active Warnings (critical card + high/notable lists)
 * - Key Levels (resistance/support with distances)
 * - Timeframe Alignment (1D/4H/1H with confidence bars)
 */

const MarketNarrator = {
    // State
    _currentSymbol: 'BTCUSDT',
    _currentTimeframe: '4h',
    _lastUpdate: null,
    _pollInterval: null,
    _structureData: null,  // Store universalStructureData for event details
    _lastAnalysis: null,

    /**
     * Initialize the narrator panel
     */
    init() {
        this._bindEvents();
        this._startPolling();
        console.log('📊 Market Narrator initialized - listening for analysis data');
    },

    /**
     * Bind UI events
     */
    _bindEvents() {
        // Event binding now handled via onclick attributes in HTML
    },

    /**
     * Toggle section body (called from onclick in HTML)
     */
    _toggleSectionBody(bodyId, headerEl) {
        const body = document.getElementById(bodyId);
        const icon = headerEl.querySelector('.expand-icon');

        if (body) {
            const isHidden = body.style.display === 'none';
            body.style.display = isHidden ? 'block' : 'none';
            if (icon) icon.textContent = isHidden ? '▲' : '▼';
        }
    },

    /**
     * Start polling for analysis data updates
     */
    _startPolling() {
        // Check every 2 seconds for new data
        this._pollInterval = setInterval(() => {
            this._checkForUpdates();
        }, 2000);

        // Initial check
        this._checkForUpdates();
    },

    /**
     * Check for new analysis data
     */
    _checkForUpdates() {
        const analysis = window.deepPhaseAnalysisData;
        const warnings = window.lastMarketWarnings;

        if (analysis && analysis !== this._lastAnalysis) {
            this._lastAnalysis = analysis;
            this._updateFromAnalysis(analysis, warnings);
        }
    },

    /**
     * Update all sections from analysis data
     */
    _updateFromAnalysis(analysis, warnings) {
        console.log('📊 Narrator updating with new analysis data', analysis);

        this._currentSymbol = analysis.symbol || this._currentSymbol;
        this._currentTimeframe = analysis.base_timeframe || this._currentTimeframe;

        // Update all sections
        this._updateStructureOverview(analysis);
        this._updateEventsSection(analysis);
        this._updateWarningsSection(warnings, analysis);
        this._updateKeyLevels(analysis);
        this._updateTFAlignment(analysis);

        this._lastUpdate = Date.now();
    },

    /**
     * Update Structure Overview section
     */
    _updateStructureOverview(analysis) {
        if (!analysis || !analysis.current_phase) {
            console.log('No phase data available');
            return;
        }

        const phase = analysis.current_phase;
        const phaseType = phase.phase_type || 'unknown';
        const confidence = Math.round((phase.confidence || 0) * 100);

        // Update phase summary (show the summary card)
        const summaryCard = document.getElementById('structureSummaryCard');
        const summaryEl = document.getElementById('structureSummaryText');
        if (summaryCard) summaryCard.style.display = 'flex';
        if (summaryEl) {
            const normalizedPhase = this._normalizePhaseType(phaseType);
            const displayPhase = this._getPhaseLabel(normalizedPhase);
            summaryEl.textContent = `${displayPhase} phase with ${confidence}% confidence. Bias: ${analysis.market_bias || 'neutral'}`;
        }

        // Update market state card
        this._updateMarketStateCard(phase, analysis);
        
        // Update HTF card
        this._updateHTFCard(analysis);
        
        // Update LTF card
        this._updateLTFCard(phase);
        
        // Update Bias card
        this._updateBiasCard(analysis);
    },

    /**
     * Update Market State card
     */
    _updateMarketStateCard(phase, analysis) {
        const valueEl = document.getElementById('marketStateValue');
        const detailEl = document.getElementById('marketStateDetail');

        if (!phase) return;

        const phaseType = phase.phase_type || 'unknown';
        const confidence = Math.round((phase.confidence || 0) * 100);
        const normalizedPhase = this._normalizePhaseType(phaseType);
        const displayPhase = this._getPhaseLabel(normalizedPhase);

        if (valueEl) {
            valueEl.textContent = `${displayPhase} (${confidence}%)`;
        }
        
        if (detailEl) {
            let detailText = phase.structure_description || 
                `Market is in ${displayPhase.toLowerCase()} phase`;
            if (phase.metrics) {
                const integrity = Math.round((phase.metrics.structure_integrity || 0) * 100);
                detailText += `. Structure integrity: ${integrity}%`;
            }
            detailEl.textContent = detailText;
        }
    },

    /**
     * Update HTF (Higher Timeframe) card
     */
    _updateHTFCard(analysis) {
        const detailEl = document.getElementById('htfDetail');
        if (!detailEl) return;

        if (!analysis.htf_context || Object.keys(analysis.htf_context).length === 0) {
            detailEl.textContent = 'No HTF data available';
            return;
        }

        const htfEntries = Object.entries(analysis.htf_context);
        const htfParts = htfEntries.map(([tf, data]) => {
            const phase = this._getPhaseLabel(this._normalizePhaseType(data.phase_type));
            const conf = Math.round((data.confidence || 0) * 100);
            return `${tf.toUpperCase()}: ${phase} (${conf}%)`;
        });

        const alignment = Math.round((analysis.alignment_score || 0) * 100);
        detailEl.textContent = `${htfParts.join(' | ')} — Alignment: ${alignment}%`;
    },

    /**
     * Update LTF (Lower Timeframe / Internal Structure) card
     */
    _updateLTFCard(phase) {
        const detailEl = document.getElementById('ltfDetail');
        if (!detailEl) return;

        if (!phase || !phase.ltf_phases || phase.ltf_phases.length === 0) {
            detailEl.textContent = phase?.internal_structure ? 
                `Internal structure: ${phase.internal_structure}` : 
                'No LTF phases detected';
            return;
        }

        const ltfTf = phase.ltf_timeframe || 'LTF';
        const ltfCount = phase.ltf_phases.length;
        const lastLtf = phase.ltf_phases[phase.ltf_phases.length - 1];
        const lastPhase = this._getPhaseLabel(this._normalizePhaseType(lastLtf.phase_type));
        
        detailEl.textContent = `${ltfTf}: ${ltfCount} phases detected. Latest: ${lastPhase}`;
    },

    /**
     * Update Bias card
     */
    _updateBiasCard(analysis) {
        const valueEl = document.getElementById('biasValue');
        const detailEl = document.getElementById('biasDetail');

        if (!analysis) return;

        const bias = analysis.market_bias || 'neutral';
        const biasConfidence = Math.round((analysis.bias_confidence || 0) * 100);

        if (valueEl) {
            valueEl.textContent = `${bias.charAt(0).toUpperCase() + bias.slice(1)} (${biasConfidence}%)`;
        }

        if (detailEl) {
            let biasDetail = '';
            if (bias === 'bullish') {
                biasDetail = biasConfidence >= 70 ? 
                    'Strong bullish bias. Look for long entries on pullbacks.' :
                    'Moderate bullish bias. Confirm with structure.';
            } else if (bias === 'bearish') {
                biasDetail = biasConfidence >= 70 ? 
                    'Strong bearish bias. Look for short entries on rallies.' :
                    'Moderate bearish bias. Confirm with structure.';
            } else {
                biasDetail = 'Neutral bias. Wait for clearer direction.';
            }
            detailEl.textContent = biasDetail;
        }
    },

    /**
     * Update Events section
     */
    _updateEventsSection(analysis) {
        const summaryCard = document.getElementById('eventsSummaryCard');
        const summaryText = document.getElementById('eventsSummaryText');
        const eventsBody = document.getElementById('eventsBody');

        if (!analysis || !analysis.current_phase) {
            if (summaryText) summaryText.textContent = 'No events detected';
            return;
        }

        const phase = analysis.current_phase;
        const allEvents = analysis.all_events || phase.events_in_phase || [];
        
        // Update summary
        if (summaryCard) summaryCard.style.display = 'flex';
        if (summaryText) {
            const eventCount = allEvents.length;
            const reversalCount = (phase.reversal_warning_events || []).length;
            const continuationCount = (phase.continuation_events || []).length;
            
            let summary = `${eventCount} events detected`;
            if (reversalCount > 0) summary += ` (⚠️ ${reversalCount} reversal warnings)`;
            else if (continuationCount > 0) summary += ` (${continuationCount} continuations)`;
            
            summaryText.textContent = summary;
        }

        // Build events list
        if (eventsBody) {
            const listContainer = eventsBody.querySelector('.structure-info-list');
            if (listContainer) {
                let html = '';
                
                // Show recent events (max 5)
                const recentEvents = allEvents.slice(-5).reverse();
                if (recentEvents.length > 0) {
                    recentEvents.forEach(event => {
                        const type = event.type || event.event_type || 'Unknown';
                        const direction = event.direction || '';
                        const price = event.price?.toFixed(2) || event.trigger_price?.toFixed(2) || '--';
                        
                        const isBullish = direction.toLowerCase() === 'bullish' || type.includes('Bull');
                        const isBearish = direction.toLowerCase() === 'bearish' || type.includes('Bear');
                        const colorClass = isBullish ? 'bullish' : isBearish ? 'bearish' : '';
                        
                        html += `
                            <div class="structure-info-row event-row ${colorClass}">
                                <div class="structure-info-label">
                                    <span class="info-icon">${isBullish ? '🟢' : isBearish ? '🔴' : '⚪'}</span>
                                    <span class="info-name">${type}</span>
                                </div>
                                <div class="structure-info-value">$${price}</div>
                            </div>
                        `;
                    });
                } else {
                    html = '<div class="no-data">No recent events</div>';
                }
                
                listContainer.innerHTML = html;
            }
        }
    },

    /**
     * Update Warnings section with proper HTML structure
     */
    _updateWarningsSection(warnings, analysis) {
        // Update warning count badge
        const warningCountEl = document.getElementById('warningCount');
        const criticalList = document.getElementById('criticalWarningList');
        const highList = document.getElementById('highWarningList');
        const notableList = document.getElementById('notableWarningList');
        const criticalCount = document.getElementById('criticalWarningCount');
        const highCount = document.getElementById('highWarningCount');
        const notableCount = document.getElementById('notableWarningCount');
        const notableGroup = document.getElementById('notableWarningsGroup');

        // Get warnings from multiple sources
        let allWarnings = [];
        
        if (warnings && warnings.warnings) {
            allWarnings = [...warnings.warnings];
        }
        
        // Also check for reversal warnings from phase
        if (analysis && analysis.current_phase && analysis.current_phase.reversal_warning_events) {
            analysis.current_phase.reversal_warning_events.forEach(event => {
                allWarnings.push({
                    type: event.type || 'Reversal Signal',
                    title: event.type || 'Reversal Warning',
                    message: `${event.direction || ''} ${event.type || 'signal'} at $${event.price?.toFixed(2) || '--'}`,
                    severity: 'high',
                    price: event.price
                });
            });
        }

        // Update total count
        if (warningCountEl) {
            warningCountEl.textContent = allWarnings.length;
        }

        // Group by severity
        const critical = allWarnings.filter(w => w.severity === 'critical');
        const high = allWarnings.filter(w => w.severity === 'high');
        const notable = allWarnings.filter(w => w.severity === 'notable' || w.severity === 'medium' || w.severity === 'low');

        // Update critical warnings
        if (criticalList) {
            if (critical.length > 0) {
                criticalList.innerHTML = critical.map(w => `
                    <div class="warning-detail-card">
                        <div class="warning-detail-header">
                            <span class="warning-type">${w.title || w.type}</span>
                        </div>
                        <div class="warning-detail-body">
                            <p>${w.message || w.description || ''}</p>
                        </div>
                    </div>
                `).join('');
            } else {
                criticalList.innerHTML = '<div class="empty-warning">No critical warnings</div>';
            }
        }
        if (criticalCount) criticalCount.textContent = `(${critical.length})`;

        // Update high priority warnings
        if (highList) {
            if (high.length > 0) {
                highList.innerHTML = high.map(w => `
                    <div class="warning-detail-card">
                        <div class="warning-detail-header">
                            <span class="warning-type">${w.title || w.type}</span>
                        </div>
                        <div class="warning-detail-body">
                            <p>${w.message || w.description || ''}</p>
                        </div>
                    </div>
                `).join('');
            } else {
                highList.innerHTML = '<div class="empty-warning">No high priority warnings</div>';
            }
        }
        if (highCount) highCount.textContent = `(${high.length})`;

        // Update notable warnings
        if (notableGroup) {
            notableGroup.style.display = notable.length > 0 ? 'block' : 'none';
        }
        if (notableList) {
            if (notable.length > 0) {
                notableList.innerHTML = notable.map(w => `
                    <div class="warning-detail-card">
                        <div class="warning-detail-header">
                            <span class="warning-type">${w.title || w.type}</span>
                        </div>
                        <div class="warning-detail-body">
                            <p>${w.message || w.description || ''}</p>
                        </div>
                    </div>
                `).join('');
            } else {
                notableList.innerHTML = '<div class="empty-warning">No notable warnings</div>';
            }
        }
        if (notableCount) notableCount.textContent = `(${notable.length})`;
    },

    /**
     * Update Key Levels section with proper HTML structure
     */
    _updateKeyLevels(analysis) {
        const resistance1D = document.getElementById('resistance1D');
        const resistance4H = document.getElementById('resistance4H');
        const support4H = document.getElementById('support4H');
        const support1D = document.getElementById('support1D');
        const currentPriceEl = document.getElementById('currentPriceValue');

        const currentPrice = analysis?.current_price || 0;
        
        // Update current price
        if (currentPriceEl && currentPrice) {
            currentPriceEl.textContent = '$' + currentPrice.toFixed(2);
        }

        // Get levels from phase
        const phase = analysis?.current_phase;
        const resistanceLevels = phase?.resistance_levels || [];
        const supportLevels = phase?.support_levels || [];

        // Helper to update a level row
        const updateLevelRow = (rowEl, price, tf) => {
            if (!rowEl) return;
            const priceEl = rowEl.querySelector('.level-price');
            const distanceEl = rowEl.querySelector('.level-distance');
            
            if (price && currentPrice) {
                if (priceEl) priceEl.textContent = '$' + price.toFixed(2);
                if (distanceEl) {
                    const dist = ((price - currentPrice) / currentPrice * 100);
                    distanceEl.textContent = (dist >= 0 ? '+' : '') + dist.toFixed(2) + '%';
                }
            } else {
                if (priceEl) priceEl.textContent = '--';
                if (distanceEl) distanceEl.textContent = '--';
            }
        };

        // Update resistance levels
        updateLevelRow(resistance1D, resistanceLevels[0], '1D');
        updateLevelRow(resistance4H, resistanceLevels[1], '4H');

        // Update support levels
        updateLevelRow(support4H, supportLevels[0], '4H');
        updateLevelRow(support1D, supportLevels[1], '1D');
    },

    /**
     * Update Timeframe Alignment section
     * Uses htf_context from deep phase analysis, falls back to current_phase for base timeframe
     */
    _updateTFAlignment(analysis) {
        // Try htf_context first (from deep phase analysis)
        const htfContext = analysis?.htf_context || {};
        const baseTimeframe = analysis?.base_timeframe || '1h';
        
        console.log('📊 TF Alignment - htf_context:', htfContext, 'base:', baseTimeframe);
        
        // Map timeframes - HTML uses tf1D, tf4H, tf1H as IDs
        const tfMapping = {
            '1d': 'tf1D',
            '4h': 'tf4H', 
            '1h': 'tf1H'
        };

        // Update each timeframe row
        for (const [tfKey, htmlId] of Object.entries(tfMapping)) {
            let phaseData = htfContext[tfKey] || htfContext[tfKey.toUpperCase()];
            
            // If no htf_context data but this is the base timeframe, use current_phase
            if (!phaseData && analysis?.current_phase && tfKey === baseTimeframe.toLowerCase()) {
                phaseData = analysis.current_phase;
                console.log(`📊 Using current_phase for ${tfKey}:`, phaseData);
            }
            
            this._updateTFRow(htmlId, phaseData);
        }
    },

    /**
     * Update individual timeframe row by ID
     */
    _updateTFRow(rowId, phaseData) {
        const row = document.getElementById(rowId);
        if (!row) return;

        const directionEl = row.querySelector('.tf-direction');
        const trendEl = row.querySelector('.tf-trend');
        const barFill = row.querySelector('.tf-bar-fill');
        const percentEl = row.querySelector('.tf-percent');

        if (!phaseData) {
            if (directionEl) {
                directionEl.textContent = '—';
                directionEl.className = 'tf-direction neutral';
            }
            if (trendEl) trendEl.textContent = 'No data';
            if (barFill) barFill.style.width = '0%';
            if (percentEl) percentEl.textContent = '0%';
            return;
        }

        const phaseType = phaseData.phase_type || phaseData.phase || 'unknown';
        const confidence = (phaseData.confidence || 0.5) * 100;

        // Normalize phase type to handle both old and new values
        const normalizedPhase = this._normalizePhaseType(phaseType);

        // Determine direction
        let direction = 'neutral';
        let arrow = '◆';
        let trendText = 'Range';
        let color = '#f59e0b';

        if (normalizedPhase === 'mark-up') {
            direction = 'up';
            arrow = '▲';
            trendText = 'Mark-Up';
            color = '#22c55e';
        } else if (normalizedPhase === 'mark-down') {
            direction = 'down';
            arrow = '▼';
            trendText = 'Mark-Down';
            color = '#ef4444';
        } else if (normalizedPhase === 'range') {
            direction = 'neutral';
            arrow = '◆';
            trendText = 'Range';
            color = '#f59e0b';
        }

        if (directionEl) {
            directionEl.textContent = arrow;
            directionEl.className = `tf-direction ${direction}`;
            directionEl.style.color = color;
        }

        if (trendEl) {
            trendEl.textContent = trendText;
        }

        if (barFill) {
            barFill.style.width = `${confidence}%`;
            barFill.style.background = color;
        }

        if (percentEl) {
            percentEl.textContent = `${Math.round(confidence)}%`;
        }
    },

    /**
     * Normalize phase type to canonical values
     */
    _normalizePhaseType(phaseType) {
        const normalized = (phaseType || '').toLowerCase().replace(/^phase\./, '');
        
        const phaseMap = {
            'mark-up': 'mark-up',
            'markup': 'mark-up',
            'uptrend': 'mark-up',
            'mark-down': 'mark-down',
            'markdown': 'mark-down',
            'downtrend': 'mark-down',
            'range': 'range',
            'ranging': 'range',
            'transition': 'transition',
            'unknown': 'unknown'
        };

        return phaseMap[normalized] || 'transition';
    },

    /**
     * Get display label for phase
     */
    _getPhaseLabel(normalizedPhase) {
        const labels = {
            'mark-up': 'Mark-Up',
            'mark-down': 'Mark-Down',
            'range': 'Range',
            'transition': 'Transition',
            'unknown': 'Unknown'
        };
        return labels[normalizedPhase] || normalizedPhase;
    },

    /**
     * Manual update trigger (can be called from market-chart.js after analysis)
     */
    forceUpdate() {
        const analysis = window.deepPhaseAnalysisData;
        const warnings = window.lastMarketWarnings;
        if (analysis) {
            this._updateFromAnalysis(analysis, warnings);
        }
    },

    /**
     * Update with direct data (called from market-chart.js)
     */
    update(symbol, timeframe, chartData, structureData) {
        if (structureData) {
            this._structureData = structureData;
            this._currentSymbol = symbol;
            this._currentTimeframe = timeframe;
            
            // Trigger a refresh
            this.forceUpdate();
        }
    },

    /**
     * Toggle warning item details
     */
    _toggleWarningItem(headerEl) {
        const detailsEl = headerEl.nextElementSibling;
        if (detailsEl && detailsEl.classList.contains('warning-detail-body')) {
            const isHidden = detailsEl.style.display === 'none';
            detailsEl.style.display = isHidden ? 'block' : 'none';
        }
    },

    /**
     * Toggle historical warnings
     */
    _toggleHistorical() {
        const historicalEl = document.getElementById('historicalWarningsList');
        if (historicalEl) {
            const isHidden = historicalEl.style.display === 'none';
            historicalEl.style.display = isHidden ? 'block' : 'none';
        }
    },

    /**
     * Cleanup
     */
    destroy() {
        if (this._pollInterval) {
            clearInterval(this._pollInterval);
            this._pollInterval = null;
        }
    }
};

// Initialize on load
document.addEventListener('DOMContentLoaded', () => {
    MarketNarrator.init();
});

// Also try immediate init if DOM already loaded
if (document.readyState === 'complete' || document.readyState === 'interactive') {
    setTimeout(() => MarketNarrator.init(), 100);
}

// Export for global access
if (typeof window !== 'undefined') {
    window.MarketNarrator = MarketNarrator;
}
