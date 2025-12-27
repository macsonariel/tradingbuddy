/**
 * Universal Structure Pipeline - Test Render
 * 
 * Test/development renderer with console logging and debug info.
 * Used for testing and validating the Universal Structure Pipeline output.
 * 
 * Related renderers:
 * - structure-client.js: Client-side with animations (end users)
 * - structure-admin.js: Admin-side with full debug info (developers)
 * - structure-test.js: Test/dev render with logging (this file)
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

    // Use phase colors for universal structure rendering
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
        const swingClass = point.swing.swing_class || 'internal';  // external or internal
        const isExternal = swingClass === 'external';
        
        // Color based on swing type
        const color = isHigh ? '#22c55e' : '#ef4444';  // Green for highs, red for lows
        const bgColor = isHigh ? 'rgba(34, 197, 94, 0.15)' : 'rgba(239, 68, 68, 0.15)';
        
        // External swings get a thicker border and different styling
        const pointRadius = isExternal ? 7 : 6;
        const borderWidth = isExternal ? 3 : 2;
        const borderColor = isExternal ? '#fbbf24' : 'white';  // Gold for external, white for internal
        
        // Draw larger circle at swing point
        zigzagGroup.append('circle')
            .attr('cx', point.x)
            .attr('cy', point.y)
            .attr('r', pointRadius)
            .attr('fill', color)
            .attr('stroke', borderColor)
            .attr('stroke-width', borderWidth)
            .attr('class', `swing-point ${point.swing.type} ${swingClass}`)
            .style('cursor', 'pointer')
            .append('title')
            .text(`${structure} (${swingClass.toUpperCase()})\nPrice: ${point.swing.price.toFixed(2)}\nType: ${point.swing.type}${point.swing.htf_level ? '\nHTF Level: ' + point.swing.htf_level.toFixed(2) : ''}`);

        // Structure label (HH, HL, LH, LL, H, L)
        const labelOffset = isHigh ? -20 : 20;
        const labelY = point.y + labelOffset;
        
        // Background box for structure label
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
        
        // Add external/internal badge
        const badgeOffset = isHigh ? -38 : 38;
        const badgeY = point.y + badgeOffset;
        const badgeText = isExternal ? 'EXT' : 'INT';
        const badgeColor = isExternal ? '#fbbf24' : '#6b7280';  // Gold for external, gray for internal
        const badgeBg = isExternal ? 'rgba(251, 191, 36, 0.2)' : 'rgba(107, 114, 128, 0.2)';
        const badgeWidth = 32;
        const badgeHeight = 14;
        
        zigzagGroup.append('rect')
            .attr('x', point.x - badgeWidth / 2)
            .attr('y', badgeY - badgeHeight / 2)
            .attr('width', badgeWidth)
            .attr('height', badgeHeight)
            .attr('fill', badgeBg)
            .attr('stroke', badgeColor)
            .attr('stroke-width', 1)
            .attr('rx', 2)
            .attr('class', `swing-class-badge ${swingClass}`);

        zigzagGroup.append('text')
            .attr('x', point.x)
            .attr('y', badgeY + 3.5)
            .attr('text-anchor', 'middle')
            .attr('fill', badgeColor)
            .attr('font-size', '9px')
            .attr('font-weight', '600')
            .attr('class', `swing-class-text ${swingClass}`)
            .text(badgeText);
        
        if (index < 5) {
            console.log(`    Swing ${index}: ${structure} (${swingClass}) at x=${point.x.toFixed(1)}, y=${point.y.toFixed(1)}, price=${point.swing.price}`);
        }
    });

    console.log(`  ✓ Rendered zig-zag with ${pathPoints.length} swing points (${pathPoints.length - 1} line segments)`);
}

/**
 * Render HTF (Higher Timeframe) zig-zag lines in the background
 * These are drawn with dashed lines and muted colors to show HTF structure context
 */
