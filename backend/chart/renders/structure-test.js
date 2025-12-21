/**
 * Fixed Universal Structure Pipeline Visualization
 * 
 * Minimal renderer for Universal Structure Pipeline visualization
 */

/**
 * Helper: normalize various timestamp formats to milliseconds
 */
function normalizeTimestamp(ts) {
    // If already a Date
    if (ts instanceof Date) return ts.getTime();

    // If a number: assume seconds if small, milliseconds if large
    if (typeof ts === 'number') {
        return ts > 1e12 ? ts : ts * 1000;
    }

    // If string, try to parse
    const parsed = Date.parse(ts);
    if (!isNaN(parsed)) return parsed;

    // Fallback: return NaN
    return NaN;
}

/**
 * Render phase rectangles as background regions (placeholder - phases not yet implemented)
 */
function renderPhaseRectangles(group, phases, xScale, yScale) {
    if (!phases || phases.length === 0) return;

    // Use the same palette already used by phase-render.js (PHASE_COLORS_D3)
    // but mapped to universal phase names.
    const PHASE_FILL = {
        uptrend: 'rgba(16, 185, 129, 0.30)',
        downtrend: 'rgba(239, 68, 68, 0.30)',
        ranging: 'rgba(147, 197, 253, 0.30)',
        transition: 'rgba(156, 163, 175, 0.25)',
        unknown: 'rgba(156, 163, 175, 0.25)'
    };

    const xDomain = xScale.domain();
    const domainStartMs = xDomain?.[0] instanceof Date ? xDomain[0].getTime() : NaN;
    const domainEndMs = xDomain?.[1] instanceof Date ? xDomain[1].getTime() : NaN;

    // Full chart height (yScale range is typically [height, 0])
    const yRange = yScale.range();
    const yTop = Math.min(...yRange);
    const yBottom = Math.max(...yRange);
    const height = yBottom - yTop;

    const phasesLayer = group.append('g').attr('class', 'universal-phases-layer');
    const rectLayer = phasesLayer.append('g').attr('class', 'universal-phases-rects');
    const labelLayer = phasesLayer.append('g').attr('class', 'universal-phases-labels');

    for (const phase of phases) {
        const rawPhase = (phase.label || phase.phase || '').toString();
        const phaseName = rawPhase
            .replace(/^Phase\./, '')
            .toLowerCase();

        const startMs = normalizeTimestamp(phase.start_timestamp);
        if (isNaN(startMs)) continue;

        let endMs = normalizeTimestamp(phase.end_timestamp);
        if (isNaN(endMs)) {
            endMs = !isNaN(domainEndMs) ? domainEndMs : startMs;
        }

        // Clamp to viewport domain if available
        const clampedStart = !isNaN(domainStartMs) ? Math.max(startMs, domainStartMs) : startMs;
        const clampedEnd = !isNaN(domainEndMs) ? Math.min(endMs, domainEndMs) : endMs;
        if (clampedEnd <= clampedStart) continue;

        const x0 = xScale(new Date(clampedStart));
        const x1 = xScale(new Date(clampedEnd));
        const width = Math.max(1, x1 - x0);

        const fill = PHASE_FILL[phaseName] || PHASE_FILL.unknown;
        const stroke = fill
            .replace('0.30', '0.70')
            .replace('0.25', '0.60');

        const confidence = typeof phase.confidence === 'number' ? phase.confidence : null;
        const opacity = confidence == null ? 0.35 : Math.max(0.15, Math.min(0.55, 0.15 + confidence * 0.55));

        const phaseGroup = rectLayer.append('g').attr('class', 'universal-phase-group');

        phaseGroup.append('rect')
            .attr('class', 'universal-phase-rect')
            .attr('x', x0)
            .attr('y', yTop)
            .attr('width', width)
            .attr('height', height)
            .attr('fill', fill)
            .attr('stroke', stroke)
            .attr('stroke-width', 1)
            .attr('opacity', opacity)
            .style('pointer-events', 'none');

        const labelText = phaseName ? phaseName.toUpperCase() : 'PHASE';
        const label = confidence == null ? labelText : `${labelText} ${(confidence * 100).toFixed(0)}%`;

        // Label near top-left inside the rectangle, with small padding
        labelLayer.append('text')
            .attr('class', 'universal-phase-label')
            .attr('x', x0 + 6)
            .attr('y', yTop + 14)
            .attr('text-anchor', 'start')
            .attr('fill', '#000')
            .attr('font-size', '10px')
            .attr('font-weight', 'bold')
            .attr('opacity', 0.9)
            .style('pointer-events', 'none')
            .text(label);
    }

    // Ensure labels are above the phase rectangles
    if (typeof labelLayer.raise === 'function') {
        labelLayer.raise();
    }

    return { rectLayer, labelLayer };
}

