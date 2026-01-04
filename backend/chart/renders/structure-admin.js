/**
 * Universal Structure Pipeline - Admin Render
 * 
 * Admin-side renderer with instant rendering and detailed debug information
 * Designed for developers and power users who need full visibility into the data
 */

/**
 * Debug configuration for admin renders
 */
const ADMIN_DEBUG = {
    logSwings: true,
    logEvents: true,
    logPhases: true,
    logKeyLevels: true,
    logTimings: true,
    verboseLabels: true
};

/**
 * Color palette for admin renders (high contrast for visibility)
 */
const ADMIN_COLORS = {
    bullish: {
        primary: '#00ff88',      // Bright green
        secondary: 'rgba(0, 255, 136, 0.25)',
        stroke: '#00cc6a'
    },
    bearish: {
        primary: '#ff4466',      // Bright red
        secondary: 'rgba(255, 68, 102, 0.25)',
        stroke: '#cc3355'
    },
    neutral: {
        primary: '#888888',
        secondary: 'rgba(136, 136, 136, 0.25)',
        stroke: '#666666'
    },
    bos: {
        bullish: { fill: '#00ff88', stroke: '#00cc6a' },
        bearish: { fill: '#ff4466', stroke: '#cc3355' }
    },
    choch: {
        bullish: { fill: '#4488ff', stroke: '#3366cc' },
        bearish: { fill: '#ffaa00', stroke: '#cc8800' }
    },
    phases: {
        'mark-up': 'rgba(0, 255, 136, 0.25)',
        uptrend: 'rgba(0, 255, 136, 0.25)',
        'mark-down': 'rgba(255, 68, 102, 0.25)',
        downtrend: 'rgba(255, 68, 102, 0.25)',
        range: 'rgba(100, 180, 255, 0.25)',
        ranging: 'rgba(100, 180, 255, 0.25)',
        transition: 'rgba(180, 180, 180, 0.20)',
        unknown: 'rgba(150, 150, 150, 0.15)'
    },
    levels: {
        resistance: '#ff4466',
        support: '#00ff88',
        structural_high: '#ffaa00',
        structural_low: '#4488ff',
        unknown: '#888888'
    },
    swing: {
        external: '#ffd700',     // Gold for external swings
        internal: '#ffffff'      // White for internal swings
    }
};

/**
 * Helper: normalize various timestamp formats to milliseconds
 */
function normalizeTimestampAdmin(ts) {
    if (ts instanceof Date) return ts.getTime();
    if (typeof ts === 'number') return ts > 1e12 ? ts : ts * 1000;
    const parsed = Date.parse(ts);
    if (!isNaN(parsed)) return parsed;
    return NaN;
}

/**
 * Helper: normalize phase name to match color keys (mark-up, mark-down, range)
 */
function normalizePhaseNameAdmin(phaseName) {
    const normalized = (phaseName || '').toLowerCase().replace(/^phase\./, '');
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
}

/**
 * Performance timer for admin debugging
 */
function startTimer(label) {
    if (!ADMIN_DEBUG.logTimings) return null;
    return { label, start: performance.now() };
}

function endTimer(timer) {
    if (!timer) return;
    const duration = (performance.now() - timer.start).toFixed(2);
    console.log(`[Admin] ⏱ ${timer.label}: ${duration}ms`);
}

/**
 * Render phase rectangles with full debug info (instant, no animation)
 */
