/**
 * Universal Structure Pipeline - Client Render
 * 
 * Client-side renderer with smooth animations and polished visuals
 * Designed for end-user experience with clean, non-intrusive overlays
 */

/**
 * Drawing configuration - controls which elements are rendered on the chart
 * Set these values to enable/disable specific structure drawings
 */
const STRUCTURE_DRAW_CONFIG = {
    // Main structure elements
    swings: true,           // LTF swing zig-zag lines
    htfSwings: true,        // HTF swing zig-zag (background)
    events: true,           // BOS/CHoCH labels
    phases: true,           // Phase background rectangles
    keyLevels: true,        // Support/Resistance levels
    
    // Master toggle - if false, nothing renders regardless of above settings
    enabled: true
};

/**
 * Enable all structure drawings
 */
function enableAllStructureDrawings() {
    STRUCTURE_DRAW_CONFIG.swings = true;
    STRUCTURE_DRAW_CONFIG.htfSwings = true;
    STRUCTURE_DRAW_CONFIG.events = true;
    STRUCTURE_DRAW_CONFIG.phases = true;
    STRUCTURE_DRAW_CONFIG.keyLevels = true;
    STRUCTURE_DRAW_CONFIG.enabled = true;
    console.log('[Structure-Client] All drawings enabled');
}

/**
 * Disable all structure drawings
 */
function disableAllStructureDrawings() {
    STRUCTURE_DRAW_CONFIG.swings = false;
    STRUCTURE_DRAW_CONFIG.htfSwings = false;
    STRUCTURE_DRAW_CONFIG.events = false;
    STRUCTURE_DRAW_CONFIG.phases = false;
    STRUCTURE_DRAW_CONFIG.keyLevels = false;
    STRUCTURE_DRAW_CONFIG.enabled = false;
    console.log('[Structure-Client] All drawings disabled');
}

/**
 * Enable specific structure drawings
 * @param {Object} config - Object with keys matching STRUCTURE_DRAW_CONFIG
 */
function enableStructureDrawings(config = {}) {
    if (config.swings !== undefined) STRUCTURE_DRAW_CONFIG.swings = config.swings;
    if (config.htfSwings !== undefined) STRUCTURE_DRAW_CONFIG.htfSwings = config.htfSwings;
    if (config.events !== undefined) STRUCTURE_DRAW_CONFIG.events = config.events;
    if (config.phases !== undefined) STRUCTURE_DRAW_CONFIG.phases = config.phases;
    if (config.keyLevels !== undefined) STRUCTURE_DRAW_CONFIG.keyLevels = config.keyLevels;
    if (config.enabled !== undefined) STRUCTURE_DRAW_CONFIG.enabled = config.enabled;
    console.log('[Structure-Client] Drawing config updated:', STRUCTURE_DRAW_CONFIG);
}

/**
 * Get current drawing configuration
 * @returns {Object} Current drawing configuration
 */
function getStructureDrawConfig() {
    return { ...STRUCTURE_DRAW_CONFIG };
}

/**
 * Animation configuration for client renders
 */
const CLIENT_ANIMATION = {
    duration: 400,
    stagger: 50,
    lineDuration: 300,  // Duration for each line segment
    lineStagger: 80,    // Delay between sequential line segments
    easing: 'ease-out',
    fadeIn: { opacity: { from: 0, to: 1 } },
    slideIn: { transform: { from: 'translateY(10px)', to: 'translateY(0)' } },
    scaleIn: { transform: { from: 'scale(0.8)', to: 'scale(1)' } }
};

// Track animation state to handle interruptions
let currentAnimationId = 0;
let activeAnimations = new Set();

/**
 * Color palette for client renders (softer, more accessible colors)
 */
const CLIENT_COLORS = {
    bullish: {
        primary: '#10b981',      // Emerald green
        secondary: 'rgba(16, 185, 129, 0.2)',
        text: '#10b981'
    },
    bearish: {
        primary: '#ef4444',      // Red
        secondary: 'rgba(239, 68, 68, 0.2)',
        text: '#ef4444'
    },
    neutral: {
        primary: '#6b7280',      // Gray
        secondary: 'rgba(107, 114, 128, 0.2)',
        text: '#6b7280'
    },
    bos: {
        bullish: '#22c55e',
        bearish: '#ef4444'
    },
    choch: {
        bullish: '#3b82f6',      // Blue for reversal
        bearish: '#f59e0b'       // Orange for reversal
    },
    phases: {
        uptrend: 'rgba(16, 185, 129, 0.45)',      // More visible green
        pre_uptrend: 'rgba(16, 185, 129, 0.25)',  // Lower opacity green
        downtrend: 'rgba(239, 68, 68, 0.45)',     // More visible red
        pre_downtrend: 'rgba(239, 68, 68, 0.25)', // Lower opacity red
        ranging: 'rgba(147, 197, 253, 0.40)',     // More visible blue
        transition: 'rgba(156, 163, 175, 0.35)'   // More visible gray
    },
    phaseBorders: {
        uptrend: 'rgba(16, 185, 129, 0.8)',
        pre_uptrend: 'rgba(16, 185, 129, 0.5)',
        downtrend: 'rgba(239, 68, 68, 0.8)',
        pre_downtrend: 'rgba(239, 68, 68, 0.5)',
        ranging: 'rgba(147, 197, 253, 0.7)',
        transition: 'rgba(156, 163, 175, 0.6)'
    },
    levels: {
        resistance: '#ef4444',
        support: '#22c55e',
        structural_high: '#f59e0b',
        structural_low: '#3b82f6'
    }
};