function renderHTFZigZag(group, htfSwings, xScale, yScale, htfTimeframe = 'HTF', chartData = null) {
    if (!htfSwings || htfSwings.length < 2) {
        console.log(`  Not enough HTF swings for zig-zag (need at least 2), got: ${htfSwings?.length || 0}`);
        return;
    }

    const htfZigzagGroup = group.append('g').attr('class', 'htf-zigzag-group');

    // Sort HTF swings by timestamp
    const sortedSwings = [...htfSwings].sort((a, b) => {
        const tsA = normalizeTimestamp(a.timestamp);
        const tsB = normalizeTimestamp(b.timestamp);
        return tsA - tsB;
    });

    console.log(`  Drawing HTF (${htfTimeframe}) zig-zag with ${sortedSwings.length} swing points`);

    // Build path points for HTF zig-zag
    const pathPoints = [];
    
    sortedSwings.forEach((swing) => {
        const timestampMs = normalizeTimestamp(swing.timestamp);
        const date = new Date(timestampMs);
        const x = xScale(date);
        const y = yScale(swing.price);

        if (!isNaN(x) && !isNaN(y) && x !== undefined && y !== undefined) {
            pathPoints.push({ x, y, swing });
        }
    });

    console.log(`  Valid HTF path points: ${pathPoints.length}`);

    if (pathPoints.length < 2) {
        console.log('  Not enough valid HTF points for zig-zag line');
        return;
    }

    // Draw the HTF zig-zag path with dashed lines and muted colors
    for (let i = 0; i < pathPoints.length - 1; i++) {
        const p1 = pathPoints[i];
        const p2 = pathPoints[i + 1];
        
        // Muted colors for HTF lines (gray/blue tone)
        const lineColor = 'rgba(156, 163, 175, 0.5)';  // Muted gray
        
        htfZigzagGroup.append('line')
            .attr('x1', p1.x)
            .attr('y1', p1.y)
            .attr('x2', p2.x)
            .attr('y2', p2.y)
            .attr('stroke', lineColor)
            .attr('stroke-width', 2)
            .attr('stroke-dasharray', '5,5')  // Dashed line
            .attr('stroke-linecap', 'round')
            .attr('opacity', 0.6)
            .attr('class', 'htf-zigzag-segment');
    }

    // Draw connection from last HTF swing to current price
    if (chartData && pathPoints.length > 0) {
        const lastPoint = pathPoints[pathPoints.length - 1];
        const currentPrice = chartData.close?.[chartData.close.length - 1];
        const currentTimestamp = chartData.x?.[chartData.x.length - 1];
        
        if (currentPrice && currentTimestamp) {
            const currentX = xScale(new Date(normalizeTimestamp(currentTimestamp)));
            const currentY = yScale(currentPrice);
            
            if (!isNaN(currentX) && !isNaN(currentY)) {
                // Draw dotted line to current price (different from dashed HTF lines)
                htfZigzagGroup.append('line')
                    .attr('x1', lastPoint.x)
                    .attr('y1', lastPoint.y)
                    .attr('x2', currentX)
                    .attr('y2', currentY)
                    .attr('stroke', 'rgba(156, 163, 175, 0.7)')
                    .attr('stroke-width', 2)
                    .attr('stroke-dasharray', '2,3')  // Dotted line (shorter dashes)
                    .attr('stroke-linecap', 'round')
                    .attr('opacity', 0.8)
                    .attr('class', 'htf-to-current-line');
                
                // Add a small marker at current price point
                htfZigzagGroup.append('circle')
                    .attr('cx', currentX)
                    .attr('cy', currentY)
                    .attr('r', 3)
                    .attr('fill', 'rgba(156, 163, 175, 0.8)')
                    .attr('stroke', 'white')
                    .attr('stroke-width', 1)
                    .attr('opacity', 0.8)
                    .attr('class', 'htf-current-price-marker')
                    .append('title')
                    .text(`Current Price: ${currentPrice.toFixed(2)}`);
                
                console.log(`  ✓ Connected last HTF swing to current price: ${currentPrice.toFixed(2)}`);
            }
        }
    }

    // Draw smaller circles at HTF swing points (less prominent)
    pathPoints.forEach((point) => {
        const isHigh = point.swing.type === 'high';
        const structure = point.swing.structure || (isHigh ? 'H' : 'L');
        
        // Muted colors for HTF swing points
        const color = 'rgba(156, 163, 175, 0.6)';  // Muted gray
        const bgColor = 'rgba(156, 163, 175, 0.1)';
        
        // Draw smaller circle at HTF swing point
        htfZigzagGroup.append('circle')
            .attr('cx', point.x)
            .attr('cy', point.y)
            .attr('r', 4)  // Smaller than LTF swings
            .attr('fill', color)
            .attr('stroke', 'rgba(156, 163, 175, 0.8)')
            .attr('stroke-width', 1.5)
            .attr('opacity', 0.7)
            .attr('class', `htf-swing-point ${point.swing.type}`)
            .style('cursor', 'pointer')
            .append('title')
            .text(`HTF (${htfTimeframe}): ${structure}\nPrice: ${point.swing.price.toFixed(2)}`);

        // Optional: Add small HTF label
        const labelOffset = isHigh ? -15 : 15;
        const labelY = point.y + labelOffset;
        
        htfZigzagGroup.append('text')
            .attr('x', point.x)
            .attr('y', labelY)
            .attr('text-anchor', 'middle')
            .attr('fill', 'rgba(156, 163, 175, 0.8)')
            .attr('font-size', '9px')
            .attr('font-weight', '500')
            .attr('opacity', 0.6)
            .attr('class', 'htf-swing-label')
            .text(structure);
    });

    console.log(`  ✓ Rendered HTF zig-zag with ${pathPoints.length} swing points`);
}

