/**
 * Volume Detection Rendering Module (D3.js Version)
 */
function renderVolumeD3(volumeData, chartData, overlay, xScale, yScale, options = {}) {
    const { clearExisting = true, showLabels = true } = options;
    
    if (!volumeData || volumeData.length === 0) return { count: 0 };
    
    if (clearExisting) {
        overlay.selectAll('.volume-group').remove();
        overlay.selectAll('.volume-label').remove();
    }
    
    const volumeGroup = overlay.append('g').attr('class', 'volume-group');
    
    volumeData.forEach((vol) => {
        if (vol.index < 0 || vol.index >= chartData.x.length) return;
        
        const timestamp = new Date(chartData.x[vol.index]);
        const x = xScale(timestamp);
        const high = chartData.high[vol.index];
        const y = yScale(high) - 10;
        
        const volumeValue = vol.volume || chartData.volume[vol.index] || 0;
        const volumeRatio = vol.volumeRatio || 1.0;
        const direction = vol.direction || 'neutral';
        
        let bgColor = 'rgba(156, 163, 175, 0.8)';
        let borderColor = 'rgba(156, 163, 175, 1.0)';
        
        if (direction === 'increasing') {
            bgColor = 'rgba(16, 185, 129, 0.8)';
            borderColor = 'rgba(16, 185, 129, 1.0)';
        } else if (direction === 'decreasing') {
            bgColor = 'rgba(239, 68, 68, 0.8)';
            borderColor = 'rgba(239, 68, 68, 1.0)';
        }
        
        if (showLabels) {
            const volumeFormatted = volumeValue >= 1000000 
                ? (volumeValue / 1000000).toFixed(2) + 'M'
                : volumeValue >= 1000
                ? (volumeValue / 1000).toFixed(2) + 'K'
                : volumeValue.toFixed(0);
            
            volumeGroup.append('text')
                .attr('class', 'volume-label')
                .attr('x', x)
                .attr('y', y)
                .attr('text-anchor', 'middle')
                .attr('fill', '#ffffff')
                .attr('font-size', 9)
                .attr('font-weight', 'bold')
                .style('pointer-events', 'none')
                .text(`${volumeFormatted} ${(volumeRatio * 100).toFixed(0)}%`);
        }
    });
    
    return { count: volumeData.length };
}

if (typeof window !== 'undefined') {
    window.renderVolumeD3 = renderVolumeD3;
}