/**
 * Helper: normalize various timestamp formats to milliseconds
 */
function normalizeTimestampClient(ts) {
    if (ts instanceof Date) return ts.getTime();
    if (typeof ts === 'number') return ts > 1e12 ? ts : ts * 1000;
    const parsed = Date.parse(ts);
    if (!isNaN(parsed)) return parsed;
    return NaN;
}

/**
 * Apply enter animation to D3 selection
 */
function animateEnter(selection, delay = 0) {
    return selection
        .attr('opacity', 0)
        .transition()
        .duration(CLIENT_ANIMATION.duration)
        .delay(delay)
        .ease(d3.easeQuadOut)
        .attr('opacity', 1);
}

/**
 * Apply staggered enter animation to group of elements
 */
function animateStaggered(selection, baseDelay = 0) {
    return selection
        .attr('opacity', 0)
        .transition()
        .duration(CLIENT_ANIMATION.duration)
        .delay((d, i) => baseDelay + i * CLIENT_ANIMATION.stagger)
        .ease(d3.easeQuadOut)
        .attr('opacity', 1);
}

/**
 * Get price range (high/low) for candles within a time range
 */
function getPriceRangeForPhase(chartData, startMs, endMs) {
    if (!chartData || !chartData.x || chartData.x.length === 0) {
        return null;
    }

    let minPrice = Infinity;
    let maxPrice = -Infinity;
    let foundCandles = false;

    for (let i = 0; i < chartData.x.length; i++) {
        const candleTime = normalizeTimestampClient(chartData.x[i]);
        
        if (candleTime >= startMs && candleTime <= endMs) {
            foundCandles = true;
            const high = chartData.high[i];
            const low = chartData.low[i];
            
            if (typeof high === 'number' && high > maxPrice) maxPrice = high;
            if (typeof low === 'number' && low < minPrice) minPrice = low;
        }
    }

    if (!foundCandles || minPrice === Infinity || maxPrice === -Infinity) {
        return null;
    }

    // Add small padding (2% of range) to make the highlight slightly larger than candles
    const range = maxPrice - minPrice;
    const padding = range * 0.02;
    
    return {
        high: maxPrice + padding,
        low: minPrice - padding
    };
}

/**
 * Render phase rectangles with fade-in animation
 * Height is restricted to the price range within each phase
 */
function renderPhaseRectanglesClient(group, phases, xScale, yScale, chartData) {
    if (!phases || phases.length === 0) return null;

    const phasesLayer = group.append('g').attr('class', 'client-phases-layer');

    phases.forEach((phase, index) => {
        const rawPhase = (phase.label || phase.phase || '').toString();
        const phaseName = rawPhase.replace(/^Phase\./, '').toLowerCase();

        const startMs = normalizeTimestampClient(phase.start_timestamp);
        if (isNaN(startMs)) return;

        let endMs = normalizeTimestampClient(phase.end_timestamp);
        // If no end timestamp, extend to a reasonable future point
        if (isNaN(endMs)) {
            const xDomain = xScale.domain();
            const domainEndMs = xDomain?.[1] instanceof Date ? xDomain[1].getTime() : NaN;
            endMs = !isNaN(domainEndMs) ? domainEndMs : startMs + 86400000; // Default to +1 day
        }

        // Calculate price range for this phase from chart data
        const priceRange = getPriceRangeForPhase(chartData, startMs, endMs);
        
        // Fall back to full chart height if no price data found
        let yTop, yBottom, height;
        if (priceRange) {
            yTop = yScale(priceRange.high);
            yBottom = yScale(priceRange.low);
            height = Math.abs(yBottom - yTop);
        } else {
            const yRange = yScale.range();
            yTop = Math.min(...yRange);
            yBottom = Math.max(...yRange);
            height = yBottom - yTop;
        }

        // Don't clamp - render full phase extent so it persists during zoom/pan
        const x0 = xScale(new Date(startMs));
        const x1 = xScale(new Date(endMs));
        const width = Math.max(1, x1 - x0);

        const fill = CLIENT_COLORS.phases[phaseName] || CLIENT_COLORS.phases.transition;
        const stroke = CLIENT_COLORS.phaseBorders[phaseName] || CLIENT_COLORS.phaseBorders.transition;

        const phaseGroup = phasesLayer.append('g').attr('class', 'client-phase-group');

        const rect = phaseGroup.append('rect')
            .attr('class', 'client-phase-rect')
            .attr('x', x0)
            .attr('y', yTop)
            .attr('width', width)
            .attr('height', height)
            .attr('fill', fill)
            .attr('stroke', stroke)
            .attr('stroke-width', 1.5)
            .attr('rx', 4)  // Rounded corners
            .style('pointer-events', 'none')
            .attr('data-start-ms', startMs)
            .attr('data-end-ms', endMs)
            .attr('data-is-active', phase.is_active ? 'true' : 'false')
            .attr('data-high', priceRange ? priceRange.high : '')
            .attr('data-low', priceRange ? priceRange.low : '');

        animateEnter(rect, index * 30);

        // Add phase label
        const labelText = phaseName.toUpperCase();
        const labelPadding = { x: 8, y: 6 };
        const labelX = x0 + labelPadding.x;
        const labelY = yTop + labelPadding.y + 12;

        // Only show label if there's enough space
        if (width > 60 && height > 20) {
            // Label background
            const textWidth = labelText.length * 7 + 10;
            const labelBg = phaseGroup.append('rect')
                .attr('class', 'client-phase-label-bg')
                .attr('x', labelX - 4)
                .attr('y', labelY - 14)
                .attr('width', textWidth)
                .attr('height', 18)
                .attr('fill', 'rgba(0, 0, 0, 0.75)')
                .attr('stroke', stroke)
                .attr('stroke-width', 1)
                .attr('rx', 3)
                .style('pointer-events', 'none');

            // Label text
            const labelTextEl = phaseGroup.append('text')
                .attr('class', 'client-phase-label')
                .attr('x', labelX)
                .attr('y', labelY)
                .attr('fill', '#fff')
                .attr('font-size', '11px')
                .attr('font-weight', '600')
                .attr('font-family', 'monospace')
                .style('pointer-events', 'none')
                .text(labelText);

            animateEnter(labelBg, index * 30 + 50);
            animateEnter(labelTextEl, index * 30 + 50);
        }
    });

    return phasesLayer;
}