function renderPhaseRectanglesAdmin(group, phases, xScale, yScale) {
    if (!phases || phases.length === 0) return null;

    const timer = startTimer('Phase Rectangles');

    const xDomain = xScale.domain();
    const domainStartMs = xDomain?.[0] instanceof Date ? xDomain[0].getTime() : NaN;
    const domainEndMs = xDomain?.[1] instanceof Date ? xDomain[1].getTime() : NaN;

    const yRange = yScale.range();
    const yTop = Math.min(...yRange);
    const yBottom = Math.max(...yRange);
    const height = yBottom - yTop;

    const phasesLayer = group.append('g').attr('class', 'admin-phases-layer');
    const rectLayer = phasesLayer.append('g').attr('class', 'admin-phases-rects');
    const labelLayer = phasesLayer.append('g').attr('class', 'admin-phases-labels');

    let renderedCount = 0;

    phases.forEach((phase, index) => {
        const rawPhase = (phase.label || phase.phase || '').toString();
        const phaseName = normalizePhaseNameAdmin(rawPhase);

        const startMs = normalizeTimestampAdmin(phase.start_timestamp);
        if (isNaN(startMs)) {
            if (ADMIN_DEBUG.logPhases) console.warn(`[Admin] Phase ${index}: Invalid start timestamp`);
            return;
        }

        let endMs = normalizeTimestampAdmin(phase.end_timestamp);
        if (isNaN(endMs)) endMs = !isNaN(domainEndMs) ? domainEndMs : startMs;

        const clampedStart = !isNaN(domainStartMs) ? Math.max(startMs, domainStartMs) : startMs;
        const clampedEnd = !isNaN(domainEndMs) ? Math.min(endMs, domainEndMs) : endMs;
        if (clampedEnd <= clampedStart) return;

        const x0 = xScale(new Date(clampedStart));
        const x1 = xScale(new Date(clampedEnd));
        const width = Math.max(1, x1 - x0);

        const fill = ADMIN_COLORS.phases[phaseName] || ADMIN_COLORS.phases.unknown;
        const confidence = typeof phase.confidence === 'number' ? phase.confidence : null;
        const opacity = confidence == null ? 0.4 : Math.max(0.2, Math.min(0.6, 0.2 + confidence * 0.5));

        // Phase rectangle with border
        rectLayer.append('rect')
            .attr('class', 'admin-phase-rect')
            .attr('x', x0)
            .attr('y', yTop)
            .attr('width', width)
            .attr('height', height)
            .attr('fill', fill)
            .attr('stroke', fill.replace('0.25', '0.8').replace('0.20', '0.7'))
            .attr('stroke-width', 2)
            .attr('opacity', opacity)
            .style('pointer-events', 'none');

        // Verbose label with all info
        const labelParts = [phaseName.toUpperCase()];
        if (confidence != null) labelParts.push(`${(confidence * 100).toFixed(0)}%`);
        if (ADMIN_DEBUG.verboseLabels) {
            labelParts.push(`[${index}]`);
        }
        const labelText = labelParts.join(' ');

        // Label background
        const textWidth = labelText.length * 7 + 8;
        labelLayer.append('rect')
            .attr('x', x0 + 4)
            .attr('y', yTop + 4)
            .attr('width', textWidth)
            .attr('height', 18)
            .attr('fill', 'rgba(0, 0, 0, 0.8)')
            .attr('stroke', '#fff')
            .attr('stroke-width', 1)
            .attr('rx', 2);

        labelLayer.append('text')
            .attr('class', 'admin-phase-label')
            .attr('x', x0 + 8)
            .attr('y', yTop + 16)
            .attr('text-anchor', 'start')
            .attr('fill', '#fff')
            .attr('font-size', '11px')
            .attr('font-weight', 'bold')
            .attr('font-family', 'monospace')
            .text(labelText);

        renderedCount++;
    });

    if (ADMIN_DEBUG.logPhases) {
        console.log(`[Admin] Rendered ${renderedCount}/${phases.length} phases`);
    }

    endTimer(timer);
    return { rectLayer, labelLayer, count: renderedCount };
}

/**
 * Render BOS/CHoCH labels with full debug info (admin style)
 */
