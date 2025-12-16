/**
 * EMA Detection Rendering Module (D3.js Version)
 */
function renderEMAsD3(emaData, chartData, overlay, xScale, yScale, options = {}) {
    const { clearExisting = true, showEMA_A = true, showEMA_B = true } = options;
    
    if (!emaData || (!emaData.ema1 && !emaData.ema2)) return { count: 0 };
    
    if (clearExisting) {
        overlay.selectAll('.ema-line').remove();
        overlay.selectAll('.ema-label').remove();
    }
    
    const emaGroup = overlay.append('g').attr('class', 'ema-group');
    
    // Draw EMA A
    if (showEMA_A && emaData.ema1) {
        const ema1Data = [];
        for (let i = 0; i < chartData.x.length; i++) {
            if (emaData.ema1[i] != null && !isNaN(emaData.ema1[i])) {
                ema1Data.push({
                    timestamp: new Date(chartData.x[i]),
                    value: emaData.ema1[i]
                });
            }
        }
        
        if (ema1Data.length > 0) {
            const ema1Line = d3.line()
                .x(d => xScale(d.timestamp))
                .y(d => yScale(d.value))
                .defined(d => d.value != null && !isNaN(d.value));
            
            emaGroup.append('path')
                .attr('class', 'ema-line ema-a')
                .attr('d', ema1Line(ema1Data))
                .attr('fill', 'none')
                .attr('stroke', '#3b82f6')
                .attr('stroke-width', 2)
                .style('pointer-events', 'none');
        }
    }
    
    // Draw EMA B
    if (showEMA_B && emaData.ema2) {
        const ema2Data = [];
        for (let i = 0; i < chartData.x.length; i++) {
            if (emaData.ema2[i] != null && !isNaN(emaData.ema2[i])) {
                ema2Data.push({
                    timestamp: new Date(chartData.x[i]),
                    value: emaData.ema2[i]
                });
            }
        }
        
        if (ema2Data.length > 0) {
            const ema2Line = d3.line()
                .x(d => xScale(d.timestamp))
                .y(d => yScale(d.value))
                .defined(d => d.value != null && !isNaN(d.value));
            
            emaGroup.append('path')
                .attr('class', 'ema-line ema-b')
                .attr('d', ema2Line(ema2Data))
                .attr('fill', 'none')
                .attr('stroke', '#f59e0b')
                .attr('stroke-width', 2)
                .style('pointer-events', 'none');
        }
    }
    
    return { count: (showEMA_A && emaData.ema1 ? 1 : 0) + (showEMA_B && emaData.ema2 ? 1 : 0) };
}

if (typeof window !== 'undefined') {
    window.renderEMAsD3 = renderEMAsD3;
}

