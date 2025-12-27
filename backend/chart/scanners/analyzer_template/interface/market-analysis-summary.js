// Market Analysis Summary - Visual Analytics Controller
(function() {
    'use strict';

    let currentData = null;
    let phaseChartInstance = null;
    let swingTimelineInstance = null;

    /**
     * Initialize the market analysis summary
     */
    function init() {
        console.log('Initializing Market Analysis Summary...');

        // Load CSS
        ensureCss();

        console.log('Market Analysis Summary initialized');
    }

    /**
     * Load the HTML fragment (HTML is now inline, just setup event listeners)
     */
    async function loadFragment() {
        const container = document.getElementById('marketAnalysisSummaryContainer');
        if (!container) {
            console.error('marketAnalysisSummaryContainer not found');
            return;
        }

        // Check if already loaded
        if (container.dataset.loaded === '1') {
            console.log('Market Analysis Summary already loaded');
            return;
        }

        try {
            // HTML is now inline in market-chart.html, just mark as loaded and setup
            container.dataset.loaded = '1';

            // Setup event listeners
            setupEventListeners();

            console.log('✓ Market Analysis Summary initialized successfully');
        } catch (error) {
            console.error('Error initializing Market Analysis Summary:', error);
        }
    }

    /**
     * Ensure CSS is loaded
     */
    function ensureCss() {
        const cssPath = '../../backend/chart/scanners/analyzer_template/interface/market-analysis-summary.css';
        if (!document.querySelector(`link[href="${cssPath}"]`)) {
            const link = document.createElement('link');
            link.rel = 'stylesheet';
            link.href = cssPath;
            document.head.appendChild(link);
            console.log('Market Analysis Summary CSS loaded');
        }
    }

    /**
     * Setup event listeners for controls
     */
    function setupEventListeners() {
        // Toggle view button
        const toggleViewBtn = document.getElementById('toggleViewBtn');
        if (toggleViewBtn) {
            toggleViewBtn.addEventListener('click', handleToggleView);
        }

        // Refresh button
        const refreshBtn = document.getElementById('refreshAnalysis');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', handleRefresh);
        }

        // Minimize button
        const minimizeBtn = document.getElementById('minimizeSummary');
        if (minimizeBtn) {
            minimizeBtn.addEventListener('click', handleMinimize);
        }
    }

    /**
     * Handle refresh button click
     */
    function handleRefresh() {
        console.log('Refreshing market analysis...');
        if (currentData) {
            updateAnalysis(currentData);
        }
        // TODO: Trigger backend fetch when ready
    }

    /**
     * Handle minimize/maximize
     */
    function handleMinimize() {
        const summary = document.getElementById('marketAnalysisSummary');
        if (summary) {
            summary.classList.toggle('minimized');
        }
    }

    /**
     * Handle toggle between compact and detailed comparison view
     */
    function handleToggleView() {
        const compactView = document.querySelector('.summary-body-vibrant');
        const comparisonView = document.getElementById('comparisonView');

        if (!compactView || !comparisonView) return;

        // Toggle display
        if (comparisonView.style.display === 'none') {
            // Show comparison view
            compactView.style.display = 'none';
            comparisonView.style.display = 'block';

            // Update comparison view with current data
            if (currentData) {
                updateComparisonView(currentData);
            }
        } else {
            // Show compact view
            compactView.style.display = 'block';
            comparisonView.style.display = 'none';
        }
    }

    /**
     * Update the analysis with new data
     * @param {Object} data - Market structure data from UniversalMarketStructure.to_dict()
     */
    function updateAnalysis(data) {
        console.log('Updating Market Analysis Summary with data:', data);

        if (!data || !data.context) {
            console.error('Invalid market structure data');
            return;
        }

        currentData = data;
        const ctx = data.context;

        // Update summary text
        updateSummaryText(data.summary, ctx);

        // Update metrics bar
        updateMetricsBar(ctx);

        // Update details grid
        updateDetailsGrid(ctx, data.structure);

        console.log('Market Analysis Summary update complete');
    }

    /**
     * Render markdown bold text (**text**) as HTML
     */
    function renderMarkdown(text) {
        if (!text) return '';
        // Convert **text** to <strong>text</strong>
        return text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    }

    /**
     * Update summary text
     */
    function updateSummaryText(summary, ctx) {
        const summaryEl = document.getElementById('summaryText');
        if (!summaryEl) return;

        // Use provided summary or generate from context
        if (summary) {
            // Render markdown bold syntax
            summaryEl.innerHTML = renderMarkdown(summary);
        } else {
            // Generate summary text
            const parts = [];

            if (ctx.current_phase) {
                parts.push(`Market is in ${formatPhase(ctx.current_phase).toLowerCase()} phase`);
                if (ctx.phase_confidence) {
                    const conf = Math.round(ctx.phase_confidence * 100);
                    parts.push(`(${conf}% confidence)`);
                }
            }

            if (ctx.last_event) {
                parts.push(`with ${ctx.last_event.type} (${formatDirection(ctx.last_event.direction).toLowerCase()})`);
            }

            if (ctx.nearest_support && ctx.nearest_resistance && ctx.current_price) {
                const supDist = ((ctx.current_price - ctx.nearest_support.price) / ctx.current_price) * 100;
                const resDist = ((ctx.nearest_resistance.price - ctx.current_price) / ctx.current_price) * 100;
                parts.push(`Support at $${formatPrice(ctx.nearest_support.price)} (${supDist.toFixed(1)}% away)`);
                parts.push(`Resistance at $${formatPrice(ctx.nearest_resistance.price)} (${resDist.toFixed(1)}% away)`);
            }

            if (ctx.current_price) {
                parts.push(`Currently at $${formatPrice(ctx.current_price)}`);
            }

            summaryEl.textContent = parts.length > 0 ? parts.join('. ') + '.' : 'Analyzing market structure...';
        }
    }

    /**
     * Update metrics bar
     */
    function updateMetricsBar(ctx) {
        // Phase
        const phaseEl = document.getElementById('metricPhase');
        if (phaseEl) {
            phaseEl.textContent = formatPhase(ctx.current_phase);
            phaseEl.className = 'metric-value-vibrant phase-value ' + getPhaseClass(ctx.current_phase);
        }

        // Confidence graph
        updateConfidenceGraph(ctx.phase_confidence);

        // Direction
        const dirEl = document.getElementById('metricDirection');
        if (dirEl) {
            dirEl.textContent = formatDirection(ctx.current_direction);
            dirEl.className = 'metric-value-vibrant direction-value ' + getDirectionClass(ctx.current_direction);
        }

        // Last Event (no price)
        const eventEl = document.getElementById('metricEvent');
        if (eventEl && ctx.last_event) {
            eventEl.textContent = `${ctx.last_event.type}`;
            eventEl.className = 'metric-value-vibrant event-value ' + getDirectionClass(ctx.last_event.direction);
        } else if (eventEl) {
            eventEl.textContent = '--';
        }
    }

    /**
     * Update confidence graph visualization
     */
    function updateConfidenceGraph(confidence) {
        const confidenceBar = document.getElementById('confidenceBar');
        const confidenceText = document.getElementById('metricConfidence');

        if (!confidenceBar || !confidenceText) return;

        const percentage = Math.round(confidence * 100);
        confidenceText.textContent = percentage + '%';

        // Animate the bar width
        confidenceBar.style.width = percentage + '%';

        // Color based on confidence level
        let color;
        if (percentage >= 80) color = '#22c55e'; // Green - high confidence
        else if (percentage >= 60) color = '#3b82f6'; // Blue - medium confidence
        else if (percentage >= 40) color = '#f59e0b'; // Orange - low confidence
        else color = '#ef4444'; // Red - very low confidence

        confidenceBar.style.backgroundColor = color;
    }

    /**
     * Update details grid
     */
    function updateDetailsGrid(ctx, structure) {
        // Pattern text
        updatePatternText(structure);

        // Pattern graph
        drawPatternGraph(ctx);

        // Key Levels - Major and Minor
        updateKeyLevels(ctx, structure);

        // Last Swing - show full name
        const swingEl = document.getElementById('detailLastSwing');
        if (swingEl && ctx.last_swing) {
            const fullSwingName = formatStructureName(ctx.last_swing.structure);
            swingEl.textContent = `${fullSwingName} @ $${formatPrice(ctx.last_swing.price)}`;
        } else if (swingEl) {
            swingEl.textContent = '--';
        }

        // HTF Summary Section
        updateHTFSummary(ctx);
    }

    /**
     * Update pattern text display
     */
    function updatePatternText(structure) {
        const patternTextEl = document.getElementById('patternText');
        if (!patternTextEl) return;

        if (structure && structure.recent_pattern) {
            patternTextEl.textContent = structure.recent_pattern;
        } else {
            patternTextEl.textContent = '--';
        }
    }

    /**
     * Update key levels (major and minor)
     */
    function updateKeyLevels(ctx, structure) {
        // Get all levels if available
        const allLevels = structure && structure.all_levels ? structure.all_levels : [];

        // Find resistance levels
        const resistanceLevels = allLevels
            .filter(l => l.levelType === 'resistance' && l.price > ctx.current_price)
            .sort((a, b) => a.price - b.price); // Closest first

        // Find support levels
        const supportLevels = allLevels
            .filter(l => l.levelType === 'support' && l.price < ctx.current_price)
            .sort((a, b) => b.price - a.price); // Closest first

        // Major Resistance (strongest or nearest resistance)
        const majorResEl = document.getElementById('levelMajorResistance');
        if (majorResEl) {
            if (ctx.nearest_resistance) {
                majorResEl.textContent = '$' + formatPrice(ctx.nearest_resistance.price);
            } else if (resistanceLevels.length > 0) {
                majorResEl.textContent = '$' + formatPrice(resistanceLevels[0].price);
            } else {
                majorResEl.textContent = '--';
            }
        }

        // Minor Resistance (second nearest)
        const minorResEl = document.getElementById('levelMinorResistance');
        if (minorResEl) {
            if (resistanceLevels.length > 1) {
                minorResEl.textContent = '$' + formatPrice(resistanceLevels[1].price);
            } else {
                minorResEl.textContent = '--';
            }
        }

        // Minor Support (second nearest)
        const minorSupEl = document.getElementById('levelMinorSupport');
        if (minorSupEl) {
            if (supportLevels.length > 1) {
                minorSupEl.textContent = '$' + formatPrice(supportLevels[1].price);
            } else {
                minorSupEl.textContent = '--';
            }
        }

        // Major Support (strongest or nearest support)
        const majorSupEl = document.getElementById('levelMajorSupport');
        if (majorSupEl) {
            if (ctx.nearest_support) {
                majorSupEl.textContent = '$' + formatPrice(ctx.nearest_support.price);
            } else if (supportLevels.length > 0) {
                majorSupEl.textContent = '$' + formatPrice(supportLevels[0].price);
            } else {
                majorSupEl.textContent = '--';
            }
        }
    }

    /**
     * Update HTF summary section
     */
    function updateHTFSummary(ctx) {
        // HTF Timeframe badge
        const htfTimeframeBadge = document.getElementById('htfTimeframeBadge');
        if (htfTimeframeBadge) {
            htfTimeframeBadge.textContent = ctx.htf_timeframe || '--';
        }

        // HTF Phase
        const htfPhaseValue = document.getElementById('htfPhaseValue');
        if (htfPhaseValue) {
            if (ctx.htf_phase) {
                htfPhaseValue.textContent = formatPhase(ctx.htf_phase);
                htfPhaseValue.className = 'htf-metric-value ' + getPhaseClass(ctx.htf_phase);
            } else {
                htfPhaseValue.textContent = '--';
                htfPhaseValue.className = 'htf-metric-value';
            }
        }

        // HTF Direction
        const htfDirectionValue = document.getElementById('htfDirectionValue');
        if (htfDirectionValue) {
            if (ctx.htf_direction) {
                htfDirectionValue.textContent = formatDirection(ctx.htf_direction);
                htfDirectionValue.className = 'htf-metric-value ' + getDirectionClass(ctx.htf_direction);
            } else {
                htfDirectionValue.textContent = '--';
                htfDirectionValue.className = 'htf-metric-value';
            }
        }

        // Alignment
        const htfAlignment = document.getElementById('htfAlignment');
        if (htfAlignment) {
            const isAligned = ctx.current_direction === ctx.htf_direction;
            htfAlignment.textContent = isAligned ? 'Aligned' : 'Misaligned';
            htfAlignment.className = 'htf-metric-value alignment-badge ' + (isAligned ? 'aligned' : 'misaligned');
        }
    }

    /**
     * Draw animated pattern graph on canvas
     */
    let animationFrameId = null;
    let animationProgress = 0;

    function drawPatternGraph(ctx) {
        const canvas = document.getElementById('patternGraph');
        if (!canvas) return;

        const canvasCtx = canvas.getContext('2d');

        // Collect all swings
        const allSwings = [];
        if (ctx.recent_highs) {
            ctx.recent_highs.forEach(swing => {
                allSwings.push({ ...swing, type: 'high' });
            });
        }
        if (ctx.recent_lows) {
            ctx.recent_lows.forEach(swing => {
                allSwings.push({ ...swing, type: 'low' });
            });
        }

        if (allSwings.length === 0) {
            canvasCtx.clearRect(0, 0, canvas.width, canvas.height);
            canvasCtx.fillStyle = '#9ca3af';
            canvasCtx.font = '12px sans-serif';
            canvasCtx.textAlign = 'center';
            canvasCtx.fillText('No swing data', canvas.width / 2, canvas.height / 2);
            return;
        }

        // Sort by timestamp or index
        allSwings.sort((a, b) => (a.timestamp || 0) - (b.timestamp || 0));

        // Take last 8 swings for visualization
        const displaySwings = allSwings.slice(-8);

        // Start animation loop
        if (animationFrameId) {
            cancelAnimationFrame(animationFrameId);
        }

        animatePatternGraph(canvasCtx, canvas, displaySwings);
    }

    function animatePatternGraph(canvasCtx, canvas, swings) {
        const padding = 20;
        const width = canvas.width - 2 * padding;
        const height = canvas.height - 2 * padding;

        // Find price range
        const prices = swings.map(s => s.price);
        const minPrice = Math.min(...prices);
        const maxPrice = Math.max(...prices);
        const priceRange = maxPrice - minPrice || 1;

        function draw() {
            canvasCtx.clearRect(0, 0, canvas.width, canvas.height);

            const step = width / (swings.length - 1 || 1);

            // Draw connecting lines
            canvasCtx.lineWidth = 2;
            for (let i = 0; i < swings.length - 1; i++) {
                const swing = swings[i];
                const nextSwing = swings[i + 1];

                const x1 = padding + i * step;
                const y1 = padding + height - ((swing.price - minPrice) / priceRange) * height;
                const x2 = padding + (i + 1) * step;
                const y2 = padding + height - ((nextSwing.price - minPrice) / priceRange) * height;

                // Color based on direction
                const isUpward = nextSwing.price > swing.price;
                canvasCtx.strokeStyle = isUpward ? 'rgba(34, 197, 94, 0.4)' : 'rgba(239, 68, 68, 0.4)';

                canvasCtx.beginPath();
                canvasCtx.moveTo(x1, y1);
                canvasCtx.lineTo(x2, y2);
                canvasCtx.stroke();
            }

            // Draw points and highlight animation
            for (let i = 0; i < swings.length; i++) {
                const swing = swings[i];
                const x = padding + i * step;
                const y = padding + height - ((swing.price - minPrice) / priceRange) * height;

                // Calculate if this point should be highlighted
                const highlightIndex = Math.floor(animationProgress) % swings.length;
                const isHighlighted = i === highlightIndex;

                // Draw point
                canvasCtx.fillStyle = swing.type === 'high' ? '#22c55e' : '#ef4444';
                canvasCtx.beginPath();
                canvasCtx.arc(x, y, isHighlighted ? 6 : 4, 0, 2 * Math.PI);
                canvasCtx.fill();

                // Highlight with glow
                if (isHighlighted) {
                    canvasCtx.strokeStyle = swing.type === 'high' ? '#22c55e' : '#ef4444';
                    canvasCtx.lineWidth = 2;
                    canvasCtx.beginPath();
                    canvasCtx.arc(x, y, 10, 0, 2 * Math.PI);
                    canvasCtx.stroke();

                    // Draw label
                    canvasCtx.fillStyle = '#ffffff';
                    canvasCtx.font = 'bold 10px sans-serif';
                    canvasCtx.textAlign = 'center';
                    canvasCtx.fillText(swing.structure || '', x, y - 15);
                }
            }

            // Increment animation
            animationProgress += 0.02;

            // Continue animation
            animationFrameId = requestAnimationFrame(draw);
        }

        draw();
    }

    /**
     * Format structure abbreviation to full name
     */
    function formatStructureName(structure) {
        if (!structure) return '--';
        const nameMap = {
            'HH': 'Higher High',
            'HL': 'Higher Low',
            'LH': 'Lower High',
            'LL': 'Lower Low',
            'EH': 'Equal High',
            'EL': 'Equal Low',
            'H': 'High',
            'L': 'Low'
        };
        return nameMap[structure] || structure;
    }

    /**
     * Update comparison view with HTF and LTF data
     */
    function updateComparisonView(data) {
        console.log('Updating comparison view with data:', data);

        if (!data || !data.context) {
            console.error('Invalid data for comparison view');
            return;
        }

        const ctx = data.context;
        const structure = data.structure || {};

        // Update HTF column
        updateHTFColumn(ctx, structure);

        // Update LTF column
        updateLTFColumn(ctx, structure, data);

        // Update alignment section
        updateAlignmentSection(ctx);
    }

    /**
     * Update HTF column in comparison view
     */
    function updateHTFColumn(ctx, structure) {
        // HTF Badge
        const htfBadge = document.getElementById('htfBadgeDetailed');
        if (htfBadge) {
            htfBadge.textContent = ctx.htf_timeframe || '--';
        }

        // HTF Summary Text (generate from HTF data)
        const htfSummary = document.getElementById('htfSummaryText');
        if (htfSummary) {
            htfSummary.textContent = generateHTFSummary(ctx);
        }

        // HTF Phase
        const htfPhase = document.getElementById('htfPhaseDetailed');
        if (htfPhase) {
            htfPhase.textContent = formatPhase(ctx.htf_phase);
            htfPhase.className = 'tf-metric-value ' + getPhaseClass(ctx.htf_phase);
        }

        // HTF Direction
        const htfDirection = document.getElementById('htfDirectionDetailed');
        if (htfDirection) {
            htfDirection.textContent = formatDirection(ctx.htf_direction);
            htfDirection.className = 'tf-metric-value ' + getDirectionClass(ctx.htf_direction);
        }

        // HTF Pattern (would need HTF structure data - placeholder for now)
        const htfPattern = document.getElementById('htfPatternDetailed');
        if (htfPattern) {
            htfPattern.textContent = ctx.htf_pattern || '--';
        }

        // HTF Levels (would need HTF levels data - using placeholders)
        updateHTFLevels(ctx);

        // HTF Last Event
        const htfEventType = document.getElementById('htfEventTypeDetailed');
        const htfEventDetails = document.getElementById('htfEventDetailsDetailed');
        if (htfEventType && htfEventDetails) {
            if (ctx.htf_last_event) {
                htfEventType.textContent = ctx.htf_last_event.type || '--';
                htfEventDetails.textContent = `${formatDirection(ctx.htf_last_event.direction)} @ $${formatPrice(ctx.htf_last_event.trigger_price || 0)}`;
            } else {
                htfEventType.textContent = 'No Recent Event';
                htfEventDetails.textContent = '--';
            }
        }
    }

    /**
     * Update LTF column in comparison view
     */
    function updateLTFColumn(ctx, structure, data) {
        // LTF Badge
        const ltfBadge = document.getElementById('ltfBadgeDetailed');
        if (ltfBadge) {
            ltfBadge.textContent = ctx.timeframe || '--';
        }

        // LTF Summary Text
        const ltfSummary = document.getElementById('ltfSummaryText');
        if (ltfSummary) {
            if (data.summary) {
                ltfSummary.innerHTML = renderMarkdown(data.summary);
            } else {
                ltfSummary.textContent = 'No summary available';
            }
        }

        // LTF Phase
        const ltfPhase = document.getElementById('ltfPhaseDetailed');
        if (ltfPhase) {
            ltfPhase.textContent = formatPhase(ctx.current_phase);
            ltfPhase.className = 'tf-metric-value ' + getPhaseClass(ctx.current_phase);
        }

        // LTF Direction
        const ltfDirection = document.getElementById('ltfDirectionDetailed');
        if (ltfDirection) {
            ltfDirection.textContent = formatDirection(ctx.current_direction);
            ltfDirection.className = 'tf-metric-value ' + getDirectionClass(ctx.current_direction);
        }

        // LTF Pattern
        const ltfPattern = document.getElementById('ltfPatternDetailed');
        if (ltfPattern) {
            ltfPattern.textContent = structure.recent_pattern || '--';
        }

        // LTF Levels
        updateLTFLevels(ctx, structure);

        // LTF Last Event
        const ltfEventType = document.getElementById('ltfEventTypeDetailed');
        const ltfEventDetails = document.getElementById('ltfEventDetailsDetailed');
        if (ltfEventType && ltfEventDetails) {
            if (ctx.last_event) {
                ltfEventType.textContent = ctx.last_event.type || '--';
                ltfEventDetails.textContent = `${formatDirection(ctx.last_event.direction)} @ $${formatPrice(ctx.last_event.trigger_price || 0)}`;
            } else {
                ltfEventType.textContent = 'No Recent Event';
                ltfEventDetails.textContent = '--';
            }
        }

        // LTF Volatility & Volume
        updateLTFMarketConditions(data);
    }

    /**
     * Generate HTF summary text
     */
    function generateHTFSummary(ctx) {
        const parts = [];

        if (ctx.htf_phase) {
            parts.push(`HTF is in ${formatPhase(ctx.htf_phase).toLowerCase()}`);
        }

        if (ctx.htf_direction && ctx.htf_direction !== 'neutral') {
            parts.push(`with ${formatDirection(ctx.htf_direction).toLowerCase()} bias`);
        }

        return parts.length > 0 ? parts.join(' ') + '.' : 'HTF data not available';
    }

    /**
     * Update HTF levels in comparison view
     */
    function updateHTFLevels(ctx) {
        // Note: Would need HTF-specific level data from backend
        // For now using placeholders
        const htfMajorRes = document.getElementById('htfMajorResDetailed');
        const htfMinorRes = document.getElementById('htfMinorResDetailed');
        const htfMinorSup = document.getElementById('htfMinorSupDetailed');
        const htfMajorSup = document.getElementById('htfMajorSupDetailed');

        if (htfMajorRes) htfMajorRes.textContent = '--';
        if (htfMinorRes) htfMinorRes.textContent = '--';
        if (htfMinorSup) htfMinorSup.textContent = '--';
        if (htfMajorSup) htfMajorSup.textContent = '--';
    }

    /**
     * Update LTF levels in comparison view
     */
    function updateLTFLevels(ctx, structure) {
        const allLevels = structure && structure.all_levels ? structure.all_levels : [];

        // Find resistance levels
        const resistanceLevels = allLevels
            .filter(l => l.levelType === 'resistance' && l.price > ctx.current_price)
            .sort((a, b) => a.price - b.price);

        // Find support levels
        const supportLevels = allLevels
            .filter(l => l.levelType === 'support' && l.price < ctx.current_price)
            .sort((a, b) => b.price - a.price);

        // Major Resistance
        const ltfMajorRes = document.getElementById('ltfMajorResDetailed');
        if (ltfMajorRes) {
            if (ctx.nearest_resistance) {
                ltfMajorRes.textContent = '$' + formatPrice(ctx.nearest_resistance.price);
            } else if (resistanceLevels.length > 0) {
                ltfMajorRes.textContent = '$' + formatPrice(resistanceLevels[0].price);
            } else {
                ltfMajorRes.textContent = '--';
            }
        }

        // Minor Resistance
        const ltfMinorRes = document.getElementById('ltfMinorResDetailed');
        if (ltfMinorRes) {
            if (resistanceLevels.length > 1) {
                ltfMinorRes.textContent = '$' + formatPrice(resistanceLevels[1].price);
            } else {
                ltfMinorRes.textContent = '--';
            }
        }

        // Minor Support
        const ltfMinorSup = document.getElementById('ltfMinorSupDetailed');
        if (ltfMinorSup) {
            if (supportLevels.length > 1) {
                ltfMinorSup.textContent = '$' + formatPrice(supportLevels[1].price);
            } else {
                ltfMinorSup.textContent = '--';
            }
        }

        // Major Support
        const ltfMajorSup = document.getElementById('ltfMajorSupDetailed');
        if (ltfMajorSup) {
            if (ctx.nearest_support) {
                ltfMajorSup.textContent = '$' + formatPrice(ctx.nearest_support.price);
            } else if (supportLevels.length > 0) {
                ltfMajorSup.textContent = '$' + formatPrice(supportLevels[0].price);
            } else {
                ltfMajorSup.textContent = '--';
            }
        }
    }

    /**
     * Update LTF market conditions (volatility & volume)
     */
    function updateLTFMarketConditions(data) {
        const volatilityEl = document.getElementById('ltfVolatilityDetailed');
        const volumeEl = document.getElementById('ltfVolumeDetailed');

        if (volatilityEl) {
            // Check if volatility data exists in the data object
            if (data.volatility) {
                volatilityEl.textContent = data.volatility.level || '--';
                volatilityEl.className = 'tf-metric-value ' + (data.volatility.class || '');
            } else {
                volatilityEl.textContent = '--';
            }
        }

        if (volumeEl) {
            // Check if volume data exists in the data object
            if (data.volume) {
                volumeEl.textContent = data.volume.level || '--';
                volumeEl.className = 'tf-metric-value ' + (data.volume.class || '');
            } else {
                volumeEl.textContent = '--';
            }
        }
    }

    /**
     * Update alignment section with scoring
     */
    function updateAlignmentSection(ctx) {
        // Calculate alignment scores
        const phaseMatch = ctx.htf_phase && ctx.current_phase && ctx.htf_phase === ctx.current_phase;
        const directionMatch = ctx.htf_direction && ctx.current_direction && ctx.htf_direction === ctx.current_direction;

        // Phase alignment
        const phaseScore = phaseMatch ? 100 : 0;
        updateAlignmentBar('phaseAlignmentBar', 'phaseAlignmentValue', phaseScore);

        // Direction alignment
        const directionScore = directionMatch ? 100 : 0;
        updateAlignmentBar('directionAlignmentBar', 'directionAlignmentValue', directionScore);

        // Overall alignment (weighted: 40% phase + 60% direction)
        const overallScore = Math.round(phaseScore * 0.4 + directionScore * 0.6);
        updateAlignmentBar('overallAlignmentBar', 'overallAlignmentValue', overallScore);

        // Update alignment score badge
        const scoreBadge = document.getElementById('alignmentScoreBadge');
        if (scoreBadge) {
            scoreBadge.textContent = overallScore + '%';
        }

        // Update alignment conclusion
        const conclusion = document.getElementById('alignmentConclusion');
        if (conclusion) {
            conclusion.innerHTML = generateAlignmentConclusion(phaseMatch, directionMatch, overallScore);
        }
    }

    /**
     * Update alignment bar and value
     */
    function updateAlignmentBar(barId, valueId, score) {
        const bar = document.getElementById(barId);
        const value = document.getElementById(valueId);

        if (bar) {
            bar.style.width = score + '%';

            // Color based on score
            if (score >= 80) {
                bar.style.background = 'linear-gradient(90deg, #22c55e 0%, #16a34a 100%)';
            } else if (score >= 50) {
                bar.style.background = 'linear-gradient(90deg, #f59e0b 0%, #d97706 100%)';
            } else {
                bar.style.background = 'linear-gradient(90deg, #ef4444 0%, #dc2626 100%)';
            }
        }

        if (value) {
            value.textContent = score === 100 ? 'Matched' : score === 0 ? 'Mismatched' : score + '%';
        }
    }

    /**
     * Generate alignment conclusion text
     */
    function generateAlignmentConclusion(phaseMatch, directionMatch, overallScore) {
        const parts = [];

        if (overallScore >= 80) {
            parts.push('<strong>Strong Alignment</strong>: HTF and LTF are well aligned.');
        } else if (overallScore >= 50) {
            parts.push('<strong>Partial Alignment</strong>: HTF and LTF show some alignment.');
        } else {
            parts.push('<strong>Low Alignment</strong>: HTF and LTF are diverging.');
        }

        if (phaseMatch && directionMatch) {
            parts.push('Both phase and direction are in sync, suggesting a strong trend continuation setup.');
        } else if (phaseMatch && !directionMatch) {
            parts.push('Phase matches but direction differs - potential transition or reversal in progress.');
        } else if (!phaseMatch && directionMatch) {
            parts.push('Direction matches but phase differs - LTF may be forming new phase within HTF trend.');
        } else {
            parts.push('Neither phase nor direction match - exercise caution as timeframes are misaligned.');
        }

        return parts.join(' ');
    }

    /**
     * Update quick stats bar
     */
    function updateQuickStats(ctx) {
        const phaseEl = document.getElementById('quickPhase');
        const directionEl = document.getElementById('quickDirection');
        const confidenceEl = document.getElementById('quickConfidence');
        const timeframeEl = document.getElementById('quickTimeframe');

        if (phaseEl) {
            phaseEl.textContent = formatPhase(ctx.current_phase);
            phaseEl.className = 'stat-value ' + getPhaseClass(ctx.current_phase);
        }

        if (directionEl) {
            directionEl.textContent = formatDirection(ctx.current_direction);
            directionEl.className = 'stat-value ' + getDirectionClass(ctx.current_direction);
        }

        if (confidenceEl) {
            const confidence = Math.round(ctx.phase_confidence * 100);
            confidenceEl.textContent = confidence + '%';
        }

        if (timeframeEl) {
            timeframeEl.textContent = ctx.timeframe || '--';
        }
    }

    /**
     * Update phase confidence chart (doughnut chart)
     */
    function updatePhaseChart(ctx) {
        const canvas = document.getElementById('phaseChart');
        if (!canvas) return;

        const chartCtx = canvas.getContext('2d');
        const confidence = ctx.phase_confidence || 0;

        // Clear previous chart
        if (phaseChartInstance) {
            chartCtx.clearRect(0, 0, canvas.width, canvas.height);
        }

        // Draw doughnut chart
        const centerX = canvas.width / 2;
        const centerY = canvas.height / 2;
        const radius = 70;
        const lineWidth = 20;

        // Background arc
        chartCtx.beginPath();
        chartCtx.arc(centerX, centerY, radius, 0, 2 * Math.PI);
        chartCtx.strokeStyle = 'rgba(255, 255, 255, 0.1)';
        chartCtx.lineWidth = lineWidth;
        chartCtx.stroke();

        // Confidence arc
        const endAngle = -Math.PI / 2 + (2 * Math.PI * confidence);
        chartCtx.beginPath();
        chartCtx.arc(centerX, centerY, radius, -Math.PI / 2, endAngle);
        chartCtx.strokeStyle = getConfidenceColor(confidence);
        chartCtx.lineWidth = lineWidth;
        chartCtx.stroke();

        // Center text
        chartCtx.fillStyle = '#e1e4e8';
        chartCtx.font = 'bold 32px sans-serif';
        chartCtx.textAlign = 'center';
        chartCtx.textBaseline = 'middle';
        chartCtx.fillText(Math.round(confidence * 100) + '%', centerX, centerY);

        // Phase label
        chartCtx.fillStyle = '#6b7280';
        chartCtx.font = '12px sans-serif';
        chartCtx.fillText(formatPhase(ctx.current_phase), centerX, centerY + 30);
    }

    /**
     * Get color based on confidence level
     */
    function getConfidenceColor(confidence) {
        if (confidence >= 0.8) return '#22c55e';
        if (confidence >= 0.6) return '#eab308';
        if (confidence >= 0.4) return '#f97316';
        return '#ef4444';
    }

    /**
     * Update price position visual
     */
    function updatePricePosition(ctx) {
        const currentPriceEl = document.getElementById('currentPriceValue');
        const resistanceLevelEl = document.getElementById('resistanceLevel');
        const resistanceDistEl = document.getElementById('resistanceDist');
        const supportLevelEl = document.getElementById('supportLevel');
        const supportDistEl = document.getElementById('supportDist');

        if (currentPriceEl) {
            currentPriceEl.textContent = '$' + formatPrice(ctx.current_price);
        }

        if (ctx.nearest_resistance) {
            const res = ctx.nearest_resistance;
            if (resistanceLevelEl) {
                resistanceLevelEl.textContent = '$' + formatPrice(res.price);
            }
            if (resistanceDistEl) {
                const dist = ((res.price - ctx.current_price) / ctx.current_price) * 100;
                resistanceDistEl.textContent = '+' + dist.toFixed(2) + '%';
            }
        } else {
            if (resistanceLevelEl) resistanceLevelEl.textContent = '--';
            if (resistanceDistEl) resistanceDistEl.textContent = '--';
        }

        if (ctx.nearest_support) {
            const sup = ctx.nearest_support;
            if (supportLevelEl) {
                supportLevelEl.textContent = '$' + formatPrice(sup.price);
            }
            if (supportDistEl) {
                const dist = ((ctx.current_price - sup.price) / ctx.current_price) * 100;
                supportDistEl.textContent = '-' + dist.toFixed(2) + '%';
            }
        } else {
            if (supportLevelEl) supportLevelEl.textContent = '--';
            if (supportDistEl) supportDistEl.textContent = '--';
        }
    }

    /**
     * Update structure pattern display
     */
    function updateStructurePattern(ctx, structure) {
        const patternEl = document.getElementById('patternDisplay');
        const highsListEl = document.getElementById('recentHighsList');
        const lowsListEl = document.getElementById('recentLowsList');

        // Update pattern
        if (patternEl && structure && structure.recent_pattern) {
            patternEl.textContent = structure.recent_pattern;
        } else if (patternEl) {
            patternEl.textContent = '--';
        }

        // Update highs
        if (highsListEl) {
            if (ctx.recent_highs && ctx.recent_highs.length > 0) {
                highsListEl.innerHTML = ctx.recent_highs.slice(-3).map(swing =>
                    `<div class="swing-item ${getStructureClass(swing.structure)}">
                        <span class="swing-structure">${swing.structure}</span>
                        <span class="swing-price">$${formatPrice(swing.price)}</span>
                    </div>`
                ).join('');
            } else {
                highsListEl.textContent = '--';
            }
        }

        // Update lows
        if (lowsListEl) {
            if (ctx.recent_lows && ctx.recent_lows.length > 0) {
                lowsListEl.innerHTML = ctx.recent_lows.slice(-3).map(swing =>
                    `<div class="swing-item ${getStructureClass(swing.structure)}">
                        <span class="swing-structure">${swing.structure}</span>
                        <span class="swing-price">$${formatPrice(swing.price)}</span>
                    </div>`
                ).join('');
            } else {
                lowsListEl.textContent = '--';
            }
        }
    }

    /**
     * Update HTF context
     */
    function updateHTFContext(ctx) {
        const timeframeEl = document.getElementById('htfTimeframeValue');
        const phaseEl = document.getElementById('htfPhaseValue');
        const directionEl = document.getElementById('htfDirectionValue');
        const alignmentEl = document.getElementById('alignmentStatus');

        if (timeframeEl) {
            timeframeEl.textContent = ctx.htf_timeframe || '--';
        }

        if (phaseEl) {
            if (ctx.htf_phase) {
                phaseEl.textContent = formatPhase(ctx.htf_phase);
                phaseEl.className = 'htf-value phase-badge ' + getPhaseClass(ctx.htf_phase);
            } else {
                phaseEl.textContent = '--';
                phaseEl.className = 'htf-value phase-badge';
            }
        }

        if (directionEl) {
            if (ctx.htf_direction) {
                directionEl.textContent = formatDirection(ctx.htf_direction);
                directionEl.className = 'htf-value direction-badge ' + getDirectionClass(ctx.htf_direction);
            } else {
                directionEl.textContent = '--';
                directionEl.className = 'htf-value direction-badge';
            }
        }

        // Calculate alignment
        if (alignmentEl) {
            const isAligned = ctx.current_direction === ctx.htf_direction &&
                             ctx.current_phase === ctx.htf_phase;
            alignmentEl.textContent = isAligned ? 'Aligned' : 'Misaligned';
            alignmentEl.className = 'alignment-status ' + (isAligned ? 'aligned' : 'misaligned');
        }
    }

    /**
     * Update last event display
     */
    function updateLastEvent(ctx) {
        const typeEl = document.getElementById('eventType');
        const directionEl = document.getElementById('eventDirection');
        const priceEl = document.getElementById('eventPrice');
        const brokenLevelEl = document.getElementById('eventBrokenLevel');

        if (!ctx.last_event) {
            if (typeEl) typeEl.textContent = 'No Recent Event';
            if (directionEl) directionEl.textContent = '--';
            if (priceEl) priceEl.textContent = '--';
            if (brokenLevelEl) brokenLevelEl.textContent = '--';
            return;
        }

        const event = ctx.last_event;

        if (typeEl) {
            typeEl.textContent = event.type || '--';
        }

        if (directionEl) {
            directionEl.textContent = formatDirection(event.direction);
            directionEl.className = 'event-value direction-badge ' + getDirectionClass(event.direction);
        }

        if (priceEl && event.trigger_price) {
            priceEl.textContent = '$' + formatPrice(event.trigger_price);
        } else if (priceEl) {
            priceEl.textContent = '--';
        }

        if (brokenLevelEl && event.broken_level) {
            brokenLevelEl.textContent = '$' + formatPrice(event.broken_level);
        } else if (brokenLevelEl) {
            brokenLevelEl.textContent = '--';
        }
    }

    /**
     * Update swing timeline chart
     */
    function updateSwingTimeline(ctx) {
        const canvas = document.getElementById('swingTimeline');
        if (!canvas) return;

        const chartCtx = canvas.getContext('2d');
        chartCtx.clearRect(0, 0, canvas.width, canvas.height);

        // Combine and sort swings by timestamp
        const allSwings = [];
        if (ctx.recent_highs) {
            ctx.recent_highs.forEach(swing => {
                allSwings.push({ ...swing, type: 'high' });
            });
        }
        if (ctx.recent_lows) {
            ctx.recent_lows.forEach(swing => {
                allSwings.push({ ...swing, type: 'low' });
            });
        }

        if (allSwings.length === 0) {
            chartCtx.fillStyle = '#6b7280';
            chartCtx.font = '14px sans-serif';
            chartCtx.textAlign = 'center';
            chartCtx.fillText('No swing data available', canvas.width / 2, canvas.height / 2);
            return;
        }

        allSwings.sort((a, b) => (a.timestamp || 0) - (b.timestamp || 0));

        // Draw timeline
        const padding = 40;
        const width = canvas.width - 2 * padding;
        const height = canvas.height - 2 * padding;
        const baseY = padding + height / 2;

        // Find price range
        const prices = allSwings.map(s => s.price);
        const minPrice = Math.min(...prices);
        const maxPrice = Math.max(...prices);
        const priceRange = maxPrice - minPrice || 1;

        // Draw baseline
        chartCtx.strokeStyle = 'rgba(255, 255, 255, 0.1)';
        chartCtx.lineWidth = 1;
        chartCtx.beginPath();
        chartCtx.moveTo(padding, baseY);
        chartCtx.lineTo(canvas.width - padding, baseY);
        chartCtx.stroke();

        // Draw swings
        const step = width / (allSwings.length - 1 || 1);
        chartCtx.lineWidth = 2;

        for (let i = 0; i < allSwings.length; i++) {
            const swing = allSwings[i];
            const x = padding + i * step;
            const normalizedPrice = (swing.price - minPrice) / priceRange;
            const y = baseY - (normalizedPrice - 0.5) * height * 0.8;

            // Draw line to previous swing
            if (i > 0) {
                const prevSwing = allSwings[i - 1];
                const prevX = padding + (i - 1) * step;
                const prevNormalizedPrice = (prevSwing.price - minPrice) / priceRange;
                const prevY = baseY - (prevNormalizedPrice - 0.5) * height * 0.8;

                chartCtx.strokeStyle = swing.type === 'high' ?
                    'rgba(34, 197, 94, 0.5)' : 'rgba(239, 68, 68, 0.5)';
                chartCtx.beginPath();
                chartCtx.moveTo(prevX, prevY);
                chartCtx.lineTo(x, y);
                chartCtx.stroke();
            }

            // Draw point
            chartCtx.fillStyle = swing.type === 'high' ? '#22c55e' : '#ef4444';
            chartCtx.beginPath();
            chartCtx.arc(x, y, 5, 0, 2 * Math.PI);
            chartCtx.fill();

            // Draw structure label
            chartCtx.fillStyle = '#e1e4e8';
            chartCtx.font = 'bold 10px sans-serif';
            chartCtx.textAlign = 'center';
            chartCtx.fillText(swing.structure || '', x, y - 15);
        }
    }

    // ========== Formatting Helpers ==========

    function formatPhase(phase) {
        if (!phase) return '--';
        const map = {
            'uptrend': 'Uptrend',
            'downtrend': 'Downtrend',
            'pre_uptrend': 'Pre-Uptrend',
            'pre_downtrend': 'Pre-Downtrend',
            'ranging': 'Ranging',
            'transition': 'Transition',
            'unknown': 'Unknown'
        };
        return map[phase] || phase;
    }

    function formatDirection(direction) {
        if (!direction) return '--';
        const map = {
            'bullish': 'Bullish',
            'bearish': 'Bearish',
            'neutral': 'Neutral'
        };
        return map[direction] || direction;
    }

    function formatPrice(price) {
        if (price >= 1000) {
            return price.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
        } else if (price >= 1) {
            return price.toFixed(2);
        } else if (price >= 0.01) {
            return price.toFixed(4);
        } else {
            return price.toFixed(8);
        }
    }

    function getPhaseClass(phase) {
        if (!phase) return '';
        const map = {
            'uptrend': 'bullish',
            'downtrend': 'bearish',
            'pre_uptrend': 'bullish',
            'pre_downtrend': 'bearish',
            'ranging': 'neutral',
            'transition': 'neutral',
            'unknown': 'neutral'
        };
        return map[phase] || '';
    }

    function getDirectionClass(direction) {
        if (!direction) return '';
        const map = {
            'bullish': 'bullish',
            'bearish': 'bearish',
            'neutral': 'neutral'
        };
        return map[direction] || '';
    }

    function getStructureClass(structure) {
        if (!structure) return '';
        const map = {
            'HH': 'bullish',
            'HL': 'bullish',
            'LH': 'bearish',
            'LL': 'bearish',
            'EH': 'neutral',
            'EL': 'neutral',
            'H': 'neutral',
            'L': 'neutral'
        };
        return map[structure] || '';
    }

    // ========== Public API ==========

    window.marketAnalysisSummary = {
        init,
        loadFragment,
        updateAnalysis
    };

    // Auto-initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

})();