function renderStructureEventLabelsAdmin(group, events, xScale, yScale) {
    if (!events || events.length === 0) return;

    const timer = startTimer('Structure Event Labels');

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

    const labelsGroup = group.append('g').attr('class', 'admin-events-group');

    let bosCount = 0, chochCount = 0;

    selected.forEach((event, index) => {
        const type = event.type || event.event_type || event.eventType;
        const tsMs = normalizeTimestampAdmin(event.timestamp);
        if (isNaN(tsMs)) return;

        const triggerPrice = event.trigger_price ?? event.triggerPrice ?? event.price;
        if (typeof triggerPrice !== 'number') return;

        const x = xScale(new Date(tsMs));
        const y = yScale(triggerPrice);
        if (isNaN(x) || isNaN(y)) return;

        const isBullish = event.direction === 'bullish';
        
        let colors, label;
        if (type === 'CHoCH') {
            colors = isBullish ? ADMIN_COLORS.choch.bullish : ADMIN_COLORS.choch.bearish;
            label = isBullish ? 'CHoCH↑' : 'CHoCH↓';
            chochCount++;
        } else {
            colors = isBullish ? ADMIN_COLORS.bos.bullish : ADMIN_COLORS.bos.bearish;
            label = isBullish ? 'BOS↑' : 'BOS↓';
            bosCount++;
        }

        // Add index for debugging
        if (ADMIN_DEBUG.verboseLabels) {
            label += ` [${index}]`;
        }

        const rectHeight = 20;
        const rectWidth = label.length * 8 + 12;

        // Background with thick border
        labelsGroup.append('rect')
            .attr('x', x - rectWidth / 2)
            .attr('y', y - rectHeight / 2)
            .attr('width', rectWidth)
            .attr('height', rectHeight)
            .attr('fill', colors.fill)
            .attr('stroke', colors.stroke)
            .attr('stroke-width', 2)
            .attr('rx', 4)
            .attr('class', `admin-label-bg ${type.toLowerCase()}`);

        labelsGroup.append('text')
            .attr('x', x)
            .attr('y', y + 5)
            .attr('text-anchor', 'middle')
            .attr('fill', '#000')
            .attr('font-size', '11px')
            .attr('font-weight', 'bold')
            .attr('font-family', 'monospace')
            .attr('class', `admin-label ${type.toLowerCase()}`)
            .text(label);

        // Price tooltip on hover
        labelsGroup.append('title')
            .text(`${type} ${event.direction}\nPrice: ${triggerPrice.toFixed(2)}\nTime: ${new Date(tsMs).toISOString()}`);
    });

    if (ADMIN_DEBUG.logEvents) {
        console.log(`[Admin] Rendered ${selected.length} events (BOS: ${bosCount}, CHoCH: ${chochCount})`);
    }

    endTimer(timer);
}

/**
 * Render swing zig-zag with full detail (admin style - instant, all info visible)
 */