/**
 * Render key levels as horizontal lines across the chart
 */
function renderKeyLevels(group, keyLevels, xScale, yScale) {
    if (!keyLevels || !Array.isArray(keyLevels) || keyLevels.length === 0) {
        console.log('  No key levels to render');
        return;
    }

    console.log(`  Rendering ${keyLevels.length} key levels`);

    const keyLevelsGroup = group.append('g').attr('class', 'key-levels-group');

    // Define colors for different level types
    const LEVEL_COLORS = {
        'resistance': '#ef4444',        // Red
        'support': '#22c55e',          // Green
        'structural_high': '#f59e0b',  // Orange
        'structural_low': '#3b82f6',   // Blue
        'high': '#f59e0b',             // Orange (fallback)
        'low': '#3b82f6',              // Blue (fallback)
        'unknown': '#6b7280'           // Gray
    };

    // Get chart width for full horizontal lines
    const xRange = xScale.range();
    const chartWidth = Math.abs(xRange[1] - xRange[0]);
    const xStart = Math.min(xRange[0], xRange[1]);
    const xEnd = Math.max(xRange[0], xRange[1]);

    keyLevels.forEach((level, index) => {
        if (!level || typeof level.price !== 'number') {
            console.log(`    Skipping invalid level at index ${index}:`, level);
            return;
        }

        const price = level.price;
        const levelType = level.levelType || 'unknown';
        const strength = level.strength || 1.0;
        const touches = level.touches || 1;
        const source = level.source || 'unknown';
        const isHTF = level.is_htf || false;
        const isLTF = level.is_ltf || false;
        const label = level.label || levelType;

        // Calculate y position
        const y = yScale(price);
        if (isNaN(y)) {
            console.log(`    Skipping level with invalid y position: price=${price}, y=${y}`);
            return;
        }

        // Determine line color and style based on level type and HTF status
        const baseColor = LEVEL_COLORS[levelType] || LEVEL_COLORS.unknown;
        
        // Adjust opacity and style for HTF levels
        let opacity, lineWidth, dashArray;
        if (isHTF) {
            // HTF levels: more transparent, thinner, always dashed
            opacity = Math.max(0.2, Math.min(0.5, 0.2 + strength * 0.3));
            lineWidth = Math.max(1, Math.min(2, 1 + touches * 0.3));
            dashArray = '8,4';  // Longer dashes for HTF
        } else if (isLTF) {
            // LTF levels: normal opacity and thickness
            opacity = Math.max(0.3, Math.min(0.8, 0.3 + strength * 0.5));
            lineWidth = Math.max(1, Math.min(3, 1 + touches * 0.5));
            dashArray = levelType.includes('structural') ? '5,5' : 'none';
        } else {
            // Fallback for levels without explicit HTF/LTF marking
            opacity = Math.max(0.3, Math.min(0.6, 0.3 + strength * 0.4));
            lineWidth = Math.max(1, Math.min(2.5, 1 + touches * 0.4));
            dashArray = levelType.includes('structural') ? '5,5' : 'none';
        }
        
        // Create a group for this level
        const levelGroup = keyLevelsGroup.append('g')
            .attr('class', `key-level key-level-${levelType}${isHTF ? ' key-level-htf' : ''}${isLTF ? ' key-level-ltf' : ''}`)
            .attr('data-price', price)
            .attr('data-type', levelType)
            .attr('data-strength', strength)
            .attr('data-is-htf', isHTF)
            .attr('data-is-ltf', isLTF);

        // Draw the horizontal line across the full chart width
        levelGroup.append('line')
            .attr('class', 'key-level-line')
            .attr('x1', xStart)
            .attr('y1', y)
            .attr('x2', xEnd)
            .attr('y2', y)
            .attr('stroke', baseColor)
            .attr('stroke-width', lineWidth)
            .attr('stroke-opacity', opacity)
            .attr('stroke-dasharray', dashArray)
            .style('pointer-events', 'none');

        // Add price label on the right side (only for LTF levels to avoid clutter)
        if (!isHTF) {
            const labelX = xEnd - 10;  // 10px from right edge
            const labelY = y - 5;      // Slightly above the line

            // Background rectangle for label
            const labelText = `$${price.toFixed(2)}`;
            const textWidth = labelText.length * 7;  // Rough estimate
            
            levelGroup.append('rect')
                .attr('class', 'key-level-label-bg')
                .attr('x', labelX - textWidth - 4)
                .attr('y', labelY - 12)
                .attr('width', textWidth + 8)
                .attr('height', 16)
                .attr('fill', 'rgba(0, 0, 0, 0.8)')
                .attr('stroke', baseColor)
                .attr('stroke-width', 1)
                .attr('rx', 3);

            // Price text
            levelGroup.append('text')
                .attr('class', 'key-level-label')
                .attr('x', labelX)
                .attr('y', labelY)
                .attr('text-anchor', 'end')
                .attr('fill', 'white')
                .attr('font-size', '11px')
                .attr('font-weight', 'bold')
                .attr('font-family', 'monospace')
                .text(labelText);
        }

        // Add level type indicator on the left (smaller for HTF levels)
        const typeLabel = levelType.replace('_', ' ').toUpperCase();
        const typeLabelX = xStart + 10;
        const typeLabelY = y - 5;
        const typeLabelSize = isHTF ? 8 : 9;  // Smaller font for HTF
        const typeLabelWidth = typeLabel.length * (isHTF ? 5 : 6) + 4;

        levelGroup.append('rect')
            .attr('class', 'key-level-type-bg')
            .attr('x', typeLabelX - 2)
            .attr('y', typeLabelY - 12)
            .attr('width', typeLabelWidth)
            .attr('height', isHTF ? 14 : 16)  // Smaller height for HTF
            .attr('fill', baseColor)
            .attr('stroke', 'white')
            .attr('stroke-width', 1)
            .attr('rx', 2);

        levelGroup.append('text')
            .attr('class', 'key-level-type')
            .attr('x', typeLabelX)
            .attr('y', typeLabelY)
            .attr('text-anchor', 'start')
            .attr('fill', 'white')
            .attr('font-size', `${typeLabelSize}px`)
            .attr('font-weight', 'bold')
            .text(typeLabel);

        // Add HTF indicator if it's an HTF level
        if (isHTF) {
            const htfIndicator = source.replace('htf_', '').toUpperCase();
            const htfX = typeLabelX + typeLabelWidth + 5;
            const htfY = typeLabelY;
            
            levelGroup.append('rect')
                .attr('class', 'key-level-htf-indicator-bg')
                .attr('x', htfX - 2)
                .attr('y', htfY - 10)
                .attr('width', htfIndicator.length * 5 + 4)
                .attr('height', 12)
                .attr('fill', 'rgba(0, 0, 0, 0.7)')
                .attr('stroke', baseColor)
                .attr('stroke-width', 1)
                .attr('rx', 1);

            levelGroup.append('text')
                .attr('class', 'key-level-htf-indicator')
                .attr('x', htfX)
                .attr('y', htfY - 1)
                .attr('text-anchor', 'start')
                .attr('fill', 'white')
                .attr('font-size', '7px')
                .attr('font-weight', 'bold')
                .text(htfIndicator);
        }

        // Add LTF indicator if it's an LTF level
        if (isLTF) {
            const ltfIndicator = source.replace('ltf_', '').toUpperCase();
            const ltfX = typeLabelX + typeLabelWidth + 5;
            const ltfY = typeLabelY;
            
            levelGroup.append('rect')
                .attr('class', 'key-level-ltf-indicator-bg')
                .attr('x', ltfX - 2)
                .attr('y', ltfY - 10)
                .attr('width', ltfIndicator.length * 5 + 4)
                .attr('height', 12)
                .attr('fill', 'rgba(0, 0, 0, 0.7)')
                .attr('stroke', baseColor)
                .attr('stroke-width', 1)
                .attr('rx', 1);

            levelGroup.append('text')
                .attr('class', 'key-level-ltf-indicator')
                .attr('x', ltfX)
                .attr('y', ltfY - 1)
                .attr('text-anchor', 'start')
                .attr('fill', 'white')
                .attr('font-size', '7px')
                .attr('font-weight', 'bold')
                .text(ltfIndicator);
        }

        if (index < 3) {
            console.log(`    Level ${index}: ${levelType} @ $${price.toFixed(2)} (${isHTF ? 'HTF' : isLTF ? 'LTF' : 'UNK'}, strength: ${strength.toFixed(2)}, touches: ${touches})`);
        }
    });

    console.log(`  ✓ Rendered ${keyLevels.length} key levels`);
}