/**
 * Render BOS + CHoCH labels at the trigger swing point.
 * CHoCH overrides BOS for the same trigger swing.
 */
function renderStructureEventLabels(group, events, xScale, yScale) {
    if (!events || events.length === 0) return;

    // Prefer CHoCH over BOS for the same trigger swing
    const byTrigger = new Map();
    for (const e of events) {
        const type = e.type || e.event_type || e.eventType;
        if (type !== 'BOS' && type !== 'CHoCH') continue;

        const key = e.trigger_swing_id || e.triggerSwingId || e.event_id || e.eventId || `${e.timestamp}-${e.direction}`;
        const existing = byTrigger.get(key);
        if (!existing) {
            byTrigger.set(key, e);
            continue;
        }

        const existingType = existing.type || existing.event_type || existing.eventType;
        if (existingType === 'BOS' && type === 'CHoCH') {
            byTrigger.set(key, e);
        }
    }

    const selected = Array.from(byTrigger.values());
    if (selected.length === 0) return;

    const labelsGroup = group.append('g').attr('class', 'structure-events-group');

    selected.forEach((event) => {
        const type = event.type || event.event_type || event.eventType;
        const tsMs = normalizeTimestamp(event.timestamp);
        if (isNaN(tsMs)) return;

        const triggerPrice = (
            typeof event.trigger_price === 'number' ? event.trigger_price :
            (typeof event.triggerPrice === 'number' ? event.triggerPrice : null)
        );
        const price = triggerPrice ?? event.price;
        if (typeof price !== 'number') return;

        const x = xScale(new Date(tsMs));
        const y = yScale(price);
        if (!x || !y || isNaN(x) || isNaN(y)) return;

        const isBullish = event.direction === 'bullish';

        let color;
        let backgroundColor;
        let fallbackLabel;

        if (type === 'CHoCH') {
            // Reversal colors
            if (isBullish) {
                color = '#3b82f6';
                backgroundColor = 'rgba(59, 130, 246, 0.9)';
                fallbackLabel = 'CHoCH↑';
            } else {
                color = '#f59e0b';
                backgroundColor = 'rgba(245, 158, 11, 0.9)';
                fallbackLabel = 'CHoCH↓';
            }
        } else {
            // BOS continuation colors
            if (isBullish) {
                color = '#22c55e';
                backgroundColor = 'rgba(34, 197, 94, 0.9)';
                fallbackLabel = 'BOS↑';
            } else {
                color = '#ef4444';
                backgroundColor = 'rgba(239, 68, 68, 0.9)';
                fallbackLabel = 'BOS↓';
            }
        }

        const label = event.label || fallbackLabel;

        const rectHeight = 16;
        const rectWidth = Math.max(42, label.length * 7 + 10);

        labelsGroup.append('rect')
            .attr('x', x - rectWidth / 2)
            .attr('y', y - rectHeight / 2)
            .attr('width', rectWidth)
            .attr('height', rectHeight)
            .attr('fill', backgroundColor)
            .attr('stroke', color)
            .attr('stroke-width', 1.5)
            .attr('rx', 3)
            .attr('class', `structure-label-bg ${String(type).toLowerCase()}`);

        labelsGroup.append('text')
            .attr('x', x)
            .attr('y', y + 4)
            .attr('text-anchor', 'middle')
            .attr('fill', 'white')
            .attr('font-size', '10px')
            .attr('font-weight', 'bold')
            .attr('class', `structure-label ${String(type).toLowerCase()}`)
            .text(label);
    });
}

