/**
 * FINAL CORRECTED Enhanced Swing Detection Rendering Module
 * 
 * KEY FIX:
 * - Horizontal lines end at the CANDLE that closes above/below the break level
 * - NOT at the swing point
 * - Finds the exact candle that confirms the break
 */

/**
 * Render swings with enhanced BOS/CHOCH visualization
 */
function renderSwingsD3Enhanced(swings, chartData, overlay, xScale, yScale, options = {}) {
    const {
        showLabels = true,
        showBOS = true,
        showCHOCH = true,
        showLines = true,
        showBreakLines = true,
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
        overlay.selectAll('.swing-break-line').remove();
        overlay.selectAll('.break-line-label').remove();
        overlay.selectAll('.break-line-label-bg').remove();
        overlay.selectAll('.break-tick').remove();
    }

    const swingsGroup = overlay.append('g').attr('class', 'swings-group');
    const lines = [];
    const labels = [];

    // ========================================
    // DRAW BOS/CHOCH BREAK LINES
    // ========================================
    if (showBreakLines) {
        const breakLinesGroup = swingsGroup.append('g').attr('class', 'break-lines-group');
        
        // Debug logging
        const bosOnly = swings.filter(s => s.bos && !s.choch);
        const chochOnly = swings.filter(s => s.choch);
        console.log(`🎯 [MACRO] BOS: ${bosOnly.length}, CHoCH: ${chochOnly.length}, Total: ${swings.length}`);
        
        let renderedCount = 0;
        let skippedCount = 0;
        
        swings.forEach((swing, swingIndex) => {
            // Skip if no break data
            if (swing.brokenSwingIndex == null) {
                return;
            }
            if (swing.breakLevel == null) {
                return;
            }
            
            // PRIORITY CHECK: CHoCH takes priority over BOS
            let isCHOCH = swing.choch && showCHOCH;
            let isBOS = swing.bos && showBOS && !swing.choch;
            
            if (!isCHOCH && !isBOS) return;
            
            // Get the broken swing (start of the horizontal level)
            // brokenSwingIndex is the position in the swings array
            if (swing.brokenSwingIndex < 0 || swing.brokenSwingIndex >= swings.length) {
                console.warn(`⚠️ [MACRO] Invalid brokenSwingIndex ${swing.brokenSwingIndex} for swing at index ${swingIndex}`);
                skippedCount++;
                return;
            }
            const brokenSwing = swings[swing.brokenSwingIndex];
            if (!brokenSwing || !brokenSwing.timestamp) {
                console.warn(`⚠️ [MACRO] No broken swing found at index ${swing.brokenSwingIndex}`);
                skippedCount++;
                return;
            }
            
            // Start: broken swing timestamp
            const startTime = new Date(brokenSwing.timestamp);
            const breakLevel = swing.breakLevel;
            
            // KEY FIX: Find the candle that closed above/below the break level
            // This is the actual break confirmation candle
            let endTime = new Date(swing.timestamp); // fallback to swing time
            
            if (chartData && chartData.x && chartData.close) {
                // Get the broken swing's candle index
                const brokenSwingTime = new Date(brokenSwing.timestamp).getTime();
                let brokenSwingCandleIndex = -1;
                
                // Find the broken swing's candle
                for (let i = 0; i < chartData.x.length; i++) {
                    const candleTime = new Date(chartData.x[i]).getTime();
                    if (candleTime === brokenSwingTime) {
                        brokenSwingCandleIndex = i;
                        break;
                    }
                }
                
                if (brokenSwingCandleIndex !== -1) {
                    // Search forward from the broken swing to find the break candle
                    const isBreakingUp = swing.type === 'high'; // HH or bullish CHoCH
                    
                    for (let i = brokenSwingCandleIndex + 1; i < chartData.x.length; i++) {
                        const candleClose = chartData.close[i];
                        
                        // Check if this candle closes above/below the break level
                        if (isBreakingUp) {
                            // Breaking upward: close above break level
                            if (candleClose > breakLevel) {
                                endTime = new Date(chartData.x[i]);
                                break;
                            }
                        } else {
                            // Breaking downward: close below break level
                            if (candleClose < breakLevel) {
                                endTime = new Date(chartData.x[i]);
                                break;
                            }
                        }
                    }
                }
            }
            
            // Calculate positions
            const x1 = xScale(startTime);
            const x2 = xScale(endTime);
            const y = yScale(breakLevel);
            
            // Determine line style
            let lineColor, lineWidth, dashArray, label, bgColor;
            
            if (isCHOCH) {
                const isBullishBreak = swing.type === 'high';
                lineColor = isBullishBreak ? '#f59e0b' : '#3b82f6';
                bgColor = isBullishBreak ? '#fef3c7' : '#dbeafe';
                lineWidth = 2.5;
                dashArray = '5,3';
                label = 'CHoCH';
            } else if (isBOS) {
                const isBullishBreak = swing.type === 'high';
                lineColor = isBullishBreak ? '#22c55e' : '#ef4444';
                bgColor = isBullishBreak ? '#dcfce7' : '#fee2e2';
                lineWidth = 2.5;
                dashArray = '5,3';
                label = 'BOS';
            } else {
                return;
            }
            
            // Draw horizontal line
            breakLinesGroup.append('line')
                .attr('class', `swing-break-line ${label.toLowerCase()}-line`)
                .attr('x1', x1)
                .attr('y1', y)
                .attr('x2', x2)
                .attr('y2', y)
                .attr('stroke', lineColor)
                .attr('stroke-width', lineWidth)
                .attr('stroke-dasharray', dashArray)
                .attr('opacity', 0.8)
                .style('pointer-events', 'none');
            
            // Label at 80% position
            const labelX = x1 + (x2 - x1) * 0.8;
            const labelPadding = 4;
            const labelWidth = label.length * 7 + labelPadding * 2;
            const labelHeight = 16;
            
            // Background rectangle
            breakLinesGroup.append('rect')
                .attr('class', 'break-line-label-bg')
                .attr('x', labelX - labelWidth / 2)
                .attr('y', y - labelHeight / 2)
                .attr('width', labelWidth)
                .attr('height', labelHeight)
                .attr('rx', 3)
                .attr('ry', 3)
                .attr('fill', bgColor)
                .attr('stroke', lineColor)
                .attr('stroke-width', 1)
                .attr('opacity', 0.95)
                .style('pointer-events', 'none');
            
            // Label text
            breakLinesGroup.append('text')
                .attr('class', 'break-line-label')
                .attr('x', labelX)
                .attr('y', y + 4)
                .attr('text-anchor', 'middle')
                .attr('fill', lineColor)
                .attr('font-size', 10)
                .attr('font-weight', 'bold')
                .attr('opacity', 1)
                .style('pointer-events', 'none')
                .text(label);
            
            // Vertical tick at break point
            const tickHeight = 8;
            breakLinesGroup.append('line')
                .attr('class', 'break-tick')
                .attr('x1', x2)
                .attr('y1', y - tickHeight)
                .attr('x2', x2)
                .attr('y2', y + tickHeight)
                .attr('stroke', lineColor)
                .attr('stroke-width', 2.5)
                .attr('opacity', 0.8)
                .style('pointer-events', 'none');
            
            renderedCount++;
        });
        
        console.log(`✅ [MACRO] Rendered: ${renderedCount}, Skipped: ${skippedCount}`);
    }

    // ========================================
    // DRAW SWING CONNECTING LINES
    // ========================================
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

    // ========================================
    // DRAW SWING LABELS AND MARKERS
    // ========================================
    swings.forEach((swing, index) => {
        if (!swing.timestamp || swing.price == null) return;

        const x = xScale(new Date(swing.timestamp));
        const y = yScale(swing.price);
        
        // Get label
        let label = swing.label;
        if (!label && swing.structure) {
            if (typeof swing.structure === 'string') {
                const emphasize = swing.isHigherTF;
                label = emphasize ? swing.structure : swing.structure;
            } else {
                label = swing.type === 'high' ? 'H' : 'L';
            }
        }
        if (!label) {
            label = swing.type === 'high' ? 'H' : 'L';
        }
        
        // Get color
        let color = '#666';
        if (swing.structure === 'HH' || swing.structure === 'hh') color = '#10b981';
        else if (swing.structure === 'HL' || swing.structure === 'hl') color = '#3b82f6';
        else if (swing.structure === 'LH' || swing.structure === 'lh') color = '#f59e0b';
        else if (swing.structure === 'LL' || swing.structure === 'll') color = '#ef4444';
        else color = '#6b7280';

        // Draw swing label
        if (showLabels) {
            const offsetY = swing.type === 'high' ? -30 : 30;
            const emphasize = swing.isHigherTF;
            swingsGroup.append('text')
                .attr('class', 'swing-label')
                .attr('x', x)
                .attr('y', y + offsetY)
                .attr('text-anchor', 'middle')
                .attr('fill', color)
                .attr('font-size', emphasize ? 14 : 12)
                .attr('font-weight', 'bold')
                .style('pointer-events', 'none')
                .text(label);
        }
    });

    return { lines, labels, count: swings.length };
}