/**
 * Get HTF timeframe reference for a given timeframe
 */
function getHTFForTimeframe(timeframe) {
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
 * Render the complete Universal Structure Pipeline visualization
 * Updated to properly handle event types
 */
function renderUniversalStructure(pipelineData, chartData, overlay, xScale, yScale, options = {}) {
    const {
        showSwings = false,  // Disabled by default
        showEvents = false,  // Disabled by default
        showPhases = false,  // Disabled by default
        showHTFSwings = false,  // Disabled by default
        showKeyLevels = true,  // Enabled by default for key levels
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
    const keyLevels = pipelineData.key_levels_by_timeframe?.[selectedTimeframe] || [];
    
    // Get HTF swings if available
    const htfTimeframe = getHTFForTimeframe(selectedTimeframe);
    const htfSwings = htfTimeframe ? (pipelineData.swings?.[htfTimeframe] || []) : [];

    console.log(`  Swings: ${swings.length}`);
    console.log(`  Events: ${events.length} total`);
    console.log(`  Phases: ${phases.length}`);
    console.log(`  Key Levels: ${keyLevels.length}`);
    if (htfTimeframe) {
        console.log(`  HTF (${htfTimeframe}) Swings: ${htfSwings.length}`);
    }

    // Render in order: phases (background) -> key levels -> HTF zig-zag -> LTF zig-zag -> swing points -> events (foreground)
    let phaseLayers = null;
    if (showPhases && phases.length > 0) {
        phaseLayers = renderPhaseRectangles(structureGroup, phases, xScale, yScale);
    }

    // Render key levels as horizontal lines
    if (showKeyLevels && keyLevels.length > 0) {
        renderKeyLevels(structureGroup, keyLevels, xScale, yScale);
    }

    // Render HTF zig-zag lines (in background)
    if (showHTFSwings && htfSwings.length > 0) {
        renderHTFZigZag(structureGroup, htfSwings, xScale, yScale, htfTimeframe, chartData);
    }

    // Render LTF swing zig-zag lines (on top of HTF)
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
    window.renderHTFZigZag = renderHTFZigZag;
    window.getHTFForTimeframe = getHTFForTimeframe;
}