/**
 * Trendlines - Visual Module
 * 
 * Renders trendlines and channels on the chart.
 * Properly integrates with chart pan/zoom via updateScales().
 * 
 * Usage in browser console:
 *   Trendlines.test()           // Fetch and render trendlines
 *   Trendlines.toggle()         // Toggle visibility
 *   Trendlines.clear()          // Clear trendlines
 *   Trendlines.showLines()      // Log trendline list
 */

const Trendlines = (function () {
    'use strict';

    // State
    let svg = null;
    let layer = null;
    let xScale = null;
    let yScale = null;
    let cachedData = { trendlines: [], channels: [] };
    let cachedSymbol = null;
    let cachedTimeframe = null;
    let showLabels = true;
    let showTouchPoints = true;

    // Separate visibility for trendlines and channels
    let showTrendlines = false;
    let showChannels = false;

    // Styling
    const COLORS = {
        ascending: '#22c55e',      // Green for support
        descending: '#ef4444',     // Red for resistance
        broken: '#6b7280',         // Gray for broken lines
        channel_fill: '#3b82f6',   // Blue for channel fill
    };

    /**
     * Initialize the module
     */
    function init() {
        const chartSvg = document.querySelector('#candlestickChart');
        if (chartSvg) {
            svg = d3.select(chartSvg);

            const mainG = svg.select('g');
            if (mainG.node()) {
                layer = mainG.select('.trendlines-layer');
                if (layer.empty()) {
                    layer = mainG.append('g')
                        .attr('class', 'trendlines-layer')
                        .attr('clip-path', 'url(#chart-clip)')
                        .style('pointer-events', 'none');
                }
            }
        }
        console.log('[Trendlines] Initialized');
    }

    /**
     * Update scales - CALLED BY MARKET-CHART.JS ON PAN/ZOOM
     */
    function updateScales(newXScale, newYScale) {
        xScale = newXScale;
        yScale = newYScale;

        if ((showTrendlines || showChannels) && cachedData.trendlines.length > 0) {
            render();
        }
    }

    /**
     * Get scales from PriceActionEngine if available
     */
    function getScalesFromEngine() {
        if (typeof PriceActionEngine !== 'undefined' && PriceActionEngine.getScales) {
            const scales = PriceActionEngine.getScales();
            if (scales.xScale && scales.yScale) {
                xScale = scales.xScale;
                yScale = scales.yScale;
                return true;
            }
        }
        return false;
    }

    /**
     * Render all trendlines and channels
     */
    function render() {
        if (!layer || layer.empty()) {
            init();
            if (!layer || layer.empty()) {
                console.error('[Trendlines] No layer available');
                return;
            }
        }

        if (!xScale || !yScale) {
            console.error('[Trendlines] No scales available');
            return;
        }

        // Clear existing
        layer.selectAll('*').remove();

        if (!showTrendlines && !showChannels) return;

        // Render channels first (as background) - only if channels enabled
        if (showChannels) {
            cachedData.channels.forEach(channel => {
                renderChannel(channel);
            });
        }

        // Render trendlines - only if trendlines enabled
        if (showTrendlines) {
            cachedData.trendlines.forEach(trendline => {
                renderTrendline(trendline);
            });
        }

        console.log(`[Trendlines] Rendered: trendlines=${showTrendlines ? cachedData.trendlines.length : 0}, channels=${showChannels ? cachedData.channels.length : 0}`);
    }

    /**
     * Render a single trendline
     * 
     * If broken: draws two segments
     * - First segment (start to break): original color (green=support, red=resistance)
     * - Second segment (break to end/current): new S/R role color (swapped)
     */
    function renderTrendline(tl) {
        // Get x positions from timestamps
        const x1 = xScale(new Date(tl.start_timestamp));
        const x2 = xScale(new Date(tl.end_timestamp));

        // Calculate extended line to current position (or second break point)
        const domain = xScale.domain();
        const xCurrent = xScale(domain[1]);  // Right edge of visible area

        if (x1 === undefined || isNaN(x1)) return;

        // Calculate y positions
        const y1 = yScale(tl.start_price);
        const y2 = yScale(tl.end_price);

        // Calculate slope for extension
        const pixelSlope = (y2 - y1) / (x2 - x1);

        // Original color based on type
        const originalColor = tl.type === 'ascending' ? COLORS.ascending : COLORS.descending;
        // S/R role color after break (swapped)
        const srColor = tl.sr_role === 'support' ? COLORS.ascending : COLORS.descending;

        // Create trendline group
        const group = layer.append('g')
            .attr('class', `trendline tl-${tl.type} ${tl.is_broken ? 'broken' : ''} ${tl.terminated ? 'terminated' : ''}`);

        // If trendline is broken, draw two segments
        if (tl.is_broken && tl.break_index !== null) {
            // We need the break point position - calculate from break_index
            // Use break_timestamp if available, otherwise estimate
            const breakTimestamp = tl.break_timestamp || (tl.touch_points && tl.touch_points.length > 0
                ? tl.touch_points[tl.touch_points.length - 1].timestamp + (tl.break_index - tl.touch_points[tl.touch_points.length - 1].index) * 86400000
                : tl.start_timestamp + (tl.break_index - tl.start_index) * 86400000);

            const xBreak = breakTimestamp ? xScale(new Date(breakTimestamp)) : x2;
            const yBreak = tl.break_price ? yScale(tl.break_price) : y1 + pixelSlope * (xBreak - x1);

            // SEGMENT 1: Start to Break Point - Original color
            group.append('line')
                .attr('x1', x1)
                .attr('y1', y1)
                .attr('x2', xBreak)
                .attr('y2', yBreak)
                .attr('stroke', originalColor)
                .attr('stroke-width', 2)
                .attr('opacity', 0.8);

            // Break point marker
            group.append('circle')
                .attr('cx', xBreak)
                .attr('cy', yBreak)
                .attr('r', 5)
                .attr('fill', 'white')
                .attr('stroke', originalColor)
                .attr('stroke-width', 2);

            // SEGMENT 2: Break Point to End/Current - S/R role color
            // If terminated, stop at second break; otherwise extend to current
            let xEnd, yEnd;
            if (tl.terminated && tl.second_break_index !== null) {
                const secondBreakTimestamp = tl.second_break_timestamp || breakTimestamp + (tl.second_break_index - tl.break_index) * 86400000;
                xEnd = xScale(new Date(secondBreakTimestamp));
                yEnd = tl.second_break_price ? yScale(tl.second_break_price) : yBreak + pixelSlope * (xEnd - xBreak);

                // Second break marker (X mark)
                group.append('line')
                    .attr('x1', xEnd - 6)
                    .attr('y1', yEnd - 6)
                    .attr('x2', xEnd + 6)
                    .attr('y2', yEnd + 6)
                    .attr('stroke', srColor)
                    .attr('stroke-width', 2);
                group.append('line')
                    .attr('x1', xEnd - 6)
                    .attr('y1', yEnd + 6)
                    .attr('x2', xEnd + 6)
                    .attr('y2', yEnd - 6)
                    .attr('stroke', srColor)
                    .attr('stroke-width', 2);
            } else {
                xEnd = xCurrent;
                yEnd = yBreak + pixelSlope * (xCurrent - xBreak);
            }

            group.append('line')
                .attr('x1', xBreak)
                .attr('y1', yBreak)
                .attr('x2', xEnd)
                .attr('y2', yEnd)
                .attr('stroke', srColor)
                .attr('stroke-width', tl.terminated ? 1 : 2)
                .attr('stroke-dasharray', tl.terminated ? '5,5' : 'none')
                .attr('opacity', tl.terminated ? 0.5 : 0.8);

        } else {
            // Not broken - draw single line extending to current
            const yExtended = y2 + pixelSlope * (xCurrent - x2);

            group.append('line')
                .attr('x1', x1)
                .attr('y1', y1)
                .attr('x2', xCurrent)
                .attr('y2', yExtended)
                .attr('stroke', originalColor)
                .attr('stroke-width', 2)
                .attr('opacity', 0.8);
        }

        // Touch point markers
        if (showTouchPoints && tl.touch_points) {
            tl.touch_points.forEach(tp => {
                const tpX = xScale(new Date(tp.timestamp));
                const tpY = yScale(tp.price);

                if (!isNaN(tpX) && !isNaN(tpY)) {
                    group.append('circle')
                        .attr('cx', tpX)
                        .attr('cy', tpY)
                        .attr('r', 4)
                        .attr('fill', originalColor)
                        .attr('fill-opacity', 0.3)
                        .attr('stroke', originalColor)
                        .attr('stroke-width', 1.5);
                }
            });
        }

        // Label at end of line
        if (showLabels) {
            // Label shows current S/R role
            let labelText, labelColor;
            if (tl.is_broken && tl.becomes_sr) {
                labelText = tl.sr_role === 'support' ? 'Now Support' : 'Now Resistance';
                labelColor = srColor;
            } else {
                labelText = tl.type === 'ascending' ? 'Support' : 'Resistance';
                labelColor = originalColor;
            }

            if (tl.terminated) {
                labelText = 'Invalidated';
                labelColor = COLORS.broken;
            }

            const labelX = x2 + 10;
            const labelY = y2;

            group.append('text')
                .attr('x', labelX)
                .attr('y', labelY)
                .attr('fill', labelColor)
                .attr('font-size', '10px')
                .attr('font-weight', '600')
                .attr('dominant-baseline', 'middle')
                .text(`${labelText} (${tl.touch_count} touches)`);
        }
    }

    /**
     * Render a channel
     */
    function renderChannel(ch) {
        // Use embedded support/resistance data
        const support = ch.support;
        const resistance = ch.resistance;

        if (!support || !resistance) {
            console.error('[Trendlines] Channel missing support/resistance data', ch);
            return;
        }

        // Get positions from embedded timestamps
        const x1S = xScale(new Date(support.start_timestamp));
        const x2S = xScale(new Date(support.end_timestamp));
        const x1R = xScale(new Date(resistance.start_timestamp));
        const x2R = xScale(new Date(resistance.end_timestamp));

        const domain = xScale.domain();
        const xCurrent = xScale(domain[1]);

        // Use the leftmost start and calculate from there
        const x1 = Math.min(x1S, x1R);

        if (isNaN(x1) || isNaN(xCurrent)) return;

        // Y positions
        const yS1 = yScale(support.start_price);
        const yS2 = yScale(support.end_price);
        const yR1 = yScale(resistance.start_price);
        const yR2 = yScale(resistance.end_price);

        // Calculate extended points at current x
        const supportSlope = (yS2 - yS1) / (x2S - x1S);
        const resistanceSlope = (yR2 - yR1) / (x2R - x1R);

        const ySExtended = yS2 + supportSlope * (xCurrent - x2S);
        const yRExtended = yR2 + resistanceSlope * (xCurrent - x2R);

        // Draw channel fill
        const group = layer.append('g')
            .attr('class', 'channel');

        // Polygon for channel fill
        group.append('polygon')
            .attr('points', `${x1S},${yS1} ${xCurrent},${ySExtended} ${xCurrent},${yRExtended} ${x1R},${yR1}`)
            .attr('fill', COLORS.channel_fill)
            .attr('fill-opacity', 0.08)
            .attr('stroke', COLORS.channel_fill)
            .attr('stroke-width', 1)
            .attr('stroke-opacity', 0.3);

        // Support line (green)
        group.append('line')
            .attr('x1', x1S)
            .attr('y1', yS1)
            .attr('x2', xCurrent)
            .attr('y2', ySExtended)
            .attr('stroke', COLORS.ascending)
            .attr('stroke-width', 2)
            .attr('opacity', 0.8);

        // Resistance line (red)
        group.append('line')
            .attr('x1', x1R)
            .attr('y1', yR1)
            .attr('x2', xCurrent)
            .attr('y2', yRExtended)
            .attr('stroke', COLORS.descending)
            .attr('stroke-width', 2)
            .attr('opacity', 0.8);

        // Label
        if (showLabels) {
            group.append('text')
                .attr('x', xCurrent - 80)
                .attr('y', (ySExtended + yRExtended) / 2)
                .attr('fill', COLORS.channel_fill)
                .attr('font-size', '10px')
                .attr('font-weight', '600')
                .attr('dominant-baseline', 'middle')
                .text(`Channel (${ch.type.replace('_channel', '')})`);
        }
    }

    /**
     * Load data (internal) - reloads if symbol/timeframe changes
     */
    async function loadData(symbol = 'BTCUSDT', timeframe = '1h', forceReload = false) {
        // Reload if symbol or timeframe changed
        if (!forceReload && cachedData.trendlines.length > 0 && symbol === cachedSymbol && timeframe === cachedTimeframe) {
            return cachedData; // Already loaded for this symbol/timeframe
        }

        try {
            const response = await fetch(
                `/api/price-action/trendlines?symbol=${symbol}&timeframe=${timeframe}&periods=200`
            );
            if (!response.ok) throw new Error(`API error: ${response.status}`);

            const data = await response.json();
            cachedData = {
                trendlines: data.trendlines || [],
                channels: data.channels || [],
            };
            cachedSymbol = symbol;
            cachedTimeframe = timeframe;

            console.log(`[Trendlines] Loaded ${cachedData.trendlines.length} trendlines, ${cachedData.channels.length} channels for ${symbol} ${timeframe}`);
            return cachedData;
        } catch (error) {
            console.error('[Trendlines] Error loading data:', error);
            return { trendlines: [], channels: [] };
        }
    }

    /**
     * Test/show trendlines only
     */
    async function testTrendlines(symbol = 'BTCUSDT', timeframe = '1h') {
        console.log(`[Trendlines] Showing trendlines for ${symbol} ${timeframe}...`);

        if (!layer || layer.empty()) init();
        if (!xScale || !yScale) getScalesFromEngine();
        if (!xScale || !yScale) {
            console.error('[Trendlines] No scales. Make sure chart is loaded.');
            return;
        }

        await loadData(symbol, timeframe);
        showTrendlines = true;
        render();
        logSummary();
        return cachedData;
    }

    /**
     * Test/show channels only
     */
    async function testChannels(symbol = 'BTCUSDT', timeframe = '1h') {
        console.log(`[Trendlines] Showing channels for ${symbol} ${timeframe}...`);

        if (!layer || layer.empty()) init();
        if (!xScale || !yScale) getScalesFromEngine();
        if (!xScale || !yScale) {
            console.error('[Trendlines] No scales. Make sure chart is loaded.');
            return;
        }

        await loadData(symbol, timeframe);
        showChannels = true;
        render();
        logSummary();
        return cachedData;
    }

    /**
     * Test function - fetch and render all (trendlines + channels)
     */
    async function test(symbol = 'BTCUSDT', timeframe = '1h') {
        console.log(`[Trendlines] Testing ${symbol} ${timeframe}...`);

        if (!layer || layer.empty()) init();
        if (!xScale || !yScale) getScalesFromEngine();
        if (!xScale || !yScale) {
            console.error('[Trendlines] No scales. Make sure chart is loaded.');
            return;
        }

        // Force reload
        cachedData = { trendlines: [], channels: [] };
        await loadData(symbol, timeframe);
        showTrendlines = true;
        showChannels = true;
        render();
        logSummary();
        return cachedData;
    }

    /**
     * Log summary
     */
    function logSummary() {
        if (cachedData.trendlines.length === 0) {
            console.log('[Trendlines] No trendlines found');
            return;
        }

        const ascending = cachedData.trendlines.filter(t => t.type === 'ascending').length;
        const descending = cachedData.trendlines.filter(t => t.type === 'descending').length;
        const broken = cachedData.trendlines.filter(t => t.is_broken).length;

        console.log('[Trendlines] Summary:');
        console.log(`  Ascending (support): ${ascending}`);
        console.log(`  Descending (resistance): ${descending}`);
        console.log(`  Broken: ${broken}`);
        console.log(`  Channels: ${cachedData.channels.length}`);
    }

    /**
     * Show trendlines in console
     */
    function showLines() {
        console.table(cachedData.trendlines.map(t => ({
            type: t.type,
            signal: t.signal,
            touches: t.touch_count,
            validity: t.validity_score,
            broken: t.is_broken,
            start: t.start_price,
            end: t.end_price,
        })));
        return cachedData.trendlines;
    }

    /**
     * Toggle trendlines visibility
     */
    function toggleTrendlines() {
        showTrendlines = !showTrendlines;
        render();
        console.log(`[Trendlines] Trendlines ${showTrendlines ? 'visible' : 'hidden'}`);
        return showTrendlines;
    }

    /**
     * Toggle channels visibility
     */
    function toggleChannels() {
        showChannels = !showChannels;
        render();
        console.log(`[Trendlines] Channels ${showChannels ? 'visible' : 'hidden'}`);
        return showChannels;
    }

    /**
     * Toggle all visibility
     */
    function toggle() {
        const isVisible = showTrendlines || showChannels;
        showTrendlines = !isVisible;
        showChannels = !isVisible;
        render();
        console.log(`[Trendlines] All ${!isVisible ? 'visible' : 'hidden'}`);
        return !isVisible;
    }

    /**
     * Clear trendlines only
     */
    function clearTrendlines() {
        showTrendlines = false;
        render();
        console.log('[Trendlines] Trendlines cleared');
    }

    /**
     * Clear channels only
     */
    function clearChannels() {
        showChannels = false;
        render();
        console.log('[Trendlines] Channels cleared');
    }

    /**
     * Clear all
     */
    function clear() {
        if (layer && !layer.empty()) {
            layer.selectAll('*').remove();
        }
        showTrendlines = false;
        showChannels = false;
        cachedData = { trendlines: [], channels: [] };
        console.log('[Trendlines] All cleared');
    }

    /**
     * Get state
     */
    function getState() {
        return {
            trendlineCount: cachedData.trendlines.length,
            channelCount: cachedData.channels.length,
            showLabels,
            showTouchPoints,
            showTrendlines,
            showChannels,
            hasScales: !!(xScale && yScale),
        };
    }

    // Public API
    return {
        init,
        updateScales,
        test,
        testTrendlines,
        testChannels,
        render,
        showLines,
        toggle,
        toggleTrendlines,
        toggleChannels,
        clear,
        clearTrendlines,
        clearChannels,
        getState,
    };
})();

// Expose globally
if (typeof window !== 'undefined') {
    window.Trendlines = Trendlines;
    console.log('[Trendlines] Ready. Use Trendlines.test() to run.');
}