/**
 * Render BOS/CHoCH labels with slide-in animation (client style - minimal, clean)
 */
function renderStructureEventLabelsClient(group, events, xScale, yScale) {
    if (!events || events.length === 0) return;

    // Deduplicate: prefer CHoCH over BOS for same trigger
    const byTrigger = new Map();
    for (const e of events) {
        const type = e.type || e.event_type || e.eventType;
        if (type !== 'BOS' && type !== 'CHoCH') continue;

        const key = e.trigger_swing_id || e.triggerSwingId || e.event_id || `${e.timestamp}-${e.direction}`;
        const existing = byTrigger.get(key);
        if (!existing) {
            byTrigger.set(key, e);
        } else if ((existing.type || existing.event_type) === 'BOS' && type === 'CHoCH') {
            byTrigger.set(key, e);
        }
    }

    const selected = Array.from(byTrigger.values());
    if (selected.length === 0) return;

    const labelsGroup = group.append('g').attr('class', 'client-events-group');

    // Only show last 10 events
    const startIndex = Math.max(0, selected.length - 10);
    selected.forEach((event, index) => {
        // Skip events that are not in the last 10
        if (index < startIndex) return;

        const type = event.type || event.event_type || event.eventType;
        const tsMs = normalizeTimestampClient(event.timestamp);
        if (isNaN(tsMs)) return;

        const triggerPrice = event.trigger_price ?? event.triggerPrice ?? event.price;
        if (typeof triggerPrice !== 'number') return;

        const x = xScale(new Date(tsMs));
        const y = yScale(triggerPrice);
        if (isNaN(x) || isNaN(y)) return;

        const isBullish = event.direction === 'bullish';
        
        let color, label;
        if (type === 'CHoCH') {
            color = isBullish ? CLIENT_COLORS.choch.bullish : CLIENT_COLORS.choch.bearish;
            label = isBullish ? 'CHoCH' : 'CHoCH';
        } else {
            color = isBullish ? CLIENT_COLORS.bos.bullish : CLIENT_COLORS.bos.bearish;
            label = 'BOS';
        }

        const eventGroup = labelsGroup.append('g')
            .attr('class', `client-event client-event-${type.toLowerCase()}`)
            .attr('transform', `translate(${x}, ${y})`)
            .attr('data-timestamp', tsMs)
            .attr('data-index', index)
            .attr('data-price', triggerPrice);

        // Simple pill-shaped label
        const rectHeight = 18;
        const rectWidth = label.length * 8 + 12;

        eventGroup.append('rect')
            .attr('x', -rectWidth / 2)
            .attr('y', -rectHeight / 2)
            .attr('width', rectWidth)
            .attr('height', rectHeight)
            .attr('fill', color)
            .attr('rx', 9)
            .attr('opacity', 0.9);

        eventGroup.append('text')
            .attr('y', 4)
            .attr('text-anchor', 'middle')
            .attr('fill', 'white')
            .attr('font-size', '10px')
            .attr('font-weight', '600')
            .attr('letter-spacing', '0.5px')
            .text(label);

        // Direction indicator (small arrow)
        const arrowY = isBullish ? -rectHeight / 2 - 6 : rectHeight / 2 + 6;
        eventGroup.append('text')
            .attr('y', arrowY)
            .attr('text-anchor', 'middle')
            .attr('fill', color)
            .attr('font-size', '12px')
            .attr('font-weight', 'bold')
            .text(isBullish ? '▲' : '▼');

        // Animate the group
        eventGroup
            .attr('opacity', 0)
            .transition()
            .duration(CLIENT_ANIMATION.duration)
            .delay((index - startIndex) * CLIENT_ANIMATION.stagger)
            .ease(d3.easeBackOut)
            .attr('opacity', 1);
    });
}

/**
 * Render swing zig-zag with smooth line animation (client style)
 * Elements are created immediately, then animated for visual appeal
 */