// Backward compatible name (older callers)
function renderBOSLabels(group, events, xScale, yScale, _options = {}) {
    return renderStructureEventLabels(group, events, xScale, yScale);
}

// Backward compatible export name (used by earlier code)
function renderEventLabels(group, events, xScale, yScale, options = {}) {
    return renderStructureEventLabels(group, events, xScale, yScale, options);
}

/**
 * Render zig-zag lines connecting swing points
 */
function renderSwingZigZag(group, swings, xScale, yScale) {
    if (!swings || swings.length < 2) {
        console.log('  Not enough swings for zig-zag (need at least 2), got:', swings?.length || 0);
        return;
    }

    const zigzagGroup = group.append('g').attr('class', 'zigzag-group');

    // Sort swings by timestamp
    const sortedSwings = [...swings].sort((a, b) => {
        const tsA = normalizeTimestamp(a.timestamp);
        const tsB = normalizeTimestamp(b.timestamp);
        return tsA - tsB;
    });

    console.log(`  Drawing zig-zag with ${sortedSwings.length} swing points`);
    if (sortedSwings.length > 0) {
        console.log('    First swing:', sortedSwings[0]);
        console.log('    Last swing:', sortedSwings[sortedSwings.length - 1]);
    }

    // Build path data for the zig-zag line
    const pathPoints = [];
    
    sortedSwings.forEach((swing, index) => {
        const timestampMs = normalizeTimestamp(swing.timestamp);
        const date = new Date(timestampMs);
        const x = xScale(date);
        const y = yScale(swing.price);

        if (index < 3) {
            console.log(`    Swing ${index}: ts=${timestampMs}, x=${x}, y=${y}, price=${swing.price}`);
        }

        if (!isNaN(x) && !isNaN(y) && x !== undefined && y !== undefined) {
            pathPoints.push({ x, y, swing });
        }
    });

    console.log(`  Valid path points: ${pathPoints.length}`);

    if (pathPoints.length < 2) {
        console.log('  Not enough valid points for zig-zag line');
        return;
    }

    // Draw the zig-zag path manually using line segments
    for (let i = 0; i < pathPoints.length - 1; i++) {
        const p1 = pathPoints[i];
        const p2 = pathPoints[i + 1];
        
        // Determine line color based on direction (going up or down)
        const goingUp = p2.y < p1.y;  // y is inverted in SVG (lower y = higher on screen)
        const lineColor = goingUp ? 'rgba(34, 197, 94, 0.9)' : 'rgba(239, 68, 68, 0.9)';  // Green up, Red down
        
        zigzagGroup.append('line')
            .attr('x1', p1.x)
            .attr('y1', p1.y)
            .attr('x2', p2.x)
            .attr('y2', p2.y)
            .attr('stroke', lineColor)
            .attr('stroke-width', 2.5)
            .attr('stroke-linecap', 'round')
            .attr('class', 'zigzag-segment');
    }

    // Draw circles at each swing point with structure labels
    pathPoints.forEach((point, index) => {
        const isHigh = point.swing.type === 'high';
        const structure = point.swing.structure || (isHigh ? 'H' : 'L');
        
        // Color based on swing type
        const color = isHigh ? '#22c55e' : '#ef4444';  // Green for highs, red for lows
        const bgColor = isHigh ? 'rgba(34, 197, 94, 0.15)' : 'rgba(239, 68, 68, 0.15)';
        
        // Draw larger circle at swing point
        zigzagGroup.append('circle')
            .attr('cx', point.x)
            .attr('cy', point.y)
            .attr('r', 6)
            .attr('fill', color)
            .attr('stroke', 'white')
            .attr('stroke-width', 2)
            .attr('class', `swing-point ${point.swing.type}`)
            .style('cursor', 'pointer')
            .append('title')
            .text(`${structure}\nPrice: ${point.swing.price.toFixed(2)}\nType: ${point.swing.type}`);

        // Always add structure label (HH, HL, LH, LL, H, L)
        const labelOffset = isHigh ? -20 : 20;
        const labelY = point.y + labelOffset;
        
        // Background box for label
        const textWidth = structure.length * 8 + 8;
        const rectHeight = 16;
        
        zigzagGroup.append('rect')
            .attr('x', point.x - textWidth / 2)
            .attr('y', labelY - rectHeight / 2)
            .attr('width', textWidth)
            .attr('height', rectHeight)
            .attr('fill', bgColor)
            .attr('stroke', color)
            .attr('stroke-width', 1)
            .attr('rx', 3)
            .attr('class', 'swing-label-bg');

        zigzagGroup.append('text')
            .attr('x', point.x)
            .attr('y', labelY + 4)
            .attr('text-anchor', 'middle')
            .attr('fill', color)
            .attr('font-size', '11px')
            .attr('font-weight', 'bold')
            .attr('class', 'swing-label')
            .text(structure);
        
        if (index < 5) {
            console.log(`    Swing ${index}: ${structure} at x=${point.x.toFixed(1)}, y=${point.y.toFixed(1)}, price=${point.swing.price}`);
        }
    });

    console.log(`  ✓ Rendered zig-zag with ${pathPoints.length} swing points (${pathPoints.length - 1} line segments)`);
}