function renderSwingZigZagAdmin(group, swings, xScale, yScale) {
    if (!swings || swings.length < 2) {
        if (ADMIN_DEBUG.logSwings) console.log('[Admin] Not enough swings for zig-zag');
        return;
    }

    const timer = startTimer('Swing Zig-Zag');

    const zigzagGroup = group.append('g').attr('class', 'admin-zigzag-group');

    const sortedSwings = [...swings].sort((a, b) => {
        return normalizeTimestampAdmin(a.timestamp) - normalizeTimestampAdmin(b.timestamp);
    });

    const pathPoints = [];
    sortedSwings.forEach((swing, i) => {
        const timestampMs = normalizeTimestampAdmin(swing.timestamp);
        const x = xScale(new Date(timestampMs));
        const y = yScale(swing.price);
        if (!isNaN(x) && !isNaN(y)) {
            pathPoints.push({ x, y, swing, index: i });
        }
    });

    if (pathPoints.length < 2) return;

    // Draw line segments with thick strokes
    for (let i = 0; i < pathPoints.length - 1; i++) {
        const p1 = pathPoints[i];
        const p2 = pathPoints[i + 1];
        const goingUp = p2.y < p1.y;
        const lineColor = goingUp ? ADMIN_COLORS.bullish.primary : ADMIN_COLORS.bearish.primary;

        zigzagGroup.append('line')
            .attr('x1', p1.x)
            .attr('y1', p1.y)
            .attr('x2', p2.x)
            .attr('y2', p2.y)
            .attr('stroke', lineColor)
            .attr('stroke-width', 3)
            .attr('stroke-linecap', 'round')
            .attr('class', 'admin-zigzag-segment');
    }

    // Draw detailed swing points
    pathPoints.forEach((point) => {
        const isHigh = point.swing.type === 'high';
        const structure = point.swing.structure || (isHigh ? 'H' : 'L');
        const swingClass = point.swing.swing_class || 'internal';
        const isExternal = swingClass === 'external';
        
        const color = isHigh ? ADMIN_COLORS.bullish.primary : ADMIN_COLORS.bearish.primary;
        const borderColor = isExternal ? ADMIN_COLORS.swing.external : ADMIN_COLORS.swing.internal;
        
        // Larger points for admin view
        const pointRadius = isExternal ? 8 : 6;

        zigzagGroup.append('circle')
            .attr('cx', point.x)
            .attr('cy', point.y)
            .attr('r', pointRadius)
            .attr('fill', color)
            .attr('stroke', borderColor)
            .attr('stroke-width', isExternal ? 3 : 2)
            .attr('class', `admin-swing-point ${point.swing.type} ${swingClass}`)
            .style('cursor', 'pointer')
            .append('title')
            .text(`[${point.index}] ${structure} (${swingClass.toUpperCase()})\nPrice: ${point.swing.price.toFixed(4)}\nType: ${point.swing.type}${point.swing.htf_level ? '\nHTF Level: ' + point.swing.htf_level.toFixed(4) : ''}`);

        // Structure label
        const labelOffset = isHigh ? -22 : 22;
        const labelY = point.y + labelOffset;
        
        const labelText = ADMIN_DEBUG.verboseLabels ? `${structure}[${point.index}]` : structure;
        const textWidth = labelText.length * 8 + 8;
        const rectHeight = 18;
        
        zigzagGroup.append('rect')
            .attr('x', point.x - textWidth / 2)
            .attr('y', labelY - rectHeight / 2)
            .attr('width', textWidth)
            .attr('height', rectHeight)
            .attr('fill', 'rgba(0, 0, 0, 0.85)')
            .attr('stroke', color)
            .attr('stroke-width', 1.5)
            .attr('rx', 3)
            .attr('class', 'admin-swing-label-bg');

        zigzagGroup.append('text')
            .attr('x', point.x)
            .attr('y', labelY + 5)
            .attr('text-anchor', 'middle')
            .attr('fill', color)
            .attr('font-size', '11px')
            .attr('font-weight', 'bold')
            .attr('font-family', 'monospace')
            .attr('class', 'admin-swing-label')
            .text(labelText);
        
        // External/Internal badge
        const badgeOffset = isHigh ? -42 : 42;
        const badgeY = point.y + badgeOffset;
        const badgeText = isExternal ? 'EXT' : 'INT';
        const badgeColor = isExternal ? ADMIN_COLORS.swing.external : ADMIN_COLORS.neutral.primary;
        const badgeWidth = 36;
        const badgeHeight = 16;
        
        zigzagGroup.append('rect')
            .attr('x', point.x - badgeWidth / 2)
            .attr('y', badgeY - badgeHeight / 2)
            .attr('width', badgeWidth)
            .attr('height', badgeHeight)
            .attr('fill', 'rgba(0, 0, 0, 0.8)')
            .attr('stroke', badgeColor)
            .attr('stroke-width', 1.5)
            .attr('rx', 2)
            .attr('class', `admin-swing-class-badge ${swingClass}`);

        zigzagGroup.append('text')
            .attr('x', point.x)
            .attr('y', badgeY + 4)
            .attr('text-anchor', 'middle')
            .attr('fill', badgeColor)
            .attr('font-size', '10px')
            .attr('font-weight', '600')
            .attr('font-family', 'monospace')
            .attr('class', `admin-swing-class-text ${swingClass}`)
            .text(badgeText);
    });

    if (ADMIN_DEBUG.logSwings) {
        const external = pathPoints.filter(p => p.swing.swing_class === 'external').length;
        const internal = pathPoints.filter(p => p.swing.swing_class !== 'external').length;
        console.log(`[Admin] Rendered ${pathPoints.length} swings (External: ${external}, Internal: ${internal})`);
    }

    endTimer(timer);
}