function renderSwingZigZagClient(group, swings, xScale, yScale) {
    if (!swings || swings.length < 2) {
        return;
    }

    const zigzagGroup = group.append('g').attr('class', 'client-zigzag-group');

    const sortedSwings = [...swings].sort((a, b) => {
        return normalizeTimestampClient(a.timestamp) - normalizeTimestampClient(b.timestamp);
    });

    const pathPoints = [];
    sortedSwings.forEach((swing) => {
        const timestampMs = normalizeTimestampClient(swing.timestamp);
        const x = xScale(new Date(timestampMs));
        const y = yScale(swing.price);
        if (!isNaN(x) && !isNaN(y)) {
            pathPoints.push({ x, y, swing });
        }
    });

    if (pathPoints.length < 2) {
        return;
    }

    // Store path points as data attribute for updates during pan/zoom
    zigzagGroup.attr('data-path-count', pathPoints.length);

    // First, create ALL elements immediately (so they exist for pan/zoom updates)
    // Then animate them for visual effect
    
    // Create all line segments first
    for (let i = 0; i < pathPoints.length - 1; i++) {
        const p1 = pathPoints[i];
        const p2 = pathPoints[i + 1];
        const goingUp = p2.y < p1.y;
        const lineColor = goingUp ? CLIENT_COLORS.bullish.primary : CLIENT_COLORS.bearish.primary;

        zigzagGroup.append('line')
            .attr('class', 'client-zigzag-line')
            .attr('data-index', i)
            .attr('data-x1', p1.x)
            .attr('data-y1', p1.y)
            .attr('data-x2', p2.x)
            .attr('data-y2', p2.y)
            .attr('x1', p1.x)
            .attr('y1', p1.y)
            .attr('x2', p2.x)
            .attr('y2', p2.y)
            .attr('stroke', lineColor)
            .attr('stroke-width', 2)
            .attr('stroke-linecap', 'round')
            .attr('opacity', 0.8);
    }

    // Create all swing point groups
    pathPoints.forEach((point, index) => {
        const isHigh = point.swing.type === 'high';
        const structure = point.swing.structure || (isHigh ? 'H' : 'L');
        const color = isHigh ? CLIENT_COLORS.bullish.primary : CLIENT_COLORS.bearish.primary;
        const isExternal = point.swing.is_external || (structure.includes('HH') || structure.includes('LL'));
        const showLabel = isExternal || index >= pathPoints.length - 10;

        const pointGroup = zigzagGroup.append('g')
            .attr('class', 'client-swing-point-group')
            .attr('data-index', index);

        // Circle at swing point
        pointGroup.append('circle')
            .attr('class', 'client-swing-circle')
            .attr('data-x', point.x)
            .attr('data-y', point.y)
            .attr('cx', point.x)
            .attr('cy', point.y)
            .attr('r', 4)
            .attr('fill', color)
            .attr('stroke', 'white')
            .attr('stroke-width', 1.5);

        // Structure label
        if (showLabel) {
            const labelOffset = isHigh ? -14 : 14;
            pointGroup.append('text')
                .attr('class', 'client-swing-label')
                .attr('data-x', point.x)
                .attr('data-y', point.y)
                .attr('data-offset', labelOffset)
                .attr('x', point.x)
                .attr('y', point.y + labelOffset)
                .attr('text-anchor', 'middle')
                .attr('fill', color)
                .attr('font-size', '10px')
                .attr('font-weight', '600')
                .text(structure);
        }
    });

    // Now animate the elements (optional visual polish)
    // This animation can be safely interrupted without losing elements
    const animationId = ++currentAnimationId;
    
    // Animate lines with stagger
    zigzagGroup.selectAll('.client-zigzag-line')
        .attr('opacity', 0)
        .transition()
        .duration(CLIENT_ANIMATION.duration)
        .delay((d, i) => i * 30)
        .ease(d3.easeQuadOut)
        .attr('opacity', 0.8);

    // Animate points with stagger after lines
    const lineCount = pathPoints.length - 1;
    const pointsDelay = lineCount * 30 + 100;
    
    zigzagGroup.selectAll('.client-swing-point-group')
        .attr('opacity', 0)
        .transition()
        .duration(200)
        .delay((d, i) => pointsDelay + i * 20)
        .ease(d3.easeBackOut.overshoot(1.5))
        .attr('opacity', 1);
}

/**
 * Render HTF zig-zag (client style - subtle background)
 */
function renderHTFZigZagClient(group, htfSwings, xScale, yScale, htfTimeframe = 'HTF', chartData = null) {
    if (!htfSwings || htfSwings.length < 2) return;

    const htfGroup = group.append('g').attr('class', 'client-htf-zigzag-group');

    const sortedSwings = [...htfSwings].sort((a, b) => {
        return normalizeTimestampClient(a.timestamp) - normalizeTimestampClient(b.timestamp);
    });

    const pathPoints = [];
    sortedSwings.forEach((swing) => {
        const timestampMs = normalizeTimestampClient(swing.timestamp);
        const x = xScale(new Date(timestampMs));
        const y = yScale(swing.price);
        if (!isNaN(x) && !isNaN(y)) {
            pathPoints.push({ x, y, swing });
        }
    });

    if (pathPoints.length < 2) return;

    // Draw subtle dashed lines
    for (let i = 0; i < pathPoints.length - 1; i++) {
        const p1 = pathPoints[i];
        const p2 = pathPoints[i + 1];

        htfGroup.append('line')
            .attr('class', 'client-htf-line')
            .attr('x1', p1.x)
            .attr('y1', p1.y)
            .attr('x2', p2.x)
            .attr('y2', p2.y)
            .attr('stroke', CLIENT_COLORS.neutral.primary)
            .attr('stroke-width', 1.5)
            .attr('stroke-dasharray', '6,4')
            .attr('opacity', 0.4);
    }

    // Small markers at HTF swings
    pathPoints.forEach((point) => {
        htfGroup.append('circle')
            .attr('class', 'client-htf-circle')
            .attr('cx', point.x)
            .attr('cy', point.y)
            .attr('r', 3)
            .attr('fill', CLIENT_COLORS.neutral.primary)
            .attr('opacity', 0.5);
    });

    // Animate entire group
    animateEnter(htfGroup);
}

