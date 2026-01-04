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
    swings: false,          // LTF swing zig-zag lines
    htfSwings: false,       // HTF swing zig-zag (background)
    events: false,          // BOS/CHoCH labels
    phases: true,           // Phase background rectangles (current timeframe)
    keyLevels: false,       // Support/Resistance levels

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
 * Animation configuration for client renders (reduced for performance)
 */
const CLIENT_ANIMATION = {
    duration: 2000,      // Much slower fade-in for phases
    stagger: 350,        // Bigger stagger between phase starts
    lineDuration: 400,
    lineStagger: 120,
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
        'mark-up': 'rgba(16, 185, 129, 0.45)',      // More visible green
        uptrend: 'rgba(16, 185, 129, 0.45)',        // Alias for backward compatibility
        'pre_mark-up': 'rgba(16, 185, 129, 0.25)',  // Lower opacity green
        pre_uptrend: 'rgba(16, 185, 129, 0.25)',    // Alias
        'mark-down': 'rgba(239, 68, 68, 0.45)',     // More visible red
        downtrend: 'rgba(239, 68, 68, 0.45)',       // Alias
        'pre_mark-down': 'rgba(239, 68, 68, 0.25)', // Lower opacity red
        pre_downtrend: 'rgba(239, 68, 68, 0.25)',   // Alias
        range: 'rgba(147, 197, 253, 0.40)',         // More visible blue
        ranging: 'rgba(147, 197, 253, 0.40)',       // Alias
        neutral: 'rgba(251, 191, 36, 0.35)',        // Yellow/amber for decision pending
        transition: 'rgba(156, 163, 175, 0.35)'     // More visible gray
    },
    phaseBorders: {
        'mark-up': 'rgba(16, 185, 129, 0.8)',
        uptrend: 'rgba(16, 185, 129, 0.8)',
        'pre_mark-up': 'rgba(16, 185, 129, 0.5)',
        pre_uptrend: 'rgba(16, 185, 129, 0.5)',
        'mark-down': 'rgba(239, 68, 68, 0.8)',
        downtrend: 'rgba(239, 68, 68, 0.8)',
        'pre_mark-down': 'rgba(239, 68, 68, 0.5)',
        pre_downtrend: 'rgba(239, 68, 68, 0.5)',
        range: 'rgba(147, 197, 253, 0.7)',
        ranging: 'rgba(147, 197, 253, 0.7)',
        neutral: 'rgba(251, 191, 36, 0.7)',       // Yellow/amber border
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
 * Includes fallback to ensure elements are visible even if animation fails
 */
function animateEnter(selection, delay = 0) {
    // Store reference to ensure visibility after animation
    const node = selection.node();
    
    return selection
        .attr('opacity', 0)
        .transition()
        .duration(CLIENT_ANIMATION.duration)
        .delay(delay)
        .ease(d3.easeQuadOut)
        .attr('opacity', 1)
        .on('end', function() {
            // Ensure opacity is set after transition completes
            d3.select(this).attr('opacity', 1);
        })
        .on('interrupt', function() {
            // If transition is interrupted, still show the element
            d3.select(this).attr('opacity', 1);
        });
}

/**
 * Apply staggered enter animation to group of elements
 * Includes fallback to ensure elements are visible even if animation fails
 */
function animateStaggered(selection, baseDelay = 0) {
    return selection
        .attr('opacity', 0)
        .transition()
        .duration(CLIENT_ANIMATION.duration)
        .delay((d, i) => baseDelay + i * CLIENT_ANIMATION.stagger)
        .ease(d3.easeQuadOut)
        .attr('opacity', 1)
        .on('end', function() {
            d3.select(this).attr('opacity', 1);
        })
        .on('interrupt', function() {
            d3.select(this).attr('opacity', 1);
        });
}

/**
 * Update existing phase positions and sizes during pan/zoom
 */
function updateExistingPhases(phasesLayer, xScale, yScale) {
    phasesLayer.selectAll('.client-phase-group').each(function() {
        const phaseGroup = d3.select(this);
        const rect = phaseGroup.select('.client-phase-rect');
        
        // Get stored data attributes
        const startMs = parseFloat(rect.attr('data-start-ms'));
        const endMs = parseFloat(rect.attr('data-end-ms'));
        const storedHigh = parseFloat(rect.attr('data-high'));
        const storedLow = parseFloat(rect.attr('data-low'));
        
        // Calculate new positions using stored price range
        const x0 = xScale(new Date(startMs));
        const x1 = xScale(new Date(endMs));
        const width = Math.max(1, x1 - x0);
        
        let yTop, yBottom, height;
        if (!isNaN(storedHigh) && !isNaN(storedLow)) {
            // Use stored price range for consistent height
            yTop = yScale(storedHigh);
            yBottom = yScale(storedLow);
            height = Math.abs(yBottom - yTop);
        } else {
            // Fallback shouldn't happen, but use current domain if needed
            const yDomain = yScale.domain();
            yTop = yScale(yDomain[1]);
            yBottom = yScale(yDomain[0]);
            height = Math.abs(yBottom - yTop);
        }
        
        // Update rectangle position and size
        rect.attr('x', x0)
            .attr('y', yTop)
            .attr('width', width)
            .attr('height', height);
        
        // Update label positions if they exist
        const labelBg = phaseGroup.select('.client-phase-label-bg');
        const labelText = phaseGroup.select('.client-phase-label');
        
        if (!labelBg.empty() && !labelText.empty()) {
            const labelPadding = { y: 6 };
            const textWidth = parseFloat(labelBg.attr('width')) || 0;
            const labelX = x0 + (width / 2); // Center horizontally
            const labelY = yTop + labelPadding.y + 12;
            
            // Check if there's still enough space for label
            if (width > 60 && height > 20) {
                labelBg.attr('x', labelX - (textWidth / 2)).attr('y', labelY - 14).style('display', null);
                labelText.attr('x', labelX).attr('y', labelY).attr('text-anchor', 'middle').style('display', null);
            } else {
                labelBg.style('display', 'none');
                labelText.style('display', 'none');
            }
        }
    });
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
 * Normalize phase name to match color keys
 */
function normalizePhaseNameClient(phaseName) {
    const normalized = (phaseName || '').toLowerCase().replace(/^phase\./, '');
    // Map variations to canonical keys
    const phaseMap = {
        'mark-up': 'mark-up',
        'markup': 'mark-up',
        'uptrend': 'mark-up',
        'mark-down': 'mark-down',
        'markdown': 'mark-down',
        'downtrend': 'mark-down',
        'range': 'range',
        'ranging': 'range',
        'neutral': 'neutral',
        'transition': 'transition',
        'pre_mark-up': 'pre_mark-up',
        'pre_uptrend': 'pre_mark-up',
        'pre_markup': 'pre_mark-up',
        'pre_mark-down': 'pre_mark-down',
        'pre_downtrend': 'pre_mark-down',
        'pre_markdown': 'pre_mark-down',
        'unknown': 'transition'
    };
    return phaseMap[normalized] || 'transition';
}

/**
 * Render phase rectangles for the current timeframe
 * Unified function that works for any timeframe's phases
 */
function renderPhasesClient(group, phases, timeframe, xScale, yScale, chartData) {
    if (!phases || phases.length === 0) {
        console.log('[Phase Render] No phases to render');
        return null;
    }

    console.log(`[Phase Render] Rendering ${phases.length} phases for ${timeframe}`);

    const phasesLayer = group.append('g').attr('class', 'client-phases-layer');

    phases.forEach((phase, index) => {
        const rawPhase = (phase.label || phase.phase || '').toString();
        const phaseName = normalizePhaseNameClient(rawPhase);

        const startMs = normalizeTimestampClient(phase.start_timestamp);
        if (isNaN(startMs)) {
            console.warn(`[Phase Render] Skipping phase ${index} - invalid start_timestamp:`, phase.start_timestamp);
            return;
        }

        let endMs = normalizeTimestampClient(phase.end_timestamp);
        if (isNaN(endMs)) {
            const xDomain = xScale.domain();
            const domainEndMs = xDomain?.[1] instanceof Date ? xDomain[1].getTime() : NaN;
            const lastCandleMs = (chartData && chartData.x && chartData.x.length)
                ? normalizeTimestampClient(chartData.x[chartData.x.length - 1])
                : NaN;
            
            if (phase.is_active && !isNaN(lastCandleMs)) {
                endMs = lastCandleMs;
            } else {
                endMs = !isNaN(domainEndMs) ? domainEndMs : startMs + 86400000;
            }
        }

        // Calculate price bounds - always use chart data for accurate candle coverage
        let yTop, yBottom, height;
        let actualHigh, actualLow;  // Store the actual price values for data attributes
        
        const priceRange = getPriceRangeForPhase(chartData, startMs, endMs);
        if (priceRange) {
            actualHigh = priceRange.high;
            actualLow = priceRange.low;
            yTop = yScale(actualHigh);
            yBottom = yScale(actualLow);
            height = Math.abs(yBottom - yTop);
        } else {
            // Fallback to full chart height only if no chart data
            actualHigh = null;
            actualLow = null;
            const yRange = yScale.range();
            yTop = Math.min(...yRange);
            yBottom = Math.max(...yRange);
            height = yBottom - yTop;
        }

        const x0 = xScale(new Date(startMs));
        const x1 = xScale(new Date(endMs));
        const width = Math.max(1, x1 - x0);

        const fill = CLIENT_COLORS.phases[phaseName] || CLIENT_COLORS.phases.transition;
        const stroke = CLIENT_COLORS.phaseBorders[phaseName] || CLIENT_COLORS.phaseBorders.transition;

        const phaseGroup = phasesLayer.append('g').attr('class', 'client-phase-group');

        // Phase rectangle - store calculated price bounds in data attributes
        const rect = phaseGroup.append('rect')
            .attr('class', 'client-phase-rect')
            .attr('x', x0)
            .attr('y', yTop)
            .attr('width', width)
            .attr('height', height)
            .attr('fill', fill)
            .attr('stroke', stroke)
            .attr('stroke-width', 1)
            .attr('rx', 4)
            .style('pointer-events', 'none')
            .attr('data-start-ms', startMs)
            .attr('data-end-ms', endMs)
            .attr('data-is-active', phase.is_active ? 'true' : 'false')
            .attr('data-high', actualHigh !== null ? actualHigh : '')
            .attr('data-low', actualLow !== null ? actualLow : '');

        animateEnter(rect, index * CLIENT_ANIMATION.stagger);

        // Add phase label
        const labelText = phaseName.toUpperCase();
        const labelPadding = { x: 8, y: 6 };
        const labelX = x0 + labelPadding.x;
        const labelY = yTop + labelPadding.y + 12;

        // Only show label if there's enough space
        if (width > 60 && height > 25) {
            const textWidth = labelText.length * 7 + 10;
            const labelBg = phaseGroup.append('rect')
                .attr('class', 'client-phase-label-bg')
                .attr('x', labelX - 4)
                .attr('y', labelY - 14)
                .attr('width', textWidth)
                .attr('height', 18)
                .attr('fill', 'rgba(0, 0, 0, 0.7)')
                .attr('stroke', stroke)
                .attr('stroke-width', 1)
                .attr('rx', 3)
                .style('pointer-events', 'none');

            const labelTextEl = phaseGroup.append('text')
                .attr('class', 'client-phase-label')
                .attr('x', labelX)
                .attr('y', labelY)
                .attr('fill', '#fff')
                .attr('font-size', '10px')
                .attr('font-weight', '600')
                .attr('font-family', 'monospace')
                .style('pointer-events', 'none')
                .text(labelText);

            animateEnter(labelBg, index * CLIENT_ANIMATION.stagger);
            animateEnter(labelTextEl, index * CLIENT_ANIMATION.stagger);
        }
    });

    console.log(`[Phase Render] Rendered ${phasesLayer.selectAll('.client-phase-group').size()} phase rectangles`);

    return phasesLayer;
}

/**
 * Render BOS/CHoCH labels with slide-in animation (client style - minimal, clean)
 */
function renderStructureEventLabelsClient(group, events, xScale, yScale) {
    if (!events || events.length === 0) return;

    console.log(`[Event Render] Rendering ${events.length} events`);
    console.log('[Event Render] xScale domain:', xScale.domain());
    events.slice(0, 5).forEach((e, i) => {
        console.log(`[Event Render] Event ${i}: ${e.type || e.event_type} at ${e.timestamp}`);
    });
    if (events.length > 5) console.log(`[Event Render] ... and ${events.length - 5} more`);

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

    // Show all events (no limit)
    selected.forEach((event, index) => {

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
            .delay(index * CLIENT_ANIMATION.stagger)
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
 * Get HTF candle duration in milliseconds
 */
function getHTFCandleDurationMs(htfTimeframe) {
    const durations = {
        '1m': 60 * 1000,
        '5m': 5 * 60 * 1000,
        '15m': 15 * 60 * 1000,
        '30m': 30 * 60 * 1000,
        '1h': 60 * 60 * 1000,
        '4h': 4 * 60 * 60 * 1000,
        '1d': 24 * 60 * 60 * 1000,
        '1w': 7 * 24 * 60 * 60 * 1000,
        '1M': 30 * 24 * 60 * 60 * 1000,  // ~30 days
        '3M': 90 * 24 * 60 * 60 * 1000   // ~90 days (quarterly)
    };
    return durations[htfTimeframe] || 24 * 60 * 60 * 1000;
}

/**
 * Find the LTF candle where the HTF swing actually occurred
 * by searching for the candle with matching high/low within the HTF period
 */
function findAlignedLTFCandle(swing, htfTimeframe, chartData) {
    if (!chartData || !chartData.x || chartData.x.length === 0) {
        return null;
    }

    const htfTimestampMs = normalizeTimestampClient(swing.timestamp);
    const htfDuration = getHTFCandleDurationMs(htfTimeframe);
    
    // HTF timestamp is the candle OPEN time, so search forward from there
    const htfStartMs = htfTimestampMs;
    const htfEndMs = htfTimestampMs + htfDuration;
    
    const isHigh = swing.type === 'high' || swing.type === 'HH' || swing.type === 'LH';
    const targetPrice = swing.price;
    const priceTolerance = targetPrice * 0.0005; // 0.05% tolerance for float comparison
    
    let bestMatch = null;
    let bestMatchIndex = -1;
    let closestPriceDiff = Infinity;
    
    // Search LTF candles within the HTF candle's time range
    for (let i = 0; i < chartData.x.length; i++) {
        const candleTimeMs = normalizeTimestampClient(chartData.x[i]);
        
        // Check if candle is within HTF period
        // Allow small buffer before for edge cases
        const buffer = htfDuration * 0.1; // 10% buffer before HTF start
        if (candleTimeMs >= htfStartMs - buffer && candleTimeMs < htfEndMs) {
            const candlePrice = isHigh ? chartData.high[i] : chartData.low[i];
            const priceDiff = Math.abs(candlePrice - targetPrice);
            
            // Check if this candle's high/low matches the swing price closely
            if (priceDiff <= priceTolerance) {
                // Found close match - use the one closest to target price
                if (priceDiff < closestPriceDiff) {
                    bestMatch = { timestamp: candleTimeMs, price: targetPrice };
                    bestMatchIndex = i;
                    closestPriceDiff = priceDiff;
                }
            }
        }
    }
    
    // If no exact match, find the candle with the most extreme price in the HTF period
    if (!bestMatch) {
        let extremePrice = isHigh ? -Infinity : Infinity;
        let extremeIndex = -1;
        
        for (let i = 0; i < chartData.x.length; i++) {
            const candleTimeMs = normalizeTimestampClient(chartData.x[i]);
            
            // Search within HTF candle period
            if (candleTimeMs >= htfStartMs && candleTimeMs < htfEndMs) {
                const candlePrice = isHigh ? chartData.high[i] : chartData.low[i];
                
                if (isHigh ? candlePrice > extremePrice : candlePrice < extremePrice) {
                    extremePrice = candlePrice;
                    extremeIndex = i;
                }
            }
        }
        
        if (extremeIndex >= 0) {
            bestMatch = { 
                timestamp: normalizeTimestampClient(chartData.x[extremeIndex]), 
                price: targetPrice // Keep original swing price for y-position
            };
        }
    }
    
    return bestMatch;
}

/**
 * Render HTF zig-zag (client style - subtle background)
 * Aligns HTF swing points to actual LTF candles where the swing occurred
 */
function renderHTFZigZagClient(group, htfSwings, xScale, yScale, htfTimeframe = 'HTF', chartData = null) {
    if (!htfSwings || htfSwings.length < 2) return;

    const htfGroup = group.append('g').attr('class', 'client-htf-zigzag-group');

    const sortedSwings = [...htfSwings].sort((a, b) => {
        return normalizeTimestampClient(a.timestamp) - normalizeTimestampClient(b.timestamp);
    });

    const pathPoints = [];
    sortedSwings.forEach((swing) => {
        let timestampMs = normalizeTimestampClient(swing.timestamp);
        let price = swing.price;
        
        // Try to find the aligned LTF candle for this HTF swing
        if (chartData && chartData.x && chartData.x.length > 0) {
            const aligned = findAlignedLTFCandle(swing, htfTimeframe, chartData);
            if (aligned) {
                timestampMs = aligned.timestamp;
                // Keep original price for accurate y-position
            }
        }
        
        const x = xScale(new Date(timestampMs));
        const y = yScale(price);
        if (!isNaN(x) && !isNaN(y)) {
            pathPoints.push({ x, y, swing });
        }
    });

    if (pathPoints.length < 2) return;

    // Create gradient and glow definitions
    const defs = htfGroup.append('defs');
    
    // Purple gradient
    const gradient = defs.append('linearGradient')
        .attr('id', 'htf-purple-gradient')
        .attr('x1', '0%')
        .attr('y1', '0%')
        .attr('x2', '100%')
        .attr('y2', '0%');
    
    gradient.append('stop')
        .attr('offset', '0%')
        .attr('stop-color', '#8b5cf6')
        .attr('stop-opacity', 0.8);
    
    gradient.append('stop')
        .attr('offset', '50%')
        .attr('stop-color', '#a855f7')
        .attr('stop-opacity', 1);
    
    gradient.append('stop')
        .attr('offset', '100%')
        .attr('stop-color', '#8b5cf6')
        .attr('stop-opacity', 0.8);
    
    // Glow filter
    const filter = defs.append('filter')
        .attr('id', 'htf-glow')
        .attr('x', '-50%')
        .attr('y', '-50%')
        .attr('width', '200%')
        .attr('height', '200%');
    
    filter.append('feGaussianBlur')
        .attr('stdDeviation', '2')
        .attr('result', 'coloredBlur');
    
    const feMerge = filter.append('feMerge');
    feMerge.append('feMergeNode').attr('in', 'coloredBlur');
    feMerge.append('feMergeNode').attr('in', 'SourceGraphic');

    // Draw solid purple lines with gradient and glow
    for (let i = 0; i < pathPoints.length - 1; i++) {
        const p1 = pathPoints[i];
        const p2 = pathPoints[i + 1];

        htfGroup.append('line')
            .attr('class', 'client-htf-line')
            .attr('data-index', i)
            .attr('x1', p1.x)
            .attr('y1', p1.y)
            .attr('x2', p2.x)
            .attr('y2', p2.y)
            .attr('stroke', 'url(#htf-purple-gradient)')
            .attr('stroke-width', 2)
            .attr('filter', 'url(#htf-glow)')
            .attr('opacity', 0.9);
    }

    // Small markers at HTF swings with labels
    pathPoints.forEach((point, index) => {
        const swing = point.swing;
        const isHigh = swing.type === 'high' || swing.type === 'HH' || swing.type === 'LH';
        
        // Determine swing label (full text: Higher High, Lower Low, etc.)
        let swingLabel = '';
        let abbreviation = '';
        if (swing.structure) {
            abbreviation = swing.structure;
        } else {
            // Infer from context if structure not provided
            if (index > 0) {
                const prevSwing = pathPoints[index - 1].swing;
                const prevIsHigh = prevSwing.type === 'high' || prevSwing.type === 'HH' || prevSwing.type === 'LH';
                
                if (isHigh) {
                    // Current is high - compare with previous high
                    const prevHighPrice = prevIsHigh ? prevSwing.price : (index > 1 ? pathPoints[index - 2].swing.price : swing.price);
                    abbreviation = swing.price > prevHighPrice ? 'HH' : 'LH';
                } else {
                    // Current is low - compare with previous low
                    const prevLowPrice = !prevIsHigh ? prevSwing.price : (index > 1 ? pathPoints[index - 2].swing.price : swing.price);
                    abbreviation = swing.price > prevLowPrice ? 'HL' : 'LL';
                }
            } else {
                abbreviation = isHigh ? 'H' : 'L';
            }
        }
        
        // Convert abbreviation to full text
        const labelMap = {
            'HH': 'Higher High',
            'HL': 'Higher Low',
            'LH': 'Lower High',
            'LL': 'Lower Low',
            'H': 'High',
            'L': 'Low'
        };
        swingLabel = labelMap[abbreviation] || abbreviation;
        
        // Create a group for the swing point (circle + label)
        const swingGroup = htfGroup.append('g')
            .attr('class', 'client-htf-swing-group')
            .attr('data-index', index)
            .attr('data-price', swing.price)
            .attr('data-label', swingLabel)
            .attr('data-abbrev', abbreviation)
            .attr('data-type', isHigh ? 'high' : 'low');
        
        // Circle at swing point
        swingGroup.append('circle')
            .attr('class', 'client-htf-circle')
            .attr('cx', point.x)
            .attr('cy', point.y)
            .attr('r', 4)
            .attr('fill', '#a855f7')
            .attr('stroke', '#8b5cf6')
            .attr('stroke-width', 1)
            .attr('filter', 'url(#htf-glow)')
            .attr('opacity', 0.8);
        
        // Label for swing type (initially hidden, shown when price hits)
        const labelY = isHigh ? point.y - 12 : point.y + 18;
        swingGroup.append('text')
            .attr('class', 'client-htf-label')
            .attr('x', point.x)
            .attr('y', labelY)
            .attr('text-anchor', 'middle')
            .attr('font-size', '10px')
            .attr('font-weight', 'bold')
            .attr('fill', '#a855f7')
            .attr('filter', 'url(#htf-glow)')
            .attr('opacity', 0)  // Hidden by default
            .text(swingLabel);
    });
    
    // Return pathPoints for orchestrator to use in animation
    return pathPoints;
}

/**
 * Check if current price has hit any swing points and light them up
 * @param {number} currentPrice - The current price to check
 * @param {number} tolerance - Price tolerance percentage (default 0.1%)
 */
function checkSwingPointHits(currentPrice, tolerance = 0.001) {
    if (typeof d3 === 'undefined') return;
    
    const swingGroups = d3.selectAll('.client-htf-swing-group');
    
    swingGroups.each(function() {
        const group = d3.select(this);
        const swingPrice = parseFloat(group.attr('data-price'));
        const swingLabel = group.attr('data-label');
        const swingType = group.attr('data-type');
        
        if (!swingPrice || isNaN(swingPrice)) return;
        
        const priceDiff = Math.abs(currentPrice - swingPrice) / swingPrice;
        const isHit = priceDiff <= tolerance;
        
        const circle = group.select('.client-htf-circle');
        const label = group.select('.client-htf-label');
        
        if (isHit) {
            // Price hit this swing point - light it up!
            circle
                .transition()
                .duration(300)
                .attr('r', 8)
                .attr('fill', swingType === 'high' ? '#22c55e' : '#ef4444')  // Green for high, red for low
                .attr('stroke', swingType === 'high' ? '#16a34a' : '#dc2626')
                .attr('stroke-width', 2)
                .attr('opacity', 1);
            
            // Show the label with animation
            label
                .transition()
                .duration(300)
                .attr('opacity', 1)
                .attr('fill', swingType === 'high' ? '#22c55e' : '#ef4444');
        } else {
            // Reset to default state
            circle
                .transition()
                .duration(200)
                .attr('r', 4)
                .attr('fill', '#a855f7')
                .attr('stroke', '#8b5cf6')
                .attr('stroke-width', 1)
                .attr('opacity', 0.8);
            
            label
                .transition()
                .duration(200)
                .attr('opacity', 0);
        }
    });
}

/**
 * Light up a specific swing point by index
 * @param {number} index - The index of the swing point to light up
 * @param {boolean} showLabel - Whether to show the label
 */
function lightUpSwingPoint(index, showLabel = true) {
    if (typeof d3 === 'undefined') return;
    
    const swingGroups = d3.selectAll('.client-htf-swing-group');
    const targetGroup = d3.select(swingGroups.nodes()[index]);
    
    if (targetGroup.empty()) return;
    
    const swingType = targetGroup.attr('data-type');
    const circle = targetGroup.select('.client-htf-circle');
    const label = targetGroup.select('.client-htf-label');
    
    // Pulse animation for the circle
    circle
        .transition()
        .duration(200)
        .attr('r', 10)
        .attr('fill', swingType === 'high' ? '#22c55e' : '#ef4444')
        .attr('stroke', swingType === 'high' ? '#16a34a' : '#dc2626')
        .attr('stroke-width', 3)
        .attr('opacity', 1)
        .transition()
        .duration(300)
        .attr('r', 6)
        .attr('stroke-width', 2);
    
    if (showLabel) {
        label
            .transition()
            .duration(300)
            .attr('opacity', 1)
            .attr('fill', swingType === 'high' ? '#22c55e' : '#ef4444')
            .attr('font-size', '11px');
    }
}

/**
 * Reset all swing points to default state
 */
function resetAllSwingPoints() {
    if (typeof d3 === 'undefined') return;
    
    d3.selectAll('.client-htf-circle')
        .transition()
        .duration(200)
        .attr('r', 4)
        .attr('fill', '#a855f7')
        .attr('stroke', '#8b5cf6')
        .attr('stroke-width', 1)
        .attr('opacity', 0.8);
    
    d3.selectAll('.client-htf-label')
        .transition()
        .duration(200)
        .attr('opacity', 0);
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
    // HTF mapping for swing zig-zag renders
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

    console.log('[Structure Client] Phases received for rendering:', {
        selectedTimeframe,
        phasesCount: phases.length,
        phases: phases.map(p => ({
            phase: p.phase || p.label,
            start: p.start_timestamp,
            end: p.end_timestamp,
            is_active: p.is_active
        })),
        allTimeframesPhases: Object.entries(pipelineData.phases_by_timeframe || {}).map(([tf, tfPhases]) => ({
            timeframe: tf,
            count: tfPhases.length
        }))
    });
    
    console.log('[Structure Client] Render config:', {
        showHTFSwings,
        selectedTimeframe,
        htfTimeframe,
        htfSwingsCount: htfSwings.length,
        availableTimeframes: Object.keys(pipelineData.swings || {})
    });

    // Render layers in order (back to front)

    // 1. Phase backgrounds (current timeframe phases)
    if (showPhases && phases.length > 0) {
        console.log(`[Structure Client] Rendering ${phases.length} phases for ${selectedTimeframe}`);
        renderPhasesClient(structureGroup, phases, selectedTimeframe, xScale, yScale, chartData);
    }

    // 2. Key levels
    if (showKeyLevels && keyLevels.length > 0) {
        renderKeyLevelsClient(structureGroup, keyLevels, xScale, yScale);
    }

    // 3. HTF zig-zag (subtle background)
    if (showHTFSwings && htfSwings.length > 0) {
        console.log('[Structure Client] Rendering HTF zig-zag with', htfSwings.length, 'swings');
        renderHTFZigZagClient(structureGroup, htfSwings, xScale, yScale, htfTimeframe, chartData);
    } else {
        console.log('[Structure Client] Skipping HTF zig-zag:', { showHTFSwings, htfSwingsLength: htfSwings.length });
    }

    // 5. LTF swing zig-zag
    if (showSwings && swings.length > 0) {
        renderSwingZigZagClient(structureGroup, swings, xScale, yScale);
    }

    // 6. Structure events (BOS/CHoCH labels)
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
        // Structure not yet rendered - this is normal during initial zoom/pan before data loads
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
        updatePhaseRectanglesClient(overlay, phases, xScale, yScale, chartData);
    }

    // Update key levels
    if (showKeyLevels && keyLevels.length > 0) {
        updateKeyLevelsClient(structureGroup, keyLevels, xScale, yScale);
    }

    // Update HTF zig-zag
    if (showHTFSwings && htfSwings.length > 0) {
        updateHTFZigZagClient(structureGroup, htfSwings, xScale, yScale, htfTimeframe, chartData);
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
function updatePhaseRectanglesClient(overlay, phases, xScale, yScale, chartData) {
    // Search for phases layer anywhere within the overlay hierarchy
    const phasesLayer = overlay.select('.client-phases-layer');
    if (phasesLayer.empty()) {
        // Also try selecting from within client-structure-group
        const structureGroup = overlay.select('.client-structure-group');
        if (!structureGroup.empty()) {
            const nestedPhasesLayer = structureGroup.select('.client-phases-layer');
            if (!nestedPhasesLayer.empty()) {
                updatePhaseRectsInLayer(nestedPhasesLayer, phases, xScale, yScale, chartData);
                return;
            }
        }
        return;
    }
    
    updatePhaseRectsInLayer(phasesLayer, phases, xScale, yScale, chartData);
}

/**
 * Helper to update phase rects in a given layer
 * Uses stored price data from data attributes for Y positioning
 * Active phases (last detected) always extend to chart edge
 */
function updatePhaseRectsInLayer(phasesLayer, phases, xScale, yScale, chartData) {
    if (!phases || phases.length === 0) return;

    // Update all phases
    const xDomain = xScale.domain();
    const domainEndMs = xDomain?.[1] instanceof Date ? xDomain[1].getTime() : NaN;
    const lastCandleMs = (chartData && chartData.x && chartData.x.length)
        ? normalizeTimestampClient(chartData.x[chartData.x.length - 1])
        : NaN;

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
            // Active phases should end at the last known candle (so they align exactly)
            endMs = !isNaN(lastCandleMs) ? lastCandleMs : (!isNaN(domainEndMs) ? domainEndMs : startMs);
        } else {
            endMs = normalizeTimestampClient(phase.end_timestamp);
            if (isNaN(endMs)) endMs = !isNaN(domainEndMs) ? domainEndMs : startMs;
        }

        // Get stored price data from data attributes
        const storedHigh = parseFloat(rect.attr('data-high'));
        const storedLow = parseFloat(rect.attr('data-low'));

        // Calculate Y positions based on price data
        let yTop, height;
        if (!isNaN(storedHigh) && !isNaN(storedLow) && storedHigh > 0 && storedLow > 0) {
            yTop = yScale(storedHigh);
            const yBottom = yScale(storedLow);
            height = Math.abs(yBottom - yTop);
        } else {
            // Recalculate from chart data if stored values are missing
            const priceRange = getPriceRangeForPhase(chartData, startMs, endMs);
            if (priceRange) {
                yTop = yScale(priceRange.high);
                const yBottom = yScale(priceRange.low);
                height = Math.abs(yBottom - yTop);
                // Store the calculated values for future updates
                rect.attr('data-high', priceRange.high);
                rect.attr('data-low', priceRange.low);
            } else {
                // Only fall back to full chart height if no chart data available
                const yRange = yScale.range();
                yTop = Math.min(...yRange);
                const yBottom = Math.max(...yRange);
                height = yBottom - yTop;
            }
        }

        // Update X positions
        const x0 = xScale(new Date(startMs));
        const x1 = xScale(new Date(endMs));
        const width = Math.max(1, x1 - x0);

        // Update stored end timestamp so future updates reuse the same anchor
        rect.attr('data-end-ms', endMs);

        // Update rectangle position
        rect.attr('x', x0)
            .attr('y', yTop)
            .attr('width', width)
            .attr('height', height);

        // Update label positions if they exist (centered at top)
        const labelPadding = { y: 6 };
        const labelX = x0 + (width / 2); // center horizontally
        const labelY = yTop + labelPadding.y + 12;

        const labelBg = phaseGroup.select('.client-phase-label-bg');
        const labelText = phaseGroup.select('.client-phase-label');

        if (!labelBg.empty()) {
            const textWidth = parseFloat(labelBg.attr('width')) || 0;
            labelBg.attr('x', labelX - (textWidth / 2))
                .attr('y', labelY - 14);
        }

        if (!labelText.empty()) {
            labelText.attr('x', labelX)
                .attr('y', labelY)
                .attr('text-anchor', 'middle');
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
 * Uses same alignment logic as render to match LTF candles
 */
function updateHTFZigZagClient(group, htfSwings, xScale, yScale, htfTimeframe = 'HTF', chartData = null) {
    const htfGroup = group.select('.client-htf-zigzag-group');
    if (htfGroup.empty() || !htfSwings || htfSwings.length === 0) return;

    // Interrupt any ongoing animations
    htfGroup.selectAll('*').interrupt();

    const sortedSwings = [...htfSwings].sort((a, b) => {
        return normalizeTimestampClient(a.timestamp) - normalizeTimestampClient(b.timestamp);
    });

    const pathPoints = [];
    sortedSwings.forEach((swing) => {
        let timestampMs = normalizeTimestampClient(swing.timestamp);
        let price = swing.price;
        
        // Align to LTF candle where swing actually occurred
        if (chartData && chartData.x && chartData.x.length > 0) {
            const aligned = findAlignedLTFCandle(swing, htfTimeframe, chartData);
            if (aligned) {
                timestampMs = aligned.timestamp;
            }
        }
        
        const x = xScale(new Date(timestampMs));
        const y = yScale(price);
        if (!isNaN(x) && !isNaN(y)) {
            pathPoints.push({ x, y, swing });
        }
    });

    // Update HTF line segments by data-index attribute
    htfGroup.selectAll('.client-htf-line').each(function() {
        const line = d3.select(this);
        const index = parseInt(line.attr('data-index'), 10);
        
        if (!isNaN(index) && index < pathPoints.length - 1) {
            line.attr('x1', pathPoints[index].x)
                .attr('y1', pathPoints[index].y)
                .attr('x2', pathPoints[index + 1].x)
                .attr('y2', pathPoints[index + 1].y);
        }
    });

    // Update HTF swing groups (circle + label) by data-index attribute
    htfGroup.selectAll('.client-htf-swing-group').each(function() {
        const swingGroup = d3.select(this);
        const index = parseInt(swingGroup.attr('data-index'), 10);
        
        if (!isNaN(index) && pathPoints[index]) {
            const point = pathPoints[index];
            const isHigh = point.swing.type === 'high' || point.swing.type === 'HH' || point.swing.type === 'LH';
            
            // Update circle position
            swingGroup.select('.client-htf-circle')
                .attr('cx', point.x)
                .attr('cy', point.y);
            
            // Update label position (use same offset as render: -12 for high, +18 for low)
            const labelY = isHigh ? point.y - 12 : point.y + 18;
            swingGroup.select('.client-htf-label')
                .attr('x', point.x)
                .attr('y', labelY);
        }
    });

    // Update extension line from last swing to current price
    const extensionLine = htfGroup.select('.client-htf-extension-line');
    if (!extensionLine.empty() && pathPoints.length > 0 && chartData && chartData.x && chartData.x.length > 0) {
        const lastPoint = pathPoints[pathPoints.length - 1];
        
        // Get current candle position
        const currentCandleIndex = chartData.x.length - 1;
        const currentTime = normalizeTimestampClient(chartData.x[currentCandleIndex]);
        const currentPrice = chartData.close[currentCandleIndex];
        const currentX = xScale(new Date(currentTime));
        const currentY = yScale(currentPrice);
        
        if (!isNaN(currentX) && !isNaN(currentY)) {
            extensionLine
                .attr('x1', lastPoint.x)
                .attr('y1', lastPoint.y)
                .attr('x2', currentX)
                .attr('y2', currentY);
            
            // Update current price marker
            htfGroup.select('.client-htf-current-marker')
                .attr('cx', currentX)
                .attr('cy', currentY);
            
            // Update "NOW" label
            htfGroup.select('.client-htf-current-label')
                .attr('x', currentX)
                .attr('y', currentY - 12);
        }
    }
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
    window.renderPhasesClient = renderPhasesClient;
    window.renderStructureEventLabelsClient = renderStructureEventLabelsClient;
    window.updateStructureEventLabelsClient = updateStructureEventLabelsClient;
    window.renderSwingZigZagClient = renderSwingZigZagClient;
    window.updateSwingZigZagClient = updateSwingZigZagClient;
    window.renderHTFZigZagClient = renderHTFZigZagClient;
    window.updateHTFZigZagClient = updateHTFZigZagClient;
    window.renderKeyLevelsClient = renderKeyLevelsClient;
    window.updateKeyLevelsClient = updateKeyLevelsClient;
    window.getHTFForTimeframeClient = getHTFForTimeframeClient;
    
    // Swing point interaction functions
    window.checkSwingPointHits = checkSwingPointHits;
    window.lightUpSwingPoint = lightUpSwingPoint;
    window.resetAllSwingPoints = resetAllSwingPoints;
}
