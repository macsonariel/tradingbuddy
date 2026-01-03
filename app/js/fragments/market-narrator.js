/**
 * Market Narrator Panel Controller
 * Consumes data from window.lastMarketWarnings and window.deepPhaseAnalysisData
 * Displays:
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
        console.log('📊 Narrator updating with new analysis data');

        this._currentSymbol = analysis.symbol || this._currentSymbol;
        this._currentTimeframe = analysis.base_timeframe || this._currentTimeframe;

        // Update all sections
        this._updateStructureOverview(analysis);  // NEW: Structure cards
        this._updateWarningsSection(warnings, analysis);
        this._updateKeyLevels(analysis);
        this._updateTFAlignment(analysis);

        this._lastUpdate = Date.now();
    },

    /**
     * Helper: Create a detail pill element
     */
    _createPill(text, type = 'info') {
        return `<span class="detail-pill ${type}">${text}</span>`;
    },

    /**
     * Helper: Wrap text that's not a pill
     */
    _createText(text) {
        return `<span class="detail-text">${text}</span>`;
    },

    /**
     * Update Structure Overview cards with key market state information
     */
    _updateStructureOverview(analysis) {
        if (!analysis) return;

        const phase = analysis.current_phase;
        const tf = analysis.base_timeframe || '1h';

        // === SUMMARY BAR ===
        this._updateStructureSummary(phase, analysis);

        // === MARKET STATE CARD ===
        this._updateMarketStateCard(phase, analysis);

        // === EVENTS CARD ===
        this._updateEventsCard(phase);

        // === HTF CONTEXT CARD ===
        this._updateHTFCard(analysis);

        // === LTF CONTEXT CARD ===
        this._updateLTFCard(phase, tf);

        // === MOMENTUM CARD ===
        this._updateMomentumCard(phase);

        // === BIAS CARD ===
        this._updateBiasCard(analysis);
    },

    /**
     * Update Structure Summary bar
     */
    _updateStructureSummary(phase, analysis) {
        const summaryEl = document.getElementById('structureSummaryText');
        if (!summaryEl || !phase) return;

        // Extract data
        const phaseType = phase.phase_type || 'unknown';
        const confidence = Math.round((phase.confidence || 0) * 100);
        const internalStructure = phase.internal_structure || 'unknown';
        const bias = analysis.bias || 'neutral';
        const alignment = Math.round((analysis.alignment_score || 0) * 100);

        // Format phase type
        const phaseLabels = {
            'uptrend': 'Trending Up',
            'downtrend': 'Trending Down',
            'ranging': 'Ranging',
            'unknown': 'Analyzing'
        };
        const phaseLabel = phaseLabels[phaseType] || phaseType;

        // Format internal structure
        const internalLabels = {
            'bullish': 'Bullish',
            'bearish': 'Bearish',
            'trending_up': 'Trending Up',
            'trending_down': 'Trending Down',
            'ranging': 'Ranging',
            'neutral': 'Neutral',
            'unknown': 'Unknown'
        };
        const internalLabel = internalLabels[internalStructure] || internalStructure;

        // Format alignment
        let alignmentLabel = 'not aligned';
        if (alignment >= 70) {
            alignmentLabel = 'aligned';
        } else if (alignment >= 40) {
            alignmentLabel = 'partially aligned';
        } else {
            alignmentLabel = 'conflicting';
        }

        // Build summary text (plain text to match existing UI style)
        const summaryText = `${phaseLabel} phase (${confidence}% confidence) with ${internalLabel} internal structure. Market bias: ${bias}. HTF alignment: ${alignmentLabel} (${alignment}%).`;
        
        summaryEl.textContent = summaryText;
    },

    /**
     * Update Market State (Phase) card
     */
    _updateMarketStateCard(phase, analysis) {
        const card = document.getElementById('marketStateCard');
        const valueEl = document.getElementById('marketStateValue');
        const detailEl = document.getElementById('marketStateDetail');

        if (!card || !phase) return;

        // Reset card classes
        card.className = 'structure-info-row market-state-row';

        const phaseType = phase.phase_type || 'unknown';
        const confidence = Math.round((phase.confidence || 0) * 100);

        const phaseLabels = {
            'uptrend': 'Uptrend',
            'downtrend': 'Downtrend',
            'ranging': 'Ranging',
            'unknown': 'Analyzing...'
        };

        valueEl.textContent = `${phaseLabels[phaseType] || phaseType} (${confidence}%)`;
        
        // Use structure_description from backend if available
        let detailText = `Active ${phaseType} with ${confidence}% confidence`;
        if (phase.structure_description) {
            detailText = `The market is ${phaseType} with ${confidence}% confidence. ${phase.structure_description}`;
        }
        detailEl.innerHTML = this._createText(detailText);

        // Apply state class
        if (phaseType === 'uptrend') {
            card.classList.add('bullish');
        } else if (phaseType === 'downtrend') {
            card.classList.add('bearish');
        } else if (phaseType === 'ranging') {
            card.classList.add('neutral');
        }
    },

    /**
     * Update Events summary card and detailed events list
     */
    _updateEventsCard(phase) {
        const summaryCard = document.getElementById('eventsSummaryCard');
        const summaryText = document.getElementById('eventsSummaryText');

        if (!summaryCard || !phase) return;

        // Get most recent event for summary
        const analysisData = window.lastMarketAnalysisData;
        let summary = '';

        if (analysisData && analysisData.events && analysisData.events.length > 0) {
            // Filter events for current timeframe
            const allEvents = analysisData.events.filter(e => 
                e.timeframe === this._currentTimeframe
            );

            if (allEvents.length > 0) {
                // Sort by timestamp (most recent first)
                const sortedEvents = [...allEvents].sort((a, b) => {
                    const aTime = a.timestamp || a.time || 0;
                    const bTime = b.timestamp || b.time || 0;
                    return bTime - aTime;
                });

                const lastEvent = sortedEvents[0];
                const type = lastEvent.type || lastEvent.event_type || 'Unknown';
                const direction = lastEvent.direction || '';
                const price = lastEvent.price?.toFixed(2) || lastEvent.trigger_price?.toFixed(2) || '--';
                const confidence = Math.round((lastEvent.confidence || lastEvent.priority_score || 0) * 100);

                // Get market context
                const marketContext = this._getMarketContext();
                const volume = marketContext.volume || {};
                const momentum = marketContext.momentum || {};
                const volatility = marketContext.volatility || {};

                // Build enhanced summary with more detail than event-narrative
                if (type.includes('BOS')) {
                    summary = `<strong>${direction === 'bullish' ? 'Bullish' : 'Bearish'} Break of Structure</strong> occurred at $${price}, confirming ${direction === 'bullish' ? 'buyers' : 'sellers'} have control. `;
                    
                    // Confidence assessment
                    if (confidence >= 75) {
                        summary += `High-confidence signal (${confidence}%) backed by strong technical factors. `;
                    } else if (confidence >= 50) {
                        summary += `Moderate-confidence signal (${confidence}%) with reasonable support. `;
                    } else {
                        summary += `Lower-confidence signal (${confidence}%) requiring additional confirmation. `;
                    }

                    // Volume analysis with specifics
                    if (volume.volumeRatio !== undefined) {
                        if (volume.volumeRatio > 1.5) {
                            summary += `Volume surged <strong>${(volume.volumeRatio * 100 - 100).toFixed(0)}% above average</strong>, showing strong institutional participation. `;
                        } else if (volume.volumeRatio > 1.0) {
                            summary += `Volume was above average (${volume.volumeRatio.toFixed(2)}x), showing healthy participation. `;
                        } else {
                            summary += `Volume was below average (${volume.volumeRatio.toFixed(2)}x), suggesting weaker conviction. Watch for confirmation. `;
                        }
                    }

                    // Momentum analysis
                    if (momentum.direction) {
                        const momDirection = momentum.direction.toLowerCase();
                        const momScore = momentum.score ? Math.round(momentum.score * 100) : 0;
                        
                        if (momDirection === direction) {
                            summary += `Momentum aligns with break (${momScore}% ${momDirection}), suggesting follow-through likely. `;
                        } else if (momDirection === 'neutral') {
                            summary += `Momentum neutral - market may consolidate before next move. `;
                        } else {
                            summary += `⚠️ <strong>Momentum conflicts</strong> (${momDirection}), raising false breakout risk. `;
                        }
                    }

                    // Volatility context
                    if (volatility.volRegime) {
                        const regime = volatility.volRegime.toLowerCase();
                        if (regime === 'high' || regime === 'expanding') {
                            summary += `Volatility elevated - use wider stops. `;
                        } else if (regime === 'low' || regime === 'contracting') {
                            summary += `Low volatility suggests sustained directional move ahead. `;
                        }
                    }

                    // Trading implication
                    summary += `<em>Trade: Look for ${direction === 'bullish' ? 'pullbacks to buy' : 'rallies to sell'} near broken structure.</em>`;

                } else if (type.includes('CHoCH') || type.includes('CHOCH')) {
                    summary = `<strong>${direction === 'bullish' ? 'Bullish' : 'Bearish'} Change of Character</strong> at $${price} suggests potential trend reversal. `;
                    summary += `This is an early signal (${confidence}% confidence) showing ${direction === 'bullish' ? 'buyers' : 'sellers'} stepping in. `;
                    
                    // Volume context
                    if (volume.volumeRatio !== undefined) {
                        if (volume.volumeRatio > 1.5) {
                            summary += `Strong volume (${volume.volumeRatio.toFixed(2)}x average) supports reversal potential. `;
                        } else if (volume.volumeRatio < 0.8) {
                            summary += `Weak volume (${volume.volumeRatio.toFixed(2)}x average) raises caution. `;
                        } else {
                            summary += `Moderate volume observed. `;
                        }
                    }

                    // Momentum check
                    if (momentum.direction) {
                        const momDirection = momentum.direction.toLowerCase();
                        if (momDirection === direction) {
                            summary += `Momentum beginning to shift ${direction}ward. `;
                        }
                    }

                    // Trading implication
                    summary += `<em>Trade: Wait for confirming BOS ${direction === 'bullish' ? 'above' : 'below'} this level before entering.</em>`;
                }
            } else {
                summary = 'No events detected for current timeframe.';
            }
        } else {
            summary = 'No events detected in current phase.';
        }

        summaryText.innerHTML = summary;
        
        // Render detailed events list below the summary card
        this._renderEventsList();
    },

    /**
     * Render detailed list of individual events
     * Shows: most recent event + highest confidence event from last 5 (if close to current price)
     */
    _renderEventsList() {
        const eventsBody = document.getElementById('eventsBody');
        if (!eventsBody) return;

        // Get events from the enhanced market analysis data (from narrateMarketAnalysis)
        const analysisData = window.lastMarketAnalysisData;
        if (!analysisData || !analysisData.events || analysisData.events.length === 0) {
            return; // No events to display
        }

        // Get current price from analysis data
        const currentPrice = analysisData.current_price || 0;

        // Filter events for current timeframe
        const allEvents = analysisData.events.filter(e => 
            e.timeframe === this._currentTimeframe
        );

        if (allEvents.length === 0) {
            return; // No events to display for this timeframe
        }

        // Sort by timestamp (most recent first) - handle various timestamp formats
        const sortedEvents = [...allEvents].sort((a, b) => {
            const aTime = a.timestamp || a.time || 0;
            const bTime = b.timestamp || b.time || 0;
            return bTime - aTime;
        });

        // Get most recent event
        const mostRecent = sortedEvents[0];

        // Get last 5 events and find highest confidence that's close to current price
        const lastFive = sortedEvents.slice(0, 5);
        
        // Calculate price proximity (within 5% of current price is considered "close")
        const proximityThreshold = 0.05; // 5%
        const closeEvents = lastFive.filter(event => {
            const eventPrice = event.price || event.trigger_price || 0;
            if (!eventPrice || !currentPrice) return true; // Include if we can't determine price
            const priceDistance = Math.abs(eventPrice - currentPrice) / currentPrice;
            return priceDistance <= proximityThreshold;
        });

        // Get highest confidence from events close to current price
        const highestConfidence = closeEvents.length > 0 
            ? closeEvents.reduce((max, event) => 
                (event.confidence || event.priority_score || 0) > (max.confidence || max.priority_score || 0) ? event : max
              , closeEvents[0])
            : null;

        // Determine which events to display
        const eventsToDisplay = [];
        eventsToDisplay.push(mostRecent);
        
        // Only add highest confidence if it exists, is close to price, and is different from most recent
        if (highestConfidence) {
            const mostRecentTime = mostRecent.timestamp || mostRecent.time || 0;
            const highestConfTime = highestConfidence.timestamp || highestConfidence.time || 0;
            if (highestConfTime !== mostRecentTime) {
                eventsToDisplay.push(highestConfidence);
            }
        }

        // Check if events list container exists, if not create it
        let eventsListContainer = eventsBody.querySelector('.events-list-container');
        if (!eventsListContainer) {
            eventsListContainer = document.createElement('div');
            eventsListContainer.className = 'events-list-container';
            eventsBody.appendChild(eventsListContainer);
        }

        // Get market context for narratives (volume, momentum, volatility)
        const marketContext = this._getMarketContext();

        // Render events with narratives
        eventsListContainer.innerHTML = eventsToDisplay.map(event => 
            this._renderEventCard(event, event === mostRecent, event === highestConfidence, marketContext)
        ).join('');
    },

    /**
     * Get market context (volume, momentum, volatility) for event narratives
     */
    _getMarketContext() {
        // Try to get from universalStructureData first
        const structureData = window.universalStructureData;
        const currentTimeframe = this._currentTimeframe;
        
        const context = {
            volume: null,
            momentum: null,
            volatility: null
        };

        if (structureData) {
            // Get latest volume data for current timeframe
            if (structureData.volume_by_timeframe && structureData.volume_by_timeframe[currentTimeframe]) {
                const volumeArray = structureData.volume_by_timeframe[currentTimeframe];
                context.volume = volumeArray[volumeArray.length - 1]; // Get most recent
            }

            // Get latest momentum data (if available)
            if (structureData.momentum_by_timeframe && structureData.momentum_by_timeframe[currentTimeframe]) {
                const momentumArray = structureData.momentum_by_timeframe[currentTimeframe];
                context.momentum = momentumArray[momentumArray.length - 1]; // Get most recent
            }

            // Get latest volatility data
            if (structureData.volatility_by_timeframe && structureData.volatility_by_timeframe[currentTimeframe]) {
                const volatilityArray = structureData.volatility_by_timeframe[currentTimeframe];
                context.volatility = volatilityArray[volatilityArray.length - 1]; // Get most recent
            }
        }

        return context;
    },

    /**
     * Render a single event card with narrative
     */
    _renderEventCard(event, isMostRecent, isHighestConfidence, marketContext) {
        const confidence = Math.round((event.confidence || event.priority_score || 0) * 100);
        const price = event.price?.toFixed(2) || '--';
        const type = event.type || event.event_type || 'Unknown';
        const direction = event.direction || '';
        
        // Format timestamp - handle various timestamp formats
        const timestamp = event.timestamp || event.time || Date.now();
        const date = new Date(timestamp);
        const timeStr = date.toLocaleString('en-US', { 
            month: 'short', 
            day: 'numeric', 
            hour: '2-digit', 
            minute: '2-digit' 
        });

        // Determine badges
        const badges = [];
        if (isMostRecent) badges.push('<span class="event-badge recent">Most Recent</span>');
        if (isHighestConfidence) badges.push('<span class="event-badge high-conf">Highest Confidence</span>');

        // Determine event color based on type and direction
        let eventClass = 'event-card';
        if (type.includes('BOS')) {
            eventClass += direction === 'bullish' ? ' bullish-event' : ' bearish-event';
        } else if (type.includes('CHoCH') || type.includes('CHOCH')) {
            eventClass += ' neutral-event';
        }

        // Generate summary using narrateStructureEvent function (10-15 words)
        let summary = '';
        if (typeof window.narrateStructureEvent === 'function') {
            summary = window.narrateStructureEvent(event, marketContext, 'summary');
        }

        return `
            <div class="${eventClass}">
                <div class="event-header">
                    <span class="info-icon">📊</span>
                    <span class="event-type">${type} ${direction}</span>
                    <span class="event-confidence">(${confidence}%)</span>
                </div>
                <div class="event-details">
                    $${price} • ${timeStr}
                    ${badges.length > 0 ? badges.map(b => `<span class="event-badge ${b.includes('Recent') ? 'recent' : 'high-conf'}">${b.includes('Recent') ? 'Recent' : 'High Conf'}</span>`).join('') : ''}
                </div>
                ${summary ? `<div class="event-narrative">${summary}</div>` : ''}
            </div>
        `;
    },

    /**
     * Update Higher Timeframe context card
     */
    _updateHTFCard(analysis) {
        const card = document.getElementById('htfCard');
        const detailEl = document.getElementById('htfDetail');

        if (!card) return;

        card.className = 'structure-info-row htf-row';
        
        const alignment = Math.round((analysis.alignment_score || 0) * 100);
        const htfContext = analysis.htf_context || {};
        const htfPhases = Object.entries(htfContext);

        let alignmentLabel = '';
        if (alignment >= 70) {
            alignmentLabel = `Aligned (${alignment}%)`;
            card.classList.add('aligned');
        } else if (alignment >= 40) {
            alignmentLabel = `Partial (${alignment}%)`;
            card.classList.add('neutral');
        } else {
            alignmentLabel = `Conflicting (${alignment}%)`;
            card.classList.add('conflicting');
        }

        if (htfPhases.length > 0) {
            // Build pills for each HTF phase
            const pills = htfPhases.map(([tf, p]) => {
                const phaseType = p.phase_type || 'unknown';
                return this._createPill(`${tf}: ${phaseType}`, phaseType);
            }).join('');

            if (alignment < 40) {
                detailEl.innerHTML = this._createText('HTF conflicting. Counter-trend risk elevated. ') + pills;
            } else {
                detailEl.innerHTML = pills;
            }
        } else {
            detailEl.innerHTML = this._createText('No HTF data available');
        }
    },

    /**
     * Update Lower Timeframe context card
     * Shows last 3 phases in pill form with structure description below
     */
    _updateLTFCard(phase, baseTf) {
        const card = document.getElementById('ltfCard');
        const detailEl = document.getElementById('ltfDetail');

        if (!card || !phase) return;

        card.className = 'structure-info-row ltf-row';

        const ltfTf = phase.ltf_timeframe || 'LTF';

        // Get LTF phases from the global universalStructureData
        // Try multiple sources: universalStructureData (via window or global), or fallback to phase.ltf_phases
        let ltfPhases = [];
        
        // Try accessing universalStructureData both ways (window. and global)
        const usd = window.universalStructureData || (typeof universalStructureData !== 'undefined' ? universalStructureData : null);
        
        if (usd?.phases_by_timeframe?.[ltfTf]) {
            ltfPhases = usd.phases_by_timeframe[ltfTf];
            console.log(`[LTF] Using universalStructureData for ${ltfTf}:`, ltfPhases.length, 'phases', ltfPhases);
        } else {
            ltfPhases = phase.ltf_phases || [];
            console.log(`[LTF] Using phase.ltf_phases for ${ltfTf}:`, ltfPhases.length, 'phases');
            console.log('[LTF] universalStructureData check:', {
                hasWindow: !!window.universalStructureData,
                hasGlobal: typeof universalStructureData !== 'undefined',
                availableTFs: Object.keys(usd?.phases_by_timeframe || {}),
                requestedTF: ltfTf
            });
        }

        if (ltfPhases.length === 0) {
            detailEl.textContent = 'No lower timeframe analysis';
            return;
        }

        // Get last 3 phases INCLUDING current (not excluding)
        const recentLTF = ltfPhases.slice(-3);
        const lastLTF = recentLTF[recentLTF.length - 1];

        // Get confidence for the last LTF phase
        const ltfConfidence = lastLTF.confidence ? Math.round(lastLTF.confidence * 100) : 0;

        // Build pills for LTF phases with arrows between them
        // Handle both raw backend phases (use 'phase' field) and PhaseDetail objects (use 'phase_type' field)
        const ltfPills = recentLTF.map(p => {
            const phaseType = p.phase_type || p.phase;
            return this._createPill(phaseType, phaseType);
        }).join('<span class="pill-arrow">→</span>');

        // Check LTF vs main phase alignment
        let ltfDetail = '';

        // Get phase_type from lastLTF (handle both formats)
        const lastLTFPhase = lastLTF.phase_type || lastLTF.phase;
        const mainPhase = phase.phase_type || phase.phase;

        if (lastLTF && mainPhase) {
            if (lastLTFPhase === mainPhase) {
                card.classList.add('aligned');
                // Show pills, then structure description below
                ltfDetail = ltfPills;
                if (lastLTF.structure_description) {
                    ltfDetail += `<br>${this._createText(`${ltfTf} is ${lastLTFPhase} with ${ltfConfidence}% confidence. ${lastLTF.structure_description}`)}`;
                }
            } else if ((mainPhase === 'uptrend' && lastLTFPhase === 'downtrend') ||
                       (mainPhase === 'downtrend' && lastLTFPhase === 'uptrend')) {
                card.classList.add('warning');
                ltfDetail = ltfPills;
                if (lastLTF.structure_description) {
                    ltfDetail += `<br>${this._createText(`${ltfTf} is ${lastLTFPhase} with ${ltfConfidence}% confidence. ${lastLTF.structure_description}`)}`;
                }
            } else if (lastLTFPhase === 'ranging') {
                card.classList.add('neutral');
                ltfDetail = ltfPills;
                if (lastLTF.structure_description) {
                    ltfDetail += `<br>${this._createText(`${ltfTf} is ${lastLTFPhase} with ${ltfConfidence}% confidence. ${lastLTF.structure_description}`)}`;
                }
            } else {
                ltfDetail = ltfPills;
                if (lastLTF.structure_description) {
                    ltfDetail += `<br>${this._createText(`${ltfTf} is ${lastLTFPhase} with ${ltfConfidence}% confidence. ${lastLTF.structure_description}`)}`;
                }
            }
        } else {
            ltfDetail = ltfPills;
            if (lastLTF?.structure_description) {
                ltfDetail += `<br>${this._createText(`${ltfTf} is ${lastLTFPhase} with ${ltfConfidence}% confidence. ${lastLTF.structure_description}`)}`;
            }
        }

        detailEl.innerHTML = ltfDetail;
    },

    /**
     * Update Momentum & Volatility card
     */
    _updateMomentumCard(phase) {
        const card = document.getElementById('momentumCard');
        const valueEl = document.getElementById('momentumValue');
        const detailEl = document.getElementById('momentumDetail');

        if (!card || !phase) return;

        card.className = 'structure-info-row momentum-row';
        
        const metrics = phase.metrics || {};
        const trendStrength = Math.round((metrics.trend_strength || 0) * 100);
        const integrity = Math.round((metrics.structure_integrity || 0) * 100);
        const structureType = phase.structure_type || '';
        
        // Momentum label
        let momentumLabel = '';
        if (trendStrength >= 70) {
            momentumLabel = `Strong (${trendStrength}%)`;
            card.classList.add('bullish');
        } else if (trendStrength >= 40) {
            momentumLabel = `Moderate (${trendStrength}%)`;
            card.classList.add('neutral');
        } else {
            momentumLabel = `Weak (${trendStrength}%)`;
            card.classList.add('warning');
        }
        
        valueEl.textContent = momentumLabel;
        
        // Build detail with volatility info
        let detail = '';
        
        if (integrity >= 70) {
            detail = 'High structure integrity. ';
        } else if (integrity >= 40) {
            detail = 'Some choppy action. ';
        } else {
            detail = 'Low integrity, expect whipsaws. ';
        }
        
        // Add volatility context
        if (structureType === 'contracting') {
            detail += 'Volatility contracting - breakout imminent.';
        } else if (structureType === 'expanding') {
            detail += 'Volatility expanding - significant move underway.';
        } else if (structureType === 'consolidating') {
            detail += 'Price consolidating in range.';
        }

        detailEl.innerHTML = this._createText(detail || `Trend strength: ${trendStrength}%`);
    },

    /**
     * Update Trading Bias card
     */
    _updateBiasCard(analysis) {
        const card = document.getElementById('biasCard');
        const valueEl = document.getElementById('biasValue');
        const detailEl = document.getElementById('biasDetail');

        if (!card) return;

        card.className = 'structure-info-row bias-row';
        
        const bias = analysis.market_bias || 'neutral';
        const confidence = Math.round((analysis.bias_confidence || 0) * 100);
        
        let biasLabel = '';
        let biasDetail = '';
        
        if (bias === 'bullish') {
            if (confidence >= 70) {
                biasLabel = `Strong Bullish 🟢`;
                biasDetail = 'Look for long entries on pullbacks.';
            } else if (confidence >= 40) {
                biasLabel = `Moderate Bullish 🟡`;
                biasDetail = 'Favor longs, be selective.';
            } else {
                biasLabel = `Weak Bullish 🟠`;
                biasDetail = 'Slight bullish lean, low conviction.';
            }
            card.classList.add('bullish');
        } else if (bias === 'bearish') {
            if (confidence >= 70) {
                biasLabel = `Strong Bearish 🔴`;
                biasDetail = 'Look for short entries on rallies.';
            } else if (confidence >= 40) {
                biasLabel = `Moderate Bearish 🟡`;
                biasDetail = 'Favor shorts, be selective.';
            } else {
                biasLabel = `Weak Bearish 🟠`;
                biasDetail = 'Slight bearish lean, low conviction.';
            }
            card.classList.add('bearish');
        } else {
            biasLabel = `Neutral ⚪`;
            biasDetail = 'No clear edge. Range-trade or wait.';
            card.classList.add('neutral');
        }
        
        valueEl.textContent = `${biasLabel} (${confidence}%)`;
        detailEl.innerHTML = this._createText(biasDetail);
    },

    /**
     * Update the Active Warnings section from window.lastMarketWarnings
     * Now with recency/priority tracking for current vs old data distinction
     */
    _updateWarningsSection(warnings, analysis) {
        if (!warnings || !warnings.warnings) {
            this._showNoWarnings();
            return;
        }

        // Sort warnings by priority (highest first)
        const sortedWarnings = [...warnings.warnings].sort((a, b) => 
            (b.priority_score || 0) - (a.priority_score || 0)
        );

        // Separate current vs historical warnings
        const currentWarnings = sortedWarnings.filter(w => 
            w.is_current !== false && (w.recency_score === undefined || w.recency_score >= 0.5)
        );
        const historicalWarnings = sortedWarnings.filter(w => 
            w.is_current === false || (w.recency_score !== undefined && w.recency_score < 0.5)
        );

        // Group by severity (from current warnings primarily)
        const criticalWarnings = currentWarnings.filter(w => w.severity === 'critical');
        const highWarnings = currentWarnings.filter(w => w.severity === 'high');
        const mediumWarnings = currentWarnings.filter(w => w.severity === 'medium');

        // Update warning count badge (show total from all groups)
        const countEl = document.getElementById('warningCount');
        if (countEl) {
            const totalWarnings = criticalWarnings.length + highWarnings.length + mediumWarnings.length;
            countEl.textContent = totalWarnings;
            countEl.style.background = criticalWarnings.length > 0 ? '#ef4444' :
                                       highWarnings.length > 0 ? '#f97316' :
                                       mediumWarnings.length > 0 ? '#eab308' : '#22c55e';
        }

        // Update warnings summary
        this._updateWarningsSummary(criticalWarnings, highWarnings, mediumWarnings, warnings.overall_risk_level);

        // Update critical warning card
        this._updateCriticalWarning(criticalWarnings, warnings.overall_risk_level);

        // Update high priority list
        this._updateHighWarnings(highWarnings);

        // Update notable warnings list (current)
        this._updateNotableWarnings(mediumWarnings);

        // Update historical warnings section (dimmed, collapsible)
        this._updateHistoricalWarnings(historicalWarnings);
    },

    /**
     * Update warnings summary row
     */
    _updateWarningsSummary(criticalWarnings, highWarnings, mediumWarnings, overallRiskLevel) {
        const summaryEl = document.getElementById('warningsSummaryText');
        if (!summaryEl) return;

        const totalWarnings = criticalWarnings.length + highWarnings.length + mediumWarnings.length;

        if (totalWarnings === 0) {
            summaryEl.textContent = 'No active warnings';
            return;
        }

        // Determine risk level display
        let riskIcon = '🟢';
        let riskText = 'LOW RISK';
        let riskLevel = overallRiskLevel || 'normal';

        if (criticalWarnings.length > 0) {
            riskIcon = '🔴';
            riskText = 'CRITICAL RISK';
            riskLevel = 'critical';
        } else if (highWarnings.length > 0) {
            riskIcon = '🟠';
            riskText = 'HIGH RISK';
            riskLevel = 'high';
        } else if (mediumWarnings.length > 0) {
            riskIcon = '🟡';
            riskText = 'ELEVATED';
            riskLevel = 'elevated';
        }

        // Build summary text with warning counts
        let summaryParts = [];
        
        if (criticalWarnings.length > 0) {
            summaryParts.push(`${criticalWarnings.length} critical`);
        }
        if (highWarnings.length > 0) {
            summaryParts.push(`${highWarnings.length} high-priority`);
        }
        if (mediumWarnings.length > 0) {
            summaryParts.push(`${mediumWarnings.length} notable`);
        }

        const warningCountText = summaryParts.join(', ');

        // Get top warning titles for preview (max 2-3)
        const topWarnings = [...criticalWarnings, ...highWarnings].slice(0, 2);
        const warningTitles = topWarnings.map(w => w.title || w.warning_type).join('; ');

        // Format: "🔴 HIGH RISK: 4 high-priority warning(s) detected. | High: Multiple Counter-Trend Signals; At Major Support"
        summaryEl.innerHTML = `${riskIcon} <strong>${riskText}</strong>: ${warningCountText} warning(s) detected. ${warningTitles ? `| ${warningTitles}` : ''}`;
    },

    /**
     * Update historical warnings section (older events that are no longer current)
     */
    _updateHistoricalWarnings(historicalWarnings) {
        let historyContainer = document.getElementById('historicalWarningsGroup');
        
        if (historicalWarnings.length === 0) {
            if (historyContainer) historyContainer.style.display = 'none';
            return;
        }

        // Create container if it doesn't exist
        if (!historyContainer) {
            const warningsBody = document.getElementById('warningsBody');
            if (!warningsBody) return;

            historyContainer = document.createElement('div');
            historyContainer.id = 'historicalWarningsGroup';
            historyContainer.className = 'warnings-group historical';
            historyContainer.innerHTML = `
                <div class="warnings-group-header historical-header" onclick="MarketNarrator._toggleHistorical()">
                    <span class="group-icon">📜</span>
                    <span class="group-title">Past Events</span>
                    <span class="historical-count">${historicalWarnings.length}</span>
                    <span class="expand-icon">▼</span>
                </div>
                <ul class="warning-list historical-list" id="historicalWarningList" style="display: none;"></ul>
            `;
            warningsBody.appendChild(historyContainer);
        }

        historyContainer.style.display = 'block';

        // Update count
        const countEl = historyContainer.querySelector('.historical-count');
        if (countEl) countEl.textContent = historicalWarnings.length;

        // Update list
        const list = document.getElementById('historicalWarningList');
        if (list) {
            list.innerHTML = historicalWarnings.slice(0, 5).map(w => {
                const recencyLabel = w.recency_score !== undefined ? 
                    ` <span class="recency-label">(${Math.round(w.recency_score * 100)}% recent)</span>` : '';
                const severityIcon = w.severity === 'critical' ? '🔴' : 
                                     w.severity === 'high' ? '🟠' : '🟡';
                return `<li class="historical-warning" title="${w.description || ''}">
                    ${severityIcon} ${w.title || w.warning_type}${recencyLabel}
                </li>`;
            }).join('');

            if (historicalWarnings.length > 5) {
                list.innerHTML += `<li class="more-historical">+ ${historicalWarnings.length - 5} more past events</li>`;
            }
        }
    },

    /**
     * Toggle historical warnings visibility
     */
    _toggleHistorical() {
        const list = document.getElementById('historicalWarningList');
        const icon = document.querySelector('#historicalWarningsGroup .expand-icon');
        if (list) {
            const isHidden = list.style.display === 'none';
            list.style.display = isHidden ? 'block' : 'none';
            if (icon) icon.textContent = isHidden ? '▲' : '▼';
        }
    },

    /**
     * Show "All Clear" state when no warnings
     */
    _showNoWarnings() {
        // Update summary
        const summaryEl = document.getElementById('warningsSummaryText');
        if (summaryEl) {
            summaryEl.innerHTML = '🟢 <strong>ALL CLEAR</strong>: No active warnings detected.';
        }

        const card = document.getElementById('criticalWarningCard');
        if (card) {
            card.style.display = 'block';
            card.className = 'warning-card clear';

            const levelEl = card.querySelector('.warning-level');
            if (levelEl) levelEl.innerHTML = '🟢 ALL CLEAR';

            const titleEl = document.getElementById('criticalWarningTitle');
            if (titleEl) titleEl.textContent = 'No Critical Warnings';

            const priceEl = document.getElementById('criticalWarningPrice');
            if (priceEl) priceEl.textContent = '';

            const descEl = document.getElementById('criticalWarningDesc');
            if (descEl) descEl.textContent = 'Market conditions appear stable.';

            const actionEl = document.getElementById('criticalWarningAction');
            if (actionEl) actionEl.textContent = 'Continue monitoring for opportunities.';
        }

        const countEl = document.getElementById('warningCount');
        if (countEl) {
            countEl.textContent = '0';
            countEl.style.background = '#22c55e';
        }

        // Clear high/notable lists
        const highList = document.getElementById('highWarningList');
        if (highList) highList.innerHTML = '<li class="empty-warning">No high priority warnings</li>';

        const notableGroup = document.getElementById('notableWarningsGroup');
        if (notableGroup) notableGroup.style.display = 'none';
    },

    /**
     * Helper: Get recency class based on recency score
     */
    _getRecencyClass(recencyScore) {
        if (recencyScore === undefined || recencyScore === null) return '';
        if (recencyScore >= 0.8) return 'fresh';
        if (recencyScore >= 0.5) return 'recent';
        return 'stale';
    },

    /**
     * Helper: Get recency label text
     */
    _getRecencyLabel(recencyScore, ageInCandles) {
        if (recencyScore === undefined || recencyScore === null) return '';
        if (recencyScore >= 0.8) return 'Just now';
        if (recencyScore >= 0.6) return ageInCandles ? `${ageInCandles} bars ago` : 'Recent';
        if (recencyScore >= 0.3) return ageInCandles ? `${ageInCandles} bars ago` : 'Earlier';
        return 'Old';
    },

    /**
     * Update the critical warning card with full details
     */
    _updateCriticalWarning(criticalWarnings, overallRiskLevel) {
        const card = document.getElementById('criticalWarningCard');
        if (!card) return;

        if (criticalWarnings.length > 0) {
            const warning = criticalWarnings[0]; // Show most critical/recent
            card.style.display = 'block';

            // Apply recency class to card + proximity class if applicable
            const recencyClass = this._getRecencyClass(warning.recency_score);
            const isProximityAlert = warning.source === 'proximity_tracker' || warning.warning_type === 'proximity_alert';
            card.className = `warning-card critical ${recencyClass} ${isProximityAlert ? 'proximity-critical' : ''}`;

            const levelEl = card.querySelector('.warning-level');
            if (levelEl) {
                if (isProximityAlert) {
                    levelEl.innerHTML = '🎯 APPROACHING KEY LEVEL';
                } else {
                    levelEl.innerHTML = '🔴 CRITICAL';
                }
            }

            // Update recency badge
            const recencyEl = document.getElementById('criticalRecency');
            if (recencyEl) {
                const recencyLabel = this._getRecencyLabel(warning.recency_score, warning.age_in_candles);
                recencyEl.textContent = recencyLabel;
                recencyEl.className = `warning-recency ${recencyClass}`;
            }

            const titleEl = document.getElementById('criticalWarningTitle');
            if (titleEl) titleEl.textContent = warning.title || warning.warning_type || 'Critical Warning';

            const priceEl = document.getElementById('criticalWarningPrice');
            if (priceEl) {
                if (warning.price_level) {
                    // Enhanced display for proximity alerts
                    if (isProximityAlert && warning.distance_pct !== undefined) {
                        priceEl.innerHTML = `@ $${warning.price_level.toFixed(2)} <span class="distance-badge">${warning.distance_pct.toFixed(2)}% ${warning.direction || 'away'}</span>`;
                    } else {
                        priceEl.textContent = `@ $${warning.price_level.toFixed(2)}`;
                    }
                    priceEl.style.display = 'inline-block';
                } else {
                    priceEl.style.display = 'none';
                }
            }

            const descEl = document.getElementById('criticalWarningDesc');
            if (descEl) descEl.textContent = warning.description || '';

            // Update implication
            const implEl = document.getElementById('criticalWarningImplication');
            if (implEl) {
                implEl.textContent = warning.implication || '';
            }

            const actionEl = document.getElementById('criticalWarningAction');
            if (actionEl) actionEl.textContent = warning.action_suggested || 'Take immediate action.';

            // Handle additional critical warnings
            const moreContainer = document.getElementById('criticalMoreContainer');
            const moreList = document.getElementById('criticalMoreList');

            if (criticalWarnings.length > 1 && moreContainer && moreList) {
                moreContainer.style.display = 'block';
                moreList.innerHTML = criticalWarnings.slice(1, 4).map(w => {
                    const recClass = this._getRecencyClass(w.recency_score);
                    const recLabel = this._getRecencyLabel(w.recency_score, w.age_in_candles);
                    return `<div class="warning-more-item ${recClass}">
                        <span class="item-title">${w.title || w.warning_type}</span>
                        <span class="item-recency">${recLabel}</span>
                    </div>`;
                }).join('');

                if (criticalWarnings.length > 4) {
                    moreList.innerHTML += `<div class="warning-more-item stale">
                        <span class="item-title">+ ${criticalWarnings.length - 4} more</span>
                        <span class="item-recency"></span>
                    </div>`;
                }
            } else if (moreContainer) {
                moreContainer.style.display = 'none';
            }
        } else {
            // Show overall risk level instead
            card.style.display = 'block';

            const riskColors = {
                'critical': { bg: 'critical', emoji: '🔴', text: 'CRITICAL RISK' },
                'high': { bg: 'high', emoji: '🟠', text: 'HIGH RISK' },
                'elevated': { bg: 'elevated', emoji: '🟡', text: 'ELEVATED' },
                'normal': { bg: 'normal', emoji: '🟢', text: 'NORMAL' },
                'low': { bg: 'clear', emoji: '🟢', text: 'LOW RISK' }
            };

            const risk = riskColors[overallRiskLevel] || riskColors['normal'];
            card.className = `warning-card ${risk.bg}`;

            const levelEl = card.querySelector('.warning-level');
            if (levelEl) levelEl.innerHTML = `${risk.emoji} ${risk.text}`;

            const recencyEl = document.getElementById('criticalRecency');
            if (recencyEl) recencyEl.textContent = '';

            const titleEl = document.getElementById('criticalWarningTitle');
            if (titleEl) titleEl.textContent = 'No Critical Warnings';

            const priceEl = document.getElementById('criticalWarningPrice');
            if (priceEl) priceEl.style.display = 'none';

            const descEl = document.getElementById('criticalWarningDesc');
            if (descEl) descEl.textContent = 'Monitor high priority warnings below.';

            const implEl = document.getElementById('criticalWarningImplication');
            if (implEl) implEl.textContent = '';

            const actionEl = document.getElementById('criticalWarningAction');
            if (actionEl) actionEl.textContent = 'Stay alert for developing situations.';

            const moreContainer = document.getElementById('criticalMoreContainer');
            if (moreContainer) moreContainer.style.display = 'none';
        }
    },

    /**
     * Update high priority warnings list with collapsible items
     */
    _updateHighWarnings(highWarnings) {
        const listEl = document.getElementById('highWarningList');
        const countEl = document.getElementById('highWarningCount');

        if (countEl) {
            countEl.textContent = `(${highWarnings.length})`;
        }

        if (!listEl) return;

        if (highWarnings.length === 0) {
            listEl.innerHTML = '<div class="empty-warning">No high priority warnings</div>';
        } else {
            listEl.innerHTML = highWarnings.slice(0, 5).map((w, idx) => {
                const recencyClass = this._getRecencyClass(w.recency_score);
                const implicationHtml = w.implication
                    ? `<div class="warning-detail-implication">${w.implication}</div>`
                    : '';
                const actionHtml = w.action_suggested
                    ? `<div class="warning-detail-action"><span class="action-icon">💡</span>${w.action_suggested}</div>`
                    : '';
                
                // Special formatting for proximity alerts
                const isProximityAlert = w.source === 'proximity_tracker' || w.warning_type === 'proximity_alert';
                const proximityInfo = isProximityAlert && w.price_level
                    ? `<div class="warning-proximity-info">
                         <span class="proximity-price">$${w.price_level.toFixed(2)}</span>
                         <span class="proximity-distance ${w.distance_pct < 1 ? 'close' : ''}">${w.distance_pct.toFixed(2)}% ${w.direction || 'away'}</span>
                         ${w.timeframe ? `<span class="proximity-tf">(${w.timeframe})</span>` : ''}
                       </div>`
                    : '';

                return `<div class="warning-detail-item ${recencyClass} ${isProximityAlert ? 'proximity-warning' : ''}" data-idx="${idx}">
                    <div class="warning-detail-header" onclick="MarketNarrator._toggleWarningItem(this)">
                        <span class="warning-detail-title">${w.title || w.warning_type}</span>
                        <span class="expand-icon">▼</span>
                    </div>
                    <div class="warning-detail-body" style="display: none;">
                        ${proximityInfo}
                        <div class="warning-detail-desc">${w.description || ''}</div>
                        ${implicationHtml}
                        ${actionHtml}
                    </div>
                </div>`;
            }).join('');

            if (highWarnings.length > 5) {
                listEl.innerHTML += `<div class="empty-warning">+ ${highWarnings.length - 5} more warnings</div>`;
            }
        }
    },

    /**
     * Update notable (medium) warnings list with collapsible items
     */
    _updateNotableWarnings(mediumWarnings) {
        const groupEl = document.getElementById('notableWarningsGroup');
        const listEl = document.getElementById('notableWarningList');
        const countEl = document.getElementById('notableWarningCount');

        if (groupEl) {
            groupEl.style.display = mediumWarnings.length > 0 ? 'block' : 'none';
        }

        if (countEl) {
            countEl.textContent = `(${mediumWarnings.length})`;
        }

        if (!listEl) return;

        if (mediumWarnings.length === 0) {
            listEl.innerHTML = '<div class="empty-warning">No notable warnings</div>';
        } else {
            listEl.innerHTML = mediumWarnings.slice(0, 5).map((w, idx) => {
                const recencyClass = this._getRecencyClass(w.recency_score);
                const implicationHtml = w.implication
                    ? `<div class="warning-detail-implication">${w.implication}</div>`
                    : '';
                const actionHtml = w.action_suggested
                    ? `<div class="warning-detail-action"><span class="action-icon">💡</span>${w.action_suggested}</div>`
                    : '';
                
                // Special formatting for proximity alerts
                const isProximityAlert = w.source === 'proximity_tracker' || w.warning_type === 'proximity_alert';
                const proximityInfo = isProximityAlert && w.price_level
                    ? `<div class="warning-proximity-info">
                         <span class="proximity-price">$${w.price_level.toFixed(2)}</span>
                         <span class="proximity-distance ${w.distance_pct < 1 ? 'close' : ''}">${w.distance_pct.toFixed(2)}% ${w.direction || 'away'}</span>
                         ${w.timeframe ? `<span class="proximity-tf">(${w.timeframe})</span>` : ''}
                       </div>`
                    : '';

                return `<div class="warning-detail-item ${recencyClass} ${isProximityAlert ? 'proximity-warning' : ''}" data-idx="${idx}">
                    <div class="warning-detail-header" onclick="MarketNarrator._toggleWarningItem(this)">
                        <span class="warning-detail-title">${w.title || w.warning_type}</span>
                        <span class="expand-icon">▼</span>
                    </div>
                    <div class="warning-detail-body" style="display: none;">
                        ${proximityInfo}
                        <div class="warning-detail-desc">${w.description || ''}</div>
                        ${implicationHtml}
                        ${actionHtml}
                    </div>
                </div>`;
            }).join('');

            if (mediumWarnings.length > 5) {
                listEl.innerHTML += `<div class="empty-warning">+ ${mediumWarnings.length - 5} more warnings</div>`;
            }
        }
    },

    /**
     * Toggle warning detail item expansion
     */
    _toggleWarningItem(headerEl) {
        const item = headerEl.closest('.warning-detail-item');
        const body = item.querySelector('.warning-detail-body');
        const icon = headerEl.querySelector('.expand-icon');

        if (body) {
            const isHidden = body.style.display === 'none';
            body.style.display = isHidden ? 'block' : 'none';
            if (icon) icon.textContent = isHidden ? '▲' : '▼';
        }
    },

    /**
     * Update Key Levels section from analysis
     */
    _updateKeyLevels(analysis) {
        const currentPrice = analysis.current_price;

        // Update current price display
        const currentPriceEl = document.getElementById('currentPriceValue');
        if (currentPriceEl && currentPrice) {
            currentPriceEl.textContent = this._formatPrice(currentPrice);
        }

        // Get levels from warnings analysis if available
        const levelWarnings = analysis.warnings_analysis?.level_warnings || [];

        // Find resistance levels (above current price)
        const resistanceLevels = levelWarnings
            .filter(w => w.price_level && w.price_level > currentPrice)
            .sort((a, b) => a.price_level - b.price_level);

        // Find support levels (below current price)
        const supportLevels = levelWarnings
            .filter(w => w.price_level && w.price_level < currentPrice)
            .sort((a, b) => b.price_level - a.price_level);

        // Also check HTF context for key levels
        const htfContext = analysis.htf_context || {};

        // Update resistance rows
        this._updateLevelRow('resistance1D',
            resistanceLevels[0]?.price_level,
            currentPrice,
            '1D',
            resistanceLevels[0]?.warning_type
        );
        this._updateLevelRow('resistance4H',
            resistanceLevels[1]?.price_level || resistanceLevels[0]?.price_level,
            currentPrice,
            '4H',
            resistanceLevels[1]?.warning_type
        );

        // Update support rows
        this._updateLevelRow('support4H',
            supportLevels[0]?.price_level,
            currentPrice,
            '4H',
            supportLevels[0]?.warning_type
        );
        this._updateLevelRow('support1D',
            supportLevels[1]?.price_level || supportLevels[0]?.price_level,
            currentPrice,
            '1D',
            supportLevels[1]?.warning_type
        );
    },

    /**
     * Update a single level row
     */
    _updateLevelRow(elementId, price, currentPrice, tf, warningType) {
        const rowEl = document.getElementById(elementId);
        if (!rowEl) return;

        const priceEl = rowEl.querySelector('.level-price');
        const distEl = rowEl.querySelector('.level-distance');
        const tfEl = rowEl.querySelector('.level-tf');

        if (priceEl) {
            priceEl.textContent = price ? this._formatPrice(price) : '--';
        }

        if (tfEl) {
            tfEl.textContent = `(${tf})`;
        }

        if (distEl && price && currentPrice) {
            const isResistance = elementId.includes('resistance');
            let dist;

            if (isResistance) {
                dist = ((price - currentPrice) / currentPrice) * 100;
            } else {
                dist = ((currentPrice - price) / currentPrice) * 100;
            }

            if (dist < 0) {
                distEl.textContent = 'CROSSED';
                distEl.style.color = '#ef4444';
            } else if (dist < 0.5) {
                distEl.textContent = 'AT LEVEL';
                distEl.style.color = '#f59e0b';
            } else {
                distEl.textContent = `${dist.toFixed(1)}%`;
                distEl.style.color = dist < 1.5 ? '#f59e0b' : '#6b7280';
            }
        } else if (distEl) {
            distEl.textContent = '--';
            distEl.style.color = '#6b7280';
        }
    },

    /**
     * Update Timeframe Alignment section from HTF context
     */
    _updateTFAlignment(analysis) {
        const htfContext = analysis.htf_context || {};
        const alignmentScore = analysis.alignment_score || 0;
        const currentPhase = analysis.current_phase;

        // Map timeframes to their phases
        const tfMapping = {
            '1D': htfContext['1d'] || htfContext['1D'],
            '4H': htfContext['4h'] || htfContext['4H'] || currentPhase,
            '1H': htfContext['1h'] || htfContext['1H'] || currentPhase
        };

        // Update each TF row
        this._updateTFRow('tf1D', tfMapping['1D']);
        this._updateTFRow('tf4H', tfMapping['4H']);
        this._updateTFRow('tf1H', tfMapping['1H']);

        // Update overall alignment
        const overallPercent = Math.round(alignmentScore * 100);

        const overallFill = document.getElementById('overallAlignmentFill');
        const overallText = document.getElementById('overallAlignmentPercent');

        if (overallFill) {
            overallFill.style.width = `${overallPercent}%`;
            if (overallPercent >= 70) {
                overallFill.style.background = 'linear-gradient(90deg, #22c55e, #16a34a)';
            } else if (overallPercent >= 40) {
                overallFill.style.background = 'linear-gradient(90deg, #f59e0b, #d97706)';
            } else {
                overallFill.style.background = 'linear-gradient(90deg, #ef4444, #dc2626)';
            }
        }

        if (overallText) {
            overallText.textContent = `${overallPercent}%`;
            overallText.style.color = overallPercent >= 70 ? '#22c55e' :
                                      overallPercent >= 40 ? '#f59e0b' : '#ef4444';
        }
    },

    /**
     * Update a single TF alignment row
     */
    _updateTFRow(elementId, phaseData) {
        const rowEl = document.getElementById(elementId);
        if (!rowEl) return;

        const directionEl = rowEl.querySelector('.tf-direction');
        const trendEl = rowEl.querySelector('.tf-trend');
        const barFill = rowEl.querySelector('.tf-bar-fill');
        const percentEl = rowEl.querySelector('.tf-percent');

        if (!phaseData) {
            // No data available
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

        // Determine direction
        let direction = 'neutral';
        let arrow = '→';
        let trendText = 'Ranging';
        let color = '#6b7280';

        if (phaseType.includes('up') || phaseType === 'uptrend') {
            direction = 'up';
            arrow = '▲';
            trendText = 'Uptrend';
            color = '#22c55e';
        } else if (phaseType.includes('down') || phaseType === 'downtrend') {
            direction = 'down';
            arrow = '▼';
            trendText = 'Downtrend';
            color = '#ef4444';
        } else if (phaseType === 'ranging') {
            direction = 'neutral';
            arrow = '◆';
            trendText = 'Ranging';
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
     * Format price for display
     */
    _formatPrice(price) {
        if (!price || isNaN(price)) return '--';
        if (price >= 1000) return '$' + price.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
        if (price >= 1) return '$' + price.toFixed(4);
        return '$' + price.toFixed(6);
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
            
            // Update events display with structure data
            const analysis = window.deepPhaseAnalysisData;
            if (analysis) {
                this._updateEventsCard(analysis.current_phase);
            }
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
