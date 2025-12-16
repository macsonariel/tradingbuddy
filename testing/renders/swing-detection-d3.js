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

        // Draw quality scores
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
                const qualityY = swing.type === 'high' ? y - 70 : y + 50;
                swingsGroup.append('text')
                    .attr('class', 'swing-quality')
                    .attr('x', x + 10)
                    .attr('y', qualityY)
                    .attr('fill', overallColor)
                    .attr('font-size', 9)
                    .attr('font-weight', 'bold')
                    .style('pointer-events', 'none')
                    .text(textLines.join(' | '));
            }
        }
    });

    return { lines, labels, count: swings.length };
}

// Export
if (typeof window !== 'undefined') {
    window.renderSwingsD3 = renderSwingsD3;
}

