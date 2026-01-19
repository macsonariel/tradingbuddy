/**
 * Trendline Pattern Renderer
 * 
 * Renders detected chart patterns (triangles, wedges, pennants, rectangles)
 * using D3.js by drawing support/resistance trendlines with pattern labels.
 * 
 * Fetches pattern data from /api/price-action/trendline-patterns endpoint.
 */

class TrendlinePatternRenderer {
    constructor(options = {}) {
        this.svg = options.svg || null;
        this.xScale = options.xScale || null;
        this.yScale = options.yScale || null;
        this.g = options.g || null;  // Main chart group

        // Pattern layer group
        this.patternGroup = null;

        // Colors for different pattern types
        this.colors = {
            rising_wedge: '#ef4444',      // Red (bearish)
            falling_wedge: '#22c55e',     // Green (bullish)
            ascending_triangle: '#22c55e', // Green (bullish)
            descending_triangle: '#ef4444', // Red (bearish)
            symmetrical_triangle: '#f59e0b', // Orange (neutral)
            pennant: '#f59e0b',            // Orange
            rectangle: '#8b5cf6',          // Purple
            ascending_channel: '#22c55e',
            descending_channel: '#ef4444',
            horizontal_channel: '#8b5cf6',
        };

        // Pattern labels
        this.labels = {
            rising_wedge: 'Rising Wedge',
            falling_wedge: 'Falling Wedge',
            ascending_triangle: 'Asc Triangle',
            descending_triangle: 'Desc Triangle',
            symmetrical_triangle: 'Sym Triangle',
            pennant: 'Pennant',
            rectangle: 'Rectangle',
            ascending_channel: 'Asc Channel',
            descending_channel: 'Desc Channel',
            horizontal_channel: 'Horizontal',
        };

        this.patterns = [];
        this.enabled = true;
    }

    /**
     * Initialize the renderer with chart elements
     */
    init(svg, g, xScale, yScale) {
        this.svg = svg;
        this.g = g;
        this.xScale = xScale;
        this.yScale = yScale;

        // Create pattern layer group
        this.patternGroup = this.g.append('g')
            .attr('class', 'trendline-patterns-layer')
            .style('pointer-events', 'none');

        console.log('[TrendlinePatternRenderer] Initialized');
    }

    /**
     * Update scales (called on zoom/pan)
     */
    updateScales(xScale, yScale) {
        this.xScale = xScale;
        this.yScale = yScale;
    }

    /**
     * Fetch patterns from API
     */
    async fetchPatterns(symbol, timeframe, periods = 300) {
        try {
            const url = `/api/price-action/trendline-patterns?symbol=${symbol}&timeframe=${timeframe}&periods=${periods}`;
            const response = await fetch(url);

            if (!response.ok) {
                console.error('[TrendlinePatternRenderer] API error:', response.status);
                return [];
            }

            const data = await response.json();
            this.patterns = data.patterns || [];
            console.log(`[TrendlinePatternRenderer] Fetched ${this.patterns.length} patterns`);
            return this.patterns;

        } catch (error) {
            console.error('[TrendlinePatternRenderer] Fetch error:', error);
            return [];
        }
    }

    /**
     * Render patterns on chart
     */
    render(candles) {
        if (!this.enabled || !this.patternGroup || !this.xScale || !this.yScale) {
            return;
        }

        // Clear existing patterns
        this.patternGroup.selectAll('*').remove();

        if (this.patterns.length === 0) {
            return;
        }

        // Create timestamp to index mapping
        const timestampToIdx = new Map();
        candles.forEach((c, i) => {
            const ts = c.timestamp || c.time;
            timestampToIdx.set(ts, i);
        });

        // Render each pattern
        this.patterns.forEach((pattern, idx) => {
            this._renderPattern(pattern, candles, idx);
        });
    }

    /**
     * Render a single pattern
     */
    _renderPattern(pattern, candles, idx) {
        const color = this.colors[pattern.type] || '#a855f7';
        const label = this.labels[pattern.type] || pattern.type;

        // Get the pattern group
        const patternG = this.patternGroup.append('g')
            .attr('class', `pattern-${idx}`)
            .attr('data-pattern-type', pattern.type);

        // We need trendline data from the pattern
        // For now, draw approximate lines based on available data
        if (pattern.support_angle !== undefined && pattern.resistance_angle !== undefined) {
            // Draw support and resistance trendlines
            this._drawPatternLines(patternG, pattern, candles, color);

            // Draw label
            this._drawPatternLabel(patternG, pattern, candles, label, color);
        }
    }