/**
 * Render HTF zig-zag with source info (admin style)
 */
function renderHTFZigZagAdmin(group, htfSwings, xScale, yScale, htfTimeframe = 'HTF', chartData = null) {
    if (!htfSwings || htfSwings.length < 2) return;

    const timer = startTimer(`HTF Zig-Zag (${htfTimeframe})`);

    const htfGroup = group.append('g').attr('class', 'admin-htf-zigzag-group');

    const sortedSwings = [...htfSwings].sort((a, b) => {
        return normalizeTimestampAdmin(a.timestamp) - normalizeTimestampAdmin(b.timestamp);
    });

    const pathPoints = [];
    sortedSwings.forEach((swing, i) => {
        const timestampMs = normalizeTimestampAdmin(swing.timestamp);
        const x = xScale(new Date(timestampMs));
        const y = yScale(swing.price);
        if (!isNaN(x) && !isNaN(y)) {
            pathPoints.push({ x, y, swing, index: i });
        }
    });

    if (pathPoints.length < 2) return;

    // Dashed lines for HTF
    for (let i = 0; i < pathPoints.length - 1; i++) {
        const p1 = pathPoints[i];
        const p2 = pathPoints[i + 1];

        htfGroup.append('line')
            .attr('x1', p1.x)
            .attr('y1', p1.y)
            .attr('x2', p2.x)
            .attr('y2', p2.y)
            .attr('stroke', ADMIN_COLORS.neutral.primary)
            .attr('stroke-width', 2.5)
            .attr('stroke-dasharray', '8,6')
            .attr('opacity', 0.7)
            .attr('class', 'admin-htf-zigzag-segment');
    }

    // HTF swing markers
    pathPoints.forEach((point) => {
        const isHigh = point.swing.type === 'high';
        const structure = point.swing.structure || (isHigh ? 'H' : 'L');

        htfGroup.append('circle')
            .attr('cx', point.x)
            .attr('cy', point.y)
            .attr('r', 5)
            .attr('fill', ADMIN_COLORS.neutral.primary)
            .attr('stroke', '#fff')
            .attr('stroke-width', 2)
            .attr('opacity', 0.8)
            .attr('class', `admin-htf-swing-point ${point.swing.type}`)
            .append('title')
            .text(`HTF(${htfTimeframe}): ${structure}\nPrice: ${point.swing.price.toFixed(4)}`);

        // Small label
        const labelOffset = isHigh ? -12 : 12;
        htfGroup.append('text')
            .attr('x', point.x)
            .attr('y', point.y + labelOffset)
            .attr('text-anchor', 'middle')
            .attr('fill', ADMIN_COLORS.neutral.primary)
            .attr('font-size', '9px')
            .attr('font-weight', 'bold')
            .attr('font-family', 'monospace')
            .attr('opacity', 0.7)
            .text(`${htfTimeframe}:${structure}`);
    });

    if (ADMIN_DEBUG.logSwings) {
        console.log(`[Admin] Rendered ${pathPoints.length} HTF(${htfTimeframe}) swings`);
    }

    endTimer(timer);
}

/**
 * Render key levels with full metadata (admin style)
 */
