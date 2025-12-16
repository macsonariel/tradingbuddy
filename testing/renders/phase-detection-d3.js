/**
 * Phase Detection Rendering Module (D3.js Version)
 */
const PHASE_COLORS_D3 = {
    'Uptrend': 'rgba(16, 185, 129, 0.30)',
    'Downtrend': 'rgba(239, 68, 68, 0.30)',
    'Pre-Uptrend': 'rgba(34, 197, 94, 0.25)',
    'Pre-Downtrend': 'rgba(248, 113, 113, 0.25)',
    'Range': 'rgba(147, 197, 253, 0.30)',
    'Indecision': 'rgba(156, 163, 175, 0.25)',
    'Accumulation': 'rgba(59, 130, 246, 0.30)',
    'Mark-Up': 'rgba(16, 185, 129, 0.30)',
    'Distribution': 'rgba(245, 158, 11, 0.30)',
    'Mark-Down': 'rgba(239, 68, 68, 0.30)'
};

function renderPhasesD3(phases, chartData, overlay, xScale, yScale, options = {}) {
    const { clearExisting = true, showLabels = true } = options;
    
    if (!phases || phases.length === 0) return { count: 0 };
    
    if (clearExisting) {
        overlay.selectAll('.phases-group').remove();
        overlay.selectAll('.phase-rect').remove();
        overlay.selectAll('.phase-label').remove();
    }
    
    const phasesGroup = overlay.append('g').attr('class', 'phases-group');
    
    phases.forEach((phase, index) => {
        if (phase.startIndex < 0 || phase.endIndex >= chartData.x.length) return;
        
        const startTime = new Date(chartData.x[phase.startIndex]);
        const endTime = new Date(chartData.x[phase.endIndex]);
        const x0 = xScale(startTime);
        const x1 = xScale(endTime);
        
        // Get price range for phase
        const phasePrices = [];
        for (let i = phase.startIndex; i <= phase.endIndex && i < chartData.high.length; i++) {
            phasePrices.push(chartData.high[i], chartData.low[i]);
        }
        const minPrice = Math.min(...phasePrices);
        const maxPrice = Math.max(...phasePrices);
        const padding = (maxPrice - minPrice) * 0.05;
        
        const y0 = yScale(maxPrice + padding);
        const y1 = yScale(minPrice - padding);
        const height = y1 - y0;
        
        const color = PHASE_COLORS_D3[phase.type] || PHASE_COLORS_D3['Indecision'];
        
        phasesGroup.append('rect')
            .attr('class', 'phase-rect')
            .attr('x', x0)
            .attr('y', y0)
            .attr('width', x1 - x0)
            .attr('height', height)
            .attr('fill', color)
            .attr('stroke', color.replace('0.30', '0.75').replace('0.25', '0.70'))
            .attr('stroke-width', 2)
            .style('pointer-events', 'none');
        
        if (showLabels) {
            phasesGroup.append('text')
                .attr('class', 'phase-label')
                .attr('x', (x0 + x1) / 2)
                .attr('y', y0 + 15)
                .attr('text-anchor', 'middle')
                .attr('fill', '#1a1a1a')
                .attr('font-size', 10)
                .attr('font-weight', 'bold')
                .style('pointer-events', 'none')
                .text(phase.type || 'Phase');
        }
    });
    
    return { count: phases.length };
}

if (typeof window !== 'undefined') {
    window.renderPhasesD3 = renderPhasesD3;
}

