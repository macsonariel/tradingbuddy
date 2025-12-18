/**
 * Momentum Rendering Module (D3.js Version)
 * Draws a histogram-style momentum panel similar to the volume renderer.
 *
 * Expects momentum objects with at least:
 * - index: candle index
 * - direction: 'bullish' | 'bearish' | 'neutral'
 * - normalizedMomentum / percentMomentum / score (used for bar height)
 */
function renderMomentumD3(momentumData, chartData, overlay, xScale, yScale, options = {}) {
    const { clearExisting = true, useNormalized = true } = options;

    // Basic guards
    if (!momentumData || momentumData.length === 0) return { count: 0 };
    if (!chartData || !chartData.x || chartData.x.length === 0) return { count: 0 };
    if (!xScale || !yScale) return { count: 0 };

    // Clear existing momentum bars/groups if requested
    if (clearExisting) {
        overlay.selectAll('.momentum-bar').remove();
        overlay.selectAll('.momentum-group').remove();
    }

    // Chart dimensions
    const chartHeight = Math.abs(yScale.range()[0] - yScale.range()[1]);
    const chartBottom = Math.max(yScale.range()[0], yScale.range()[1]);

    // ------------------------------------------------------------
    // 1) Compute GLOBAL max abs momentum across all data
    //    so shapes don't morph when panning left/right.
    // ------------------------------------------------------------
    let globalMaxAbsValue = 0;
    const valueCache = new Array(momentumData.length);

    for (let i = 0; i < momentumData.length; i++) {
        const m = momentumData[i];
        const idx = typeof m.index === 'number' ? m.index : null;
        if (idx === null || idx < 0 || idx >= chartData.x.length) {
            valueCache[i] = null;
            continue;
        }

        let value;
        if (useNormalized && typeof m.normalizedMomentum === 'number') {
            value = m.normalizedMomentum;
        } else if (typeof m.percentMomentum === 'number') {
            value = m.percentMomentum;
        } else if (typeof m.score === 'number') {
            // Map score 0-1 to -1..+1
            value = (m.score - 0.5) * 2;
        } else {
            value = null;
        }

        valueCache[i] = value;

        if (typeof value === 'number' && !isNaN(value)) {
            const absVal = Math.abs(value);
            if (absVal > globalMaxAbsValue) {
                globalMaxAbsValue = absVal;
            }
        }
    }

    if (globalMaxAbsValue === 0) return { count: 0 };

    // ------------------------------------------------------------
    // 2) Filter to visible data using the SAME global scale
    // ------------------------------------------------------------
    const xDomain = xScale.domain();
    const visibleData = [];

    for (let i = 0; i < momentumData.length; i++) {
        const m = momentumData[i];
        const idx = typeof m.index === 'number' ? m.index : null;
        if (idx === null || idx < 0 || idx >= chartData.x.length) continue;

        const timestamp = new Date(chartData.x[idx]);
        if (timestamp < xDomain[0] || timestamp > xDomain[1]) continue;

        const value = valueCache[i];
        if (typeof value !== 'number' || isNaN(value)) continue;

        visibleData.push({
            index: idx,
            timestamp,
            value,
            direction: m.direction || 'neutral'
        });
    }

    if (visibleData.length === 0) return { count: 0 };

    // Use a bottom panel similar to volume (30% of chart height),
    // but with GLOBAL scaling so bar heights stay consistent.
    const panelHeight = chartHeight * 0.3;
    const momentumScale = d3.scaleLinear()
        .domain([0, globalMaxAbsValue])
        .range([chartBottom, chartBottom - panelHeight]);

    // Colors similar to volume, but keyed off momentum direction
    const upColor = 'rgba(16, 185, 129, 0.6)';
    const downColor = 'rgba(239, 68, 68, 0.6)';
    const neutralColor = 'rgba(156, 163, 175, 0.4)';

    const momentumGroup = overlay.append('g').attr('class', 'momentum-group');

    // ------------------------------------------------------------
    // 3) Compute bar width from underlying candle spacing
    //    (not from sparse momentum points) to avoid width jitter
    //    and overlapping as you pan/zoom.
    // ------------------------------------------------------------
    let barWidth = 0;
    const visibleCandles = [];

    for (let i = 0; i < chartData.x.length; i++) {
        const ts = new Date(chartData.x[i]);
        if (ts >= xDomain[0] && ts <= xDomain[1]) {
            visibleCandles.push(ts);
        }
    }

    if (visibleCandles.length > 1) {
        // Match volume-render.js logic so widths align with volume/candles
        const sampleSize = Math.min(10, Math.floor(visibleCandles.length / 2));
        let totalSpacing = 0;
        let spacingCount = 0;

        for (let i = 0; i < sampleSize && i < visibleCandles.length - 1; i++) {
            const x1 = xScale(visibleCandles[i]);
            const x2 = xScale(visibleCandles[i + 1]);
            totalSpacing += Math.abs(x2 - x1);
            spacingCount++;
        }

        const avgSpacing = spacingCount > 0
            ? totalSpacing / spacingCount
            : chartHeight / visibleCandles.length;

        barWidth = Math.max(1, Math.min(50, avgSpacing * 0.6));
    } else {
        const chartWidth = Math.abs(xScale.range()[1] - xScale.range()[0]);
        barWidth = Math.max(2, Math.min(50, (chartWidth / Math.max(visibleCandles.length, 10)) * 0.6));
    }

    // Draw histogram bars for each visible momentum value (like volume columns)
    visibleData.forEach((d) => {
        const x = xScale(d.timestamp);
        const magnitude = Math.abs(d.value);
        const barTop = momentumScale(magnitude);
        const barHeight = chartBottom - barTop;

        if (barHeight <= 0) return;

        let barColor = neutralColor;
        if (d.direction === 'bullish') {
            barColor = upColor;
        } else if (d.direction === 'bearish') {
            barColor = downColor;
        }

        momentumGroup.append('rect')
            .attr('class', 'momentum-bar')
            .attr('x', x - barWidth / 2)
            .attr('y', barTop)
            .attr('width', barWidth)
            .attr('height', barHeight)
            .attr('fill', barColor)
            .attr('stroke', 'none')
            .style('shape-rendering', 'crispEdges')
            .style('pointer-events', 'none');
    });

    return { count: visibleData.length };
}

// Backward-compatible exports
if (typeof window !== 'undefined') {
    window.renderMomentumD3 = renderMomentumD3;
}

if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        renderMomentumD3
    };
}
