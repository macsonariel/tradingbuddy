/**
 * Two-Candle Patterns - Visual Module
 * 
 * Renders two-candlestick patterns (Engulfing) on the chart.
 * Properly integrates with chart pan/zoom via updateScales().
 * 
 * Usage in browser console:
 *   TwoCandlePatterns.test()           // Fetch and render patterns
 *   TwoCandlePatterns.toggle()         // Toggle visibility
 *   TwoCandlePatterns.clear()          // Clear patterns
 *   TwoCandlePatterns.showPatterns()   // Log pattern list
 */

const TwoCandlePatterns = (function () {
    'use strict';

    // State
    let svg = null;
    let layer = null;
    let xScale = null;
    let yScale = null;
    let cachedPatterns = [];
    let showLabels = true;
    let isVisible = true;

    // Pattern styling
    const COLORS = {
        bullish: '#22c55e',    // Green
        bearish: '#ef4444',    // Red
    };

    const ICONS = {
        bullish_engulfing: '⬆',
        bearish_engulfing: '⬇',
    };

    /**
     * Initialize the module
     */
    function init() {
        const chartSvg = document.querySelector('#candlestickChart');
        if (chartSvg) {
            svg = d3.select(chartSvg);

            // Create our layer inside the main g element
            const mainG = svg.select('g');
            if (mainG.node()) {
                layer = mainG.select('.two-candle-layer');
                if (layer.empty()) {
                    layer = mainG.append('g')
                        .attr('class', 'two-candle-layer')
                        .attr('clip-path', 'url(#chart-clip)')
                        .style('pointer-events', 'none');
                }
            }
        }
        console.log('[TwoCandlePatterns] Initialized');
    }

    /**
     * Update scales - CALLED BY MARKET-CHART.JS ON PAN/ZOOM
     */
    function updateScales(newXScale, newYScale) {
        xScale = newXScale;
        yScale = newYScale;

        // Re-render with new scales using cached data
        if (cachedPatterns.length > 0 && isVisible) {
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
     * Render all patterns
     */
    function render() {
        if (!layer || layer.empty()) {
            init();
            if (!layer || layer.empty()) {
                console.error('[TwoCandlePatterns] No layer available');
                return;
            }
        }

        if (!xScale || !yScale) {
            console.error('[TwoCandlePatterns] No scales available');
            return;
        }

        // Clear existing
        layer.selectAll('*').remove();

        if (!isVisible || cachedPatterns.length === 0) return;

        // Get candle width by checking how far apart the indices are in pixels
        // Use start_index and end_index from the pattern data
        cachedPatterns.forEach(pattern => {
            renderPattern(pattern);
        });

        console.log(`[TwoCandlePatterns] Rendered ${cachedPatterns.length} patterns`);
    }

    /**
     * Render a single pattern
     */
    function renderPattern(pattern) {
        // Convert timestamp to Date for xScale
        const secondCandleTime = new Date(pattern.timestamp);
        const x2 = xScale(secondCandleTime);

        if (x2 === undefined || isNaN(x2)) {
            return;
        }

        // Calculate first candle position using indices
        // We need to calculate the x position of the first candle
        // Since we have start_index and end_index, we know it's 1 candle earlier
        // Estimate candle interval from the xScale domain
        const domain = xScale.domain();
        const range = xScale.range();
        const totalMs = domain[1].getTime() - domain[0].getTime();
        const pixelsPerMs = (range[1] - range[0]) / totalMs;

        // Estimate candle interval - patterns should have about 1 candle width between them
        // For now, use a fixed pixel width for 2 candles based on typical candle spacing
        const candlePixelWidth = 15; // Approximate width per candle visually
        const twoCandelWidth = candlePixelWidth * 2.2;

        const x1 = x2 - twoCandelWidth;
        const patternCenterX = (x1 + x2) / 2;

        const color = COLORS[pattern.signal] || COLORS.bullish;
        const icon = ICONS[pattern.pattern_type] || '●';

        // Get pattern price range
        const patternHigh = Math.max(pattern.first_high || 0, pattern.second_high || 0);
        const patternLow = Math.min(pattern.first_low || Infinity, pattern.second_low || Infinity);

        if (patternHigh === 0 || patternLow === Infinity) {
            return;
        }

        // Position marker above/below the pattern
        const markerOffset = 25;
        const yPos = pattern.signal === 'bearish'
            ? yScale(patternHigh) - markerOffset
            : yScale(patternLow) + markerOffset;

        // Create pattern group
        const group = layer.append('g')
            .attr('class', `two-candle-pattern tcp-${pattern.pattern_type}`)
            .attr('transform', `translate(${patternCenterX}, ${yPos})`);

        // Background pill/badge - fixed small size
        const pillWidth = 40;
        group.append('rect')
            .attr('x', -pillWidth / 2)
            .attr('y', -10)
            .attr('width', pillWidth)
            .attr('height', 20)
            .attr('rx', 10)
            .attr('fill', color)
            .attr('fill-opacity', 0.2)
            .attr('stroke', color)
            .attr('stroke-width', 1.5)
            .attr('stroke-opacity', 0.8);

        // Icon
        group.append('text')
            .attr('text-anchor', 'middle')
            .attr('dominant-baseline', 'central')
            .attr('fill', color)
            .attr('font-size', '12px')
            .attr('font-weight', 'bold')
            .text(icon);

        // Label
        if (showLabels) {
            const labelY = pattern.signal === 'bearish' ? -18 : 18;
            const labelText = pattern.signal === 'bullish' ? 'Bullish Engulfing' : 'Bearish Engulfing';
            group.append('text')
                .attr('class', 'tcp-label')
                .attr('x', 0)
                .attr('y', labelY)
                .attr('text-anchor', 'middle')
                .attr('fill', color)
                .attr('font-size', '8px')
                .attr('font-weight', '600')
                .text(labelText);
        }

        // Highlight zone covering EXACTLY 2 candles
        const zoneTop = yScale(patternHigh);
        const zoneBottom = yScale(patternLow);
        const zoneHeight = Math.abs(zoneBottom - zoneTop);

        if (zoneHeight > 0 && twoCandelWidth > 0) {
            layer.append('rect')
                .attr('class', 'tcp-zone')
                .attr('x', x1 - 2)
                .attr('y', zoneTop)
                .attr('width', twoCandelWidth + 4)
                .attr('height', zoneHeight)
                .attr('fill', color)
                .attr('fill-opacity', 0.06)
                .attr('stroke', color)
                .attr('stroke-width', 0.5)
                .attr('stroke-opacity', 0.4)
                .attr('stroke-dasharray', '2,2');
        }
    }

    /**
     * Test function - fetch patterns and render
     */
    async function test(symbol = 'BTCUSDT', timeframe = '1h') {
        console.log(`[TwoCandlePatterns] Testing ${symbol} ${timeframe}...`);

        // Initialize if needed
        if (!layer || layer.empty()) {
            init();
        }

        // Get scales
        if (!xScale || !yScale) {
            getScalesFromEngine();
        }

        if (!xScale || !yScale) {
            console.error('[TwoCandlePatterns] No scales. Make sure chart is loaded.');
            return;
        }

        try {
            const response = await fetch(
                `/api/price-action/two-candle-patterns?symbol=${symbol}&timeframe=${timeframe}&periods=200`
            );
            if (!response.ok) throw new Error(`API error: ${response.status}`);

            const data = await response.json();
            cachedPatterns = data.patterns || [];

            console.log(`[TwoCandlePatterns] Found ${cachedPatterns.length} patterns`);

            isVisible = true;
            render();
            logSummary();

            return cachedPatterns;
        } catch (error) {
            console.error('[TwoCandlePatterns] Error:', error);
            return [];
        }
    }

    /**
     * Log pattern summary
     */
    function logSummary() {
        if (cachedPatterns.length === 0) {
            console.log('[TwoCandlePatterns] No patterns found');
            return;
        }

        const bullish = cachedPatterns.filter(p => p.signal === 'bullish').length;
        const bearish = cachedPatterns.filter(p => p.signal === 'bearish').length;

        console.log(`[TwoCandlePatterns] Summary:`);
        console.log(`  Bullish Engulfing: ${bullish}`);
        console.log(`  Bearish Engulfing: ${bearish}`);
        console.log(`  Total: ${cachedPatterns.length}`);
    }

    /**
     * Show patterns in console
     */
    function showPatterns() {
        console.table(cachedPatterns.map(p => ({
            type: p.pattern_type,
            signal: p.signal,
            start: p.start_index,
            end: p.end_index,
            timestamp: new Date(p.timestamp).toLocaleString(),
            strength: p.strength?.toFixed(2),
        })));
        return cachedPatterns;
    }

    /**
     * Toggle visibility
     */
    function toggle() {
        isVisible = !isVisible;
        if (isVisible && cachedPatterns.length > 0) {
            render();
        } else if (layer && !layer.empty()) {
            layer.selectAll('*').remove();
        }
        console.log(`[TwoCandlePatterns] ${isVisible ? 'Visible' : 'Hidden'}`);
        return isVisible;
    }

    /**
     * Clear all patterns
     */
    function clear() {
        if (layer && !layer.empty()) {
            layer.selectAll('*').remove();
        }
        cachedPatterns = [];
        console.log('[TwoCandlePatterns] Cleared');
    }

    /**
     * Get state
     */
    function getState() {
        return {
            patternCount: cachedPatterns.length,
            showLabels,
            isVisible,
            hasScales: !!(xScale && yScale),
        };
    }

    // Public API
    return {
        init,
        updateScales,
        test,
        render,
        showPatterns,
        toggle,
        clear,
        getState,
    };
})();

// Expose globally
if (typeof window !== 'undefined') {
    window.TwoCandlePatterns = TwoCandlePatterns;
    console.log('[TwoCandlePatterns] Ready. Use TwoCandlePatterns.test() to run.');
}
