/**
 * Consolidation Detection Rendering Module (D3.js Version)
 */
function renderConsolidationD3(zonesData, chartData, overlay, xScale, yScale, options = {}) {
    const { clearExisting = true } = options;
    
    if (!zonesData || !zonesData.zones || zonesData.zones.length === 0) return { count: 0 };
    
    if (clearExisting) {
        overlay.selectAll('.consolidation-group').remove();
        overlay.selectAll('.consolidation-rect').remove();
    }
    
    const consolidationGroup = overlay.append('g').attr('class', 'consolidation-group');
    
    zonesData.zones.forEach((zone) => {
        if (zone.startIndex < 0 || zone.endIndex >= chartData.x.length) return;
        
        const startTime = new Date(chartData.x[zone.startIndex]);
        const endTime = new Date(chartData.x[zone.endIndex]);
        const x0 = xScale(startTime);
        const x1 = xScale(endTime);
        
        const y0 = yScale(zone.high);
        const y1 = yScale(zone.low);
        const height = y1 - y0;
        
        consolidationGroup.append('rect')
            .attr('class', 'consolidation-rect')
            .attr('x', x0)
            .attr('y', y0)
            .attr('width', x1 - x0)
            .attr('height', height)
            .attr('fill', 'rgba(147, 197, 253, 0.2)')
            .attr('stroke', 'rgba(59, 130, 246, 0.5)')
            .attr('stroke-width', 1)
            .attr('stroke-dasharray', '3,3')
            .style('pointer-events', 'none');
    });
    
    return { count: zonesData.zones.length };
}

if (typeof window !== 'undefined') {
    window.renderConsolidationD3 = renderConsolidationD3;
}