    /**
     * Draw support and resistance lines for pattern
     */
    _drawPatternLines(group, pattern, candles, color) {
        // Pattern typically spans pattern_age_bars from current
        const endIdx = candles.length - 1;
        const startIdx = Math.max(0, endIdx - pattern.pattern_age_bars);

        if (startIdx >= endIdx || startIdx < 0 || endIdx >= candles.length) {
            return;
        }

        const startCandle = candles[startIdx];
        const endCandle = candles[endIdx];

        // Calculate line positions based on angles
        // Support line (lower)
        const supportSlope = Math.tan(pattern.support_angle * Math.PI / 180);
        // Resistance line (upper)
        const resistanceSlope = Math.tan(pattern.resistance_angle * Math.PI / 180);

        // Get price at pattern start (approximate from candle data)
        const avgPrice = (startCandle.high + startCandle.low) / 2;
        const priceRange = endCandle.high - endCandle.low;

        // Start prices (approximate)
        const supportStartPrice = startCandle.low;
        const resistanceStartPrice = startCandle.high;

        // Calculate end prices based on slope (simplified)
        const bars = endIdx - startIdx;
        const pricePerBar = avgPrice * 0.001;  // Approximate price change per bar

        const supportEndPrice = supportStartPrice + (supportSlope * bars * pricePerBar);
        const resistanceEndPrice = resistanceStartPrice + (resistanceSlope * bars * pricePerBar);

        // Get x positions
        const x1 = this.xScale(startIdx);
        const x2 = this.xScale(endIdx);

        // Draw support line
        group.append('line')
            .attr('class', 'pattern-support-line')
            .attr('x1', x1)
            .attr('y1', this.yScale(supportStartPrice))
            .attr('x2', x2)
            .attr('y2', this.yScale(supportEndPrice))
            .attr('stroke', color)
            .attr('stroke-width', 2)
            .attr('stroke-dasharray', '5,3')
            .attr('opacity', 0.8);

        // Draw resistance line
        group.append('line')
            .attr('class', 'pattern-resistance-line')
            .attr('x1', x1)
            .attr('y1', this.yScale(resistanceStartPrice))
            .attr('x2', x2)
            .attr('y2', this.yScale(resistanceEndPrice))
            .attr('stroke', color)
            .attr('stroke-width', 2)
            .attr('stroke-dasharray', '5,3')
            .attr('opacity', 0.8);

        // Draw fill between lines
        group.append('polygon')
            .attr('class', 'pattern-fill')
            .attr('points', `${x1},${this.yScale(supportStartPrice)} ${x2},${this.yScale(supportEndPrice)} ${x2},${this.yScale(resistanceEndPrice)} ${x1},${this.yScale(resistanceStartPrice)}`)
            .attr('fill', color)
            .attr('opacity', 0.1);
    }

    /**
     * Draw pattern label
     */
    _drawPatternLabel(group, pattern, candles, label, color) {
        const endIdx = candles.length - 1;
        const startIdx = Math.max(0, endIdx - pattern.pattern_age_bars);
        const midIdx = Math.floor((startIdx + endIdx) / 2);

        if (midIdx >= candles.length) return;

        const midCandle = candles[midIdx];
        const x = this.xScale(midIdx);
        const y = this.yScale(midCandle.high) - 25;

        // Role indicator (continuation/reversal)
        const roleText = pattern.pattern_role ? ` (${pattern.pattern_role})` : '';
        const biasArrow = pattern.bias === 'bullish' ? '↑' : pattern.bias === 'bearish' ? '↓' : '';

        // Background rect
        const fullLabel = `${biasArrow} ${label}${roleText}`;
        const textWidth = fullLabel.length * 6 + 10;

        group.append('rect')
            .attr('class', 'pattern-label-bg')
            .attr('x', x - textWidth / 2)
            .attr('y', y - 12)
            .attr('width', textWidth)
            .attr('height', 18)
            .attr('rx', 4)
            .attr('fill', color)
            .attr('opacity', 0.85);

        // Label text
        group.append('text')
            .attr('class', 'pattern-label-text')
            .attr('x', x)
            .attr('y', y)
            .attr('text-anchor', 'middle')
            .attr('dominant-baseline', 'middle')
            .attr('fill', 'white')
            .attr('font-size', '11px')
            .attr('font-weight', 'bold')
            .text(fullLabel);

        // Quality score badge
        if (pattern.quality_score) {
            const qualityLabel = `Q: ${(pattern.quality_score * 100).toFixed(0)}%`;
            group.append('text')
                .attr('class', 'pattern-quality')
                .attr('x', x)
                .attr('y', y + 16)
                .attr('text-anchor', 'middle')
                .attr('fill', color)
                .attr('font-size', '9px')
                .text(qualityLabel);
        }
    }

    /**
     * Toggle visibility
     */
    toggle(enabled) {
        this.enabled = enabled;
        if (this.patternGroup) {
            this.patternGroup.style('display', enabled ? 'block' : 'none');
        }
    }

    /**
     * Clear all patterns
     */
    clear() {
        if (this.patternGroup) {
            this.patternGroup.selectAll('*').remove();
        }
        this.patterns = [];
    }
}

// Export for use in other modules
window.TrendlinePatternRenderer = TrendlinePatternRenderer;

// Create global instance
window.trendlinePatternRenderer = new TrendlinePatternRenderer();

console.log('[TrendlinePatternRenderer] Module loaded');
