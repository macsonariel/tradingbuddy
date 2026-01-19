/**
 * Single-Candle Patterns - Visual Module
 * 
 * Renders single-candlestick patterns (Doji, Hammer, Marubozu, etc) on the chart.
 * Properly integrates with chart pan/zoom via updateScales().
 * 
 * Usage in browser console:
 *   SingleCandlePatterns.test()           // Fetch and render patterns
 *   SingleCandlePatterns.toggle()         // Toggle visibility
 *   SingleCandlePatterns.clear()          // Clear patterns
 *   SingleCandlePatterns.showPatterns()   // Log pattern list
 */

const SingleCandlePatterns = (function () {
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
        neutral: '#f59e0b',    // Amber
    };

    const ICONS = {
        doji: '✚',
        doji_gravestone: '⚰',
        hammer: '🔨',
        inverted_hammer: '⇧',
        shooting_star: '⭐',
        hanging_man: '🪢',
        marubozu_bullish: '▲',
        marubozu_bearish: '▼',
    };

    const SHORT_NAMES = {
        doji: 'Doji',
        doji_gravestone: 'Gravestone Doji',
        hammer: 'Hammer',
        inverted_hammer: 'Inv Hammer',
        shooting_star: 'Shooting Star',
        hanging_man: 'Hanging Man',
        marubozu_bullish: 'Marubozu ↑',
        marubozu_bearish: 'Marubozu ↓',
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
                layer = mainG.select('.single-candle-layer');
                if (layer.empty()) {
                    layer = mainG.append('g')
                        .attr('class', 'single-candle-layer')
                        .attr('clip-path', 'url(#chart-clip)')
                        .style('pointer-events', 'none');
                }
            }
        }
        console.log('[SingleCandlePatterns] Initialized');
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
                console.error('[SingleCandlePatterns] No layer available');
                return;
            }
        }

        if (!xScale || !yScale) {
            console.error('[SingleCandlePatterns] No scales available');
            return;
        }

        // Clear existing
        layer.selectAll('*').remove();

        if (!isVisible || cachedPatterns.length === 0) return;

        cachedPatterns.forEach(pattern => {
            renderPattern(pattern);
        });

        console.log(`[SingleCandlePatterns] Rendered ${cachedPatterns.length} patterns`);
    }

    /**
     * Render a single pattern
     */
    function renderPattern(pattern) {
        // Convert timestamp to Date for xScale
        const timestamp = new Date(pattern.timestamp);
        const x = xScale(timestamp);

        if (x === undefined || isNaN(x)) {
            return;
        }

        const color = COLORS[pattern.signal] || COLORS.neutral;
        const icon = ICONS[pattern.pattern_type] || '●';
        const shortName = SHORT_NAMES[pattern.pattern_type] || pattern.pattern_type.toUpperCase();

        // Position marker above/below the candle
        const markerOffset = 20;
        const yPos = pattern.signal === 'bearish'
            ? yScale(pattern.high_price) - markerOffset
            : yScale(pattern.low_price) + markerOffset;

        // Create pattern group
        const group = layer.append('g')
            .attr('class', `single-candle-pattern scp-${pattern.pattern_type}`)
            .attr('transform', `translate(${x}, ${yPos})`);

        // Background circle/badge
        const badgeRadius = 12;
        group.append('circle')
            .attr('cx', 0)
            .attr('cy', 0)
            .attr('r', badgeRadius)
            .attr('fill', color)
            .attr('fill-opacity', 0.2)
            .attr('stroke', color)
            .attr('stroke-width', 1.5)
            .attr('stroke-opacity', 0.8);

        // Icon - use smaller font size for emojis
        group.append('text')
            .attr('text-anchor', 'middle')
            .attr('dominant-baseline', 'central')
            .attr('fill', color)
            .attr('font-size', '10px')
            .text(icon);

        // Label
        if (showLabels) {
            const labelY = pattern.signal === 'bearish' ? -18 : 18;
            group.append('text')
                .attr('class', 'scp-label')
                .attr('x', 0)
                .attr('y', labelY)
                .attr('text-anchor', 'middle')
                .attr('fill', color)
                .attr('font-size', '8px')
                .attr('font-weight', '600')
                .text(shortName);
        }

        // Connecting line to candle
        const lineY = pattern.signal === 'bearish'
            ? yScale(pattern.high_price)
            : yScale(pattern.low_price);

        group.append('line')
            .attr('x1', 0)
            .attr('y1', pattern.signal === 'bearish' ? badgeRadius : -badgeRadius)
            .attr('x2', 0)
            .attr('y2', lineY - yPos)
            .attr('stroke', color)
            .attr('stroke-width', 1)
            .attr('stroke-dasharray', '2,2')
            .attr('opacity', 0.5);
    }

    /**
     * Test function - fetch patterns and render
     */
    async function test(symbol = 'BTCUSDT', timeframe = '1h') {
        console.log(`[SingleCandlePatterns] Testing ${symbol} ${timeframe}...`);

        // Initialize if needed
        if (!layer || layer.empty()) {
            init();
        }

        // Get scales
        if (!xScale || !yScale) {
            getScalesFromEngine();
        }

        if (!xScale || !yScale) {
            console.error('[SingleCandlePatterns] No scales. Make sure chart is loaded.');
            return;
        }

        try {
            const response = await fetch(
                `/api/price-action/single-candle-patterns?symbol=${symbol}&timeframe=${timeframe}&periods=200`
            );
            if (!response.ok) throw new Error(`API error: ${response.status}`);

            const data = await response.json();
            cachedPatterns = data.patterns || [];

            console.log(`[SingleCandlePatterns] Found ${cachedPatterns.length} patterns`);

            isVisible = true;
            render();
            logSummary();

            return cachedPatterns;
        } catch (error) {
            console.error('[SingleCandlePatterns] Error:', error);
            return [];
        }
    }

    /**
     * Log pattern summary
     */
    function logSummary() {
        if (cachedPatterns.length === 0) {
            console.log('[SingleCandlePatterns] No patterns found');
            return;
        }

        // Group by pattern type
        const counts = {};
        cachedPatterns.forEach(p => {
            counts[p.pattern_type] = (counts[p.pattern_type] || 0) + 1;
        });

        console.log('[SingleCandlePatterns] Summary:');
        Object.entries(counts).forEach(([type, count]) => {
            console.log(`  ${type}: ${count}`);
        });
        console.log(`  Total: ${cachedPatterns.length}`);
    }

    /**
     * Show patterns in console
     */
    function showPatterns() {
        console.table(cachedPatterns.map(p => ({
            type: p.pattern_type,
            signal: p.signal,
            index: p.index,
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
        console.log(`[SingleCandlePatterns] ${isVisible ? 'Visible' : 'Hidden'}`);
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
        console.log('[SingleCandlePatterns] Cleared');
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
    window.SingleCandlePatterns = SingleCandlePatterns;
    console.log('[SingleCandlePatterns] Ready. Use SingleCandlePatterns.test() to run.');
}