/**
 * Render key levels (client style - clean horizontal lines)
 */
function renderKeyLevelsClient(group, keyLevels, xScale, yScale) {
    if (!keyLevels || keyLevels.length === 0) return;

    const levelsGroup = group.append('g').attr('class', 'client-key-levels-group');

    const xRange = xScale.range();
    const xStart = Math.min(xRange[0], xRange[1]);
    const xEnd = Math.max(xRange[0], xRange[1]);

    keyLevels.forEach((level, index) => {
        if (!level || typeof level.price !== 'number') return;

        const y = yScale(level.price);
        if (isNaN(y)) return;

        const levelType = level.levelType || 'unknown';
        const strength = level.strength || 1.0;
        const isHTF = level.is_htf || false;

        const color = CLIENT_COLORS.levels[levelType] || CLIENT_COLORS.neutral.primary;
        const opacity = isHTF ? 0.3 : Math.min(0.6, 0.3 + strength * 0.3);
        const dashArray = isHTF ? '8,4' : 'none';

        const levelGroup = levelsGroup.append('g').attr('class', 'client-key-level');

        // Horizontal line
        levelGroup.append('line')
            .attr('x1', xStart)
            .attr('y1', y)
            .attr('x2', xEnd)
            .attr('y2', y)
            .attr('stroke', color)
            .attr('stroke-width', isHTF ? 1 : 1.5)
            .attr('stroke-dasharray', dashArray)
            .attr('opacity', opacity);

        // Price label on right side (only for non-HTF)
        if (!isHTF) {
            const labelX = xEnd - 8;
            const priceText = level.price.toFixed(2);

            levelGroup.append('rect')
                .attr('x', labelX - priceText.length * 6 - 6)
                .attr('y', y - 10)
                .attr('width', priceText.length * 6 + 12)
                .attr('height', 16)
                .attr('fill', color)
                .attr('rx', 3)
                .attr('opacity', 0.85);

            levelGroup.append('text')
                .attr('x', labelX)
                .attr('y', y + 4)
                .attr('text-anchor', 'end')
                .attr('fill', 'white')
                .attr('font-size', '10px')
                .attr('font-weight', '500')
                .attr('font-family', 'monospace')
                .text(priceText);
        }

        // Animate
        levelGroup
            .attr('opacity', 0)
            .transition()
            .duration(CLIENT_ANIMATION.duration)
            .delay(index * 20)
            .ease(d3.easeQuadOut)
            .attr('opacity', 1);
    });
}

/**
 * Get HTF timeframe reference
 */
function getHTFForTimeframeClient(timeframe) {
    const htfMap = {
        '1m': '30m',
        '5m': '1h',
        '15m': '4h',
        '30m': '4h',
        '1h': '1d',
        '4h': '1w',
        '1d': '1M',
        '1w': '3M'
    };
    return htfMap[timeframe] || null;
}

/**
 * Main render function for client-side visualization
 * Orchestrates all render components with animations
 */
function renderUniversalStructureClient(pipelineData, chartData, overlay, xScale, yScale, options = {}) {
    // Check master toggle first
    if (!STRUCTURE_DRAW_CONFIG.enabled) {
        console.log('[Client] Structure drawings disabled via STRUCTURE_DRAW_CONFIG');
        return;
    }

    // Merge options with STRUCTURE_DRAW_CONFIG (config takes precedence)
    const {
        showSwings = STRUCTURE_DRAW_CONFIG.swings,
        showEvents = STRUCTURE_DRAW_CONFIG.events,
        showPhases = STRUCTURE_DRAW_CONFIG.phases,
        showHTFSwings = STRUCTURE_DRAW_CONFIG.htfSwings,
        showKeyLevels = STRUCTURE_DRAW_CONFIG.keyLevels,
        selectedTimeframe = '1h',
        clearExisting = true
    } = options;

    if (!pipelineData) {
        console.warn('[Client] No pipeline data to render');
        return;
    }

    // Clear existing client renders
    if (clearExisting) {
        overlay.selectAll('.client-structure-group').remove();
    }

    const structureGroup = overlay.append('g').attr('class', 'client-structure-group');

    // Extract data for selected timeframe
    const events = pipelineData.events?.filter(e => e.timeframe === selectedTimeframe) || [];
    const phases = pipelineData.phases_by_timeframe?.[selectedTimeframe] || [];
    const swings = pipelineData.swings?.[selectedTimeframe] || [];
    const keyLevels = pipelineData.key_levels_by_timeframe?.[selectedTimeframe] || [];

    const htfTimeframe = getHTFForTimeframeClient(selectedTimeframe);
    const htfSwings = htfTimeframe ? (pipelineData.swings?.[htfTimeframe] || []) : [];

    // Render layers in order (back to front)
    
    // 1. Phase backgrounds (restricted to price range within each phase)
    if (showPhases && phases.length > 0) {
        renderPhaseRectanglesClient(structureGroup, phases, xScale, yScale, chartData);
    }

    // 2. Key levels
    if (showKeyLevels && keyLevels.length > 0) {
        renderKeyLevelsClient(structureGroup, keyLevels, xScale, yScale);
    }

    // 3. HTF zig-zag (subtle background)
    if (showHTFSwings && htfSwings.length > 0) {
        renderHTFZigZagClient(structureGroup, htfSwings, xScale, yScale, htfTimeframe, chartData);
    }

    // 4. LTF swing zig-zag
    if (showSwings && swings.length > 0) {
        renderSwingZigZagClient(structureGroup, swings, xScale, yScale);
    }

    // 5. Structure events (BOS/CHoCH labels)
    if (showEvents && events.length > 0) {
        renderStructureEventLabelsClient(structureGroup, events, xScale, yScale);
    }

    console.log('[Client] Universal Structure render complete');
}