/**
 * Render the complete Universal Structure Pipeline visualization
 * Updated to properly handle event types
 */
function renderUniversalStructure(pipelineData, chartData, overlay, xScale, yScale, options = {}) {
    const {
        showSwings = true,
        showEvents = false,
        showPhases = false,
        selectedTimeframe = '1h',
        clearExisting = true
    } = options;

    if (!pipelineData) {
        console.warn('No pipeline data to render');
        return;
    }

    // Clear existing
    if (clearExisting) {
        overlay.selectAll('.universal-structure-group').remove();
    }

    const structureGroup = overlay.append('g').attr('class', 'universal-structure-group');

    const events = pipelineData.events?.filter(e => e.timeframe === selectedTimeframe) || [];
    const phases = pipelineData.phases_by_timeframe?.[selectedTimeframe] || [];
    const swings = pipelineData.swings?.[selectedTimeframe] || [];

    console.log(`  Swings: ${swings.length}`);
    console.log(`  Events: ${events.length} total`);
    console.log(`  Phases: ${phases.length}`);

    // Render in order: phases (background) -> zig-zag lines -> swing points -> events (foreground)
    let phaseLayers = null;
    if (showPhases && phases.length > 0) {
        phaseLayers = renderPhaseRectangles(structureGroup, phases, xScale, yScale);
    }

    // Render swing zig-zag lines
    if (showSwings && swings.length > 0) {
        renderSwingZigZag(structureGroup, swings, xScale, yScale);
    } else if (showSwings) {
        console.log('  No swing data available for zig-zag');
    }

    if (showEvents) {
        if (events.length > 0) {
            renderStructureEventLabels(structureGroup, events, xScale, yScale);
        } else {
            console.warn('  No events to render');
        }
    }

    // Keep phase labels readable above swings/events
    if (phaseLayers?.labelLayer && typeof phaseLayers.labelLayer.raise === 'function') {
        phaseLayers.labelLayer.raise();
    }

    console.log('✅ Universal Structure rendering complete\n');
}

// Export for use in market-chart.js
if (typeof window !== 'undefined') {
    window.renderUniversalStructure = renderUniversalStructure;
    window.renderEventLabels = renderEventLabels;
    window.renderBOSLabels = renderBOSLabels;
    window.renderStructureEventLabels = renderStructureEventLabels;
    window.renderSwingZigZag = renderSwingZigZag;
}