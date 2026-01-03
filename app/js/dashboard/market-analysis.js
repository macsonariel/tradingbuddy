/**
 * Market Analysis Module
 * Integrates with Universal Market Analyzer API
 * Automatically loads analysis on page load and timeframe changes
 */

class MarketAnalysisManager {
    constructor() {
        this.apiBaseUrl = 'http://localhost:8000/api/indicators';
        this.currentSymbol = 'BTCUSDT';
        this.currentTimeframe = localStorage.getItem('selectedTimeframe') || '1h';
        this.isLoading = false;
        this.autoRefreshInterval = null;
        this.currentView = 'general'; // 'general' or 'concept'
        this.generalAnalysisLoaded = false;
        this.conceptAnalysisLoaded = false;

        this.init();
    }

    init() {
        console.log('Initializing Market Analysis Manager...');

        // Show the panel automatically on page load
        this.showPanel();

        // Listen for symbol/timeframe changes
        this.setupEventListeners();

        // Setup toggle buttons
        this.setupToggle();

        // Load initial analysis automatically
        this.loadAnalysis();

        // Auto-refresh every 5 minutes (only if panel is visible)
        this.startAutoRefresh(5 * 60 * 1000);
    }

    setupToggle() {
        // Only select toggle buttons within the analysis panel header
        const toggleBtns = document.querySelectorAll('.analysis-toggle .toggle-btn');
        toggleBtns.forEach(btn => {
            btn.addEventListener('click', (e) => {
                const view = e.target.dataset.view;
                if (view) {
                    this.switchView(view);
                }
            });
        });

        // Setup warning filter buttons
        this.setupWarningFilters();
    }

    setupWarningFilters() {
        const filterBtns = document.querySelectorAll('.warning-filters .filter-btn');
        filterBtns.forEach(btn => {
            btn.addEventListener('click', (e) => {
                const category = e.target.dataset.category;
                
                // Update active state
                filterBtns.forEach(b => b.classList.remove('active'));
                e.target.classList.add('active');
                
                // Filter cards
                this.filterWarningCards(category);
            });
        });
    }

    filterWarningCards(category) {
        const cards = document.querySelectorAll('.warning-detail-card');
        cards.forEach(card => {
            if (category === 'all') {
                card.style.display = 'block';
            } else {
                const cardCategory = card.querySelector('.card-category')?.textContent?.toLowerCase();
                card.style.display = cardCategory === category ? 'block' : 'none';
            }
        });
    }

    switchView(view) {
        this.currentView = view;

        // Update toggle buttons (only within analysis panel)
        document.querySelectorAll('.analysis-toggle .toggle-btn').forEach(btn => {
            btn.classList.toggle('active', btn.dataset.view === view);
        });

        // Show/hide views
        const generalView = document.querySelector('.general-view');
        const conceptView = document.querySelector('.concept-view');
        const warningsView = document.querySelector('.warnings-view');

        // Hide all views first
        if (generalView) generalView.style.display = 'none';
        if (conceptView) conceptView.style.display = 'none';
        if (warningsView) warningsView.style.display = 'none';

        if (view === 'general') {
            if (generalView) generalView.style.display = 'block';
            // Reload general analysis if needed
            if (!this.generalAnalysisLoaded) {
                this.loadAnalysis();
            }
        } else if (view === 'concept') {
            if (conceptView) conceptView.style.display = 'block';
            // Load SMC concept analysis
            this.loadConceptAnalysis();
        } else if (view === 'warnings') {
            if (warningsView) warningsView.style.display = 'block';
            // Load warnings analysis
            this.loadWarningsAnalysis();
        }
    }

    async loadWarningsAnalysis() {
        console.log('Loading warnings analysis...');
        
        // Get current warnings from MarketNarrator if available
        const warningsData = this.collectWarningsData();
        this.displayWarningsAnalysis(warningsData);
    }

    collectWarningsData() {
        // Collect warnings from the current analysis state
        const warnings = {
            critical: [],
            high: [],
            notable: [],
            categories: {
                levels: 0,
                structure: 0,
                events: 0,
                alignment: 0
            }
        };

        // If we have universalStructureData from the chart, analyze it
        if (window.universalStructureData) {
            const data = window.universalStructureData;
            const currentPrice = window.chartData?.close?.[window.chartData.close.length - 1];
            
            // Check for CHoCH events (critical)
            if (data.events) {
                const recentChoch = data.events.filter(e => 
                    e.type === 'CHoCH' || e.event_type === 'CHoCH'
                ).slice(-1);
                
                if (recentChoch.length > 0) {
                    const choch = recentChoch[0];
                    warnings.critical.push({
                        title: `Bearish CHoCH in ${data.phase || 'Trend'}`,
                        price: choch.price,
                        description: `A ${choch.direction || 'bearish'} Change of Character occurred. This indicates smart money may be repositioning.`,
                        implication: 'Trend reversal could be starting. Exercise caution with current positions.',
                        action: 'Close/reduce positions in the previous trend direction. Wait for confirmation.',
                        category: 'structure'
                    });
                    warnings.categories.structure++;
                }
            }

            // Check proximity to key levels
            if (data.key_levels && currentPrice) {
                const resistance = data.key_levels.resistance || data.resistance;
                const support = data.key_levels.support || data.support;
                
                if (resistance) {
                    const distToRes = ((resistance - currentPrice) / currentPrice) * 100;
                    if (distToRes > 0 && distToRes < 1) {
                        warnings.high.push({
                            title: 'Approaching Resistance',
                            price: resistance,
                            description: `Price is ${distToRes.toFixed(2)}% from major resistance at ${this.formatPrice(resistance)}.`,
                            category: 'levels'
                        });
                        warnings.categories.levels++;
                    }
                }
                
                if (support) {
                    const distToSup = ((currentPrice - support) / currentPrice) * 100;
                    if (distToSup > 0 && distToSup < 1) {
                        warnings.high.push({
                            title: 'Approaching Support',
                            price: support,
                            description: `Price is ${distToSup.toFixed(2)}% from major support at ${this.formatPrice(support)}.`,
                            category: 'levels'
                        });
                        warnings.categories.levels++;
                    }
                }
            }

            // Check phase confidence
            const confidence = data.confidence || data.phase_confidence || 0;
            if (confidence < 0.5) {
                warnings.notable.push({
                    title: 'Low Phase Confidence',
                    description: `Market phase confidence is only ${(confidence * 100).toFixed(0)}%. Direction unclear.`,
                    category: 'alignment'
                });
                warnings.categories.alignment++;
            }
        }

        return warnings;
    }