/**
 * Update existing structure renders with new scales (for zoom/pan)
 * This repositions elements without recreating them
 */
function updateUniversalStructureClient(pipelineData, chartData, overlay, xScale, yScale, options = {}) {
    const {
        showSwings = STRUCTURE_DRAW_CONFIG.swings,
        showEvents = STRUCTURE_DRAW_CONFIG.events,
        showPhases = STRUCTURE_DRAW_CONFIG.phases,
        showHTFSwings = STRUCTURE_DRAW_CONFIG.htfSwings,
        showKeyLevels = STRUCTURE_DRAW_CONFIG.keyLevels,
        selectedTimeframe = '1h'
    } = options;

    if (!pipelineData) return;

    const structureGroup = overlay.select('.client-structure-group');
    if (structureGroup.empty()) {
        console.warn('[Client] No structure group found to update');
        return;
    }

    // Update all components that need repositioning on zoom/pan
    const events = pipelineData.events?.filter(e => e.timeframe === selectedTimeframe) || [];
    const phases = pipelineData.phases_by_timeframe?.[selectedTimeframe] || [];
    const swings = pipelineData.swings?.[selectedTimeframe] || [];
    const keyLevels = pipelineData.key_levels_by_timeframe?.[selectedTimeframe] || [];
    const htfTimeframe = getHTFForTimeframeClient(selectedTimeframe);
    const htfSwings = htfTimeframe ? (pipelineData.swings?.[htfTimeframe] || []) : [];

    // Update phase rectangles positions
    if (showPhases && phases.length > 0) {
        updatePhaseRectanglesClient(overlay, phases, xScale, yScale);
    }

    // Update key levels
    if (showKeyLevels && keyLevels.length > 0) {
        updateKeyLevelsClient(structureGroup, keyLevels, xScale, yScale);
    }

    // Update HTF zig-zag
    if (showHTFSwings && htfSwings.length > 0) {
        updateHTFZigZagClient(structureGroup, htfSwings, xScale, yScale);
    }

    // Update LTF swings zig-zag
    if (showSwings && swings.length > 0) {
        updateSwingZigZagClient(structureGroup, swings, xScale, yScale);
    }

    // Update structure event labels
    if (showEvents && events.length > 0) {
        updateStructureEventLabelsClient(structureGroup, events, xScale, yScale);
    }
}

/**
 * Update phase rectangle positions without recreating them
 */
function updatePhaseRectanglesClient(overlay, phases, xScale, yScale) {
    // Search for phases layer anywhere within the overlay hierarchy
    const phasesLayer = overlay.select('.client-phases-layer');
    if (phasesLayer.empty()) {
        // Also try selecting from within client-structure-group
        const structureGroup = overlay.select('.client-structure-group');
        if (!structureGroup.empty()) {
            const nestedPhasesLayer = structureGroup.select('.client-phases-layer');
            if (!nestedPhasesLayer.empty()) {
                updatePhaseRectsInLayer(nestedPhasesLayer, phases, xScale, yScale);
                return;
            }
        }
        return;
    }
    
    updatePhaseRectsInLayer(phasesLayer, phases, xScale, yScale);
}

/**
 * Helper to update phase rects in a given layer
 * Uses stored price data from data attributes for Y positioning
 * Active phases (last detected) always extend to chart edge
 */
function updatePhaseRectsInLayer(phasesLayer, phases, xScale, yScale) {
    if (!phases || phases.length === 0) return;

    const xDomain = xScale.domain();
    const domainEndMs = xDomain?.[1] instanceof Date ? xDomain[1].getTime() : NaN;

    phasesLayer.selectAll('.client-phase-group').each(function(d, i) {
        const phase = phases[i];
        if (!phase) return;

        const phaseGroup = d3.select(this);
        const rect = phaseGroup.select('.client-phase-rect');
        
        if (rect.empty()) return;
        
        const startMs = normalizeTimestampClient(phase.start_timestamp);
        if (isNaN(startMs)) return;

        // Check if this is an active phase that should extend to chart edge
        const isActive = rect.attr('data-is-active') === 'true' || phase.is_active;
        
        let endMs;
        if (isActive) {
            // Active phases always extend to the chart's current domain end
            endMs = !isNaN(domainEndMs) ? domainEndMs : startMs;
        } else {
            endMs = normalizeTimestampClient(phase.end_timestamp);
            if (isNaN(endMs)) endMs = !isNaN(domainEndMs) ? domainEndMs : startMs;
        }

        // Get stored price data from data attributes
        const storedHigh = parseFloat(rect.attr('data-high'));
        const storedLow = parseFloat(rect.attr('data-low'));

        // Calculate Y positions based on price data
        let yTop, height;
        if (!isNaN(storedHigh) && !isNaN(storedLow)) {
            yTop = yScale(storedHigh);
            const yBottom = yScale(storedLow);
            height = Math.abs(yBottom - yTop);
        } else {
            // Fallback to full chart height
            const yRange = yScale.range();
            yTop = Math.min(...yRange);
            const yBottom = Math.max(...yRange);
            height = yBottom - yTop;
        }

        // Update X positions
        const x0 = xScale(new Date(startMs));
        const x1 = xScale(new Date(endMs));
        const width = Math.max(1, x1 - x0);

        // Update rectangle position
        rect.attr('x', x0)
            .attr('y', yTop)
            .attr('width', width)
            .attr('height', height);

        // Update label positions if they exist
        const labelPadding = { x: 8, y: 6 };
        const labelX = x0 + labelPadding.x;
        const labelY = yTop + labelPadding.y + 12;

        const labelBg = phaseGroup.select('.client-phase-label-bg');
        const labelText = phaseGroup.select('.client-phase-label');

        if (!labelBg.empty()) {
            labelBg.attr('x', labelX - 4)
                .attr('y', labelY - 14);
        }

        if (!labelText.empty()) {
            labelText.attr('x', labelX)
                .attr('y', labelY);
        }
    });
}

