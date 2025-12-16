/**
 * Swing Detection Rendering Module (D3.js Version)
 * Renders swing detection results on D3.js charts
 */

/**
 * Render swings on D3.js chart
 */
function renderSwingsD3(swings, overlay, xScale, yScale, options = {}) {
    const {
        showLabels = true,
        showBOS = true,
        showCHOCH = true,
        showLines = true,
        showPriceRanges = false,
        showQualityScores = true,
        clearExisting = true
    } = options;

    if (!swings || swings.length === 0) {
        return { lines: [], labels: [], count: 0 };
    }

    // Clear existing
    if (clearExisting) {
        overlay.selectAll('.swing-line').remove();
        overlay.selectAll('.swing-label').remove();
        overlay.selectAll('.swing-bos').remove();
        overlay.selectAll('.swing-choch').remove();
        overlay.selectAll('.swing-quality').remove();
        overlay.selectAll('.swing-quality-box').remove();
        overlay.selectAll('.swing-price-range').remove();
    }

    const swingsGroup = overlay.append('g').attr('class', 'swings-group');
    const lines = [];
    const labels = [];

    // Draw lines connecting swings
    if (showLines) {
        for (let i = 1; i < swings.length; i++) {
            const prevSwing = swings[i - 1];
            const currSwing = swings[i];
            
            if (!prevSwing || !currSwing || !prevSwing.timestamp || !currSwing.timestamp) {
                continue;
            }
            
            let lineColor = '#9ca3af';
            if (currSwing.structure === 'HH' || currSwing.structure === 'hh') lineColor = '#10b981';
            else if (currSwing.structure === 'HL' || currSwing.structure === 'hl') lineColor = '#3b82f6';
            else if (currSwing.structure === 'LH' || currSwing.structure === 'lh') lineColor = '#f59e0b';
            else if (currSwing.structure === 'LL' || currSwing.structure === 'll') lineColor = '#ef4444';
            
            const x0 = xScale(new Date(prevSwing.timestamp));
            const y0 = yScale(prevSwing.price);
            const x1 = xScale(new Date(currSwing.timestamp));
            const y1 = yScale(currSwing.price);
            
            swingsGroup.append('line')
                .attr('class', 'swing-line')
                .attr('x1', x0)
                .attr('y1', y0)
                .attr('x2', x1)
                .attr('y2', y1)
                .attr('stroke', lineColor)
                .attr('stroke-width', currSwing.isHigherTF ? 3 : 2)
                .style('pointer-events', 'none');
            
            lines.push({ x0, y0, x1, y1 });
        }
    }

    // Draw swing labels and quality scores
    swings.forEach((swing, index) => {
        if (!swing.timestamp || swing.price == null) return;

        const x = xScale(new Date(swing.timestamp));
        const y = yScale(swing.price);
        const label = swing.label || (swing.isHigherTF ? swing.structure : swing.structure?.toLowerCase()) || (swing.type === 'high' ? 'H' : 'L');
        
        let color = '#666';
        if (swing.structure === 'HH' || swing.structure === 'hh') color = '#10b981';
        else if (swing.structure === 'HL' || swing.structure === 'hl') color = '#3b82f6';
        else if (swing.structure === 'LH' || swing.structure === 'lh') color = '#f59e0b';
        else if (swing.structure === 'LL' || swing.structure === 'll') color = '#ef4444';
        else color = '#6b7280';

        // Draw swing label
        if (showLabels) {
            const offsetY = swing.type === 'high' ? -30 : 30;
            swingsGroup.append('text')
                .attr('class', 'swing-label')
                .attr('x', x)
                .attr('y', y + offsetY)
                .attr('text-anchor', 'middle')
                .attr('fill', color)
                .attr('font-size', swing.isHigherTF ? 14 : 12)
                .attr('font-weight', 'bold')
                .style('pointer-events', 'none')
                .text(label);
        }

        // Draw BOS/CHOCH labels
        if (showBOS && swing.bos) {
            swingsGroup.append('text')
                .attr('class', 'swing-bos')
                .attr('x', x)
                .attr('y', y - 50)
                .attr('text-anchor', 'middle')
                .attr('fill', '#10b981')
                .attr('font-size', 11)
                .attr('font-weight', 'bold')
                .style('pointer-events', 'none')
                .text('BOS');
        }

        if (showCHOCH && swing.choch) {
            swingsGroup.append('text')
                .attr('class', 'swing-choch')
                .attr('x', x)
                .attr('y', y - 50)
                .attr('text-anchor', 'middle')
                .attr('fill', '#ef4444')
                .attr('font-size', 11)
                .attr('font-weight', 'bold')
                .style('pointer-events', 'none')
                .text('CHOCH');
        }

        // Draw quality scores in a bordered box (vertical format)
        if (showQualityScores) {
            const textLines = [];
            let overallColor = '#6b7280';
            
            if (swing.volumeReaction != null) {
                const vol = Math.round(parseFloat(swing.volumeReaction) * 100);
                textLines.push(`Volume: ${vol}%`);
                if (swing.volumeReaction >= 0.7) overallColor = '#10b981';
                else if (swing.volumeReaction >= 0.6) overallColor = '#3b82f6';
                else if (swing.volumeReaction >= 0.5) overallColor = '#f59e0b';
                else overallColor = '#ef4444';
            }
            
            if (swing.momentumReaction != null) {
                const mom = Math.round(parseFloat(swing.momentumReaction) * 100);
                textLines.push(`Momentum: ${mom}%`);
            }
            
            if (swing.keyLevelProximity != null) {
                const kl = Math.round(parseFloat(swing.keyLevelProximity) * 100);
                textLines.push(`Key Level: ${kl}%`);
            }
            
            if (swing.clarity != null) {
                const cl = Math.round(parseFloat(swing.clarity) * 100);
                textLines.push(`Clarity: ${cl}%`);
            }
            
            if (swing.structure != null && typeof swing.structure === 'number') {
                const st = Math.round(parseFloat(swing.structure) * 100);
                textLines.push(`Structure: ${st}%`);
            }
            
            if (swing.expandingMomentum != null) {
                const em = Math.round(parseFloat(swing.expandingMomentum) * 100);
                textLines.push(`Exp Momentum: ${em}%`);
            }
            
            if (swing.expandingVolume != null) {
                const ev = Math.round(parseFloat(swing.expandingVolume) * 100);
                textLines.push(`Exp Volume: ${ev}%`);
            }

            if (textLines.length > 0) {
                // Determine background color based on overall strength
                let bgColorRgba = 'rgba(107, 114, 128, 0.85)'; // Default gray
                if (overallColor === '#10b981') {
                    bgColorRgba = 'rgba(16, 185, 129, 0.85)'; // Green
                } else if (overallColor === '#3b82f6') {
                    bgColorRgba = 'rgba(59, 130, 246, 0.85)'; // Blue
                } else if (overallColor === '#f59e0b') {
                    bgColorRgba = 'rgba(245, 158, 11, 0.85)'; // Orange
                } else if (overallColor === '#ef4444') {
                    bgColorRgba = 'rgba(239, 68, 68, 0.85)'; // Red
                }
                
                // Position quality box on opposite side from main label
                const qualityBoxY = swing.type === 'high' ? y - 80 : y + 60;
                const fontSize = 9;
                const lineHeight = 14;
                const padding = 6;
                const boxWidth = 100; // Fixed width for the box
                const boxHeight = (textLines.length * lineHeight) + (padding * 2);
                
                // Create quality box group
                const qualityBox = swingsGroup.append('g')
                    .attr('class', 'swing-quality-box')
                    .attr('transform', `translate(${x + 10}, ${qualityBoxY})`);
                
                // Draw background rectangle with border
                qualityBox.append('rect')
                    .attr('x', 0)
                    .attr('y', 0)
                    .attr('width', boxWidth)
                    .attr('height', boxHeight)
                    .attr('fill', bgColorRgba)
                    .attr('stroke', overallColor)
                    .attr('stroke-width', 1.5)
                    .attr('rx', 3) // Rounded corners
                    .style('pointer-events', 'none');
                
                // Draw text lines vertically
                textLines.forEach((line, lineIndex) => {
                    qualityBox.append('text')
                        .attr('class', 'swing-quality')
                        .attr('x', padding)
                        .attr('y', padding + (lineIndex + 1) * lineHeight)
                        .attr('fill', '#ffffff')
                        .attr('font-size', fontSize)
                        .attr('font-weight', 'bold')
                        .attr('font-family', 'Arial, sans-serif')
                        .style('pointer-events', 'none')
                        .text(line);
                });
            }
        }
    });

    return { lines, labels, count: swings.length };
}

// Export
if (typeof window !== 'undefined') {
    window.renderSwingsD3 = renderSwingsD3;
}