    formatPrice(price) {
        if (!price || isNaN(price)) return '--';
        if (price >= 1000) return '$' + price.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
        if (price >= 1) return '$' + price.toFixed(4);
        return '$' + price.toFixed(6);
    }

    displayWarningsAnalysis(warnings) {
        const container = document.getElementById('warningCardsContainer');
        const emptyState = document.getElementById('warningsEmptyState');
        const riskSummary = document.getElementById('riskSummary');
        
        if (!container) return;

        // Clear existing cards (except template and empty state)
        container.querySelectorAll('.warning-detail-card:not(#warningCardTemplate)').forEach(el => el.remove());

        const totalWarnings = warnings.critical.length + warnings.high.length + warnings.notable.length;

        // Update risk summary
        if (riskSummary) {
            if (warnings.critical.length > 0) {
                riskSummary.className = 'risk-summary high';
                riskSummary.innerHTML = `<span class="risk-icon">🔴</span><span class="risk-text">HIGH RISK: ${warnings.critical.length} critical warning(s). Trade with extreme caution.</span>`;
            } else if (warnings.high.length > 0) {
                riskSummary.className = 'risk-summary elevated';
                riskSummary.innerHTML = `<span class="risk-icon">🟠</span><span class="risk-text">ELEVATED RISK: ${warnings.high.length} high-priority warning(s). Trade with caution.</span>`;
            } else {
                riskSummary.className = 'risk-summary low';
                riskSummary.innerHTML = `<span class="risk-icon">🟢</span><span class="risk-text">LOW RISK: No active warnings. Market conditions favorable.</span>`;
            }
        }

        // Update filter counts
        document.getElementById('filterAllCount').textContent = totalWarnings;
        document.getElementById('filterLevelsCount').textContent = warnings.categories.levels;
        document.getElementById('filterStructureCount').textContent = warnings.categories.structure;
        document.getElementById('filterEventsCount').textContent = warnings.categories.events;
        document.getElementById('filterAlignmentCount').textContent = warnings.categories.alignment;

        // Show/hide empty state
        if (emptyState) {
            emptyState.style.display = totalWarnings === 0 ? 'flex' : 'none';
        }

        // Create warning cards
        const createCard = (warning, severity) => {
            const card = document.createElement('div');
            card.className = `warning-detail-card ${severity}`;
            card.innerHTML = `
                <div class="card-severity">
                    <span class="severity-badge ${severity}">${severity === 'critical' ? '🔴 CRITICAL' : severity === 'high' ? '🟠 HIGH' : '🟡 NOTABLE'}</span>
                    <span class="card-category">${warning.category?.toUpperCase() || 'GENERAL'}</span>
                </div>
                <div class="card-title">${warning.title}</div>
                ${warning.price ? `<div style="font-size: 12px; color: #6b7280; padding: 4px 14px;">@ ${this.formatPrice(warning.price)}</div>` : ''}
                <div class="card-divider"></div>
                <div class="card-description">${warning.description}</div>
                ${warning.implication ? `
                <div class="card-implication">
                    <span class="impl-icon">💡</span>
                    <span class="impl-label">IMPLICATION:</span>
                    <span class="impl-text">${warning.implication}</span>
                </div>` : ''}
                ${warning.action ? `
                <div class="card-action">
                    <span class="action-icon">🎯</span>
                    <span class="action-label">ACTION:</span>
                    <span class="action-text">${warning.action}</span>
                </div>` : ''}
                <div class="card-buttons">
                    <button class="card-btn show-chart">Show on Chart</button>
                    <button class="card-btn dismiss">Dismiss</button>
                </div>
            `;
            return card;
        };

        // Add critical warnings
        warnings.critical.forEach(w => {
            container.insertBefore(createCard(w, 'critical'), emptyState);
        });

        // Add high warnings
        warnings.high.forEach(w => {
            container.insertBefore(createCard(w, 'high'), emptyState);
        });

        // Add notable warnings
        warnings.notable.forEach(w => {
            container.insertBefore(createCard(w, 'notable'), emptyState);
        });
    }

