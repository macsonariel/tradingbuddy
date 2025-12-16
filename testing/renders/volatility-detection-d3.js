/**
 * Volatility Detection Rendering Module (D3.js Version)
 */
function renderVolatilityD3(volatilityResults, chartData, overlay, xScale, yScale, options = {}) {
    const { clearExisting = true } = options;
    
    if (!volatilityResults || volatilityResults.length === 0) return { count: 0 };
    
    if (clearExisting) {
        overlay.selectAll('.volatility-group').remove();
        overlay.selectAll('.volatility-rect').remove();
        overlay.selectAll('.volatility-label').remove();
    }
    
    const volatilityGroup = overlay.append('g').attr('class', 'volatility-group');
    
    volatilityResults.forEach((vol) => {
        if (vol.index < 0 || vol.index >= chartData.x.length) return;
        
        const timestamp = new Date(chartData.x[vol.index]);
        const x = xScale(timestamp);
        const regime = vol.regime || 'normal';
        
        let color = 'rgba(156, 163, 175, 0.2)';
        if (regime === 'compression') color = 'rgba(245, 158, 11, 0.3)';
        else if (regime === 'expansion') color = 'rgba(239, 68, 68, 0.3)';
        
        // Draw small rectangle indicator
        volatilityGroup.append('rect')
            .attr('class', 'volatility-rect')
            .attr('x', x - 2)
            .attr('y', yScale.range()[0] - 20)
            .attr('width', 4)
            .attr('height', 15)
            .attr('fill', color)
            .style('pointer-events', 'none');
    });
    
    return { count: volatilityResults.length };
}

if (typeof window !== 'undefined') {
    window.renderVolatilityD3 = renderVolatilityD3;
}

