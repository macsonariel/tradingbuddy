/**
 * Structure Animation Orchestrator
 * Single play button that renders structure elements in sequence:
 * Phases → HTF Swings → LTF Swings → Events → Key Levels
 * 
 * The goal is to take the trader on a step-by-step analysis of the chart,
 * starting with market phases showed with explanatory popups.
 */

const StructureOrchestrator = {
    // Animation timing - longer delays for visual effect
    animationSpeed: 1200, // ms between stages (increased from 600)
    isPlaying: false,
    isRendered: false,

    // Current state machine state (now 5 steps)
    currentState: 'idle', // 'idle', 'phases', 'htf-swings', 'ltf-swings', 'events', 'keylevels', 'complete'
    currentStep: 0,
    totalSteps: 5,

    // Render context - set by chart when data is loaded
    _context: null,

    // Popup element reference
    _popup: null,

    /**
     * Store render context for orchestrated rendering
     */
    setContext(pipelineData, chartData, structureLayer, xScale, yScale, options) {
        const isNewData = !this._context || this._context.pipelineData !== pipelineData;
        this._context = { pipelineData, chartData, structureLayer, xScale, yScale, options };

        // Only reset isRendered when we get new data (not just scale updates)
        if (isNewData) {
            this.isRendered = false;
            this.currentState = 'idle';
            this.currentStep = 0;
            console.log('[Orchestrator] Context set with new data, ready for playback');
        }
    },

    /**
     * Update scales and redraw when pan/zoom occurs
     * Since the chart uses direct scale redraw (not SVG transforms),
     * we must update all element positions when scales change.
     */
    updateScales(xScale, yScale) {
        if (!this._context) return;
        this._context.xScale = xScale;
        this._context.yScale = yScale;

        // If rendered, redraw all current elements with new scales
        if (this.isRendered && this.currentStep > 0) {
            this._redrawCurrentElements();
        }
    },

    /**
     * Redraw all currently rendered elements with updated scales
     * This is called during pan/zoom to keep drawings aligned with candles
     * Uses UPDATE functions to reposition elements WITHOUT recreating them
     */
    _redrawCurrentElements() {
        const structureGroup = this._getStructureGroup();
        if (!structureGroup) return;

        const { pipelineData, chartData, xScale, yScale, options } = this._context;

        // Update phases if we're at step 1 or beyond - use UPDATE function
        if (this.currentStep >= 1) {
            const phases = this._getLastNPhases(2);
            if (phases.length > 0 && typeof updatePhaseRectanglesClient === 'function') {
                updatePhaseRectanglesClient(structureGroup, phases, xScale, yScale, chartData);
            }
        }

        // Update HTF swings if we're at step 2 or beyond
        if (this.currentStep >= 2) {
            const htfTimeframe = typeof getHTFForTimeframeClient === 'function'
                ? getHTFForTimeframeClient(options.selectedTimeframe)
                : null;
            const htfSwings = htfTimeframe ? (pipelineData.swings?.[htfTimeframe] || []) : [];

            if (htfSwings.length > 0 && typeof updateHTFZigZagClient === 'function') {
                updateHTFZigZagClient(structureGroup, htfSwings, xScale, yScale, htfTimeframe, chartData);
            }
        }

        // Update LTF swings if we're at step 3 or beyond
        if (this.currentStep >= 3) {
            const allSwings = pipelineData.swings?.[options.selectedTimeframe] || [];
            let lastHTFTime = 0;
            if (this._lastHTFSwingIndex !== undefined && this._lastHTFSwingIndex >= 0 && chartData && chartData.x) {
                lastHTFTime = this._normalizeTimestamp(chartData.x[this._lastHTFSwingIndex]);
            }
            const filteredSwings = allSwings.filter(swing => {
                const swingTime = this._normalizeTimestamp(swing.timestamp);
                return swingTime >= lastHTFTime;
            });

            if (filteredSwings.length > 0 && typeof updateSwingZigZagClient === 'function') {
                updateSwingZigZagClient(structureGroup, filteredSwings, xScale, yScale);
            }
        }

        // Update events if we're at step 4 or beyond
        if (this.currentStep >= 4) {
            const events = pipelineData.events?.filter(e => e.timeframe === options.selectedTimeframe) || [];
            if (events.length > 0 && typeof updateStructureEventLabelsClient === 'function') {
                updateStructureEventLabelsClient(structureGroup, events, xScale, yScale);
            }
        }

        // Update key levels if we're at step 5
        if (this.currentStep >= 5) {
            const keyLevels = pipelineData.key_levels_by_timeframe?.[options.selectedTimeframe] || [];
            if (keyLevels.length > 0 && typeof updateKeyLevelsClient === 'function') {
                updateKeyLevelsClient(structureGroup, keyLevels, xScale, yScale);
            }
        }
    },

    /**
     * Render LTF swings immediately without animation (for pan/zoom redraw)
     */
    _renderLTFSwingsImmediate(structureGroup) {
        const { pipelineData, chartData, xScale, yScale, options } = this._context;

        let lastHTFTime = 0;
        if (this._lastHTFSwingIndex !== undefined && this._lastHTFSwingIndex >= 0 && chartData && chartData.x) {
            lastHTFTime = this._normalizeTimestamp(chartData.x[this._lastHTFSwingIndex]);
        }

        const allSwings = pipelineData.swings?.[options.selectedTimeframe] || [];
        const filteredSwings = allSwings.filter(swing => {
            const swingTime = this._normalizeTimestamp(swing.timestamp);
            return swingTime >= lastHTFTime;
        });

        if (filteredSwings.length > 0 && typeof renderSwingZigZagClient === 'function') {
            renderSwingZigZagClient(structureGroup, filteredSwings, xScale, yScale);
        }
    },

    /**
     * Check if context is available
     */
    hasContext() {
        return this._context !== null && this._context.pipelineData !== null;
    },

    /**
     * Clear all rendered structure elements
     */
    clearAll() {
        if (typeof d3 === 'undefined') return;

        // Clear structure group contents from persistent layer
        d3.selectAll('.persistent-structure-layer .client-structure-group').remove();

        // Hide popup
        this._hidePopup();

        this.isRendered = false;
        this.currentState = 'idle';
        this.currentStep = 0;
    },

    /**
     * Get or create the structure group
     * Uses the structureLayer from context passed via setContext()
     */
    _getStructureGroup() {
        console.log('[Orchestrator] _getStructureGroup() called');

        // IMPORTANT: Use the structureLayer from context - this is the layer created by market-chart.js
        if (this._context && this._context.structureLayer) {
            const persistentLayer = this._context.structureLayer;
            console.log('[Orchestrator] Using structureLayer from context');

            let structureGroup = persistentLayer.select('.client-structure-group');
            if (structureGroup.empty()) {
                structureGroup = persistentLayer.append('g').attr('class', 'client-structure-group');
                console.log('[Orchestrator] Created client-structure-group');
            }
            console.log('[Orchestrator] Returning structureGroup from context');
            return structureGroup;
        }

        // Fallback: Try to find persistent layer in DOM (less reliable)
        console.log('[Orchestrator] WARNING: No structureLayer in context, falling back to DOM search');
        let persistentLayer = d3.select('.persistent-structure-layer');

        // If not found, try within the main chart group
        if (persistentLayer.empty()) {
            // Try multiple parent selectors
            const possibleParents = [
                d3.select('#chart-container svg g'),
                d3.select('#candlestickChart g'),
                d3.select('.chart-canvas svg g'),
                d3.select('svg g')
            ];

            for (const chartG of possibleParents) {
                if (!chartG.empty()) {
                    persistentLayer = chartG.select('.persistent-structure-layer');
                    if (!persistentLayer.empty()) {
                        console.log('[Orchestrator] Found persistent layer via fallback search');
                        break;
                    }

                    // Still not found? Create it
                    persistentLayer = chartG.insert('g', ':first-child')
                        .attr('class', 'persistent-structure-layer')
                        .attr('clip-path', 'url(#chart-clip)');
                    console.log('[Orchestrator] Created persistent-structure-layer via fallback');
                    break;
                }
            }
        }

        if (persistentLayer.empty()) {
            console.warn('[Orchestrator] No persistent-structure-layer found in DOM');
            return null;
        }

        let structureGroup = persistentLayer.select('.client-structure-group');
        if (structureGroup.empty()) {
            structureGroup = persistentLayer.append('g').attr('class', 'client-structure-group');
            console.log('[Orchestrator] Created client-structure-group');
        }
        console.log('[Orchestrator] Returning structureGroup:', !structureGroup.empty());
        return structureGroup;
    },

    /**
     * Get the last N phases from the data
     * Uses both pipeline phases and narrator analysis data for richer context
     */
    _getLastNPhases(n = 2) {
        if (!this._context) return [];

        const { pipelineData, options } = this._context;
        const timeframe = options.selectedTimeframe;

        // Get phases from pipeline data
        let phases = pipelineData.phases_by_timeframe?.[timeframe] || [];

        // Sort by start timestamp (most recent last)
        phases = [...phases].sort((a, b) => {
            const aTime = this._normalizeTimestamp(a.start_timestamp);
            const bTime = this._normalizeTimestamp(b.start_timestamp);
            return aTime - bTime;
        });

        // Return last N phases
        return phases.slice(-n);
    },

    /**
     * Normalize timestamp to milliseconds
     */
    _normalizeTimestamp(ts) {
        if (ts instanceof Date) return ts.getTime();
        if (typeof ts === 'number') return ts > 1e12 ? ts : ts * 1000;
        const parsed = Date.parse(ts);
        if (!isNaN(parsed)) return parsed;
        return NaN;
    },

    /**
     * Get rich phase explanation from narrator data
     */
    _getPhaseExplanation(phase) {
        const narratorData = window.lastMarketAnalysisData;
        const phaseName = (phase.label || phase.phase || 'unknown').toLowerCase();

        // Default explanations
        const phaseExplanations = {
            'mark-up': {
                title: '📈 MARK-UP PHASE',
                description: 'Smart money is actively accumulating. Price makes higher highs (HH) and higher lows (HL).',
                action: 'Look for LONG entries on pullbacks to support or the 20/50 EMA.',
                color: '#22c55e'
            },
            'uptrend': {
                title: '📈 UPTREND PHASE',
                description: 'Price is trending upward with higher highs and higher lows being respected.',
                action: 'Favor long positions. Buy dips to support levels.',
                color: '#22c55e'
            },
            'mark-down': {
                title: '📉 MARK-DOWN PHASE',
                description: 'Smart money is distributing. Price makes lower lows (LL) and lower highs (LH).',
                action: 'Look for SHORT entries on rallies to resistance.',
                color: '#ef4444'
            },
            'downtrend': {
                title: '📉 DOWNTREND PHASE',
                description: 'Price is trending downward with lower lows and lower highs being respected.',
                action: 'Favor short positions. Sell rallies to resistance levels.',
                color: '#ef4444'
            },
            'range': {
                title: '📊 RANGING PHASE',
                description: 'Price is consolidating between support and resistance. No clear trend.',
                action: 'Trade range: BUY at support, SELL at resistance. Or wait for breakout.',
                color: '#f59e0b'
            },
            'ranging': {
                title: '📊 RANGING PHASE',
                description: 'Price is moving sideways within a defined range. Watch for breakout.',
                action: 'Range trade or wait for clear breakout with volume confirmation.',
                color: '#f59e0b'
            },
            'neutral': {
                title: '⚪ NEUTRAL / DECISION ZONE',
                description: 'Market is at an inflection point. Direction is not yet confirmed.',
                action: 'Wait for confirmation before taking a position. Reduce size.',
                color: '#6b7280'
            },
            'transition': {
                title: '🔄 TRANSITION PHASE',
                description: 'Market structure is shifting. Previous trend may be ending.',
                action: 'Be cautious. Watch for new structure to develop.',
                color: '#8b5cf6'
            }
        };

        // Normalize phase name
        let normalizedPhase = phaseName.replace(/^phase\./, '');
        if (normalizedPhase.includes('mark') && normalizedPhase.includes('up')) normalizedPhase = 'mark-up';
        if (normalizedPhase.includes('mark') && normalizedPhase.includes('down')) normalizedPhase = 'mark-down';

        const explanation = phaseExplanations[normalizedPhase] || phaseExplanations['neutral'];

        // Enrich with narrator data if available
        if (narratorData && narratorData.phase) {
            const confidence = Math.round((narratorData.phase.confidence || phase.confidence || 0) * 100);
            explanation.confidence = confidence;

            if (narratorData.action) {
                explanation.action = narratorData.action.summary || explanation.action;
            }
        }

        return explanation;
    },

    /**
     * Create or get the popup element
     */
    _getOrCreatePopup() {
        if (this._popup && document.body.contains(this._popup)) {
            return this._popup;
        }

        // Create popup container
        const popup = document.createElement('div');
        popup.id = 'orchestrator-popup';
        popup.className = 'orchestrator-popup';
        popup.innerHTML = `
            <div class="orchestrator-popup-header">
                <span class="popup-step-indicator">Step 1 of ${this.totalSteps}</span>
                <button class="popup-close-btn" title="Close">×</button>
            </div>
            <div class="orchestrator-popup-content">
                <h3 class="popup-title"></h3>
                <p class="popup-description"></p>
                <div class="popup-action">
                    <span class="action-icon">🎯</span>
                    <span class="action-text"></span>
                </div>
                <div class="popup-confidence">
                    <span class="confidence-label">Confidence:</span>
                    <span class="confidence-value"></span>
                </div>
            </div>
            <div class="orchestrator-popup-footer">
                <button class="popup-btn popup-prev-btn" disabled>← Previous</button>
                <button class="popup-btn popup-next-btn">Next →</button>
            </div>
        `;

        // Add styles inline if not already in CSS
        popup.style.cssText = `
            position: absolute;
            bottom: 20px;
            right: 20px;
            width: 340px;
            background: rgba(15, 23, 42, 0.95);
            border: 1px solid rgba(99, 102, 241, 0.3);
            border-radius: 12px;
            box-shadow: 0 20px 40px rgba(0, 0, 0, 0.4);
            z-index: 1000;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            display: none;
            opacity: 0;
            transform: translateY(20px);
            transition: opacity 0.3s ease, transform 0.3s ease;
        `;

        // Add to chart container
        const chartCanvas = document.getElementById('chartCanvas');
        if (chartCanvas) {
            chartCanvas.appendChild(popup);
        } else {
            document.body.appendChild(popup);
        }

        this._popup = popup;

        // Add event listeners
        const closeBtn = popup.querySelector('.popup-close-btn');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => this._hidePopup());
        }

        const nextBtn = popup.querySelector('.popup-next-btn');
        if (nextBtn) {
            nextBtn.addEventListener('click', () => this._onNextStep());
        }

        const prevBtn = popup.querySelector('.popup-prev-btn');
        if (prevBtn) {
            prevBtn.addEventListener('click', () => this._onPrevStep());
        }

        return popup;
    },

    /**
     * Show popup with content
     */
    _showPopup(title, description, action, color, stepNumber, confidence = null) {
        const popup = this._getOrCreatePopup();

        // Update content
        popup.querySelector('.popup-step-indicator').textContent = `Step ${stepNumber} of ${this.totalSteps}`;
        popup.querySelector('.popup-title').textContent = title;
        popup.querySelector('.popup-title').style.color = color;
        popup.querySelector('.popup-description').textContent = description;
        popup.querySelector('.action-text').textContent = action;

        const confidenceValue = popup.querySelector('.confidence-value');
        if (confidence !== null) {
            confidenceValue.textContent = `${confidence}%`;
            confidenceValue.style.color = confidence >= 70 ? '#22c55e' :
                confidence >= 40 ? '#f59e0b' : '#ef4444';
            popup.querySelector('.popup-confidence').style.display = 'flex';
        } else {
            popup.querySelector('.popup-confidence').style.display = 'none';
        }

        // Update button states
        const prevBtn = popup.querySelector('.popup-prev-btn');
        const nextBtn = popup.querySelector('.popup-next-btn');
        prevBtn.disabled = stepNumber <= 1;
        nextBtn.textContent = stepNumber >= this.totalSteps ? 'Complete ✓' : 'Next →';

        // Show with animation
        popup.style.display = 'block';
        setTimeout(() => {
            popup.style.opacity = '1';
            popup.style.transform = 'translateY(0)';
        }, 10);
    },

    /**
     * Hide the popup
     */
    _hidePopup() {
        if (this._popup) {
            this._popup.style.opacity = '0';
            this._popup.style.transform = 'translateY(20px)';
            setTimeout(() => {
                if (this._popup) this._popup.style.display = 'none';
            }, 300);
        }
    },

    /**
     * Handle next step button click
     */
    _onNextStep() {
        this.currentStep++;

        switch (this.currentStep) {
            case 2:
                this._continueToHTFSwings();
                break;
            case 3:
                this._continueToLTFSwings();
                break;
            case 4:
                this._continueToEvents();
                break;
            case 5:
                this._continueToKeyLevels();
                break;
            default:
                // Complete
                this._hidePopup();
                this.currentState = 'complete';
                break;
        }
    },

    /**
     * Handle previous step button click
     */
    _onPrevStep() {
        // Go back to previous state
        console.log('[Orchestrator] Previous step requested');
    },

    /**
     * Render only the last 2 phases with animation
     */
    _renderPhases() {
        console.log('[Orchestrator] _renderPhases() called');
        if (!this._context) {
            console.log('[Orchestrator] No context in _renderPhases');
            return;
        }

        const { pipelineData, chartData, xScale, yScale, options } = this._context;

        // Get only the last 2 phases
        const phases = this._getLastNPhases(2);

        console.log('[Orchestrator] Phases to render (last 2):', phases.length);
        if (phases.length === 0) {
            console.log('[Orchestrator] No phases to render');
            return;
        }

        const structureGroup = this._getStructureGroup();
        console.log('[Orchestrator] Structure group:', structureGroup);
        if (!structureGroup) {
            console.log('[Orchestrator] Failed to get structure group');
            return;
        }

        if (typeof renderPhasesClient === 'function') {
            console.log('[Orchestrator] Calling renderPhasesClient with last 2 phases');
            console.log('[Orchestrator] Phase data:', JSON.stringify(phases.map(p => ({ label: p.label, start: p.start_timestamp, end: p.end_timestamp }))));
            console.log('[Orchestrator] xScale domain:', this._context.xScale.domain());
            console.log('[Orchestrator] yScale domain:', this._context.yScale.domain());
            renderPhasesClient(structureGroup, phases, options.selectedTimeframe, xScale, yScale, chartData);

            // Verify elements were created
            const createdElements = structureGroup.selectAll('.client-phase-rect');
            console.log('[Orchestrator] Phase rects created:', createdElements.size());
        } else {
            console.log('[Orchestrator] renderPhasesClient not available');
        }

        // Show popup for the most recent (last) phase
        const currentPhase = phases[phases.length - 1];
        if (currentPhase) {
            const explanation = this._getPhaseExplanation(currentPhase);
            this._showPopup(
                explanation.title,
                explanation.description,
                explanation.action,
                explanation.color,
                1, // Step 1
                explanation.confidence
            );
        }

        this.currentState = 'phases';
        this.currentStep = 1;
        console.log('[Orchestrator] Rendered last 2 phases:', phases.length);
    },

    /**
     * Continue to HTF (external) swings after phases
     */
    async _continueToHTFSwings() {
        this._hidePopup();
        await this._delay(300);
        this._renderHTFSwings();
        this._forceRepaint();

        // Show HTF swings popup
        this._showPopup(
            '🟣 HIGHER TIMEFRAME STRUCTURE',
            'These purple lines show the external swing structure from the higher timeframe. They represent major market turning points that control the overall trend direction.',
            'HTF swings define the "big picture". Trade in the direction of HTF structure for higher probability.',
            '#a855f7',
            2
        );

        this.currentState = 'htf-swings';
    },

    /**
     * Render HTF (external) swings with extension to current price
     */
    _renderHTFSwings() {
        if (!this._context) return;
        const { pipelineData, chartData, xScale, yScale, options } = this._context;

        const structureGroup = this._getStructureGroup();
        if (!structureGroup) return;

        // Get HTF timeframe
        const htfTimeframe = typeof getHTFForTimeframeClient === 'function'
            ? getHTFForTimeframeClient(options.selectedTimeframe)
            : null;

        const htfSwings = htfTimeframe ? (pipelineData.swings?.[htfTimeframe] || []) : [];

        if (htfSwings.length > 0) {
            structureGroup.selectAll('.client-htf-zigzag-group').remove();

            if (typeof renderHTFZigZagClient === 'function') {
                renderHTFZigZagClient(structureGroup, htfSwings, xScale, yScale, htfTimeframe, chartData);

                // Extend the last HTF swing to current price/time
                this._extendHTFToCurrent(structureGroup, htfSwings, xScale, yScale, chartData);

                // Animate the HTF lines drawing from start to end
                this._animateHTFLines(structureGroup);
            }
            console.log('[Orchestrator] Rendered HTF swings:', htfSwings.length);
        } else {
            console.log('[Orchestrator] No HTF swings available');
        }
    },

    /**
     * Extend the last HTF swing line to the current candle
     * Connects from where the last HTF line segment ENDS (the actual rendered position)
     */
    _extendHTFToCurrent(structureGroup, htfSwings, xScale, yScale, chartData) {
        if (!chartData || !chartData.x || chartData.x.length === 0) return;
        if (!htfSwings || htfSwings.length === 0) return;

        // Get the last HTF swing (most recent by time)
        const sortedSwings = [...htfSwings].sort((a, b) => {
            return this._normalizeTimestamp(a.timestamp) - this._normalizeTimestamp(b.timestamp);
        });
        const lastSwing = sortedSwings[sortedSwings.length - 1];
        if (!lastSwing) return;

        // Find the LTF candle index where this HTF swing occurred
        // Search for the candle that matches the swing's price (high or low)
        const isHigh = lastSwing.type === 'high' || lastSwing.type === 'HH' || lastSwing.type === 'LH';
        const htfTimestamp = this._normalizeTimestamp(lastSwing.timestamp);

        let lastSwingCandleIndex = -1;
        let closestMatch = Infinity;

        // Search for the candle that best matches the HTF swing
        for (let i = 0; i < chartData.x.length; i++) {
            const candleTime = this._normalizeTimestamp(chartData.x[i]);
            const candlePrice = isHigh ? chartData.high[i] : chartData.low[i];

            // Check if this candle is near the HTF timestamp and matches the price
            const timeDiff = Math.abs(candleTime - htfTimestamp);
            const priceDiff = Math.abs(candlePrice - lastSwing.price);

            // Within a reasonable time window and price match
            if (priceDiff < lastSwing.price * 0.001) { // 0.1% price tolerance
                if (timeDiff < closestMatch) {
                    closestMatch = timeDiff;
                    lastSwingCandleIndex = i;
                }
            }
        }

        // If no exact match, find by timestamp proximity
        if (lastSwingCandleIndex === -1) {
            for (let i = 0; i < chartData.x.length; i++) {
                const candleTime = this._normalizeTimestamp(chartData.x[i]);
                if (candleTime >= htfTimestamp) {
                    lastSwingCandleIndex = i;
                    break;
                }
            }
        }

        if (lastSwingCandleIndex === -1) lastSwingCandleIndex = chartData.x.length - 1;

        // Store for LTF swing filtering
        this._lastHTFSwingIndex = lastSwingCandleIndex;
        this._lastHTFSwing = lastSwing;

        console.log('[Orchestrator] Last HTF swing at candle index:', lastSwingCandleIndex,
            'Type:', lastSwing.type || lastSwing.structure,
            'Price:', lastSwing.price);

        // Get the current (latest) candle
        const currentCandleIndex = chartData.x.length - 1;
        const currentTime = this._normalizeTimestamp(chartData.x[currentCandleIndex]);
        const currentPrice = chartData.close[currentCandleIndex];

        // Calculate positions using the aligned candle index
        const lastSwingTime = this._normalizeTimestamp(chartData.x[lastSwingCandleIndex]);
        const lastSwingX = xScale(new Date(lastSwingTime));
        const lastSwingY = yScale(lastSwing.price);
        const currentX = xScale(new Date(currentTime));
        const currentY = yScale(currentPrice);

        if (isNaN(lastSwingX) || isNaN(lastSwingY) || isNaN(currentX) || isNaN(currentY)) return;

        // Get or create the HTF group
        let htfGroup = structureGroup.select('.client-htf-zigzag-group');
        if (htfGroup.empty()) {
            htfGroup = structureGroup.append('g').attr('class', 'client-htf-zigzag-group');
        }

        // Draw dashed extension line from last swing to current price
        htfGroup.append('line')
            .attr('class', 'client-htf-extension-line')
            .attr('x1', lastSwingX)
            .attr('y1', lastSwingY)
            .attr('x2', currentX)
            .attr('y2', currentY)
            .attr('stroke', '#a855f7')
            .attr('stroke-width', 2)
            .attr('stroke-dasharray', '8,4')
            .attr('opacity', 0.6);

        // Draw a small marker at current price
        htfGroup.append('circle')
            .attr('class', 'client-htf-current-marker')
            .attr('cx', currentX)
            .attr('cy', currentY)
            .attr('r', 5)
            .attr('fill', '#a855f7')
            .attr('stroke', '#8b5cf6')
            .attr('stroke-width', 2)
            .attr('opacity', 0.8);

        // Label showing "NOW"
        htfGroup.append('text')
            .attr('class', 'client-htf-current-label')
            .attr('x', currentX)
            .attr('y', currentY - 12)
            .attr('text-anchor', 'middle')
            .attr('font-size', '10px')
            .attr('font-weight', 'bold')
            .attr('fill', '#a855f7')
            .text('NOW');

        console.log('[Orchestrator] Extended HTF line to current price from index', lastSwingCandleIndex);
    },

    /**
     * Continue to LTF (internal) swings
     */
    async _continueToLTFSwings() {
        this._hidePopup();
        await this._delay(300);
        this._renderLTFSwings();
        this._forceRepaint();

        // Show LTF swings popup
        this._showPopup(
            '📊 LOWER TIMEFRAME SWINGS',
            'These smaller zig-zag lines show the internal swing structure on your current timeframe. They reveal the detailed price action within the larger HTF structure.',
            'Use LTF swings to fine-tune entries within the HTF direction. Look for HH/HL in uptrends, LH/LL in downtrends.',
            '#22c55e',
            3
        );

        this.currentState = 'ltf-swings';
    },

    /**
     * Render LTF (internal) swing points
     * Only renders swings from the last confirmed HTF swing point (by candle index) to current price
     */
    _renderLTFSwings() {
        if (!this._context) return;
        const { pipelineData, chartData, xScale, yScale, options } = this._context;

        const structureGroup = this._getStructureGroup();
        if (!structureGroup) return;

        // Use the candle index stored from Step 2 (_extendHTFToCurrent)
        // This ensures perfect alignment with where the extension line starts
        let lastHTFCandleIndex = this._lastHTFSwingIndex;
        let lastHTFTime = 0;

        if (lastHTFCandleIndex !== undefined && lastHTFCandleIndex >= 0 && chartData && chartData.x) {
            lastHTFTime = this._normalizeTimestamp(chartData.x[lastHTFCandleIndex]);
            console.log('[Orchestrator] Using stored HTF swing index:', lastHTFCandleIndex,
                'Time:', new Date(lastHTFTime).toISOString());
        } else {
            // Fallback: find last HTF swing by timestamp
            const htfTimeframe = typeof getHTFForTimeframeClient === 'function'
                ? getHTFForTimeframeClient(options.selectedTimeframe)
                : null;
            const htfSwings = htfTimeframe ? (pipelineData.swings?.[htfTimeframe] || []) : [];

            if (htfSwings.length > 0) {
                const sortedHTF = [...htfSwings].sort((a, b) => {
                    return this._normalizeTimestamp(b.timestamp) - this._normalizeTimestamp(a.timestamp);
                });
                lastHTFTime = this._normalizeTimestamp(sortedHTF[0].timestamp);
                console.log('[Orchestrator] Fallback: Last HTF timestamp:', new Date(lastHTFTime).toISOString());
            }
        }

        // Get current TF swings and filter to only those AT or AFTER the last HTF swing
        const allSwings = pipelineData.swings?.[options.selectedTimeframe] || [];
        const filteredSwings = allSwings.filter(swing => {
            const swingTime = this._normalizeTimestamp(swing.timestamp);
            return swingTime >= lastHTFTime;
        });

        console.log('[Orchestrator] LTF swings from HTF point to now:', filteredSwings.length, 'of', allSwings.length);

        if (filteredSwings.length > 0) {
            if (typeof renderSwingZigZagClient === 'function') {
                renderSwingZigZagClient(structureGroup, filteredSwings, xScale, yScale);
            }
            console.log('[Orchestrator] Rendered LTF swings:', filteredSwings.length);
        } else {
            console.log('[Orchestrator] No LTF swings available after last HTF swing');
        }
    },

    /**
     * Animate HTF zig-zag lines drawing sequentially
     * Lines outside viewport render INSTANTLY
     * Only animate lines that enter/are within the visible viewport
     */
    _animateHTFLines(structureGroup) {
        const htfGroup = structureGroup.select('.client-htf-zigzag-group');
        if (htfGroup.empty()) return;

        // Get viewport bounds from xScale
        const xScale = this._context?.xScale;
        let viewportLeft = 0;
        let viewportRight = Infinity;

        if (xScale && xScale.range) {
            const range = xScale.range();
            viewportLeft = Math.min(...range);
            viewportRight = Math.max(...range);
        }

        // Track animation index for visible lines only
        let visibleLineIndex = 0;

        // Animate lines - instant for off-screen, animated for visible
        htfGroup.selectAll('.client-htf-line').each(function (d, i) {
            const line = d3.select(this);
            const x1 = parseFloat(line.attr('x1'));
            const y1 = parseFloat(line.attr('y1'));
            const x2 = parseFloat(line.attr('x2'));
            const y2 = parseFloat(line.attr('y2'));

            // Check if this line is visible or entering viewport
            const lineMaxX = Math.max(x1, x2);
            const lineMinX = Math.min(x1, x2);
            const isVisible = lineMaxX >= viewportLeft && lineMinX <= viewportRight;

            if (!isVisible) {
                // Line is completely off-screen - render instantly
                line.attr('x2', x2).attr('y2', y2);
            } else {
                // Line is visible - animate it
                line.attr('x2', x1).attr('y2', y1);
                line.transition()
                    .duration(500)   // Slower animation
                    .delay(visibleLineIndex * 250)  // More time between lines
                    .ease(d3.easeQuadOut)
                    .attr('x2', x2)
                    .attr('y2', y2);
                visibleLineIndex++;
            }
        });

        // Calculate total animation time for visible lines (250ms stagger)
        const totalVisibleDelay = visibleLineIndex * 250;

        // Animate extension line after visible lines complete
        htfGroup.selectAll('.client-htf-extension-line').each(function () {
            const line = d3.select(this);
            const x1 = parseFloat(line.attr('x1'));
            const y1 = parseFloat(line.attr('y1'));
            const x2 = parseFloat(line.attr('x2'));
            const y2 = parseFloat(line.attr('y2'));

            line.attr('x2', x1).attr('y2', y1).attr('opacity', 0);

            line.transition()
                .duration(400)
                .delay(totalVisibleDelay + 100)
                .ease(d3.easeQuadOut)
                .attr('x2', x2)
                .attr('y2', y2)
                .attr('opacity', 0.6);
        });

        // Animate current marker after extension line
        htfGroup.selectAll('.client-htf-current-marker').each(function () {
            const circle = d3.select(this);
            circle.attr('opacity', 0).attr('r', 0);

            circle.transition()
                .duration(250)
                .delay(totalVisibleDelay + 400)
                .ease(d3.easeBackOut)
                .attr('opacity', 0.8)
                .attr('r', 5);
        });

        // Animate circles/labels - instant for off-screen, animated for visible
        let visibleSwingIndex = 0;

        htfGroup.selectAll('.client-htf-swing-group').each(function (d, i) {
            const group = d3.select(this);
            const circle = group.select('.client-htf-circle');
            const label = group.select('.client-htf-label');
            const swingType = group.attr('data-type');

            // Get position from circle
            const cx = parseFloat(circle.attr('cx'));
            const isVisible = cx >= viewportLeft && cx <= viewportRight;

            if (!isVisible) {
                // Off-screen - render instantly at final state
                circle.attr('opacity', 0.8).attr('r', 4)
                    .attr('fill', '#a855f7')
                    .attr('stroke', '#8b5cf6')
                    .attr('stroke-width', 1);
                label.attr('opacity', 1);
            } else {
                // Visible - animate with slower pacing
                circle.attr('opacity', 0).attr('r', 2);
                label.attr('opacity', 0);

                circle.transition()
                    .duration(400)  // Slower
                    .delay(visibleSwingIndex * 250 + 150)  // Match line stagger
                    .ease(d3.easeBackOut)
                    .attr('opacity', 1)
                    .attr('r', 6)
                    .attr('fill', swingType === 'high' ? '#22c55e' : '#ef4444')
                    .attr('stroke', swingType === 'high' ? '#16a34a' : '#dc2626')
                    .attr('stroke-width', 2)
                    .transition()
                    .duration(300)  // Slower settle
                    .attr('r', 4)
                    .attr('fill', '#a855f7')
                    .attr('stroke', '#8b5cf6')
                    .attr('stroke-width', 1)
                    .attr('opacity', 0.8);

                label.transition()
                    .duration(400)  // Slower
                    .delay(visibleSwingIndex * 250 + 150)  // Match circle timing
                    .attr('opacity', 1);

                visibleSwingIndex++;
            }
        });
    },

    /**
     * Continue to events after swings
     */
    async _continueToEvents() {
        this._hidePopup();
        await this._delay(300);
        this._renderEvents();
        this._forceRepaint();

        // Show events popup
        this._showPopup(
            '⚡ BOS & CHoCH EVENTS',
            'Break of Structure (BOS) confirms trend continuation. Change of Character (CHoCH) signals potential trend reversal. These are key decision points in the market.',
            'BOS = trade with trend. CHoCH = caution, possible reversal. Wait for confirmation on CHoCH.',
            '#22c55e',
            4
        );

        this.currentState = 'events';
    },

    /**
     * Render events (BOS/CHoCH) with animation
     */
    _renderEvents() {
        if (!this._context) return;
        const { pipelineData, xScale, yScale, options } = this._context;
        const events = pipelineData.events?.filter(e => e.timeframe === options.selectedTimeframe) || [];

        if (events.length === 0) {
            console.log('[Orchestrator] No events to render');
            return;
        }

        const structureGroup = this._getStructureGroup();
        if (!structureGroup) return;

        if (typeof renderStructureEventLabelsClient === 'function') {
            renderStructureEventLabelsClient(structureGroup, events, xScale, yScale);
        }
        console.log('[Orchestrator] Rendered events:', events.length);
    },

    /**
     * Continue to key levels after events
     */
    async _continueToKeyLevels() {
        this._hidePopup();
        await this._delay(300);
        this._renderKeyLevels();
        this._forceRepaint();

        // Show key levels popup
        this._showPopup(
            '🎯 KEY SUPPORT & RESISTANCE',
            'Key levels are price points where smart money previously made decisions. These levels often act as support or resistance in the future, creating trading opportunities.',
            'Watch for price reactions at these levels. Rejections can be good entries, breaks can signal continuation.',
            '#3b82f6',
            5
        );

        this.currentState = 'keylevels';
    },

    /**
     * Render key levels (support/resistance) with animation
     */
    _renderKeyLevels() {
        if (!this._context) return;
        const { pipelineData, xScale, yScale, options } = this._context;
        const keyLevels = pipelineData.key_levels_by_timeframe?.[options.selectedTimeframe] || [];

        if (keyLevels.length === 0) {
            console.log('[Orchestrator] No key levels to render');
            return;
        }

        const structureGroup = this._getStructureGroup();
        if (!structureGroup) return;

        if (typeof renderKeyLevelsClient === 'function') {
            renderKeyLevelsClient(structureGroup, keyLevels, xScale, yScale);
        }
        console.log('[Orchestrator] Rendered key levels:', keyLevels.length);
    },

    /**
     * Update all rendered element positions (for pan/zoom)
     * Uses update functions to reposition without clearing (no flicker)
     */
    _updateAllPositions() {
        if (!this._context || !this.isRendered) return;

        const { pipelineData, chartData, xScale, yScale, options } = this._context;
        const structureGroup = this._getStructureGroup();
        if (!structureGroup) return;

        const selectedTimeframe = options.selectedTimeframe;

        // Get only last 2 phases for update
        const phases = this._getLastNPhases(2);
        const swings = pipelineData.swings?.[selectedTimeframe] || [];
        const events = pipelineData.events?.filter(e => e.timeframe === selectedTimeframe) || [];
        const keyLevels = pipelineData.key_levels_by_timeframe?.[selectedTimeframe] || [];
        const htfTimeframe = typeof getHTFForTimeframeClient === 'function'
            ? getHTFForTimeframeClient(selectedTimeframe)
            : null;
        const htfSwings = htfTimeframe ? (pipelineData.swings?.[htfTimeframe] || []) : [];

        // Use update functions for smooth repositioning (no flicker)
        if (phases.length > 0 && typeof updatePhaseRectanglesClient === 'function') {
            updatePhaseRectanglesClient(structureGroup, phases, xScale, yScale, chartData);
        }

        if (swings.length > 0 && typeof updateSwingZigZagClient === 'function') {
            updateSwingZigZagClient(structureGroup, swings, xScale, yScale);
        }

        if (htfSwings.length > 0 && typeof updateHTFZigZagClient === 'function') {
            updateHTFZigZagClient(structureGroup, htfSwings, xScale, yScale, htfTimeframe, chartData);
        }

        if (events.length > 0 && typeof updateStructureEventLabelsClient === 'function') {
            updateStructureEventLabelsClient(structureGroup, events, xScale, yScale);
        }

        if (keyLevels.length > 0 && typeof updateKeyLevelsClient === 'function') {
            updateKeyLevelsClient(structureGroup, keyLevels, xScale, yScale);
        }
    },

    /**
     * Play the full animation sequence
     * Starts with last 2 phases, then user clicks through the rest
     */
    async play() {
        console.log('[Orchestrator] play() called');
        console.log('[Orchestrator] hasContext:', this.hasContext());
        console.log('[Orchestrator] _context:', this._context);

        if (!this.hasContext()) {
            console.log('[Orchestrator] Waiting for chart data to load...');
            this._showLoadingAndRetry();
            return;
        }

        if (this.isPlaying) {
            console.log('[Orchestrator] Already playing');
            return;
        }

        this.isPlaying = true;
        this._updateButtonState(true);

        console.log('[Orchestrator] About to clear all renders');
        // Clear existing renders
        this.clearAll();

        console.log('[Orchestrator] Starting animation sequence...');

        // Step 1: Phases (last 2 only) - wait a bit for clear to complete
        await this._delay(300);
        console.log('[Orchestrator] Calling _renderPhases()');
        this._renderPhases();

        // Force browser repaint to ensure elements are visible
        this._forceRepaint();

        console.log('[Orchestrator] Step 1: Last 2 phases rendered with popup');

        // Mark as playing but let user control remaining steps via popup
        this.isRendered = true;
        this.isPlaying = false;
        this._updateButtonState(false);

        console.log('[Orchestrator] Phases rendered. User can click "Next" for remaining steps.');
    },

    /**
     * Helper: delay function
     */
    _delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    },

    /**
     * Force browser repaint to ensure SVG elements are visible
     * This helps when elements are created but not immediately rendered
     */
    _forceRepaint() {
        const structureGroup = this._getStructureGroup();
        if (structureGroup && !structureGroup.empty()) {
            // Access offsetHeight to force a reflow
            const node = structureGroup.node();
            if (node) {
                // Force synchronous layout
                void node.getBoundingClientRect();
            }
        }

        // Also trigger on the SVG container
        const svg = document.querySelector('#candlestickChart');
        if (svg) {
            void svg.getBoundingClientRect();
        }
    },

    /**
     * Update button visual state
     */
    _updateButtonState(isActive) {
        const playBtn = document.getElementById('orchestratorPlayBtn');
        if (playBtn) {
            if (isActive) {
                playBtn.classList.add('active');
                playBtn.style.background = 'rgba(34, 197, 94, 0.3)';
            } else {
                playBtn.classList.remove('active');
                playBtn.style.background = '';
            }
        }
    },

    /**
     * Show loading and retry when context becomes available
     */
    _showLoadingAndRetry() {
        const playBtn = document.getElementById('orchestratorPlayBtn');
        if (playBtn) {
            playBtn.classList.add('loading');
            playBtn.style.opacity = '0.5';
        }

        let attempts = 0;
        const maxAttempts = 20;
        const pollInterval = setInterval(() => {
            attempts++;
            if (this.hasContext()) {
                clearInterval(pollInterval);
                if (playBtn) {
                    playBtn.classList.remove('loading');
                    playBtn.style.opacity = '';
                }
                console.log('[Orchestrator] Context available, starting playback');
                this.play();
            } else if (attempts >= maxAttempts) {
                clearInterval(pollInterval);
                if (playBtn) {
                    playBtn.classList.remove('loading');
                    playBtn.style.opacity = '';
                }
                console.warn('[Orchestrator] Timeout waiting for context');
            }
        }, 500);
    },

    /**
     * Initialize - attach button event listeners
     */
    init() {
        console.log('[Orchestrator] init() called');
        const playBtn = document.getElementById('orchestratorPlayBtn');
        console.log('[Orchestrator] Play button element:', playBtn);

        if (playBtn) {
            // Remove any existing listeners first
            const newBtn = playBtn.cloneNode(true);
            playBtn.parentNode.replaceChild(newBtn, playBtn);

            newBtn.addEventListener('click', (e) => {
                console.log('[Orchestrator] ⭐ Play button clicked!', e);
                e.preventDefault();
                e.stopPropagation();
                this.play();
            });
            console.log('[Orchestrator] ✅ Play button handler attached to:', newBtn.id);
        } else {
            console.warn('[Orchestrator] ❌ Play button not found in DOM');
        }

        console.log('[Orchestrator] Initialized');
    }
};

// Export for use in other modules
if (typeof window !== 'undefined') {
    window.StructureOrchestrator = StructureOrchestrator;
}