/**
 * Update swing zig-zag positions without recreating
 * Handles both completed and in-progress animations
 */
function updateSwingZigZagClient(group, swings, xScale, yScale) {
    const zigzagGroup = group.select('.client-zigzag-group');
    if (zigzagGroup.empty() || !swings || swings.length === 0) return;

    // Interrupt ongoing animations but don't cancel (elements already exist)
    zigzagGroup.selectAll('*').interrupt();

    const sortedSwings = [...swings].sort((a, b) => {
        return normalizeTimestampClient(a.timestamp) - normalizeTimestampClient(b.timestamp);
    });

    const pathPoints = [];
    sortedSwings.forEach((swing) => {
        const timestampMs = normalizeTimestampClient(swing.timestamp);
        const x = xScale(new Date(timestampMs));
        const y = yScale(swing.price);
        if (!isNaN(x) && !isNaN(y)) {
            pathPoints.push({ x, y, swing });
        }
    });

    // Update line segments - set final positions immediately
    zigzagGroup.selectAll('.client-zigzag-line').each(function() {
        const line = d3.select(this);
        const index = parseInt(line.attr('data-index'), 10);
        
        if (!isNaN(index) && index < pathPoints.length - 1) {
            // Recalculate positions based on new scales
            const p1 = pathPoints[index];
            const p2 = pathPoints[index + 1];
            line.attr('x1', p1.x)
                .attr('y1', p1.y)
                .attr('x2', p2.x)
                .attr('y2', p2.y)
                .attr('data-x1', p1.x)
                .attr('data-y1', p1.y)
                .attr('data-x2', p2.x)
                .attr('data-y2', p2.y)
                .attr('opacity', 0.8);  // Ensure visible
        }
    });

    // Update swing point groups
    zigzagGroup.selectAll('.client-swing-point-group').each(function() {
        const pointGroup = d3.select(this);
        const index = parseInt(pointGroup.attr('data-index'), 10);
        
        if (!isNaN(index) && pathPoints[index]) {
            const point = pathPoints[index];
            const isHigh = point.swing.type === 'high';
            const labelOffset = isHigh ? -14 : 14;
            
            // Update circle position
            pointGroup.select('.client-swing-circle')
                .attr('cx', point.x)
                .attr('cy', point.y)
                .attr('data-x', point.x)
                .attr('data-y', point.y);
            
            // Update label position
            pointGroup.select('.client-swing-label')
                .attr('x', point.x)
                .attr('y', point.y + labelOffset)
                .attr('data-x', point.x)
                .attr('data-y', point.y)
                .attr('data-offset', labelOffset);
            
            // Make sure it's visible
            pointGroup.attr('opacity', 1);
        }
    });
}

/**
 * Update HTF zig-zag positions without recreating
 */
function updateHTFZigZagClient(group, htfSwings, xScale, yScale) {
    const htfGroup = group.select('.client-htf-zigzag-group');
    if (htfGroup.empty() || !htfSwings || htfSwings.length === 0) return;

    const sortedSwings = [...htfSwings].sort((a, b) => {
        return normalizeTimestampClient(a.timestamp) - normalizeTimestampClient(b.timestamp);
    });

    const pathPoints = [];
    sortedSwings.forEach((swing) => {
        const timestampMs = normalizeTimestampClient(swing.timestamp);
        const x = xScale(new Date(timestampMs));
        const y = yScale(swing.price);
        if (!isNaN(x) && !isNaN(y)) {
            pathPoints.push({ x, y, swing });
        }
    });

    // Update HTF line segments
    htfGroup.selectAll('.client-htf-line').each(function(d, i) {
        if (i < pathPoints.length - 1) {
            d3.select(this)
                .attr('x1', pathPoints[i].x)
                .attr('y1', pathPoints[i].y)
                .attr('x2', pathPoints[i + 1].x)
                .attr('y2', pathPoints[i + 1].y);
        }
    });

    // Update HTF swing point circles
    htfGroup.selectAll('.client-htf-circle').each(function(d, i) {
        if (pathPoints[i]) {
            d3.select(this)
                .attr('cx', pathPoints[i].x)
                .attr('cy', pathPoints[i].y);
        }
    });
}

/**
 * Update structure event label positions without recreating
 * Handles both timestamp-based and index-based matching
 */