    async loadConceptAnalysis() {
        console.log('Loading SMC concept analysis...');

        const conceptView = document.querySelector('.concept-view');
        if (!conceptView) return;

        const loadingEl = conceptView.querySelector('.analysis-loading');
        const resultsEl = conceptView.querySelector('.analysis-results');

        if (loadingEl) loadingEl.style.display = 'flex';
        if (resultsEl) resultsEl.style.display = 'none';

        try {
            const response = await fetch(`${this.apiBaseUrl}/smc-analysis`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    symbol: this.currentSymbol,
                    current_timeframe: this.currentTimeframe,
                    source: 'binance'
                })
            });

            if (!response.ok) {
                throw new Error(`API error: ${response.statusText}`);
            }

            const data = await response.json();
            console.log('SMC Analysis received:', data);

            this.displaySMCAnalysis(data);
            this.conceptAnalysisLoaded = true;

            if (loadingEl) loadingEl.style.display = 'none';
            if (resultsEl) resultsEl.style.display = 'block';
        } catch (error) {
            console.error('Error loading SMC analysis:', error);
            if (loadingEl) loadingEl.style.display = 'none';
            if (resultsEl) {
                resultsEl.innerHTML = `
                    <div class="error-message">
                        <h3>Unable to Load SMC Analysis</h3>
                        <p>${error.message}</p>
                        <button class="btn-primary" onclick="marketAnalysis.loadConceptAnalysis()">Retry</button>
                    </div>
                `;
                resultsEl.style.display = 'block';
            }
        }
    }

    displaySMCAnalysis(data) {
        const currentTf = data.timeframes?.[data.current_timeframe];
        if (!currentTf) {
            console.warn('No current timeframe data in SMC analysis');
            return;
        }

        // Macro Structure Card
        this.updateSMCCard('macro', {
            direction: currentTf.macro_structure_direction || 'Neutral',
            quality: currentTf.macro_structure_quality || 0,
            bosCount: currentTf.macro_bos_count || 0,
            chochCount: currentTf.macro_choch_count || 0,
            bullishCount: currentTf.macro_bullish_structures || 0,
            bearishCount: currentTf.macro_bearish_structures || 0
        });

        // Micro Structure Card
        this.updateSMCCard('micro', {
            direction: currentTf.micro_structure_direction || 'Neutral',
            quality: currentTf.micro_structure_quality || 0
        });

        // Structure Breakdown
        const totalStructures = (currentTf.macro_bos_count || 0) + (currentTf.macro_choch_count || 0);
        const bosWidth = totalStructures > 0 ? (currentTf.macro_bos_count / totalStructures * 100) : 0;
        const chochWidth = totalStructures > 0 ? (currentTf.macro_choch_count / totalStructures * 100) : 0;

        const totalDirection = (currentTf.macro_bullish_structures || 0) + (currentTf.macro_bearish_structures || 0);
        const bullishWidth = totalDirection > 0 ? (currentTf.macro_bullish_structures / totalDirection * 100) : 0;
        const bearishWidth = totalDirection > 0 ? (currentTf.macro_bearish_structures / totalDirection * 100) : 0;

        this.updateElement('smcBosCount', currentTf.macro_bos_count || 0);
        this.updateElement('smcChochCount', currentTf.macro_choch_count || 0);
        this.updateElement('smcBullishCount', currentTf.macro_bullish_structures || 0);
        this.updateElement('smcBearishCount', currentTf.macro_bearish_structures || 0);

        this.updateBarWidth('smcBosBar', bosWidth);
        this.updateBarWidth('smcChochBar', chochWidth);
        this.updateBarWidth('smcBullishBar', bullishWidth);
        this.updateBarWidth('smcBearishBar', bearishWidth);

        // Market Character
        const character = currentTf.market_character || 'Neutral';
        this.updateElement('smcCharacter', character, 'character-badge ' + character.toLowerCase().replace(/\s+/g, '-'));
        this.updateElement('smcCharacterDesc', this.getCharacterDescription(character));

        // FVG Stats
        this.updateElement('fvgTotal', currentTf.macro_fvg_count || 0);
        this.updateElement('fvgActive', currentTf.macro_active_fvg_count || 0);
        const mitigated = (currentTf.macro_fvg_count || 0) - (currentTf.macro_active_fvg_count || 0);
        this.updateElement('fvgMitigated', mitigated);
    }

    updateSMCCard(type, data) {
        const directionEl = document.getElementById(`smc${type.charAt(0).toUpperCase() + type.slice(1)}Direction`);
        const progressEl = document.getElementById(`smc${type.charAt(0).toUpperCase() + type.slice(1)}Progress`);
        const qualityTextEl = document.getElementById(`smc${type.charAt(0).toUpperCase() + type.slice(1)}Quality`);

        if (directionEl) {
            directionEl.textContent = data.direction;
            directionEl.className = `card-direction ${data.direction.toLowerCase()}`;
        }

        if (progressEl && qualityTextEl) {
            const quality = Math.round(data.quality);
            qualityTextEl.textContent = `${quality}%`;

            // Animate circle progress
            const dashArray = `${quality}, 100`;
            progressEl.setAttribute('stroke-dasharray', dashArray);
            progressEl.style.stroke = this.getStrengthColor(quality);
        }
    }

    updateElement(id, value, className = null) {
        const el = document.getElementById(id);
        if (el) {
            el.textContent = value;
            if (className) {
                el.className = className;
            }
        }
    }

    updateBarWidth(id, width) {
        const el = document.getElementById(id);
        if (el) {
            el.style.width = `${width}%`;
        }
    }

    getCharacterDescription(character) {
        const descriptions = {
            'Trending-Bullish': 'Strong upward trend with consistent BOS patterns',
            'Trending-Bearish': 'Strong downward trend with consistent BOS patterns',
            'Ranging': 'Price moving sideways within defined range',
            'Choppy': 'Frequent reversals with mixed signals',
            'Neutral': 'No clear directional bias detected'
        };
        return descriptions[character] || 'Analyzing market behavior...';
    }

    setupEventListeners() {
        // Symbol change
        const symbolSelect = document.getElementById('symbolSelect');
        if (symbolSelect) {
            symbolSelect.addEventListener('change', (e) => {
                this.currentSymbol = e.target.value;
                // Mark both analyses as not loaded to force refresh
                this.generalAnalysisLoaded = false;
                this.conceptAnalysisLoaded = false;
                // Reload the current view
                if (this.currentView === 'general') {
                    this.loadAnalysis();
                } else {
                    this.loadConceptAnalysis();
                }
            });
        }

        // Timeframe change
        const timeframeSelect = document.getElementById('timeframeSelect');
        if (timeframeSelect) {
            // Set initial value from localStorage
            timeframeSelect.value = this.currentTimeframe;
            timeframeSelect.addEventListener('change', (e) => {
                this.currentTimeframe = e.target.value;
                // Save selected timeframe to localStorage
                localStorage.setItem('selectedTimeframe', this.currentTimeframe);
                // Mark both analyses as not loaded to force refresh
                this.generalAnalysisLoaded = false;
                this.conceptAnalysisLoaded = false;
                // Reload the current view
                if (this.currentView === 'general') {
                    this.loadAnalysis();
                } else {
                    this.loadConceptAnalysis();
                }
            });
        }

        // Market analysis toggle button removed - panel loads automatically
        // Close button handler
        const closeBtn = document.querySelector('.close-analysis-btn');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => {
                this.hidePanel();
            });
        }
    }

    showPanel() {
        const panel = document.getElementById('marketAnalysisPanel');
        if (panel) {
            console.log('Showing market analysis panel');
            panel.style.display = 'block';
        } else {
            console.error('Cannot show panel - element not found');
        }
    }

    hidePanel() {
        const panel = document.getElementById('marketAnalysisPanel');
        if (panel) {
            console.log('Hiding market analysis panel');
            panel.style.display = 'none';
        } else {
            console.error('Cannot hide panel - element not found');
        }
    }

    togglePanel() {
        const panel = document.getElementById('marketAnalysisPanel');
        if (panel) {
            if (panel.style.display === 'none') {
                this.showPanel();
            } else {
                this.hidePanel();
            }
        }
    }

    showLoading() {
        this.isLoading = true;
        const loadingEl = document.querySelector('.analysis-loading');
        const resultsEl = document.querySelector('.analysis-results');

        if (loadingEl) loadingEl.style.display = 'flex';
        if (resultsEl) resultsEl.style.display = 'none';
    }

    hideLoading() {
        this.isLoading = false;
        const loadingEl = document.querySelector('.analysis-loading');
        const resultsEl = document.querySelector('.analysis-results');

        if (loadingEl) loadingEl.style.display = 'none';
        if (resultsEl) resultsEl.style.display = 'block';
    }

    async loadAnalysis() {
        if (this.isLoading) {
            console.log('Analysis already loading, skipping...');
            return;
        }

        console.log(`Loading market analysis for ${this.currentSymbol} on ${this.currentTimeframe}...`);
        this.showLoading();

        try {
            const response = await fetch(`${this.apiBaseUrl}/universal-market-analysis`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    symbol: this.currentSymbol,
                    current_timeframe: this.currentTimeframe,
                    periods: 150, // Optimized default
                    source: 'binance'
                })
            });

            if (!response.ok) {
                throw new Error(`API error: ${response.statusText}`);
            }

            const data = await response.json();
            console.log('Analysis received:', data);

            this.displayAnalysis(data);
            this.generalAnalysisLoaded = true;
            this.hideLoading();
        } catch (error) {
            console.error('Error loading market analysis:', error);
            this.showError(error.message);
            this.hideLoading();
        }
    }

    displayAnalysis(data) {
        // Update current timeframe labels
        const macroTfLabel = document.getElementById('macroTfLabel');
        const microTfLabel = document.getElementById('microTfLabel');
        if (macroTfLabel) {
            macroTfLabel.textContent = data.current_timeframe || this.currentTimeframe;
        }
        if (microTfLabel) {
            microTfLabel.textContent = data.current_timeframe || this.currentTimeframe;
        }

        // Display bento cards
        this.displayMacroCard(data);
        this.displayMicroCard(data);
        this.displayHTFCard(data.htf_bias);
        this.displayAlignmentCard(data.timeframe_alignment);

        // Display volume and volatility
        this.displayVolumeIndicator(data);
        this.displayVolatilityIndicator(data);

        // Display momentum alert (only if divergent)
        this.displayMomentumAlert(data);

        // Display compact timeframes (also update the enhanced table)
        this.displayTimeframesCompact(data.timeframes, data.current_timeframe);
        this.displayAllTimeframes(data.timeframes);
    }

    displayHTFCard(htfBias) {
        if (!htfBias) return;

        const directionEl = document.getElementById('htfDirection');
        const barEl = document.getElementById('htfBar');
        const confidenceEl = document.getElementById('htfConfidence');

        if (directionEl) {
            directionEl.textContent = htfBias.direction || 'Neutral';
            directionEl.className = `direction-badge ${(htfBias.direction || '').toLowerCase()}`;
        }

        if (barEl) {
            const confidence = (htfBias.confidence || 0) * 100;
            barEl.style.width = `${confidence}%`;
            barEl.style.background = this.getGradientForStrength(confidence);
        }

        if (confidenceEl) {
            const confidence = (htfBias.confidence || 0) * 100;
            confidenceEl.textContent = `${Math.round(confidence)}%`;
        }
    }

    displayMacroCard(data) {
        const currentTf = data.timeframes?.[data.current_timeframe];
        if (!currentTf) return;

        const directionEl = document.getElementById('macroTrend');
        const progressEl = document.getElementById('macroProgress');
        const textEl = document.getElementById('macroConfText');

        if (directionEl) {
            const direction = currentTf.macro_trend_direction || 'Unknown';
            directionEl.textContent = direction;
            directionEl.className = `card-direction ${direction.toLowerCase()}`;
        }

        if (progressEl && textEl) {
            const strength = Math.round(currentTf.macro_trend_strength || 0);
            textEl.textContent = strength;

            // Animate circle progress
            const dashArray = `${strength}, 100`;
            progressEl.setAttribute('stroke-dasharray', dashArray);
            progressEl.style.stroke = this.getStrengthColor(strength);
        }
    }

    displayMicroCard(data) {
        const currentTf = data.timeframes?.[data.current_timeframe];
        if (!currentTf) return;

        const directionEl = document.getElementById('microTrend');
        const progressEl = document.getElementById('microProgress');
        const textEl = document.getElementById('microConfText');

        if (directionEl) {
            const direction = currentTf.micro_trend_direction || 'Unknown';
            directionEl.textContent = direction;
            directionEl.className = `card-direction ${direction.toLowerCase()}`;
        }

        if (progressEl && textEl) {
            const strength = Math.round(currentTf.micro_trend_strength || 0);
            textEl.textContent = strength;

            // Animate circle progress
            const dashArray = `${strength}, 100`;
            progressEl.setAttribute('stroke-dasharray', dashArray);
            progressEl.style.stroke = this.getStrengthColor(strength);
        }
    }

    displayAlignmentCard(alignment) {
        if (!alignment) return;

        const statusEl = document.getElementById('alignmentStatus');
        const barEl = document.getElementById('alignmentBar');
        const scoreEl = document.getElementById('alignmentScore');

        if (statusEl) {
            const status = alignment.status || 'Mixed-Signals';
            statusEl.textContent = status.replace(/-/g, ' ');
            statusEl.className = `alignment-badge ${status.toLowerCase().replace(/\s+/g, '-')}`;
        }

        if (barEl) {
            const score = (alignment.score || 0) * 100;
            barEl.style.width = `${score}%`;
            barEl.style.background = this.getGradientForStrength(score);
        }

        if (scoreEl) {
            const score = (alignment.score || 0) * 100;
            scoreEl.textContent = `${Math.round(score)}%`;
        }
    }

    displayVolumeIndicator(data) {
        const currentTf = data.timeframes?.[data.current_timeframe];
        if (!currentTf || !currentTf.volume_bars || currentTf.volume_bars.length === 0) return;

        const barsContainer = document.getElementById('volumeMiniBars');
        const avgEl = document.getElementById('volAvg');
        const spikeEl = document.getElementById('volSpike');
        const reactionEl = document.getElementById('volReaction');

        // Get last 20 volume bars from backend (30 available)
        const volumes = currentTf.volume_bars.slice(-20);
        const avgVolume = volumes.reduce((a, b) => a + b, 0) / volumes.length;
        const maxVolume = Math.max(...volumes);
        const latestVolume = volumes[volumes.length - 1];

        if (barsContainer) {
            barsContainer.innerHTML = volumes.map(vol => {
                const height = (vol / maxVolume) * 100;
                const isHigh = vol > avgVolume * 1.5;
                const isAboveAvg = vol > avgVolume && !isHigh;
                const className = isHigh ? 'high' : (isAboveAvg ? 'above-avg' : '');

                return `<div class="volume-bar ${className}" style="height: ${height}%"></div>`;
            }).join('');
        }

        if (avgEl) {
            avgEl.textContent = this.formatVolume(avgVolume);
        }

        if (spikeEl) {
            // Check if current volume is a spike
            const isSpike = latestVolume > avgVolume * 1.5;
            spikeEl.textContent = isSpike ? 'Yes' : 'No';
            spikeEl.style.color = isSpike ? '#22c55e' : '#6b7280';
        }

        if (reactionEl) {
            // Volume reaction (increasing/decreasing trend)
            const direction = currentTf.volume_direction || 'neutral';
            reactionEl.textContent = direction.charAt(0).toUpperCase() + direction.slice(1);
            reactionEl.style.color = direction === 'increasing' ? '#22c55e' :
                                     direction === 'decreasing' ? '#ef4444' : '#6b7280';
        }
    }

    displayVolatilityIndicator(data) {
        const currentTf = data.timeframes?.[data.current_timeframe];
        if (!currentTf || !currentTf.volatility_values || currentTf.volatility_values.length === 0) return;

        const barsContainer = document.getElementById('volatilityMiniBars');
        const atrEl = document.getElementById('volAtr');
        const regimeEl = document.getElementById('volRegime');
        const rangeEl = document.getElementById('volRange');

        // Get last 20 ATR/volatility values from backend (match volume bars)
        const atrValues = currentTf.volatility_values.slice(-20);
        const maxATR = Math.max(...atrValues);
        const latestATR = atrValues[atrValues.length - 1];
        const avgATR = atrValues.reduce((a, b) => a + b, 0) / atrValues.length;

        if (barsContainer) {
            barsContainer.innerHTML = atrValues.map(atr => {
                const height = (atr / maxATR) * 100;
                const isHigh = atr > avgATR * 1.3;
                const isAboveAvg = atr > avgATR && !isHigh;
                const className = isHigh ? 'high' : (isAboveAvg ? 'above-avg' : '');

                return `<div class="volatility-bar ${className}" style="height: ${height}%"></div>`;
            }).join('');
        }

        if (atrEl) {
            const currentATR = currentTf.atr_current || latestATR || 0;
            atrEl.textContent = currentATR.toFixed(4);
        }

        if (regimeEl) {
            const regime = currentTf.volatility_regime || 'NORMAL_VOL';
            const regimeText = regime.replace('_VOL', '').charAt(0) +
                             regime.replace('_VOL', '').slice(1).toLowerCase();
            regimeEl.textContent = regimeText;
            regimeEl.style.color = regime === 'HIGH_VOL' ? '#ef4444' :
                                   regime === 'LOW_VOL' ? '#22c55e' : '#6b7280';
        }

        if (rangeEl) {
            // Calculate volatility range (max - min over period)
            const minATR = Math.min(...atrValues);
            const range = ((maxATR - minATR) / avgATR * 100).toFixed(1);
            rangeEl.textContent = `${range}%`;
            rangeEl.style.color = range > 30 ? '#ef4444' : '#6b7280';
        }
    }

    formatVolume(volume) {
        if (volume >= 1000000) return `${(volume / 1000000).toFixed(1)}M`;
        if (volume >= 1000) return `${(volume / 1000).toFixed(1)}K`;
        return volume.toFixed(0);
    }

    getStrengthColor(value) {
        if (value >= 70) return '#22c55e'; // Green
        if (value >= 50) return '#eab308'; // Yellow
        if (value >= 35) return '#3b82f6'; // Blue
        return '#ef4444'; // Red
    }

    getDirectionClass(direction) {
        // Returns a CSS class name based on direction for styling current-tf-row
        // Check in order: strongly -> slightly -> regular (to avoid partial matches)
        const dir = direction.toLowerCase();
        if (dir.includes('strongly bullish')) return 'dir-strongly-bullish';
        if (dir.includes('strongly bearish')) return 'dir-strongly-bearish';
        if (dir.includes('slightly bullish')) return 'dir-slightly-bullish';
        if (dir.includes('slightly bearish')) return 'dir-slightly-bearish';
        if (dir.includes('bullish')) return 'dir-bullish';
        if (dir.includes('bearish')) return 'dir-bearish';
        return 'dir-neutral';
    }

    getGradientForStrength(value) {
        if (value >= 70) return 'linear-gradient(90deg, #22c55e, #16a34a)';
        if (value >= 50) return 'linear-gradient(90deg, #eab308, #ca8a04)';
        if (value >= 35) return 'linear-gradient(90deg, #3b82f6, #2563eb)';
        return 'linear-gradient(90deg, #ef4444, #dc2626)';
    }

    displayMomentumAlert(data) {
        const currentTf = data.timeframes?.[data.current_timeframe];
        if (!currentTf) return;

        const momentumEl = document.getElementById('momentumSpike');
        if (!momentumEl) return;

        const momentumDetected = currentTf.momentum_spike_detected;
        const momentumDirection = currentTf.momentum_spike_direction || 'Unknown';
        const microDirection = currentTf.micro_trend_direction || 'Unknown';
        const strength = Math.round(currentTf.momentum_spike_strength || 0);

        // Smart alert: only show if momentum detected AND diverges from micro
        const isDivergent = momentumDirection !== microDirection &&
                           momentumDirection !== 'Neutral' &&
                           microDirection !== 'Neutral';
        const showAlert = momentumDetected && isDivergent;

        if (showAlert) {
            momentumEl.style.display = 'flex';
            momentumEl.className = `bento-card momentum-card ${momentumDirection.toLowerCase()}`;
            momentumEl.innerHTML = `
                <span class="momentum-icon">${momentumDirection === 'Bullish' ? '🚀' : momentumDirection === 'Bearish' ? '💥' : '⚡'}</span>
                <div class="momentum-content">
                    <strong class="momentum-title">${momentumDirection} Momentum Divergence</strong>
                    <small class="momentum-details">Strength: ${strength}/100 • Micro: ${microDirection}</small>
                </div>
            `;
        } else {
            momentumEl.style.display = 'none';
        }
    }

    displayTimeframesCompact(timeframes, currentTimeframe) {
        if (!timeframes) return;

        // Try both IDs for compatibility
        const compactEl = document.getElementById('timeframesCompact') || document.getElementById('timeframesTable');
        if (!compactEl) return;

        // Define the specific timeframes to display in order
        const targetTimeframes = ['1w', '1d', '4h', '1h', '30m', '15m', '5m'];
        
        // Filter and order timeframes to show only the target ones
        const tfEntries = targetTimeframes
            .map(tf => {
                if (timeframes[tf]) {
                    return [tf, timeframes[tf]];
                }
                return null;
            })
            .filter(entry => entry !== null);

        if (tfEntries.length === 0) {
            compactEl.innerHTML = '<p class="empty-state" style="font-size: 0.7rem; color: #9ca3af;">No timeframe data</p>';
            return;
        }

        compactEl.innerHTML = tfEntries
            .map(([tf, tfData]) => {
                const isCurrent = tf === currentTimeframe;
                const direction = tfData.trend_direction || 'Unknown';
                const strength = Math.round(tfData.trend_strength || 0);

                return `
                    <div class="tf-badge ${isCurrent ? 'current' : ''}">
                        <span class="tf-name">${tf}</span>
                        <span class="tf-trend ${direction.toLowerCase()}">${direction.slice(0, 4)}</span>
                        <span class="tf-strength">${strength}</span>
                    </div>
                `;
            })
            .join('');
    }

    displayCurrentTF(data) {
        const currentTf = data.timeframes?.[data.current_timeframe];
        if (!currentTf) return;

        // MACRO (Overall/Big Picture)
        const macroTrendEl = document.getElementById('macroTrend');
        if (macroTrendEl) {
            macroTrendEl.textContent = currentTf.macro_trend_direction || 'Unknown';
            macroTrendEl.className = `metric-value ${(currentTf.macro_trend_direction || '').toLowerCase()}`;
        }

        const macroStrengthEl = document.getElementById('macroStrength');
        if (macroStrengthEl) {
            macroStrengthEl.textContent = `${Math.round(currentTf.macro_trend_strength || 0)}/100`;
        }

        // MICRO (Session/Current)
        const microTrendEl = document.getElementById('microTrend');
        if (microTrendEl) {
            microTrendEl.textContent = currentTf.micro_trend_direction || 'Unknown';
            microTrendEl.className = `metric-value ${(currentTf.micro_trend_direction || '').toLowerCase()}`;
        }

        const microStrengthEl = document.getElementById('microStrength');
        if (microStrengthEl) {
            microStrengthEl.textContent = `${Math.round(currentTf.micro_trend_strength || 0)}/100`;
        }

        // MOMENTUM SPIKE (Recent explosive moves)
        // Only show when momentum diverges from micro bias (smart alert)
        const momentumEl = document.getElementById('momentumSpike');
        if (momentumEl) {
            const momentumDetected = currentTf.momentum_spike_detected;
            const momentumDirection = currentTf.momentum_spike_direction || 'Unknown';
            const microDirection = currentTf.micro_trend_direction || 'Unknown';
            const strength = Math.round(currentTf.momentum_spike_strength || 0);

            // Smart alert: only show if momentum detected AND diverges from micro
            const isDivergent = momentumDirection !== microDirection &&
                               momentumDirection !== 'Neutral' &&
                               microDirection !== 'Neutral';
            const showAlert = momentumDetected && isDivergent;

            if (showAlert) {
                momentumEl.style.display = 'flex';
                momentumEl.className = `momentum-spike ${momentumDirection.toLowerCase()}`;
                momentumEl.innerHTML = `
                    <span class="momentum-icon">${momentumDirection === 'Bullish' ? '🚀' : momentumDirection === 'Bearish' ? '💥' : '⚡'}</span>
                    <span class="momentum-text">
                        <strong>${momentumDirection} Momentum Divergence</strong>
                        <small>Strength: ${strength}/100 • Micro: ${microDirection}</small>
                    </span>
                `;
            } else {
                momentumEl.style.display = 'none';
            }
        }

        // Counts
        const swingsEl = document.getElementById('currentSwings');
        const levelsEl = document.getElementById('currentLevels');
        const eventsEl = document.getElementById('currentEvents');

        if (swingsEl) swingsEl.textContent = currentTf.swings_count || 0;
        if (levelsEl) levelsEl.textContent = currentTf.levels_count || 0;
        if (eventsEl) eventsEl.textContent = currentTf.events_count || 0;
    }

    displayLTFConfirmation(ltfConfirmation) {
        if (!ltfConfirmation) return;

        const statusEl = document.getElementById('ltfStatus');
        const messageEl = document.getElementById('ltfMessage');

        if (statusEl) {
            const confirmed = ltfConfirmation.confirmed;
            const iconEl = statusEl.querySelector('.status-icon');
            const textEl = statusEl.querySelector('.status-text');

            if (iconEl) {
                iconEl.textContent = confirmed ? '✅' : '⚠️';
            }

            if (textEl) {
                textEl.textContent = confirmed ? 'Confirmed' : 'Conflicting';
                textEl.className = `status-text ${confirmed ? 'confirmed' : 'conflicting'}`;
            }
        }

        if (messageEl) {
            messageEl.textContent = ltfConfirmation.message || 'No LTF data available';
        }
    }

    displayTimeframeAlignment(alignment) {
        if (!alignment) return;

        const statusEl = document.getElementById('alignmentStatus');
        const scoreEl = document.getElementById('alignmentScore');
        const fillEl = document.getElementById('alignmentFill');
        const weightsEl = document.getElementById('directionWeights');

        if (statusEl) {
            statusEl.textContent = alignment.status || 'Unknown';
            statusEl.className = `alignment-label ${(alignment.status || '').toLowerCase().replace(/\s+/g, '-')}`;
        }

        if (scoreEl && fillEl) {
            const score = (alignment.score || 0) * 100;
            scoreEl.textContent = `${score.toFixed(1)}%`;
            fillEl.style.width = `${score}%`;

            // Color based on status
            if (score >= 70) {
                fillEl.style.background = 'var(--success)';
            } else if (score >= 50) {
                fillEl.style.background = 'var(--warning)';
            } else if (score >= 35) {
                fillEl.style.background = 'var(--info)';
            } else {
                fillEl.style.background = 'var(--error)';
            }
        }

        // Direction weights breakdown
        if (weightsEl && alignment.direction_weights) {
            weightsEl.innerHTML = Object.entries(alignment.direction_weights)
                .map(([direction, weight]) => {
                    const percentage = (weight * 100).toFixed(1);
                    return `
                        <div class="weight-item">
                            <span class="weight-direction ${direction.toLowerCase()}">${direction}</span>
                            <div class="weight-bar">
                                <div class="weight-fill" style="width: ${percentage}%; background: var(--${direction.toLowerCase()}-color, var(--text-secondary))"></div>
                            </div>
                            <span class="weight-value">${percentage}%</span>
                        </div>
                    `;
                })
                .join('');
        }
    }

    displayAllTimeframes(timeframes) {
        if (!timeframes) return;

        const tableEl = document.getElementById('timeframesTable');
        if (!tableEl) return;

        // Define the specific timeframes to display in order
        const targetTimeframes = ['1w', '1d', '4h', '1h', '30m', '15m', '5m'];
        
        // Filter and order timeframes to show only the target ones
        const tfEntries = targetTimeframes
            .map(tf => {
                if (timeframes[tf]) {
                    return [tf, timeframes[tf]];
                }
                return null;
            })
            .filter(entry => entry !== null);

        if (tfEntries.length === 0) {
            tableEl.innerHTML = '<p class="empty-state">No timeframe data available</p>';
            return;
        }

        // Enhanced table with circular confidence indicators
        const rows = tfEntries.map(([tf, data]) => {
            const strength = Math.round(data.trend_strength || 0);
            const direction = data.trend_direction || 'Neutral';
            const isCurrent = tf === this.currentTimeframe;
            const strokeColor = this.getStrengthColor(strength);
            const directionClass = this.getDirectionClass(direction);

            return `
                <div class="tf-row ${isCurrent ? 'current-tf-row' : ''} ${directionClass}">
                    <div class="tf-name-col">
                        <span class="tf-label">${tf}</span>
                        ${isCurrent ? '<span class="current-badge">Current</span>' : ''}
                    </div>
                    <div class="tf-direction-col">
                        <span class="direction-badge ${direction.toLowerCase()}">${direction}</span>
                    </div>
                    <div class="tf-strength-col">
                        <svg class="mini-confidence-circle" viewBox="0 0 36 36">
                            <path class="circle-bg" d="M18 2a16 16 0 1 0 0 32 16 16 0 0 0 0-32"/>
                            <path class="circle-progress" d="M18 2a16 16 0 1 0 0 32 16 16 0 0 0 0-32"
                                stroke-dasharray="${strength}, 100"
                                style="stroke: ${strokeColor}"/>
                            <text class="circle-text-mini" x="18" y="22">${strength}</text>
                        </svg>
                    </div>
                </div>
            `;
        }).join('');

        tableEl.innerHTML = `<div class="tf-grid">${rows}</div>`;
    }

    showError(message) {
        const resultsEl = document.querySelector('.analysis-results');
        if (resultsEl) {
            resultsEl.innerHTML = `
                <div class="error-message">
                    <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <circle cx="12" cy="12" r="10"/>
                        <line x1="12" y1="8" x2="12" y2="12"/>
                        <line x1="12" y1="16" x2="12.01" y2="16"/>
                    </svg>
                    <h3>Unable to Load Analysis</h3>
                    <p>${message}</p>
                    <button class="btn-primary" onclick="marketAnalysis.loadAnalysis()">Retry</button>
                </div>
            `;
            resultsEl.style.display = 'block';
        }
    }

    startAutoRefresh(intervalMs) {
        if (this.autoRefreshInterval) {
            clearInterval(this.autoRefreshInterval);
        }

        this.autoRefreshInterval = setInterval(() => {
            // Only refresh if panel is visible
            const panel = document.getElementById('marketAnalysisPanel');
            if (panel && panel.style.display !== 'none') {
                console.log('Auto-refreshing market analysis...');
                // Mark as not loaded to force refresh
                if (this.currentView === 'general') {
                    this.generalAnalysisLoaded = false;
                    this.loadAnalysis();
                } else {
                    this.conceptAnalysisLoaded = false;
                    this.loadConceptAnalysis();
                }
            }
        }, intervalMs);
    }

    stopAutoRefresh() {
        if (this.autoRefreshInterval) {
            clearInterval(this.autoRefreshInterval);
            this.autoRefreshInterval = null;
        }
    }

    destroy() {
        this.stopAutoRefresh();
    }
}

// Global instance
let marketAnalysis = null;

// Initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        marketAnalysis = new MarketAnalysisManager();
    });
} else {
    marketAnalysis = new MarketAnalysisManager();
}

// Export for external use
window.MarketAnalysisManager = MarketAnalysisManager;
window.marketAnalysis = marketAnalysis;
