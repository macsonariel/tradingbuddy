/**
 * Volume Detection Rendering Module (D3.js Version)
 * Similar to Pine Script volume indicator with up/down colors based on candle direction
 */
function renderVolumeD3(volumeData, chartData, overlay, xScale, yScale, options = {}) {
    const { clearExisting = true, showLabels = false } = options;
    
    if (!chartData || !chartData.x || chartData.x.length === 0) return { count: 0 };
    if (!xScale || !yScale) return { count: 0 };
    
    if (clearExisting) {
        overlay.selectAll('.volume-bar').remove();
        overlay.selectAll('.volume-group').remove();
    }
    
    // Get chart dimensions
    const chartHeight = Math.abs(yScale.range()[0] - yScale.range()[1]);
    const chartBottom = Math.max(yScale.range()[0], yScale.range()[1]); // Bottom of chart area
    
    // Calculate max volume for scaling (similar to Pine Script visible_ceiling)
    let maxVolume = 0;
    const visibleData = [];
    
    // Get visible range from xScale domain
    const xDomain = xScale.domain();
    
    for (let i = 0; i < chartData.x.length; i++) {
        const timestamp = new Date(chartData.x[i]);
        if (timestamp >= xDomain[0] && timestamp <= xDomain[1]) {
            const vol = chartData.volume[i] || 0;
            if (vol > maxVolume) maxVolume = vol;
            visibleData.push({
                index: i,
                timestamp,
                volume: vol,
                open: chartData.open[i],
                close: chartData.close[i]
            });
        }
    }
    
    if (maxVolume === 0 || visibleData.length === 0) return { count: 0 };
    
    // Create volume scale (inverted: higher volume = lower y position)
    // Volume bars at bottom, using 30% of chart height
    const volumeHeight = chartHeight * 0.3;
    const volumeScale = d3.scaleLinear()
        .domain([0, maxVolume])
        .range([chartBottom, chartBottom - volumeHeight]);
    
    // Colors similar to Pine Script
    const upColor = 'rgba(16, 185, 129, 0.6)'; // Teal/green for up volume
    const downColor = 'rgba(239, 68, 68, 0.6)'; // Red for down volume
    
    const volumeGroup = overlay.append('g').attr('class', 'volume-group');
    
    // Calculate body width for alignment with candles (match candlestick width)
    let bodyWidth = 0;
    if (visibleData.length > 1) {
        const sampleSize = Math.min(10, Math.floor(visibleData.length / 2));
        let totalSpacing = 0;
        let spacingCount = 0;
        
        for (let i = 0; i < sampleSize && i < visibleData.length - 1; i++) {
            const x1 = xScale(visibleData[i].timestamp);
            const x2 = xScale(visibleData[i + 1].timestamp);
            totalSpacing += Math.abs(x2 - x1);
            spacingCount++;
        }
        
        const avgSpacing = spacingCount > 0 ? totalSpacing / spacingCount : chartHeight / visibleData.length;
        bodyWidth = Math.max(1, Math.min(50, avgSpacing * 0.6));
    } else {
        const chartWidth = Math.abs(xScale.range()[1] - xScale.range()[0]);
        bodyWidth = Math.max(2, Math.min(50, (chartWidth / Math.max(visibleData.length, 10)) * 0.6));
    }
    
    // Draw volume bars for each visible candle
    visibleData.forEach((d) => {
        const x = xScale(d.timestamp);
        const volume = d.volume || 0;
        const barTop = volumeScale(volume);
        const barHeight = chartBottom - barTop;
        
        if (barHeight <= 0) return; // Skip zero-height bars
        
        // Determine color based on candle direction (close >= open = up, else down)
        const isUp = d.close >= d.open;
        const barColor = isUp ? upColor : downColor;
        
        // Draw volume bar (column style like Pine Script plot.style_columns)
        volumeGroup.append('rect')
            .attr('class', 'volume-bar')
            .attr('x', x - bodyWidth / 2) // Center align with candle
            .attr('y', barTop) // Top of bar
            .attr('width', bodyWidth)
            .attr('height', barHeight)
            .attr('fill', barColor)
            .attr('stroke', 'none')
            .style('shape-rendering', 'crispEdges')
            .style('pointer-events', 'none');
    });
    
    return { count: visibleData.length };
}

if (typeof window !== 'undefined') {
    window.renderVolumeD3 = renderVolumeD3;
}