function renderKeyLevelsAdmin(group, keyLevels, xScale, yScale) {
    if (!keyLevels || keyLevels.length === 0) return;

    const timer = startTimer('Key Levels');

    const levelsGroup = group.append('g').attr('class', 'admin-key-levels-group');

    const xRange = xScale.range();
    const xStart = Math.min(xRange[0], xRange[1]);
    const xEnd = Math.max(xRange[0], xRange[1]);

    keyLevels.forEach((level, index) => {
        if (!level || typeof level.price !== 'number') return;

        const y = yScale(level.price);
        if (isNaN(y)) return;

        const levelType = level.levelType || 'unknown';
        const strength = level.strength || 1.0;
        const touches = level.touches || 1;
        const isHTF = level.is_htf || false;
        const isLTF = level.is_ltf || false;
        const source = level.source || 'unknown';

        const color = ADMIN_COLORS.levels[levelType] || ADMIN_COLORS.levels.unknown;
        const lineWidth = isHTF ? 2 : Math.min(3, 1.5 + touches * 0.4);
        const dashArray = isHTF ? '10,5' : 'none';
        const opacity = Math.min(0.9, 0.4 + strength * 0.5);

        const levelGroup = levelsGroup.append('g')
            .attr('class', `admin-key-level admin-key-level-${levelType}`)
            .attr('data-index', index);

        // Horizontal line
        levelGroup.append('line')
            .attr('x1', xStart)
            .attr('y1', y)
            .attr('x2', xEnd)
            .attr('y2', y)
            .attr('stroke', color)
            .attr('stroke-width', lineWidth)
            .attr('stroke-dasharray', dashArray)
            .attr('opacity', opacity);

        // Full info label on left
        const typeLabel = levelType.replace('_', ' ').toUpperCase();
        const sourceLabel = source.toUpperCase();
        const fullLabel = `${typeLabel} [${index}] S:${strength.toFixed(2)} T:${touches}`;
        const typeLabelX = xStart + 8;
        const typeLabelY = y - 6;
        const typeLabelWidth = fullLabel.length * 6 + 8;

        levelGroup.append('rect')
            .attr('x', typeLabelX - 2)
            .attr('y', typeLabelY - 12)
            .attr('width', typeLabelWidth)
            .attr('height', 18)
            .attr('fill', 'rgba(0, 0, 0, 0.9)')
            .attr('stroke', color)
            .attr('stroke-width', 1.5)
            .attr('rx', 2);

        levelGroup.append('text')
            .attr('x', typeLabelX)
            .attr('y', typeLabelY)
            .attr('text-anchor', 'start')
            .attr('fill', '#fff')
            .attr('font-size', '10px')
            .attr('font-weight', 'bold')
            .attr('font-family', 'monospace')
            .text(fullLabel);

        // Price label on right
        const priceText = `$${level.price.toFixed(4)}`;
        const priceLabelX = xEnd - 8;
        const priceLabelWidth = priceText.length * 7 + 8;

        levelGroup.append('rect')
            .attr('x', priceLabelX - priceLabelWidth - 2)
            .attr('y', y - 16)
            .attr('width', priceLabelWidth)
            .attr('height', 18)
            .attr('fill', color)
            .attr('stroke', '#fff')
            .attr('stroke-width', 1)
            .attr('rx', 2);

        levelGroup.append('text')
            .attr('x', priceLabelX - 4)
            .attr('y', y - 4)
            .attr('text-anchor', 'end')
            .attr('fill', '#000')
            .attr('font-size', '11px')
            .attr('font-weight', 'bold')
            .attr('font-family', 'monospace')
            .text(priceText);

        // HTF/LTF indicator
        if (isHTF || isLTF) {
            const tfIndicator = isHTF ? `HTF:${sourceLabel}` : `LTF:${sourceLabel}`;
            const tfX = typeLabelX + typeLabelWidth + 5;
            
            levelGroup.append('rect')
                .attr('x', tfX - 2)
                .attr('y', typeLabelY - 12)
                .attr('width', tfIndicator.length * 6 + 6)
                .attr('height', 18)
                .attr('fill', isHTF ? 'rgba(100, 100, 255, 0.8)' : 'rgba(255, 200, 100, 0.8)')
                .attr('rx', 2);

            levelGroup.append('text')
                .attr('x', tfX)
                .attr('y', typeLabelY)
                .attr('text-anchor', 'start')
                .attr('fill', '#000')
                .attr('font-size', '9px')
                .attr('font-weight', 'bold')
                .attr('font-family', 'monospace')
                .text(tfIndicator);
        }
    });

    if (ADMIN_DEBUG.logKeyLevels) {
        const htfCount = keyLevels.filter(l => l.is_htf).length;
        const ltfCount = keyLevels.filter(l => l.is_ltf).length;
        console.log(`[Admin] Rendered ${keyLevels.length} key levels (HTF: ${htfCount}, LTF: ${ltfCount})`);
    }

    endTimer(timer);
}

