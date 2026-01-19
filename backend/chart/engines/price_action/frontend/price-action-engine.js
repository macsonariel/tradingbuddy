/**
 * Price Action Engine - D3.js Rendering
 * 
 * Renders single candlestick patterns on the chart.
 * Integrates with the chart's scale system (xScale, yScale).
 */

const PriceActionEngine = (function () {
    'use strict';

    // State
    let initialized = false;
    let svg = null;
    let xScale = null;
    let yScale = null;
    let currentSymbol = '';
    let currentTimeframe = '';
    let candleCount = 200;
    let cachedData = null;

    // Visibility toggles
    const visibility = {
        single_patterns: true,
        multi_patterns: true,
        pattern_labels: true,
    };

    // Pattern colors by signal
    const PATTERN_COLORS = {
        bullish: '#22c55e',    // Green
        bearish: '#ef4444',    // Red
        neutral: '#f59e0b',    // Orange/amber
    };

    // Pattern icons by type
    const PATTERN_ICONS = {
        doji: '✚',
        doji_gravestone: '↓',
        hammer: '🔨',
        inverted_hammer: '⬆',
        shooting_star: '⭐',
        hanging_man: '🔻',
        marubozu_bullish: '📈',
        marubozu_bearish: '📉',
    };

    /**
     * Initialize the engine
     */
    function init(svgElement, options = {}) {
        if (!svgElement) {
            console.error('[PriceActionEngine] SVG element required');
            return;
        }

        svg = d3.select(svgElement);
        currentSymbol = options.symbol || 'BTCUSDT';
        currentTimeframe = options.timeframe || '1h';

        // Create layer groups
        if (!svg.select('.price-action-layer').node()) {
            svg.append('g')
                .attr('class', 'price-action-layer')
                .style('pointer-events', 'none');
        }

        initialized = true;
        console.log('[PriceActionEngine] Initialized');
    }

    /**
     * Update scales from main chart
     */
    function updateScales(newXScale, newYScale) {
        xScale = newXScale;
        yScale = newYScale;

        if (cachedData) {
            renderAll();
        }
    }

    /**
     * Load and render price action analysis
     */
    async function loadAnalysis() {
        if (!initialized) {
            console.warn('[PriceActionEngine] Not initialized');
            return;
        }

        console.log(`[PriceActionEngine] Loading analysis for ${currentSymbol} ${currentTimeframe}...`);

        try {
            const data = await PriceActionAPI.getRenderData(
                currentSymbol,
                currentTimeframe,
                candleCount
            );

            cachedData = data;
            renderAll();

            // Dispatch event for other components
            window.dispatchEvent(new CustomEvent('priceActionLoaded', {
                detail: { symbol: currentSymbol, timeframe: currentTimeframe, data }
            }));

            return data;

        } catch (error) {
            console.error('[PriceActionEngine] Load error:', error);
            throw error;
        }
    }

    /**
     * Render all visible layers
     */
    function renderAll() {
        if (!cachedData || !xScale || !yScale) {
            console.log('[PriceActionEngine] Skipping render - missing data or scales');
            return;
        }

        const layer = svg.select('.price-action-layer');
        layer.selectAll('*').remove();

        if (visibility.single_patterns && cachedData.single_patterns) {
            renderSinglePatterns(layer, cachedData.single_patterns);
        }

        if (visibility.multi_patterns && cachedData.multi_patterns) {
            renderMultiPatterns(layer, cachedData.multi_patterns);
        }
    }

    /**
     * Render single candlestick patterns
     */
    function renderSinglePatterns(layer, patterns) {
        if (!patterns || patterns.length === 0) return;

        patterns.forEach(pattern => {
            renderSinglePattern(layer, pattern);
        });

        console.log(`[PriceActionEngine] Rendered ${patterns.length} single patterns`);
    }

    /**
     * Render a single pattern marker
     */
    function renderSinglePattern(layer, pattern) {
        const x = xScale(pattern.timestamp);
        if (x === undefined || isNaN(x)) return;

        const color = PATTERN_COLORS[pattern.signal] || PATTERN_COLORS.neutral;
        const icon = PATTERN_ICONS[pattern.type] || '●';

        // Position: above candle for bearish, below for bullish
        const yPos = pattern.signal === 'bearish'
            ? yScale(pattern.high) - 25
            : yScale(pattern.low) + 25;

        // Create pattern group
        const group = layer.append('g')
            .attr('class', `price-action-pattern pa-${pattern.type}`)
            .attr('transform', `translate(${x}, ${yPos})`)
            .style('cursor', 'pointer');

        // Background circle
        const radius = 12;
        group.append('circle')
            .attr('r', radius)
            .attr('fill', color)
            .attr('fill-opacity', 0.2)
            .attr('stroke', color)
            .attr('stroke-width', 1.5);

        // Icon
        group.append('text')
            .attr('text-anchor', 'middle')
            .attr('dominant-baseline', 'central')
            .attr('fill', color)
            .attr('font-size', '12px')
            .text(icon);

        // Label (optional, shown on hover or always if pattern_labels is on)
        if (visibility.pattern_labels) {
            const labelY = pattern.signal === 'bearish' ? -20 : 20;

            group.append('text')
                .attr('class', 'pa-label')
                .attr('x', 0)
                .attr('y', labelY)
                .attr('text-anchor', 'middle')
                .attr('fill', color)
                .attr('font-size', '10px')
                .attr('font-weight', 'bold')
                .text(formatPatternName(pattern.type));
        }

        // Tooltip on hover
        group.on('mouseover', function (event) {
            showTooltip(event, pattern);
        }).on('mouseout', function () {
            hideTooltip();
        });

        // S/R indicator
        if (pattern.at_support || pattern.at_resistance) {
            group.append('circle')
                .attr('cx', radius + 4)
                .attr('cy', -radius + 4)
                .attr('r', 4)
                .attr('fill', pattern.at_support ? '#22c55e' : '#ef4444')
                .attr('stroke', '#fff')
                .attr('stroke-width', 1);
        }
    }

    /**
     * Render multi-candle patterns (engulfing, etc.)
     */
    function renderMultiPatterns(layer, patterns) {
        if (!patterns || patterns.length === 0) return;

        patterns.forEach(pattern => {
            renderMultiPattern(layer, pattern);
        });

        console.log(`[PriceActionEngine] Rendered ${patterns.length} multi patterns`);
    }

    /**
     * Render a multi-candle pattern bracket
     */
    function renderMultiPattern(layer, pattern) {
        const x1 = xScale(pattern.timestamp);
        // For multi-candle, we'd need end timestamp too
        // For now just mark the main candle
        if (x1 === undefined || isNaN(x1)) return;

        const color = PATTERN_COLORS[pattern.direction] || PATTERN_COLORS.neutral;

        // Simple marker for now
        layer.append('rect')
            .attr('class', `price-action-multi pa-${pattern.type}`)
            .attr('x', x1 - 15)
            .attr('y', yScale.range()[0] + 10)
            .attr('width', 30)
            .attr('height', 4)
            .attr('fill', color)
            .attr('rx', 2);
    }

    /**
     * Format pattern name for display
     */
    function formatPatternName(type) {
        return type
            .replace(/_/g, ' ')
            .replace(/\b\w/g, c => c.toUpperCase())
            .replace('Doji ', '')
            .substring(0, 12);
    }

    /**
     * Show tooltip
     */
    function showTooltip(event, pattern) {
        // Remove existing tooltip
        d3.select('.pa-tooltip').remove();

        const tooltip = d3.select('body')
            .append('div')
            .attr('class', 'pa-tooltip')
            .style('position', 'absolute')
            .style('background', '#1e293b')
            .style('color', '#f1f5f9')
            .style('padding', '8px 12px')
            .style('border-radius', '6px')
            .style('font-size', '12px')
            .style('pointer-events', 'none')
            .style('z-index', 1000)
            .style('max-width', '250px')
            .style('box-shadow', '0 4px 12px rgba(0,0,0,0.3)');

        const color = PATTERN_COLORS[pattern.signal];

        tooltip.html(`
            <div style="font-weight: bold; color: ${color}; margin-bottom: 4px;">
                ${formatPatternName(pattern.type)}
            </div>
            <div style="color: #94a3b8; font-size: 11px; margin-bottom: 4px;">
                ${pattern.meaning}
            </div>
            <div style="display: flex; gap: 8px; font-size: 10px; color: #64748b;">
                <span>Signal: <span style="color: ${color}">${pattern.signal}</span></span>
                <span>Strength: ${Math.round(pattern.strength * 100)}%</span>
            </div>
            ${pattern.at_support ? '<div style="color: #22c55e; font-size: 10px; margin-top: 4px;">📍 At Support</div>' : ''}
            ${pattern.at_resistance ? '<div style="color: #ef4444; font-size: 10px; margin-top: 4px;">📍 At Resistance</div>' : ''}
        `);

        tooltip
            .style('left', (event.pageX + 10) + 'px')
            .style('top', (event.pageY - 10) + 'px');
    }

    /**
     * Hide tooltip
     */
    function hideTooltip() {
        d3.select('.pa-tooltip').remove();
    }

    /**
     * Toggle layer visibility
     */
    function toggleLayer(layerName, visible) {
        if (visibility.hasOwnProperty(layerName)) {
            visibility[layerName] = visible;
            renderAll();
            console.log(`[PriceActionEngine] Layer ${layerName}: ${visible}`);
        }
    }

    /**
     * Set symbol and timeframe
     */
    function setSymbolTimeframe(symbol, timeframe, candles = 200) {
        currentSymbol = symbol;
        currentTimeframe = timeframe;
        candleCount = candles;
        cachedData = null;
    }

    /**
     * Get current state
     */
    function getState() {
        return {
            initialized,
            symbol: currentSymbol,
            timeframe: currentTimeframe,
            visibility,
            hasCachedData: !!cachedData,
            patternCount: cachedData?.single_patterns?.length || 0,
        };
    }

    /**
     * Debug: log all cached data
     */
    function debug() {
        console.log('[PriceActionEngine] Cached data:', cachedData);
        console.log('[PriceActionEngine] Visibility:', visibility);
        console.log('[PriceActionEngine] State:', getState());
    }

    /**
     * Clear all renderings
     */
    function clear() {
        if (svg) {
            svg.select('.price-action-layer').selectAll('*').remove();
        }
        cachedData = null;
    }

    // Public API
    return {
        init,
        updateScales,
        loadAnalysis,
        renderAll,
        toggleLayer,
        setSymbolTimeframe,
        getState,
        getScales: () => ({ xScale, yScale }),
        debug,
        clear,
    };
})();

// Expose to window
if (typeof window !== 'undefined') {
    window.PriceActionEngine = PriceActionEngine;
}