// Backward compatible wrapper
function renderSwingsD3(swings, overlay, xScale, yScale, options = {}) {
    const chartData = options.chartData || { x: [], open: [], high: [], low: [], close: [] };
    return renderSwingsD3Enhanced(swings, chartData, overlay, xScale, yScale, options);
}

// Macro swing renderer wrapper (alias for macro swings)
function renderMacroSwingsD3(swings, overlay, xScale, yScale, options = {}) {
    const chartData = options.chartData || { x: [], open: [], high: [], low: [], close: [] };
    return renderSwingsD3Enhanced(swings, chartData, overlay, xScale, yScale, options);
}

/**
 * Highlight specific swing points (called by narrator)
 */
function highlightSwingPoints(swingIndices, swingTimestamps, overlay, xScale, yScale, chartData, swings) {
    console.log('🎨 highlightSwingPoints called');
    console.log('  Indices requested:', swingIndices);
    console.log('  Timestamps requested (ms):', swingTimestamps);
    console.log('  Overlay type:', overlay);
    console.log('  Swings available:', swings?.length);
    
    if (!swingIndices || swingIndices.length === 0) {
        console.log('  ⚠️ No indices to highlight');
        return;
    }
    
    if (!swings || swings.length === 0) {
        console.log('  ⚠️ No swings data available');
        return;
    }
    
    // Log first few swings to see their structure
    console.log('  First 3 swings structure:', swings.slice(0, 3).map(s => ({
        index: s.index,
        timestamp: s.timestamp,
        price: s.price,
        type: s.type
    })));
    
    // Clear previous narrator highlights
    overlay.selectAll('.narrator-swing-highlight').remove();
    console.log('  Cleared previous highlights');
    
    const highlightGroup = overlay.append('g').attr('class', 'narrator-swing-highlight');
    console.log('  Created highlight group');
    
    // Get visible domain range from xScale
    const domain = xScale.domain();
    const visibleStart = domain[0].getTime();
    const visibleEnd = domain[1].getTime();
    console.log(`  Visible time range: ${new Date(visibleStart).toISOString()} to ${new Date(visibleEnd).toISOString()}`);
    
    let highlightedCount = 0;
    let skippedOffscreen = 0;
    
    swingIndices.forEach((targetIndex, idx) => {
        console.log(`  Looking for swing at index ${targetIndex} (slot ${idx})...`);

        let swing = null;

        // If timestamps were provided, try to match by timestamp first
        const targetTsMs = Array.isArray(swingTimestamps) && swingTimestamps[idx] ? swingTimestamps[idx] : null;
        if (targetTsMs) {
            const targetTsSec = Math.floor(targetTsMs / 1000);
            console.log(`    Trying timestamp match: ${new Date(targetTsMs).toISOString()} (sec ${targetTsSec})`);
            // Exact timestamp match
            swing = swings.find(s => {
                try {
                    const sTs = typeof s.timestamp === 'number' ? s.timestamp : Math.floor(new Date(s.timestamp).getTime() / 1000);
                    return sTs === targetTsSec;
                } catch (e) {
                    return false;
                }
            });
            if (swing) console.log(`    ✅ Timestamp exact match found: swing.index=${swing.index}`);
        }

        // If no timestamp match, fall back to index matching
        if (!swing) {
            // PRIORITY 1: Try exact index match (most accurate)
            swing = swings.find(s => s.index === targetIndex);
            if (swing) {
                console.log(`    ✅ Exact match found by index: swing.index=${swing.index}`);
            } else {
                // PRIORITY 2: Try array position as fallback
                if (targetIndex >= 0 && targetIndex < swings.length) {
                    console.log(`    No exact match, trying array position ${targetIndex}`);
                    swing = swings[targetIndex];
                    console.log(`    Array position swing: index=${swing?.index}`);
                }

                // PRIORITY 3: Find closest index as last resort
                if (!swing) {
                    console.log(`    No position match, finding closest swing...`);
                    let minDiff = Infinity;
                    swings.forEach(s => {
                        const diff = Math.abs(s.index - targetIndex);
                        if (diff < minDiff) {
                            minDiff = diff;
                            swing = s;
                        }
                    });
                    if (swing) {
                        console.log(`    Found closest swing at index ${swing.index} (diff: ${minDiff})`);
                    }
                }
            }
        }
        
        if (!swing) {
            console.warn(`  ⚠️ Swing not found for index ${targetIndex}`);
            return;
        }
        
        // Check if swing is within visible viewport
        const swingTime = new Date(swing.timestamp).getTime();
        if (swingTime < visibleStart || swingTime > visibleEnd) {
            console.log(`  ⏭️ Skipping offscreen swing at index ${swing.index} (timestamp: ${new Date(swing.timestamp).toISOString()})`);
            skippedOffscreen++;
            return;
        }
        
        console.log(`  ✅ Found visible swing:`, {
            index: swing.index,
            type: swing.type,
            price: swing.price,
            timestamp: new Date(swing.timestamp).toISOString()
        });
        
        const x = xScale(new Date(swing.timestamp));
        const y = yScale(swing.price);
        
        console.log(`  Drawing at x=${x.toFixed(1)}, y=${y.toFixed(1)}`);
        
        // Draw pulsing circle around the swing point
        const circle = highlightGroup.append('circle')
            .attr('cx', x)
            .attr('cy', y)
            .attr('r', 12)
            .attr('fill', 'none')
            .attr('stroke', '#FFD700')
            .attr('stroke-width', 3)
            .attr('opacity', 0)
            .style('pointer-events', 'none');
        
        // Pulse animation
        function pulse() {
            circle
                .transition()
                .duration(1000)
                .attr('r', 20)
                .attr('opacity', 1)
                .transition()
                .duration(1000)
                .attr('r', 12)
                .attr('opacity', 0.3)
                .on('end', pulse);
        }
        pulse();
        
        highlightedCount++;
        console.log(`  ✨ Highlighted swing at index ${swing.index} (${swing.type})`);
    });
    
    console.log(`🎉 Total highlights: ${highlightedCount} drawn, ${skippedOffscreen} skipped (offscreen)`);
}

/**
 * Clear narrator swing highlights
 */
function clearNarratorHighlights(overlay) {
    overlay.selectAll('.narrator-swing-highlight').remove();
}

// Export
if (typeof window !== 'undefined') {
    window.renderSwingsD3 = renderSwingsD3;
    window.renderSwingsD3Enhanced = renderSwingsD3Enhanced;
    window.renderMacroSwingsD3 = renderMacroSwingsD3;
    window.highlightSwingPoints = highlightSwingPoints;
    window.clearNarratorHighlights = clearNarratorHighlights;
}

if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        renderSwingsD3,
        renderSwingsD3Enhanced
    };
}

