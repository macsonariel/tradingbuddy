/**
 * SMC Concept Render (D3) - Exact TradingView Match
 *
 * Matches the visual styling of "SMC Structures and FVG" by LudoGH68
 * 
 * Key features:
 * - FVG boxes with proper colors and mitigation states
 * - BOS/CHoCH lines with appropriate colors based on direction
 * - Labels positioned at midpoint of structure lines
 * - Proper color scheme matching Pine script defaults
 */

function renderSMCConceptD3(smcData, chartData, overlay, xScale, yScale, options = {}) {
    const {
        showFVG = true,
        showStructure = true,
        showLabels = true,
        clearExisting = true,
        // Color options matching Pine defaults
        bullishBosColor = '#c0c0c0',      // silver
        bearishBosColor = '#c0c0c0',      // silver
        bullishChochColor = '#ffeb3b',    // yellow
        bearishChochColor = '#ffeb3b',    // yellow
        bullishFvgColor = 'rgba(34, 197, 94, 0.5)',   // green with 50% opacity
        bearishFvgColor = 'rgba(239, 68, 68, 0.5)',   // red with 50% opacity
        mitigatedFvgColor = 'rgba(156, 163, 175, 0.5)', // gray with 50% opacity
    } = options;

    if (!smcData || !chartData || !chartData.x || !Array.isArray(chartData.x)) {
        return { fvgCount: 0, swingCount: 0 };
    }

    if (clearExisting) {
        overlay.selectAll('.smc').remove();
        overlay.selectAll('.smc-concept-group').remove();
    }

    const root = overlay.append('g')
        .attr('class', 'smc smc-concept-group');

    const fvgZones = Array.isArray(smcData.fvgZones) ? smcData.fvgZones : [];
    const structures = Array.isArray(smcData.swings)
        ? smcData.swings
        : (Array.isArray(smcData.structures) ? smcData.structures : []);

    let fvgCount = 0;
    const swingCount = structures.length;

    // =====================================================
    // FVG BOXES - Exact Pine Style
    // =====================================================
    if (showFVG && fvgZones.length > 0) {
        const zonesGroup = root.append('g').attr('class', 'smc-fvg-group');

        fvgZones.forEach(zone => {
            const leftIndex = zone.left_index ?? zone.leftIndex;
            const rightIndex = zone.right_index ?? zone.rightIndex ?? leftIndex;
            if (leftIndex == null || rightIndex == null) return;
            if (leftIndex < 0 || rightIndex < 0) return;
            if (leftIndex >= chartData.x.length || rightIndex >= chartData.x.length) return;

            const leftTime = new Date(chartData.x[leftIndex]);
            const rightTime = new Date(chartData.x[rightIndex]);
            const x1 = xScale(leftTime);
            const x2 = xScale(rightTime);
            if (!Number.isFinite(x1) || !Number.isFinite(x2)) return;

            const topPrice = zone.top ?? zone.top_price;
            const bottomPrice = zone.bottom ?? zone.bottom_price;
            if (topPrice == null || bottomPrice == null) return;

            const yTop = yScale(topPrice);
            const yBottom = yScale(bottomPrice);
            if (!Number.isFinite(yTop) || !Number.isFinite(yBottom)) return;

            const x = Math.min(x1, x2);
            const width = Math.abs(x2 - x1);
            const y = Math.min(yTop, yBottom);
            const height = Math.abs(yTop - yBottom);
            if (width <= 0 || height <= 0) return;

            const type = zone.type || zone.direction || 'bullish';
            const isBullish = type === 'bullish';

            // Color selection based on type and mitigation
            let fillColor, borderColor;
            if (zone.is_mitigated || zone.fully_mitigated) {
                fillColor = mitigatedFvgColor;
                borderColor = 'rgba(156, 163, 175, 0)'; // transparent border when mitigated
            } else {
                fillColor = isBullish ? bullishFvgColor : bearishFvgColor;
                borderColor = isBullish ? 'rgba(34, 197, 94, 0)' : 'rgba(239, 68, 68, 0)'; // transparent
            }

            // Draw FVG box
            zonesGroup.append('rect')
                .attr('class', `smc-fvg ${isBullish ? 'bullish' : 'bearish'} ${zone.is_mitigated ? 'mitigated' : ''}`)
                .attr('x', x)
                .attr('y', y)
                .attr('width', width)
                .attr('height', height)
                .attr('fill', fillColor)
                .attr('stroke', borderColor)
                .attr('stroke-width', 1)
                .attr('opacity', 1.0)
                .style('pointer-events', 'none');

            // FVG label at center
            if (showLabels) {
                const labelX = x + width / 2;
                const labelY = y + height / 2;
                const labelColor = zone.is_mitigated ? '#9ca3af' : (isBullish ? '#22c55e' : '#ef4444');

                zonesGroup.append('text')
                    .attr('class', 'smc-fvg-label')
                    .attr('x', labelX)
                    .attr('y', labelY + 4)
                    .attr('text-anchor', 'middle')
                    .attr('font-size', 10)
                    .attr('font-weight', '600')
                    .attr('fill', labelColor)
                    .attr('opacity', 0.9)
                    .style('pointer-events', 'none')
                    .text('FVG');
            }

            fvgCount++;
        });
    }

    // =====================================================
    // STRUCTURE LINES - Exact Pine Style (BOS / CHoCH)
    // =====================================================
    if (showStructure && structures.length > 0) {
        const structGroup = root.append('g').attr('class', 'smc-structure-group');

        structures.forEach(s => {
            const startIndex = s.start_index ?? s.startIndex;
            const endIndex = s.end_index ?? s.endIndex ?? startIndex;
            const level = s.level ?? s.priceLevel ?? null;
            if (startIndex == null || endIndex == null || level == null) return;
            if (startIndex < 0 || endIndex < 0) return;
            if (startIndex >= chartData.x.length || endIndex >= chartData.x.length) return;

            const startTime = new Date(chartData.x[startIndex]);
            const endTime = new Date(chartData.x[endIndex]);
            const x1 = xScale(startTime);
            const x2 = xScale(endTime);
            if (!Number.isFinite(x1) || !Number.isFinite(x2) || x2 <= x1) return;

            const y = yScale(level);
            if (!Number.isFinite(y)) return;

            const kind = (s.kind || s.type || '').toUpperCase();
            const dir = s.direction || 'bullish';
            const isBullish = dir === 'bullish';

            // Color selection matching Pine defaults
            let lineColor, labelBgColor, labelText;
            
            if (kind === 'CHoCH') {
                // CHoCH uses yellow for both directions in Pine
                lineColor = isBullish ? bullishChochColor : bearishChochColor;
                labelBgColor = 'rgba(255, 235, 59, 0.2)'; // light yellow background
                labelText = 'CHoCH';
            } else {
                // BOS uses silver for both directions in Pine
                lineColor = isBullish ? bullishBosColor : bearishBosColor;
                labelBgColor = 'rgba(192, 192, 192, 0.2)'; // light silver background
                labelText = 'BOS';
            }

            // Draw structure line (solid by default, matching Pine)
            structGroup.append('line')
                .attr('class', `smc-structure-line ${labelText.toLowerCase()}-line ${isBullish ? 'bullish' : 'bearish'}`)
                .attr('x1', x1)
                .attr('y1', y)
                .attr('x2', x2)
                .attr('y2', y)
                .attr('stroke', lineColor)
                .attr('stroke-width', 1)
                .attr('opacity', 0.85)
                .style('pointer-events', 'none');

            // Label positioned at midpoint (Pine: (bar_index + structureHighStartIndex) / 2)
            if (showLabels) {
                const labelX = (x1 + x2) / 2;
                const labelPadding = 4;
                const labelWidth = labelText.length * 6.5 + labelPadding * 2;
                const labelHeight = 14;

                // Background
                structGroup.append('rect')
                    .attr('class', 'smc-structure-label-bg')
                    .attr('x', labelX - labelWidth / 2)
                    .attr('y', y - labelHeight / 2)
                    .attr('width', labelWidth)
                    .attr('height', labelHeight)
                    .attr('rx', 2)
                    .attr('ry', 2)
                    .attr('fill', labelBgColor)
                    .attr('stroke', 'none')
                    .attr('opacity', 0.9)
                    .style('pointer-events', 'none');

                // Label text
                structGroup.append('text')
                    .attr('class', 'smc-structure-label')
                    .attr('x', labelX)
                    .attr('y', y + 3)
                    .attr('text-anchor', 'middle')
                    .attr('font-size', 9)
                    .attr('font-weight', 'normal')
                    .attr('fill', lineColor)
                    .attr('opacity', 1)
                    .style('pointer-events', 'none')
                    .text(labelText);
            }
        });
    }

    return { fvgCount, swingCount };
}


/**
 * Helper function to convert Pine color values to CSS
 * Pine uses color.new(base_color, transparency) where transparency is 0-100
 */
function pineColorToCSS(baseColor, transparency) {
    // Map common Pine colors
    const colorMap = {
        'color.green': '#22c55e',
        'color.red': '#ef4444',
        'color.silver': '#c0c0c0',
        'color.yellow': '#ffeb3b',
        'color.gray': '#9ca3af',
    };
    
    const rgb = colorMap[baseColor] || baseColor;
    const alpha = 1 - (transparency / 100);
    
    // Convert hex to rgba
    if (rgb.startsWith('#')) {
        const r = parseInt(rgb.slice(1, 3), 16);
        const g = parseInt(rgb.slice(3, 5), 16);
        const b = parseInt(rgb.slice(5, 7), 16);
        return `rgba(${r}, ${g}, ${b}, ${alpha})`;
    }
    
    return rgb;
}


// Backwards-compatible alias
function renderSMCD3(smcData, chartData, overlay, xScale, yScale, options) {
    return renderSMCConceptD3(smcData, chartData, overlay, xScale, yScale, options || {});
}


// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        renderSMCConceptD3,
        renderSMCD3,
        pineColorToCSS,
    };
}