function updateStructureEventLabelsClient(group, events, xScale, yScale) {
    const eventsGroup = group.select('.client-events-group');
    if (eventsGroup.empty() || !events || events.length === 0) return;

    // Interrupt any ongoing animations
    eventsGroup.selectAll('*').interrupt();

    // Deduplicate events same way as render function
    const byTrigger = new Map();
    for (const e of events) {
        const type = e.type || e.event_type || e.eventType;
        if (type !== 'BOS' && type !== 'CHoCH') continue;

        const key = e.trigger_swing_id || e.triggerSwingId || e.event_id || `${e.timestamp}-${e.direction}`;
        const existing = byTrigger.get(key);
        if (!existing) {
            byTrigger.set(key, e);
        } else if ((existing.type || existing.event_type) === 'BOS' && type === 'CHoCH') {
            byTrigger.set(key, e);
        }
    }

    const selected = Array.from(byTrigger.values());
    
    // Create a map of timestamp to event for efficient lookup
    const eventsByTimestamp = new Map();
    selected.forEach((event, index) => {
        const tsMs = normalizeTimestampClient(event.timestamp);
        if (!isNaN(tsMs)) {
            eventsByTimestamp.set(tsMs, { event, index });
        }
    });

    eventsGroup.selectAll('.client-event').each(function() {
        const elem = d3.select(this);
        
        // Try to get timestamp from data attribute
        const dataTs = elem.attr('data-timestamp');
        let event = null;
        
        if (dataTs) {
            const tsMs = parseInt(dataTs, 10);
            const match = eventsByTimestamp.get(tsMs);
            if (match) {
                event = match.event;
            }
        }
        
        // Fallback to index-based matching
        if (!event) {
            const dataIndex = parseInt(elem.attr('data-index'), 10);
            if (!isNaN(dataIndex) && selected[dataIndex]) {
                event = selected[dataIndex];
            }
        }
        
        if (!event) return;

        const tsMs = normalizeTimestampClient(event.timestamp);
        if (isNaN(tsMs)) return;

        const triggerPrice = event.trigger_price ?? event.triggerPrice ?? event.price;
        if (typeof triggerPrice !== 'number') return;

        const x = xScale(new Date(tsMs));
        const y = yScale(triggerPrice);
        if (isNaN(x) || isNaN(y)) return;

        // Update the transform on the group to reposition the entire event label
        elem.attr('transform', `translate(${x}, ${y})`)
            .attr('opacity', 1); // Ensure it's visible
    });
}

/**
 * Update key level positions without recreating
 */
function updateKeyLevelsClient(group, keyLevels, xScale, yScale) {
    const levelsGroup = group.select('.client-key-levels-group');
    if (levelsGroup.empty() || !keyLevels || keyLevels.length === 0) return;

    const xRange = xScale.range();
    const xStart = Math.min(xRange[0], xRange[1]);
    const xEnd = Math.max(xRange[0], xRange[1]);

    levelsGroup.selectAll('.client-key-level').each(function(d, i) {
        const level = keyLevels[i];
        if (!level) return;

        const levelGroup = d3.select(this);
        const y = yScale(level.price);

        // Update line position
        levelGroup.select('line')
            .attr('x1', xStart)
            .attr('x2', xEnd)
            .attr('y1', y)
            .attr('y2', y);

        // Update label position
        const isHTF = level.is_htf || false;
        if (!isHTF) {
            const labelX = xEnd - 8;
            const priceText = level.price.toFixed(2);
            
            levelGroup.select('rect')
                .attr('x', labelX - priceText.length * 6 - 6)
                .attr('y', y - 10);
            
            levelGroup.select('text')
                .attr('x', labelX)
                .attr('y', y + 4);
        }
    });
}

/**
 * Cancel all ongoing structure animations
 * Call this before pan/zoom to stop animations and show elements immediately
 */
function cancelStructureAnimations() {
    // Increment to stop any ongoing sequential animations
    currentAnimationId++;
    
    // Interrupt all transitions and make elements visible
    if (typeof d3 !== 'undefined') {
        d3.selectAll('.client-zigzag-group *').interrupt();
        d3.selectAll('.client-zigzag-line').attr('opacity', 0.8);
        d3.selectAll('.client-swing-point-group').attr('opacity', 1);
        d3.selectAll('.client-events-group *').interrupt();
        d3.selectAll('.client-event').attr('opacity', 1);
    }
}

// Export for use in market-chart.js
if (typeof window !== 'undefined') {
    // Drawing configuration controls
    window.STRUCTURE_DRAW_CONFIG = STRUCTURE_DRAW_CONFIG;
    window.enableAllStructureDrawings = enableAllStructureDrawings;
    window.disableAllStructureDrawings = disableAllStructureDrawings;
    window.enableStructureDrawings = enableStructureDrawings;
    window.getStructureDrawConfig = getStructureDrawConfig;
    
    // Animation control
    window.cancelStructureAnimations = cancelStructureAnimations;
    
    // Render functions
    window.renderUniversalStructureClient = renderUniversalStructureClient;
    window.updateUniversalStructureClient = updateUniversalStructureClient;
    window.updatePhaseRectanglesClient = updatePhaseRectanglesClient;
    window.renderPhaseRectanglesClient = renderPhaseRectanglesClient;
    window.renderStructureEventLabelsClient = renderStructureEventLabelsClient;
    window.renderSwingZigZagClient = renderSwingZigZagClient;
    window.renderHTFZigZagClient = renderHTFZigZagClient;
    window.renderKeyLevelsClient = renderKeyLevelsClient;
    window.getHTFForTimeframeClient = getHTFForTimeframeClient;
}