/**
 * Get HTF timeframe reference
 */
function getHTFForTimeframeAdmin(timeframe) {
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
 * Main render function for admin-side visualization
 * Instant rendering with full debug information
 */
function renderUniversalStructureAdmin(pipelineData, chartData, overlay, xScale, yScale, options = {}) {
    const totalTimer = startTimer('Total Admin Render');

    const {
        showSwings = true,
        showEvents = true,
        showPhases = true,
        showHTFSwings = true,
        showKeyLevels = true,
        selectedTimeframe = '1h',
        clearExisting = true,
        debug = ADMIN_DEBUG
    } = options;

    // Override debug settings if provided
    Object.assign(ADMIN_DEBUG, debug);

    if (!pipelineData) {
        console.warn('[Admin] No pipeline data to render');
        return;
    }

    console.log('[Admin] ═══════════════════════════════════════');
    console.log(`[Admin] Rendering Universal Structure (TF: ${selectedTimeframe})`);
    console.log('[Admin] ═══════════════════════════════════════');

    // Clear existing admin renders
    if (clearExisting) {
        overlay.selectAll('.admin-structure-group').remove();
    }

    const structureGroup = overlay.append('g').attr('class', 'admin-structure-group');

    // Extract data
    const events = pipelineData.events?.filter(e => e.timeframe === selectedTimeframe) || [];
    const phases = pipelineData.phases_by_timeframe?.[selectedTimeframe] || [];
    const swings = pipelineData.swings?.[selectedTimeframe] || [];
    const keyLevels = pipelineData.key_levels_by_timeframe?.[selectedTimeframe] || [];

    const htfTimeframe = getHTFForTimeframeAdmin(selectedTimeframe);
    const htfSwings = htfTimeframe ? (pipelineData.swings?.[htfTimeframe] || []) : [];

    console.log(`[Admin] Data summary:`);
    console.log(`[Admin]   Swings: ${swings.length}`);
    console.log(`[Admin]   Events: ${events.length}`);
    console.log(`[Admin]   Phases: ${phases.length}`);
    console.log(`[Admin]   Key Levels: ${keyLevels.length}`);
    console.log(`[Admin]   HTF (${htfTimeframe || 'N/A'}) Swings: ${htfSwings.length}`);

    // Render layers in order (back to front)
    
    if (showPhases && phases.length > 0) {
        renderPhaseRectanglesAdmin(structureGroup, phases, xScale, yScale);
    }

    if (showKeyLevels && keyLevels.length > 0) {
        renderKeyLevelsAdmin(structureGroup, keyLevels, xScale, yScale);
    }

    if (showHTFSwings && htfSwings.length > 0) {
        renderHTFZigZagAdmin(structureGroup, htfSwings, xScale, yScale, htfTimeframe, chartData);
    }

    if (showSwings && swings.length > 0) {
        renderSwingZigZagAdmin(structureGroup, swings, xScale, yScale);
    }

    if (showEvents && events.length > 0) {
        renderStructureEventLabelsAdmin(structureGroup, events, xScale, yScale);
    }

    console.log('[Admin] ═══════════════════════════════════════');
    console.log('[Admin] ✅ Admin render complete');
    endTimer(totalTimer);
    console.log('[Admin] ═══════════════════════════════════════\n');
}

// Export for use in market-chart.js
if (typeof window !== 'undefined') {
    window.renderUniversalStructureAdmin = renderUniversalStructureAdmin;
    window.renderPhaseRectanglesAdmin = renderPhaseRectanglesAdmin;
    window.renderStructureEventLabelsAdmin = renderStructureEventLabelsAdmin;
    window.renderSwingZigZagAdmin = renderSwingZigZagAdmin;
    window.renderHTFZigZagAdmin = renderHTFZigZagAdmin;
    window.renderKeyLevelsAdmin = renderKeyLevelsAdmin;
    window.getHTFForTimeframeAdmin = getHTFForTimeframeAdmin;
    window.ADMIN_DEBUG = ADMIN_DEBUG;
}
