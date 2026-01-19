/**
 * Three-Candle Patterns - Visual Module
 * 
 * Renders three-candlestick patterns on the chart:
 * - Morning Star / Evening Star
 * - Three White Soldiers / Three Black Crows
 * - Morning Doji Star / Evening Doji Star
 * - Three Inside Up / Three Inside Down
 * 
 * Usage in browser console:
 *   ThreeCandlePatterns.test()           // Fetch and render patterns
 *   ThreeCandlePatterns.toggle()         // Toggle visibility
 *   ThreeCandlePatterns.clear()          // Clear patterns
 *   ThreeCandlePatterns.showPatterns()   // Log pattern list
 */

const ThreeCandlePatterns = (function () {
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
        morning_star: '☀',
        evening_star: '🌙',
        morning_doji_star: '✦',
        evening_doji_star: '✧',
        three_white_soldiers: '⬆⬆⬆',
        three_black_crows: '⬇⬇⬇',
        three_inside_up: '⤴',
        three_inside_down: '⤵',
    };

    const SHORT_NAMES = {
        morning_star: 'Morning Star',
        evening_star: 'Evening Star',
        morning_doji_star: 'Morning Doji',
        evening_doji_star: 'Evening Doji',
        three_white_soldiers: '3 White Soldiers',
        three_black_crows: '3 Black Crows',
        three_inside_up: '3 Inside Up',
        three_inside_down: '3 Inside Down',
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
                layer = mainG.select('.three-candle-layer');
                if (layer.empty()) {
                    layer = mainG.append('g')
                        .attr('class', 'three-candle-layer')
                        .attr('clip-path', 'url(#chart-clip)')
                        .style('pointer-events', 'none');
                }
            }
        }
        console.log('[ThreeCandlePatterns] Initialized');
    }

    /**
     * Update scales - CALLED BY MARKET-CHART.JS ON PAN/ZOOM
     */
    function updateScales(newXScale, newYScale) {
        xScale = newXScale;
        yScale = newYScale;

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
                console.error('[ThreeCandlePatterns] No layer available');
                return;
            }
        }

        if (!xScale || !yScale) {
            console.error('[ThreeCandlePatterns] No scales available');
            return;
        }

        // Clear existing
        layer.selectAll('*').remove();

        if (!isVisible || cachedPatterns.length === 0) return;

        cachedPatterns.forEach(pattern => {
            renderPattern(pattern);
        });

        console.log(`[ThreeCandlePatterns] Rendered ${cachedPatterns.length} patterns`);
    }

    /**
     * Render a single pattern
     */
    function renderPattern(pattern) {
        // Use third candle timestamp for x position
        const timestamp = new Date(pattern.timestamp);
        const x3 = xScale(timestamp);

        if (x3 === undefined || isNaN(x3)) return;

        // Estimate candle width for positioning
        const candlePixelWidth = 15;
        const threeCandelWidth = candlePixelWidth * 3.2;
        const x1 = x3 - threeCandelWidth;
        const patternCenterX = (x1 + x3) / 2;

        const color = COLORS[pattern.signal] || COLORS.bullish;
        const icon = ICONS[pattern.pattern_type] || '●';
        const shortName = SHORT_NAMES[pattern.pattern_type] || pattern.pattern_type.toUpperCase();

        // Pattern price range
        const patternHigh = Math.max(
            pattern.first_high || 0,
            pattern.second_high || 0,
            pattern.third_high || 0
        );
        const patternLow = Math.min(
            pattern.first_low || Infinity,
            pattern.second_low || Infinity,
            pattern.third_low || Infinity
        );

        if (patternHigh === 0 || patternLow === Infinity) return;

        // Position marker above/below the pattern
        const markerOffset = 30;
        const yPos = pattern.signal === 'bearish'
            ? yScale(patternHigh) - markerOffset
            : yScale(patternLow) + markerOffset;

        // Create pattern group
        const group = layer.append('g')
            .attr('class', `three-candle-pattern tcp-${pattern.pattern_type}`)
            .attr('transform', `translate(${patternCenterX}, ${yPos})`);

        // Background pill/badge
        const pillWidth = 50;
        group.append('rect')
            .attr('x', -pillWidth / 2)
            .attr('y', -12)
            .attr('width', pillWidth)
            .attr('height', 24)
            .attr('rx', 12)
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
            .attr('font-size', '11px')
            .attr('font-weight', 'bold')
            .text(icon);

        // Label
        if (showLabels) {
            const labelY = pattern.signal === 'bearish' ? -20 : 20;
            group.append('text')
                .attr('class', 'tcp-label')
                .attr('x', 0)
                .attr('y', labelY)
                .attr('text-anchor', 'middle')
                .attr('fill', color)
                .attr('font-size', '8px')
                .attr('font-weight', '600')
                .text(shortName);
        }

        // Highlight zone covering 3 candles
        const zoneTop = yScale(patternHigh);
        const zoneBottom = yScale(patternLow);
        const zoneHeight = Math.abs(zoneBottom - zoneTop);

        if (zoneHeight > 0 && threeCandelWidth > 0) {
            layer.append('rect')
                .attr('class', 'tcp-zone')
                .attr('x', x1 - 2)
                .attr('y', zoneTop)
                .attr('width', threeCandelWidth + 4)
                .attr('height', zoneHeight)
                .attr('fill', color)
                .attr('fill-opacity', 0.06)
                .attr('stroke', color)
                .attr('stroke-width', 0.5)
                .attr('stroke-opacity', 0.4)
                .attr('stroke-dasharray', '3,3');
        }
    }

    /**
     * Test function - fetch patterns and render
     */
    async function test(symbol = 'BTCUSDT', timeframe = '1h') {
        console.log(`[ThreeCandlePatterns] Testing ${symbol} ${timeframe}...`);

        if (!layer || layer.empty()) {
            init();
        }

        if (!xScale || !yScale) {
            getScalesFromEngine();
        }

        if (!xScale || !yScale) {
            console.error('[ThreeCandlePatterns] No scales. Make sure chart is loaded.');
            return;
        }

        try {
            const response = await fetch(
                `/api/price-action/three-candle-patterns?symbol=${symbol}&timeframe=${timeframe}&periods=200`
            );
            if (!response.ok) throw new Error(`API error: ${response.status}`);

            const data = await response.json();
            cachedPatterns = data.patterns || [];

            console.log(`[ThreeCandlePatterns] Found ${cachedPatterns.length} patterns`);

            isVisible = true;
            render();
            logSummary();

            return cachedPatterns;
        } catch (error) {
            console.error('[ThreeCandlePatterns] Error:', error);
            return [];
        }
    }

    /**
     * Log pattern summary
     */
    function logSummary() {
        if (cachedPatterns.length === 0) {
            console.log('[ThreeCandlePatterns] No patterns found');
            return;
        }

        const counts = {};
        cachedPatterns.forEach(p => {
            counts[p.pattern_type] = (counts[p.pattern_type] || 0) + 1;
        });

        console.log('[ThreeCandlePatterns] Summary:');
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
        console.log(`[ThreeCandlePatterns] ${isVisible ? 'Visible' : 'Hidden'}`);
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
        console.log('[ThreeCandlePatterns] Cleared');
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
    window.ThreeCandlePatterns = ThreeCandlePatterns;
    console.log('[ThreeCandlePatterns] Ready. Use ThreeCandlePatterns.test() to run.');
}
