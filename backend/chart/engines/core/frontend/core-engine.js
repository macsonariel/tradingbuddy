/**
 * Core Engine - Main Integration Module
 * Renders Core engine analysis (swings, structure, levels, moves) on the D3 chart
 * 
 * This uses the Core engine's data directly, showing the "raw" analysis
 * before any engine-specific (PA, SMC, ICT) interpretation.
 */

const CoreEngine = (function () {
    'use strict';

    // State
    let initialized = false;
    let currentSymbol = null;
    let currentTimeframe = null;
    let candleCount = 400;

    // Chart references
    let chartGroup = null;
    let xScale = null;
    let yScale = null;
    let layerGroup = null;

    // Cached data
    let cachedData = null;

    // Visibility states
    const visibility = {
        swings: false,      // Core swings (off by default)
        structure: false,   // Core BOS/CHoCH (off by default)
        levels: false,      // Protected levels (off by default)
        moves: false        // Move backgrounds (off by default)
    };

    // Colors
    const COLORS = {
        swing_high: '#22c55e',      // Green
        swing_low: '#ef4444',       // Red
        swing_archived: '#eab308',  // Yellow for archived external
        swing_external: '#f59e0b',  // Orange for external
        swing_protected: '#8b5cf6', // Purple for protected
        swing_line: '#6b7280',      // Gray for zig-zag line
        bos_bullish: '#22c55e',
        bos_bearish: '#ef4444',
        choch_bullish: '#3b82f6',   // Blue
        choch_bearish: '#8b5cf6',   // Purple
        protected_high: '#22c55e33',
        protected_low: '#ef444433',
        move_bullish: 'rgba(34, 197, 94, 0.05)',
        move_bearish: 'rgba(239, 68, 68, 0.05)',
        archived_zone: 'rgba(234, 179, 8, 0.15)'  // Yellow zone for archived swings
    };

    /**
     * Initialize the Core engine
     * @param {Object} config - Configuration
     */
    function init(config) {
        chartGroup = config.chartGroup;
        xScale = config.xScale;
        yScale = config.yScale;
        currentSymbol = config.symbol || 'BTCUSDT';
        currentTimeframe = config.timeframe || '1h';
        candleCount = config.candleCount || 400;

        // Create dedicated layer group for Core engine
        if (chartGroup) {
            layerGroup = chartGroup.append('g')
                .attr('class', 'core-engine-layer');

            // Create sub-groups for each layer type
            layerGroup.append('g').attr('class', 'core-layer-zones');  // Archived zones (behind everything)
            layerGroup.append('g').attr('class', 'core-layer-moves');
            layerGroup.append('g').attr('class', 'core-layer-levels');
            layerGroup.append('g').attr('class', 'core-layer-structure');
            layerGroup.append('g').attr('class', 'core-layer-swings');

            console.log(`[CoreEngine] Layer groups created:`, layerGroup.node());
        } else {
            console.warn('[CoreEngine] No chartGroup provided!');
        }

        initialized = true;
        console.log(`✅ CoreEngine initialized for ${currentSymbol} ${currentTimeframe}`);
    }

    /**
     * Load and render analysis
     */
    async function loadAnalysis() {
        if (!initialized) {
            console.warn('CoreEngine not initialized');
            return;
        }

        try {
            console.log(`🔧 Loading Core analysis for ${currentSymbol} ${currentTimeframe}...`);

            const data = await CoreEngineAPI.getAnalysis(
                currentSymbol,
                currentTimeframe,
                candleCount
            );

            cachedData = data;

            // Render each layer based on visibility
            renderAll();

            const counts = {
                swings: data.swings?.length || 0,
                structure_breaks: data.structure_breaks?.length || 0,
                character_changes: data.character_changes?.length || 0,
                protected_levels: data.protected_levels?.length || 0
            };

            console.log(`✅ Core analysis loaded:`, counts);

            // Dispatch event
            window.dispatchEvent(new CustomEvent('coreEngineLoaded', {
                detail: { symbol: currentSymbol, timeframe: currentTimeframe, data, counts }
            }));

        } catch (error) {
            console.error('Failed to load Core analysis:', error);
        }
    }

    /**
     * Render all visible layers
     */
    function renderAll() {
        if (!cachedData || !layerGroup) {
            console.warn('[CoreEngine] renderAll: no data or layer group');
            return;
        }

        console.log('[CoreEngine] renderAll - visibility:', visibility);
        console.log('[CoreEngine] renderAll - data keys:', Object.keys(cachedData));
        console.log('[CoreEngine] renderAll - swings:', cachedData.swings?.length, 'structure_breaks:', cachedData.structure_breaks?.length);

        // Clear existing
        layerGroup.selectAll('.core-layer-zones > *').remove();
        layerGroup.selectAll('.core-layer-moves > *').remove();
        layerGroup.selectAll('.core-layer-levels > *').remove();
        layerGroup.selectAll('.core-layer-structure > *').remove();
        layerGroup.selectAll('.core-layer-swings > *').remove();

        // Always render archived zones (behind everything)
        renderArchivedZones();

        // Render each layer
        if (visibility.moves) renderMoves();
        if (visibility.levels) renderLevels();
        if (visibility.structure) {
            console.log('[CoreEngine] Rendering structure layer...');
            renderStructure();
        }
        if (visibility.swings) {
            console.log('[CoreEngine] Rendering swings layer...');
            renderSwings();
        }
    }

    /**
     * Render swing points with zig-zag line
     */
    function renderSwings() {
        if (!cachedData?.swings || !layerGroup) {
            console.warn('[CoreEngine] renderSwings: no swings data');
            return;
        }

        const swingsLayer = layerGroup.select('.core-layer-swings');
        const swings = cachedData.swings;

        console.log(`[CoreEngine] renderSwings: ${swings.length} swings to render`);
        if (swings.length > 0) {
            console.log('[CoreEngine] First swing:', swings[0]);
        }

        // Sort swings by timestamp for zig-zag line
        const sortedSwings = [...swings].sort((a, b) => a.timestamp - b.timestamp);

        // Build zig-zag path connecting all swings
        const zigzagPoints = [];
        sortedSwings.forEach(swing => {
            const x = xScale(swing.timestamp);
            const y = yScale(swing.price);
            if (!isNaN(x) && !isNaN(y)) {
                zigzagPoints.push({ x, y, swing });
            }
        });

        // Draw zig-zag line if we have at least 2 points
        if (zigzagPoints.length >= 2) {
            const lineGenerator = d3.line()
                .x(d => d.x)
                .y(d => d.y);

            swingsLayer.append('path')
                .attr('class', 'core-zigzag-line')
                .attr('d', lineGenerator(zigzagPoints))
                .attr('fill', 'none')
                .attr('stroke', COLORS.swing_line || '#888')
                .attr('stroke-width', 1.5)
                .attr('stroke-dasharray', '4,2')
                .attr('opacity', 0.7);
        }

        let rendered = 0;
        swings.forEach(swing => {
            // Use timestamp for x-position (chart xScale expects timestamp, not bar index)
            const x = xScale(swing.timestamp);
            const y = yScale(swing.price);
            if (isNaN(x) || isNaN(y)) {
                return;
            }

            const isHigh = swing.kind === 'high';

            // Color based on swing.color if provided, otherwise by kind
            let color;
            if (swing.color === 'yellow') {
                color = COLORS.swing_archived;
            } else {
                color = isHigh ? COLORS.swing_high : COLORS.swing_low;
            }
            const radius = 5;
            const yOffset = isHigh ? -12 : 12;

            // Draw circle
            swingsLayer.append('circle')
                .attr('class', `core-swing core-swing-${swing.kind}`)
                .attr('cx', x)
                .attr('cy', y)
                .attr('r', radius)
                .attr('fill', color)
                .attr('stroke', 'none')
                .attr('stroke-width', 0)
                .attr('opacity', swing.broken ? 0.5 : 1);

            // Draw label - prefix with degree
            const baseLabel = swing.label || (isHigh ? 'H' : 'L');
            const isExternal = swing.degree === 'external';
            const label = isExternal ? 'EXT ' + baseLabel : baseLabel;

            swingsLayer.append('text')
                .attr('class', 'core-swing-label')
                .attr('x', x)
                .attr('y', y + yOffset)
                .attr('text-anchor', 'middle')
                .attr('fill', color)
                .attr('font-size', isExternal ? '11px' : '9px')
                .attr('font-weight', isExternal ? '700' : '500')
                .text(label);

            rendered++;
        });
        console.log(`[CoreEngine] renderSwings: rendered ${rendered} swings`);
    }

    /**
     * Render rectangles (zones) between consecutive archived external swings
     */
    function renderArchivedZones() {
        if (!cachedData?.swings || !layerGroup) {
            return;
        }

        const zonesLayer = layerGroup.select('.core-layer-zones');
        const swings = cachedData.swings;

        // Filter to archived external swings only
        const archivedSwings = swings.filter(s => s.archived && s.degree === 'external');

        // Sort by timestamp
        const sortedArchived = [...archivedSwings].sort((a, b) => a.timestamp - b.timestamp);

        if (sortedArchived.length < 2) {
            return;
        }

        // Draw rectangles between consecutive archived swings
        for (let i = 0; i < sortedArchived.length - 1; i++) {
            const swing1 = sortedArchived[i];
            const swing2 = sortedArchived[i + 1];

            const x1 = xScale(swing1.timestamp);
            const x2 = xScale(swing2.timestamp);
            const y1 = yScale(swing1.price);
            const y2 = yScale(swing2.price);

            if (isNaN(x1) || isNaN(x2) || isNaN(y1) || isNaN(y2)) {
                continue;
            }

            // Calculate rectangle bounds
            const xMin = Math.min(x1, x2);
            const xMax = Math.max(x1, x2);
            const yMin = Math.min(y1, y2);
            const yMax = Math.max(y1, y2);

            // Draw rectangle
            zonesLayer.append('rect')
                .attr('class', 'core-archived-zone')
                .attr('x', xMin)
                .attr('y', yMin)
                .attr('width', xMax - xMin)
                .attr('height', yMax - yMin)
                .attr('fill', COLORS.archived_zone)
                .attr('stroke', COLORS.swing_archived)
                .attr('stroke-width', 1)
                .attr('stroke-dasharray', '4,2')
                .attr('opacity', 0.8);
        }

        console.log(`[CoreEngine] renderArchivedZones: rendered ${sortedArchived.length - 1} zones`);
    }

    /**
     * Render structure breaks (BOS) and character changes (CHoCH)
     */
    function renderStructure() {
        if (!layerGroup) return;

        const structureLayer = layerGroup.select('.core-layer-structure');

        // Render BOS events
        const breaks = cachedData?.structure_breaks || [];
        console.log(`[CoreEngine] renderStructure: ${breaks.length} BOS events`);
        if (breaks.length > 0) {
            console.log('[CoreEngine] First BOS:', breaks[0]);
        }
        breaks.forEach(bos => {
            renderStructureEvent(structureLayer, bos, 'BOS');
        });

        // Render CHoCH events
        const chochs = cachedData?.character_changes || [];
        console.log(`[CoreEngine] renderStructure: ${chochs.length} CHoCH events`);
        if (chochs.length > 0) {
            console.log('[CoreEngine] First CHoCH:', chochs[0]);
        }
        chochs.forEach(choch => {
            renderStructureEvent(structureLayer, choch, 'CHoCH');
        });
    }

    /**
     * Render a single structure event (BOS or CHoCH)
     */
    function renderStructureEvent(layer, event, type) {
        // Use the breaking_swing_timestamp or break_timestamp field
        const timestamp = event.breaking_swing_timestamp || event.break_timestamp;
        const x = xScale(timestamp);
        const y = yScale(event.break_price || event.level || event.breaking_swing_price);

        if (isNaN(x) || isNaN(y)) {
            console.warn(`[CoreEngine] Skipping ${type}: x=${x}, y=${y}, timestamp=${timestamp}`);
            return;
        }

        const isBullish = event.direction === 'up';
        const isChoch = type === 'CHoCH';

        const color = isChoch
            ? (isBullish ? COLORS.choch_bullish : COLORS.choch_bearish)
            : (isBullish ? COLORS.bos_bullish : COLORS.bos_bearish);

        // Draw horizontal line at the break level
        const lineWidth = isChoch ? 60 : 40;
        layer.append('line')
            .attr('class', `core-structure core-${type.toLowerCase()}`)
            .attr('x1', x - lineWidth / 2)
            .attr('y1', y)
            .attr('x2', x + lineWidth / 2)
            .attr('y2', y)
            .attr('stroke', color)
            .attr('stroke-width', isChoch ? 2 : 1.5)
            .attr('stroke-dasharray', isChoch ? '4,2' : 'none');

        // Draw label - check for dual event and severity count
        let label = type;
        if (isChoch) {
            // Add severity count if more than 1 swing was broken
            const severity = event.severity || 1;
            if (event.also_bos === true) {
                label = severity > 1 ? `CHoCH/BOS (${severity})` : 'CHoCH/BOS';
            } else {
                label = severity > 1 ? `CHoCH (${severity})` : 'CHoCH';
            }
        }
        const labelY = isBullish ? y - 8 : y + 15;
        layer.append('text')
            .attr('class', `core-structure-label`)
            .attr('x', x)
            .attr('y', labelY)
            .attr('text-anchor', 'middle')
            .attr('fill', color)
            .attr('font-size', event.also_bos ? '9px' : '10px')
            .attr('font-weight', '600')
            .text(label);
    }

    /**
     * Render protected levels
     */
    function renderLevels() {
        if (!cachedData?.protected_levels || !layerGroup) return;

        const levelsLayer = layerGroup.select('.core-layer-levels');
        const levels = cachedData.protected_levels;

        levels.forEach(level => {
            if (level.broken) return; // Don't render broken levels

            const y = yScale(level.price);
            if (isNaN(y)) return;

            const isHigh = level.kind === 'high';
            const color = isHigh ? COLORS.protected_high : COLORS.protected_low;
            const strokeColor = isHigh ? COLORS.swing_high : COLORS.swing_low;

            // Get x range for the line (use timestamp for start)
            const x1 = xScale(level.start_timestamp || level.timestamp || 0);
            const x2 = xScale.range()[1]; // Extend to right edge

            // Draw horizontal zone
            levelsLayer.append('line')
                .attr('class', `core-level core-level-${level.kind}`)
                .attr('x1', Math.max(0, x1))
                .attr('y1', y)
                .attr('x2', x2)
                .attr('y2', y)
                .attr('stroke', strokeColor)
                .attr('stroke-width', 1)
                .attr('stroke-dasharray', '6,3')
                .attr('opacity', 0.7);

            // Draw label on right side
            levelsLayer.append('text')
                .attr('class', 'core-level-label')
                .attr('x', x2 - 5)
                .attr('y', y - 4)
                .attr('text-anchor', 'end')
                .attr('fill', strokeColor)
                .attr('font-size', '9px')
                .attr('opacity', 0.8)
                .text(`${isHigh ? 'PDH' : 'PDL'} ${level.price.toFixed(0)}`);
        });
    }

    /**
     * Render move backgrounds
     */
    function renderMoves() {
        // Moves would be rendered as background rectangles
        // This requires move data which may need to be added to the API
        // For now, this is a placeholder
    }

    /**
     * Toggle layer visibility
     * @param {string} layer - Layer name
     * @param {boolean} visible - Whether to show
     */
    function toggleLayer(layer, visible) {
        console.log(`[CoreEngine] toggleLayer('${layer}', ${visible})`);

        if (visibility.hasOwnProperty(layer)) {
            visibility[layer] = visible;
            console.log(`[CoreEngine] visibility updated:`, visibility);

            // Toggle the layer group display
            if (layerGroup) {
                const layerEl = layerGroup.select(`.core-layer-${layer}`);
                console.log(`[CoreEngine] Layer element:`, layerEl.node());
                layerEl.style('display', visible ? null : 'none');
            }

            // Re-render if data is cached and now visible
            if (visible && cachedData) {
                console.log(`[CoreEngine] Re-rendering because layer ${layer} is now visible`);
                renderAll();
            } else if (visible && !cachedData) {
                console.log(`[CoreEngine] Layer visible but no data cached, need to load first`);
            }
        } else {
            console.warn(`[CoreEngine] Unknown layer: ${layer}`);
        }
    }

    /**
     * Update scales (on zoom/pan)
     */
    function updateScales(x, y) {
        xScale = x;
        yScale = y;

        if (cachedData) {
            renderAll();
        }
    }

    /**
     * Set symbol
     */
    function setSymbol(symbol) {
        if (currentSymbol === symbol) return;
        currentSymbol = symbol;
        loadAnalysis();
    }

    /**
     * Set timeframe
     */
    function setTimeframe(timeframe) {
        if (currentTimeframe === timeframe) return;
        currentTimeframe = timeframe;
        loadAnalysis();
    }

    /**
     * Get current state
     */
    function getState() {
        return {
            initialized,
            symbol: currentSymbol,
            timeframe: currentTimeframe,
            visibility: { ...visibility },
            dataCached: !!cachedData
        };
    }

    /**
     * Clear all rendered elements
     */
    function clear() {
        if (layerGroup) {
            layerGroup.selectAll('*').remove();
        }
        cachedData = null;
    }

    /**
     * Debug: Print all move data to console
     */
    function debugMoves() {
        if (!cachedData) {
            console.log('[CoreEngine Debug] No data loaded');
            return;
        }

        console.log('='.repeat(60));
        console.log('[CoreEngine Debug] MOVES DATA');
        console.log('='.repeat(60));

        const moves = cachedData.moves || [];
        console.log(`Total moves: ${moves.length}`);
        moves.forEach((move, i) => {
            console.log(`\nMove ${i + 1}: ${move.direction} (${move.state})`);
            console.log(`  External High: ${move.external_high_price} (ID: ${move.external_high_id})`);
            console.log(`  External Low: ${move.external_low_price} (ID: ${move.external_low_id})`);
            console.log(`  Protected High: ${move.protected_high_price} (ID: ${move.protected_high_id})`);
            console.log(`  Protected Low: ${move.protected_low_price} (ID: ${move.protected_low_id})`);
            console.log(`  Primary CHoCH: ${move.primary_choch_id}`);
        });

        return moves;
    }

    /**
     * Debug: Print all swing data to console
     */
    function debugSwings() {
        if (!cachedData) {
            console.log('[CoreEngine Debug] No data loaded');
            return;
        }

        console.log('='.repeat(60));
        console.log('[CoreEngine Debug] SWINGS DATA');
        console.log('='.repeat(60));

        const swings = cachedData.swings || [];
        console.log(`Total swings: ${swings.length}`);

        // Filter for interesting swings
        const externalSwings = swings.filter(s => s.degree === 'external');
        const brokenSwings = swings.filter(s => s.broken);

        console.log(`\nExternal swings: ${externalSwings.length}`);
        externalSwings.forEach(s => {
            console.log(`  ⭐ ${s.label || s.kind} @ ${s.price} (index: ${s.index})`);
        });

        console.log(`\nBroken swings: ${brokenSwings.length}`);
        brokenSwings.forEach(s => {
            console.log(`  ❌ ${s.label || s.kind} @ ${s.price} (broken by: ${s.broken_by_id})`);
        });

        console.log('\n--- All swings in order ---');
        swings.forEach(s => {
            const flags = [];
            if (s.degree === 'external') flags.push('⭐EXT');
            if (s.broken) flags.push('❌BROKEN');
            const date = new Date(s.timestamp).toLocaleDateString();
            console.log(`  ${date} | ${s.label || s.kind.toUpperCase()} @ ${s.price.toFixed(2)} [${flags.join(' ') || 'internal'}]`);
        });

        // Show HL/LH analysis for debugging protected logic
        console.log('\n--- HL/LH Analysis (for protected logic) ---');
        const lows = swings.filter(s => s.kind === 'low');
        lows.forEach((low, i) => {
            const date = new Date(low.timestamp).toLocaleDateString();
            const nextSwing = swings.find(s => s.index > low.index && s.kind === 'high');
            const nextLabel = nextSwing ? nextSwing.label : 'none';
            console.log(`  ${date} | ${low.label || 'LOW'} @ ${low.price.toFixed(2)} → next high: ${nextLabel}`);
        });

        return swings;
    }

    /**
     * Debug: Print structure breaks and CHoCH
     */
    function debugStructure() {
        if (!cachedData) {
            console.log('[CoreEngine Debug] No data loaded');
            return;
        }

        console.log('='.repeat(60));
        console.log('[CoreEngine Debug] STRUCTURE EVENTS');
        console.log('='.repeat(60));

        const bos = cachedData.structure_breaks || [];
        const choch = cachedData.character_changes || [];

        console.log(`\nBOS events: ${bos.length}`);
        bos.forEach(b => {
            console.log(`  BOS ${b.direction} @ ${b.break_price} (broke: ${b.broken_swing_ids?.join(', ')})`);
        });

        console.log(`\nCHoCH events: ${choch.length}`);
        choch.forEach(c => {
            const status = c.confirmed ? '✅CONFIRMED' : (c.invalidated ? '❌INVALIDATED' : '⏳PENDING');
            console.log(`  CHoCH ${c.direction} @ ${c.break_price} [${status}]`);
        });

        return { bos, choch };
    }

    // Public API
    return {
        init,
        loadAnalysis,
        toggleLayer,
        updateScales,
        setSymbol,
        setTimeframe,
        getState,
        clear,
        // Debug commands
        debugMoves,
        debugSwings,
        debugStructure,
        // Expose visibility for external sync
        getVisibility: () => ({ ...visibility }),
        // Expose raw data for debugging
        getData: () => cachedData
    };
})();

// Export for global access
if (typeof window !== 'undefined') {
    window.CoreEngine = CoreEngine;
}
