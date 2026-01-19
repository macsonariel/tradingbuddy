/**
 * Chart Patterns - Visual Module
 * 
 * Renders chart patterns (double tops, triangles, etc.) on the chart.
 * Shows pattern boundaries, breakout levels, and measured move targets.
 * 
 * Usage in browser console:
 *   ChartPatterns.test()           // Fetch and render patterns
 *   ChartPatterns.toggle()         // Toggle visibility
 *   ChartPatterns.clear()          // Clear patterns
 *   ChartPatterns.showPatterns()   // Log pattern list
 */

const ChartPatterns = (function () {
    'use strict';

    // State
    let svg = null;
    let layer = null;
    let xScale = null;
    let yScale = null;
    let cachedData = { patterns: [] };
    let cachedSymbol = null;
    let cachedTimeframe = null;
    let isVisible = false;
    let activePatternFilter = null;  // Array of pattern types to show, or null for all

    // Styling
    const COLORS = {
        bullish: '#22c55e',
        bearish: '#ef4444',
        neutral: '#6366f1',
        forming: '#f59e0b',
        target: '#10b981',
        neckline: '#8b5cf6',
    };

    const PATTERN_NAMES = {
        double_top: 'Double Top',
        double_bottom: 'Double Bottom',
        triple_top: 'Triple Top',
        triple_bottom: 'Triple Bottom',
        head_shoulders: 'H&S',
        inverse_head_shoulders: 'Inv H&S',
        ascending_triangle: 'Asc Triangle',
        descending_triangle: 'Desc Triangle',
        symmetrical_triangle: 'Sym Triangle',
        bull_flag: 'Bull Flag',
        bear_flag: 'Bear Flag',
        bull_pennant: 'Bull Pennant',
        bear_pennant: 'Bear Pennant',
        rectangle: 'Rectangle',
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
                layer = mainG.select('.chart-patterns-layer');
                if (layer.empty()) {
                    layer = mainG.append('g')
                        .attr('class', 'chart-patterns-layer')
                        .attr('clip-path', 'url(#chart-clip)')
                        .style('pointer-events', 'none');
                }
            }
        }
        console.log('[ChartPatterns] Initialized');
    }

    /**
     * Update scales - CALLED BY MARKET-CHART.JS ON PAN/ZOOM
     */
    function updateScales(newXScale, newYScale) {
        xScale = newXScale;
        yScale = newYScale;

        if (isVisible && cachedData.patterns.length > 0) {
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
     * Render all patterns (respects activePatternFilter)
     */
    function render() {
        if (!layer || layer.empty()) {
            init();
            if (!layer || layer.empty()) {
                console.error('[ChartPatterns] No layer available');
                return;
            }
        }

        if (!xScale || !yScale) {
            console.error('[ChartPatterns] No scales available');
            return;
        }

        // Clear existing
        layer.selectAll('*').remove();

        if (!isVisible) return;

        // Apply filter if set
        const patternsToRender = activePatternFilter
            ? cachedData.patterns.filter(p => activePatternFilter.includes(p.type))
            : cachedData.patterns;

        // Render each pattern
        patternsToRender.forEach(pattern => {
            renderPattern(pattern);
        });

        console.log(`[ChartPatterns] Rendered ${patternsToRender.length} patterns (filter: ${activePatternFilter ? activePatternFilter.join(', ') : 'none'})`);
    }

    /**
     * Render a single pattern
     */
    function renderPattern(p) {
        const group = layer.append('g')
            .attr('class', `chart-pattern pattern-${p.type} status-${p.status}`);

        const color = p.status === 'forming' ? COLORS.forming : COLORS[p.signal] || COLORS.neutral;

        // Draw pattern boundary based on type
        if (p.type.includes('triangle') || p.type === 'rectangle') {
            renderTriangleOrRectangle(group, p, color);
        } else if (p.type.includes('flag') || p.type.includes('pennant')) {
            renderFlagOrPennant(group, p, color);
        } else if (p.type.includes('double') || p.type.includes('triple')) {
            renderDoublePattern(group, p, color);
            // Skip breakout level and target for double patterns
            return;
        } else if (p.type.includes('head_shoulders')) {
            renderHeadShoulders(group, p, color);
        }


        // Draw breakout level (not for double patterns)
        if (p.breakout_level && p.status !== 'forming') {
            renderBreakoutLevel(group, p, color);
        }

        // Draw measured move target (not for double patterns)
        if (p.target_price && p.status !== 'forming') {
            renderTarget(group, p);
        }
    }

    /**
     * Render double top/bottom patterns
     */
    function renderDoublePattern(group, p, color) {
        const points = p.points || [];
        if (points.length < 3) return;

        // Find the key price level (peaks for double top, troughs for double bottom)
        const isDoubleTop = p.type.includes('top');
        const keyPoints = points.filter(pt =>
            isDoubleTop ? pt.point_type === 'peak' : pt.point_type === 'trough'
        );

        // Get the price level for the horizontal line (average of the two peaks/troughs)
        let horizontalPrice = null;
        if (keyPoints.length >= 2) {
            horizontalPrice = (keyPoints[0].price + keyPoints[1].price) / 2;
        }

        // Draw horizontal line from end to start of pattern
        const firstPoint = points[0];
        const lastPoint = points[points.length - 1];
        const xStart = xScale(new Date(firstPoint.timestamp));
        const xEnd = xScale(new Date(lastPoint.timestamp));

        if (horizontalPrice && !isNaN(xStart) && !isNaN(xEnd)) {
            const yLevel = yScale(horizontalPrice);

            group.append('line')
                .attr('x1', xEnd)  // Start from end of pattern
                .attr('y1', yLevel)
                .attr('x2', xStart)  // Extend to start of pattern
                .attr('y2', yLevel)
                .attr('stroke', color)
                .attr('stroke-width', 2)
                .attr('stroke-dasharray', p.status === 'forming' ? '5,5' : 'none')
                .attr('opacity', 0.8);
        }

        // Draw circles at key points
        points.forEach(pt => {
            const x = xScale(new Date(pt.timestamp));
            const y = yScale(pt.price);

            if (!isNaN(x) && !isNaN(y)) {
                group.append('circle')
                    .attr('cx', x)
                    .attr('cy', y)
                    .attr('r', pt.point_type === 'peak' || pt.point_type === 'trough' ? 5 : 3)
                    .attr('fill', color)
                    .attr('fill-opacity', 0.3)
                    .attr('stroke', color)
                    .attr('stroke-width', 1.5);
            }
        });

        // Label at end of the horizontal line (at the last point's x position)
        if (horizontalPrice && !isNaN(xEnd)) {
            const yLevel = yScale(horizontalPrice);
            group.append('text')
                .attr('x', xEnd + 10)
                .attr('y', yLevel)
                .attr('fill', color)
                .attr('font-size', '10px')
                .attr('font-weight', '600')
                .attr('dominant-baseline', 'middle')
                .text(`${PATTERN_NAMES[p.type] || p.type}`);
        }
    }

    /**
     * Render triangle or rectangle patterns
     */
    function renderTriangleOrRectangle(group, p, color) {
        const points = p.points || [];
        if (points.length < 4) return;

        // Separate peaks and troughs
        const peaks = points.filter(pt => pt.point_type === 'peak');
        const troughs = points.filter(pt => pt.point_type === 'trough');

        // Draw upper boundary (resistance)
        if (peaks.length >= 2) {
            const upperPath = peaks.map((pt, i) => {
                const x = xScale(new Date(pt.timestamp));
                const y = yScale(pt.price);
                return `${i === 0 ? 'M' : 'L'} ${x},${y}`;
            }).join(' ');

            // Extend to current time
            const domain = xScale.domain();
            const xRight = xScale(domain[1]);
            const lastPeak = peaks[peaks.length - 1];
            const firstPeak = peaks[0];

            // Calculate slope
            const x1 = xScale(new Date(firstPeak.timestamp));
            const x2 = xScale(new Date(lastPeak.timestamp));
            const slope = (yScale(lastPeak.price) - yScale(firstPeak.price)) / (x2 - x1);
            const yExtended = yScale(lastPeak.price) + slope * (xRight - x2);

            group.append('path')
                .attr('d', upperPath + ` L ${xRight},${yExtended}`)
                .attr('stroke', COLORS.bearish)
                .attr('stroke-width', 1.5)
                .attr('fill', 'none')
                .attr('opacity', 0.7);
        }

        // Draw lower boundary (support)
        if (troughs.length >= 2) {
            const lowerPath = troughs.map((pt, i) => {
                const x = xScale(new Date(pt.timestamp));
                const y = yScale(pt.price);
                return `${i === 0 ? 'M' : 'L'} ${x},${y}`;
            }).join(' ');

            const domain = xScale.domain();
            const xRight = xScale(domain[1]);
            const lastTrough = troughs[troughs.length - 1];
            const firstTrough = troughs[0];

            const x1 = xScale(new Date(firstTrough.timestamp));
            const x2 = xScale(new Date(lastTrough.timestamp));
            const slope = (yScale(lastTrough.price) - yScale(firstTrough.price)) / (x2 - x1);
            const yExtended = yScale(lastTrough.price) + slope * (xRight - x2);

            group.append('path')
                .attr('d', lowerPath + ` L ${xRight},${yExtended}`)
                .attr('stroke', COLORS.bullish)
                .attr('stroke-width', 1.5)
                .attr('fill', 'none')
                .attr('opacity', 0.7);
        }

        // Draw triangle fill
        if (peaks.length >= 2 && troughs.length >= 2) {
            const allSorted = [...points].sort((a, b) => a.index - b.index);
            const fillPath = allSorted.map((pt, i) => {
                const x = xScale(new Date(pt.timestamp));
                const y = yScale(pt.price);
                return `${i === 0 ? 'M' : 'L'} ${x},${y}`;
            }).join(' ') + ' Z';

            group.append('path')
                .attr('d', fillPath)
                .attr('fill', color)
                .attr('fill-opacity', 0.05)
                .attr('stroke', 'none');
        }

        // Label
        const midX = xScale(new Date(p.end_timestamp)) + 10;
        const midY = yScale(p.neckline_price || ((points[0].price + points[1].price) / 2));

        group.append('text')
            .attr('x', midX)
            .attr('y', midY)
            .attr('fill', color)
            .attr('font-size', '10px')
            .attr('font-weight', '600')
            .attr('dominant-baseline', 'middle')
            .text(`${PATTERN_NAMES[p.type] || p.type}`);
    }

    /**
     * Render flag or pennant patterns
     * Structure: pole (sharp move) + consolidation zone (flag/pennant body)
     */
    function renderFlagOrPennant(group, p, color) {
        const points = p.points || [];
        if (points.length < 4) return;

        // First two points are pole (start and end)
        const poleStart = points[0];
        const poleEnd = points[1];

        // Get pole coordinates
        const poleX1 = xScale(new Date(poleStart.timestamp));
        const poleY1 = yScale(poleStart.price);
        const poleX2 = xScale(new Date(poleEnd.timestamp));
        const poleY2 = yScale(poleEnd.price);

        // Draw pole as thick line
        if (!isNaN(poleX1) && !isNaN(poleY1) && !isNaN(poleX2) && !isNaN(poleY2)) {
            group.append('line')
                .attr('x1', poleX1)
                .attr('y1', poleY1)
                .attr('x2', poleX2)
                .attr('y2', poleY2)
                .attr('stroke', color)
                .attr('stroke-width', 3)
                .attr('opacity', 0.8);
        }

        // Remaining points form the consolidation zone
        const consolidationPoints = points.slice(2);
        if (consolidationPoints.length >= 2) {
            // Draw zig-zag connecting consolidation points
            const zigzagPath = consolidationPoints.map((pt, i) => {
                const x = xScale(new Date(pt.timestamp));
                const y = yScale(pt.price);
                return `${i === 0 ? 'M' : 'L'} ${x},${y}`;
            }).join(' ');

            group.append('path')
                .attr('d', zigzagPath)
                .attr('stroke', color)
                .attr('stroke-width', 1.5)
                .attr('fill', 'none')
                .attr('opacity', 0.7);

            // Draw filled area for consolidation zone
            const allPoints = [poleEnd, ...consolidationPoints];
            const areaPath = allPoints.map((pt, i) => {
                const x = xScale(new Date(pt.timestamp));
                const y = yScale(pt.price);
                return `${i === 0 ? 'M' : 'L'} ${x},${y}`;
            }).join(' ') + ' Z';

            group.append('path')
                .attr('d', areaPath)
                .attr('fill', color)
                .attr('fill-opacity', 0.08)
                .attr('stroke', 'none');
        }

        // Draw circles at key points
        points.forEach((pt, i) => {
            const x = xScale(new Date(pt.timestamp));
            const y = yScale(pt.price);
            const isPole = i < 2;

            if (!isNaN(x) && !isNaN(y)) {
                group.append('circle')
                    .attr('cx', x)
                    .attr('cy', y)
                    .attr('r', isPole ? 5 : 3)
                    .attr('fill', color)
                    .attr('fill-opacity', 0.3)
                    .attr('stroke', color)
                    .attr('stroke-width', isPole ? 2 : 1);
            }
        });

        // Label at pattern end
        const lastPoint = points[points.length - 1];
        const labelX = xScale(new Date(lastPoint.timestamp)) + 10;
        const labelY = yScale(lastPoint.price);

        group.append('text')
            .attr('x', labelX)
            .attr('y', labelY)
            .attr('fill', color)
            .attr('font-size', '10px')
            .attr('font-weight', '600')
            .attr('dominant-baseline', 'middle')
            .text(PATTERN_NAMES[p.type] || p.type);
    }


    /**
     * Render Head and Shoulders pattern with zig-zag lines mimicking swing points
     * 
     * Points structure (5-7 points):
     * - Full: [start_low, LS_peak, trough1, Head_peak, trough2, RS_peak, end_low]
     * - Minimum: [LS_peak, trough1, Head_peak, trough2, RS_peak]
     */
    function renderHeadShoulders(group, p, color) {
        const points = p.points || [];
        if (points.length < 5) {
            console.warn('[ChartPatterns] H&S needs at least 5 points, got:', points.length);
            return;
        }

        // Get coordinates for all points
        const coords = points.map(pt => ({
            x: xScale(new Date(pt.timestamp)),
            y: yScale(pt.price),
            price: pt.price,
            type: pt.point_type
        })).filter(c => !isNaN(c.x) && !isNaN(c.y));

        if (coords.length < 5) return;

        // Determine pattern orientation
        // For bearish H&S: first point after start_low is a peak
        // For bullish Inv H&S: first point after start_low is a trough
        const firstKeyIdx = coords[0].type === 'trough' && coords.length >= 6 ? 1 : 0;
        const isBearish = coords[firstKeyIdx].type === 'peak';

        // Find head index (middle peak/trough of the core 5 points)
        // If 7 points: head is at index 3
        // If 5 points: head is at index 2
        const headIdx = coords.length >= 7 ? 3 : 2;

        // 1. Draw zig-zag line connecting ALL points (pure swing structure)
        const zigzagPath = coords.map((c, i) =>
            `${i === 0 ? 'M' : 'L'} ${c.x},${c.y}`
        ).join(' ');

        group.append('path')
            .attr('d', zigzagPath)
            .attr('stroke', color)
            .attr('stroke-width', 2.5)
            .attr('fill', 'none')
            .attr('stroke-linejoin', 'round')
            .attr('stroke-linecap', 'round')
            .attr('opacity', 0.9);

        // 2. Draw filled area following the zig-zag shape (closed polygon)
        const areaPath = zigzagPath + ' Z';
        group.append('path')
            .attr('d', areaPath)
            .attr('fill', color)
            .attr('fill-opacity', 0.08)
            .attr('stroke', 'none');

        // 3. Draw circles at all key points with different sizes
        coords.forEach((c, i) => {
            const isHead = i === headIdx;
            const isShoulder = c.type === 'peak' && !isHead;
            const radius = isHead ? 6 : (isShoulder ? 5 : 3);

            group.append('circle')
                .attr('cx', c.x)
                .attr('cy', c.y)
                .attr('r', radius)
                .attr('fill', color)
                .attr('fill-opacity', isHead ? 0.5 : 0.3)
                .attr('stroke', color)
                .attr('stroke-width', isHead ? 2 : 1);
        });

        // 4. Draw neckline
        // For H&S patterns, the neckline connects the two points between shoulders and head:
        // - 7-point: [start, LS(1), trough/peak(2), Head(3), trough/peak(4), RS(5), end] -> indices 2 and 4
        // - 5-point: [LS(0), trough/peak(1), Head(2), trough/peak(3), RS(4)] -> indices 1 and 3
        let neckline1 = null, neckline2 = null;

        if (coords.length >= 7) {
            // 7-point pattern: indices 2 and 4 are the neckline points
            neckline1 = coords[2];
            neckline2 = coords[4];
        } else if (coords.length >= 5) {
            // 5-point pattern: indices 1 and 3 are the neckline points
            neckline1 = coords[1];
            neckline2 = coords[3];
        }

        if (neckline1 && neckline2 && neckline1 !== neckline2) {
            const necklineSlope = (neckline2.y - neckline1.y) / (neckline2.x - neckline1.x);
            const extendLeft = 30;
            const extendRight = 80;

            const x1 = neckline1.x - extendLeft;
            const x2 = neckline2.x + extendRight;
            const y1 = neckline1.y - (necklineSlope * extendLeft);
            const y2 = neckline2.y + (necklineSlope * extendRight);

            group.append('line')
                .attr('x1', x1)
                .attr('y1', y1)
                .attr('x2', x2)
                .attr('y2', y2)
                .attr('stroke', COLORS.neckline)
                .attr('stroke-width', 1.5)
                .attr('stroke-dasharray', '6,4')
                .attr('opacity', 0.7);
        }

        // 5. Add labels for LS, Head, RS
        // Determine indices for left shoulder, head, right shoulder
        // 7-point: [start, LS(1), trough, Head(3), trough, RS(5), end]
        // 5-point: [LS(0), trough, Head(2), trough, RS(4)]
        const lsIdx = coords.length >= 7 ? 1 : 0;
        const rsIdx = coords.length >= 7 ? 5 : 4;

        const labels = [
            { idx: lsIdx, text: 'LS' },
            { idx: headIdx, text: 'H' },
            { idx: rsIdx, text: 'RS' }
        ];

        labels.forEach(({ idx, text }) => {
            if (idx < coords.length) {
                const c = coords[idx];
                const isPeak = c.type === 'peak';
                const offsetY = isBearish
                    ? (isPeak ? -12 : 12)
                    : (isPeak ? 12 : -12);

                group.append('text')
                    .attr('x', c.x)
                    .attr('y', c.y + offsetY)
                    .attr('fill', color)
                    .attr('font-size', '9px')
                    .attr('font-weight', '600')
                    .attr('text-anchor', 'middle')
                    .attr('dominant-baseline', isPeak === isBearish ? 'auto' : 'hanging')
                    .text(text);
            }
        });

        // 6. Pattern name label at head position
        const headCoord = coords[headIdx];
        const labelY = isBearish ? headCoord.y - 28 : headCoord.y + 32;

        group.append('text')
            .attr('x', headCoord.x)
            .attr('y', labelY)
            .attr('fill', color)
            .attr('font-size', '10px')
            .attr('font-weight', '600')
            .attr('text-anchor', 'middle')
            .text(PATTERN_NAMES[p.type] || p.type);
    }

    /**
     * Draw breakout level line
     */
    function renderBreakoutLevel(group, p, color) {
        // Use start_timestamp or compute from pattern
        const startTs = p.start_timestamp || 0;
        if (!startTs) return;

        const domain = xScale.domain();
        const x1 = xScale(new Date(startTs));
        const x2 = xScale(domain[1]);
        const y = yScale(p.breakout_level);

        // Only draw if x1 is valid
        if (isNaN(x1) || x1 < -1000) return;

        group.append('line')
            .attr('x1', Math.max(x1, 0))
            .attr('y1', y)
            .attr('x2', x2)
            .attr('y2', y)
            .attr('stroke', color)
            .attr('stroke-width', 1)
            .attr('stroke-dasharray', '4,4')
            .attr('opacity', 0.5);
    }

    /**
     * Draw measured move target
     */
    function renderTarget(group, p) {
        const domain = xScale.domain();
        const x = xScale(domain[1]) - 50;
        const y = yScale(p.target_price);

        // Target line
        group.append('line')
            .attr('x1', x - 20)
            .attr('y1', y)
            .attr('x2', x + 20)
            .attr('y2', y)
            .attr('stroke', COLORS.target)
            .attr('stroke-width', 2);

        // Target label
        group.append('text')
            .attr('x', x + 25)
            .attr('y', y)
            .attr('fill', COLORS.target)
            .attr('font-size', '9px')
            .attr('font-weight', '600')
            .attr('dominant-baseline', 'middle')
            .text(`Target: ${p.target_price.toFixed(0)}`);
    }

    /**
     * Load data from API
     */
    async function loadData(symbol = 'BTCUSDT', timeframe = '1h') {
        if (cachedData.patterns.length > 0 && symbol === cachedSymbol && timeframe === cachedTimeframe) {
            return cachedData;
        }

        try {
            const response = await fetch(
                `/api/price-action/chart-patterns?symbol=${symbol}&timeframe=${timeframe}&periods=200`
            );
            if (!response.ok) throw new Error(`API error: ${response.status}`);

            const data = await response.json();
            cachedData = {
                patterns: data.patterns || [],
            };
            cachedSymbol = symbol;
            cachedTimeframe = timeframe;

            console.log(`[ChartPatterns] Loaded ${cachedData.patterns.length} patterns for ${symbol} ${timeframe}`);
            return cachedData;
        } catch (error) {
            console.error('[ChartPatterns] Error loading data:', error);
            return { patterns: [] };
        }
    }

    /**
     * Test function - fetch and render ALL patterns (no filter)
     */
    async function test(symbol = 'BTCUSDT', timeframe = '1h') {
        console.log(`[ChartPatterns] Testing ${symbol} ${timeframe}...`);

        if (!layer || layer.empty()) init();
        if (!xScale || !yScale) getScalesFromEngine();
        if (!xScale || !yScale) {
            console.error('[ChartPatterns] No scales. Make sure chart is loaded.');
            return;
        }

        // Force reload and clear filter (show all patterns)
        activePatternFilter = null;
        cachedData = { patterns: [] };
        await loadData(symbol, timeframe);
        isVisible = true;
        render();
        logSummary();
        return cachedData;
    }

    /**
     * Log summary
     */
    function logSummary() {
        if (cachedData.patterns.length === 0) {
            console.log('[ChartPatterns] No patterns found');
            return;
        }

        // Group by type
        const byType = {};
        cachedData.patterns.forEach(p => {
            byType[p.type] = (byType[p.type] || 0) + 1;
        });

        console.log('[ChartPatterns] Summary:');
        Object.entries(byType).forEach(([type, count]) => {
            console.log(`  ${PATTERN_NAMES[type] || type}: ${count}`);
        });
    }

    /**
     * Show patterns in console
     */
    function showPatterns() {
        console.table(cachedData.patterns.map(p => ({
            type: PATTERN_NAMES[p.type] || p.type,
            status: p.status,
            signal: p.signal,
            breakout: p.breakout_level,
            target: p.target_price,
            validity: p.validity_score,
        })));
        return cachedData.patterns;
    }

    /**
     * Toggle visibility
     */
    function toggle() {
        isVisible = !isVisible;
        if (isVisible && cachedData.patterns.length > 0) {
            render();
        } else if (layer && !layer.empty()) {
            layer.selectAll('*').remove();
        }
        console.log(`[ChartPatterns] ${isVisible ? 'Visible' : 'Hidden'}`);
        return isVisible;
    }

    /**
     * Clear all patterns and reset filter
     */
    function clear() {
        if (layer && !layer.empty()) {
            layer.selectAll('*').remove();
        }
        isVisible = false;
        activePatternFilter = null;
        cachedData = { patterns: [] };
        console.log('[ChartPatterns] Cleared');
    }

    /**
     * Test continuation patterns only (flags, pennants, triangles, rectangles)
     * @param {string} symbol - Trading symbol
     * @param {string} timeframe - Timeframe
     * @param {string[]} patternTypes - Array of pattern types to show (e.g., ['bull_flag', 'bear_flag'])
     */
    async function testContinuation(symbol = 'BTCUSDT', timeframe = '1h', patternTypes = []) {
        console.log(`[ChartPatterns] Testing continuation patterns: ${patternTypes.join(', ')}`);

        if (!layer || layer.empty()) init();
        if (!xScale || !yScale) getScalesFromEngine();
        if (!xScale || !yScale) {
            console.error('[ChartPatterns] No scales. Make sure chart is loaded.');
            return;
        }

        // Load data if not cached
        if (cachedData.patterns.length === 0 || symbol !== cachedSymbol || timeframe !== cachedTimeframe) {
            await loadData(symbol, timeframe);
        }

        // Set the pattern filter - this persists across pan/zoom
        activePatternFilter = patternTypes.length > 0 ? patternTypes : null;

        const patternsToRender = activePatternFilter
            ? cachedData.patterns.filter(p => activePatternFilter.includes(p.type))
            : cachedData.patterns;

        console.log(`[ChartPatterns] Found ${patternsToRender.length} patterns matching: ${patternTypes.join(', ')}`);

        if (patternsToRender.length === 0) {
            console.log('[ChartPatterns] No matching patterns found');
        }

        isVisible = true;
        render();  // render() will now use the filter

        return patternsToRender;
    }


    /**
     * Clear continuation patterns (flags & pennants)
     */
    function clearContinuation() {
        if (layer && !layer.empty()) {
            layer.selectAll('.pattern-bull_flag, .pattern-bear_flag, .pattern-bull_pennant, .pattern-bear_pennant').remove();
        }
        console.log('[ChartPatterns] Cleared continuation patterns');
    }

    /**
     * Clear triangle patterns
     */
    function clearTriangles() {
        if (layer && !layer.empty()) {
            layer.selectAll('.pattern-ascending_triangle, .pattern-descending_triangle, .pattern-symmetrical_triangle').remove();
        }
        console.log('[ChartPatterns] Cleared triangles');
    }

    /**
     * Clear rectangle patterns
     */
    function clearRectangles() {
        if (layer && !layer.empty()) {
            layer.selectAll('.pattern-rectangle').remove();
        }
        console.log('[ChartPatterns] Cleared rectangles');
    }

    /**
     * Clear specific pattern type
     * @param {string} patternType - Pattern type to clear (e.g., 'double_top', 'bull_flag')
     */
    function clearPatternType(patternType) {
        if (layer && !layer.empty()) {
            // Remove from DOM
            layer.selectAll(`.pattern-${patternType}`).remove();
            // Also remove from cached data
            cachedData.patterns = cachedData.patterns.filter(p => p.type !== patternType);
            // Update active filter if needed
            if (activePatternFilter && activePatternFilter.includes(patternType)) {
                activePatternFilter = activePatternFilter.filter(t => t !== patternType);
                if (activePatternFilter.length === 0) {
                    activePatternFilter = null;
                }
            }
        }
        console.log(`[ChartPatterns] Cleared ${patternType} patterns`);
    }


    /**
     * Get state
     */
    function getState() {
        return {
            patternCount: cachedData.patterns.length,
            isVisible,
            hasScales: !!(xScale && yScale),
        };
    }

    // Public API
    return {
        init,
        updateScales,
        test,
        testContinuation,
        render,
        showPatterns,
        toggle,
        clear,
        clearContinuation,
        clearTriangles,
        clearRectangles,
        clearPatternType,
        getState,
    };
})();

// Expose globally
if (typeof window !== 'undefined') {
    window.ChartPatterns = ChartPatterns;
    console.log('[ChartPatterns] Ready. Use ChartPatterns.test() to run.');
}
