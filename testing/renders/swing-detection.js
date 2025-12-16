/**
 * Swing Detection Rendering Module
 * Renders swing detection results from Python backend (swing_detection.py) on the chart
 * 
 * This module handles visualization only - all detection logic is in swing_detection.py
 * 
 * Features:
 * - Renders swing lines connecting swing points
 * - Renders swing point labels (HH, HL, LH, LL)
 * - Renders BOS and CHOCH labels
 * - Color-coded by structure type
 */

/**
 * Render swing lines on the chart
 * @param {Array} swings - Array of swing objects from Python backend
 * @param {Object} chartLayout - Plotly chart layout object to modify
 * @param {Object} options - Rendering options
 * @param {boolean} options.showLabels - Show swing point labels (default: true)
 * @param {boolean} options.showBOS - Show BOS labels (default: true)
 * @param {boolean} options.showCHOCH - Show CHOCH labels (default: true)
 * @param {boolean} options.showLines - Show lines connecting swings (default: true)
 * @param {boolean} options.clearExisting - Clear existing swing drawings first (default: true)
 * @returns {Object} { lines: Array, labels: Array, count: number }
 */
function renderSwings(swings, chartLayout, options = {}) {
    if (!swings || !Array.isArray(swings) || swings.length === 0) {
        return { lines: [], labels: [], count: 0 };
    }

    if (!chartLayout) {
        console.warn('Cannot render swings: chartLayout not provided');
        return { lines: [], labels: [], count: 0 };
    }

    const {
        showLabels = true,
        showBOS = true,  // Enabled: BOS labels
        showCHOCH = true,  // Enabled: CHOCH labels
        showLines = true,
        showPriceRanges = false,  // New option to show price ranges
        showQualityScores = true,  // New option to show quality scores
        clearExisting = true
    } = options;

    // Clear existing swing drawings if requested
    if (clearExisting) {
        removeSwingDrawings(chartLayout);
    }

    // Initialize shapes and annotations arrays if they don't exist
    if (!chartLayout.shapes) {
        chartLayout.shapes = [];
    }
    if (!chartLayout.annotations) {
        chartLayout.annotations = [];
    }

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
            
            // Determine line color based on structure
            let lineColor = '#9ca3af'; // Default gray
            if (currSwing.structure === 'HH' || currSwing.structure === 'hh') lineColor = '#10b981'; // Green
            else if (currSwing.structure === 'HL' || currSwing.structure === 'hl') lineColor = '#3b82f6'; // Blue
            else if (currSwing.structure === 'LH' || currSwing.structure === 'lh') lineColor = '#f59e0b'; // Orange
            else if (currSwing.structure === 'LL' || currSwing.structure === 'll') lineColor = '#ef4444'; // Red
            
            // Add line shape
            const line = {
                type: 'line',
                xref: 'x',
                yref: 'y',
                x0: prevSwing.timestamp,
                y0: prevSwing.price,
                x1: currSwing.timestamp,
                y1: currSwing.price,
                line: {
                    color: lineColor,
                    width: currSwing.isHigherTF ? 3 : 2,
                    dash: 'solid'
                },
                layer: 'below',
                name: `swing-line-${i}`
            };
            
            chartLayout.shapes.push(line);
            lines.push(line);
        }
    }

    // Create annotations for swing points
    if (showLabels) {
        swings.forEach((swing, index) => {
            if (!swing.timestamp || swing.price == null) {
                return;
            }

            const label = swing.label || (swing.isHigherTF ? swing.structure : swing.structure?.toLowerCase());
            const text = label || (swing.type === 'high' ? 'H' : 'L');
            
            // Color based on structure
            let color = '#666';
            if (swing.structure === 'HH' || swing.structure === 'hh') color = '#10b981'; // Green for HH
            else if (swing.structure === 'HL' || swing.structure === 'hl') color = '#3b82f6'; // Blue for HL
            else if (swing.structure === 'LH' || swing.structure === 'lh') color = '#f59e0b'; // Orange for LH
            else if (swing.structure === 'LL' || swing.structure === 'll') color = '#ef4444'; // Red for LL
            else color = '#6b7280'; // Gray for first swing
            
            // Add annotation for swing point
            const swingLabel = {
                x: swing.timestamp,
                y: swing.price,
                text: text,
                showarrow: true,
                arrowhead: swing.type === 'high' ? 2 : 2,
                arrowcolor: color,
                arrowwidth: 2,
                arrowsize: 1,
                ax: 0,
                ay: swing.type === 'high' ? -30 : 30, // Offset above for highs, below for lows
                bgcolor: 'rgba(255, 255, 255, 0.9)',
                bordercolor: color,
                borderwidth: 2,
                font: {
                    color: color,
                    size: swing.isHigherTF ? 14 : 12,
                    family: 'Arial, sans-serif',
                    weight: 'bold'
                },
                name: `swing-${index}`,
                xref: 'x',
                yref: 'y'
            };
            
            chartLayout.annotations.push(swingLabel);
            labels.push(swingLabel);
            
            // Add combined volume, momentum, key level proximity, clarity, structure, and expanding scores annotation if available
            if (showQualityScores) {
                const hasVolume = swing.volumeReaction != null && !isNaN(swing.volumeReaction);
                const hasMomentum = swing.momentumReaction != null && !isNaN(swing.momentumReaction);
                const hasKeyLevel = swing.keyLevelProximity != null && !isNaN(swing.keyLevelProximity);
                const hasClarity = swing.clarity != null && !isNaN(swing.clarity);
                const hasStructure = swing.structure != null && !isNaN(swing.structure);
                const hasExpandingMomentum = swing.expandingMomentum != null && !isNaN(swing.expandingMomentum);
                const hasExpandingVolume = swing.expandingVolume != null && !isNaN(swing.expandingVolume);
                
                if (hasVolume || hasMomentum || hasKeyLevel || hasClarity || hasStructure || hasExpandingMomentum || hasExpandingVolume) {
                    // Build vertical text with all scores
                    const textLines = [];
                    let overallColor = '#6b7280'; // Default gray
                    
                    if (hasVolume) {
                        const volumeReaction = parseFloat(swing.volumeReaction);
                        if (!isNaN(volumeReaction) && volumeReaction >= 0 && volumeReaction <= 1) {
                            const volumePercent = Math.round(volumeReaction * 100);
                            textLines.push(`Volume: ${volumePercent}%`);
                            
                            // Determine color based on volume reaction strength
                            if (volumeReaction >= 0.7) {
                                overallColor = '#10b981'; // Green for strong reaction
                            } else if (volumeReaction >= 0.6) {
                                overallColor = '#3b82f6'; // Blue for moderate-strong reaction
                            } else if (volumeReaction >= 0.5) {
                                overallColor = '#f59e0b'; // Orange for moderate reaction
                            } else {
                                overallColor = '#ef4444'; // Red for weak reaction
                            }
                        }
                    }
                    
                    if (hasMomentum) {
                        const momentumReaction = parseFloat(swing.momentumReaction);
                        if (!isNaN(momentumReaction) && momentumReaction >= 0 && momentumReaction <= 1) {
                            const momentumPercent = Math.round(momentumReaction * 100);
                            textLines.push(`Momentum: ${momentumPercent}%`);
                            
                            // Use momentum color if it's stronger than volume, or if volume not available
                            if (!hasVolume || (momentumReaction >= 0.7 && momentumReaction > parseFloat(swing.volumeReaction || 0))) {
                                if (momentumReaction >= 0.7) {
                                    overallColor = '#10b981'; // Green for strong reaction
                                } else if (momentumReaction >= 0.6) {
                                    overallColor = '#3b82f6'; // Blue for moderate-strong reaction
                                } else if (momentumReaction >= 0.5) {
                                    overallColor = '#f59e0b'; // Orange for moderate reaction
                                } else {
                                    overallColor = '#ef4444'; // Red for weak reaction
                                }
                            }
                        }
                    }
                    
                    if (hasKeyLevel) {
                        const keyLevelProximity = parseFloat(swing.keyLevelProximity);
                        if (!isNaN(keyLevelProximity) && keyLevelProximity >= 0 && keyLevelProximity <= 1) {
                            const keyLevelPercent = Math.round(keyLevelProximity * 100);
                            textLines.push(`Key Level: ${keyLevelPercent}%`);
                            
                            // Use key level color if it's the strongest indicator
                            const volumeScore = hasVolume ? parseFloat(swing.volumeReaction || 0) : 0;
                            const momentumScore = hasMomentum ? parseFloat(swing.momentumReaction || 0) : 0;
                            
                            if (keyLevelProximity > volumeScore && keyLevelProximity > momentumScore) {
                                if (keyLevelProximity >= 0.8) {
                                    overallColor = '#10b981'; // Green for very close to key level
                                } else if (keyLevelProximity >= 0.6) {
                                    overallColor = '#3b82f6'; // Blue for close to key level
                                } else if (keyLevelProximity >= 0.4) {
                                    overallColor = '#f59e0b'; // Orange for moderate proximity
                                } else {
                                    overallColor = '#ef4444'; // Red for far from key level
                                }
                            }
                        }
                    }
                    
                    if (hasClarity) {
                        const clarity = parseFloat(swing.clarity);
                        if (!isNaN(clarity) && clarity >= 0 && clarity <= 1) {
                            const clarityPercent = Math.round(clarity * 100);
                            textLines.push(`Clarity: ${clarityPercent}%`);
                            
                            // Use clarity color if it's the strongest indicator
                            const volumeScore = hasVolume ? parseFloat(swing.volumeReaction || 0) : 0;
                            const momentumScore = hasMomentum ? parseFloat(swing.momentumReaction || 0) : 0;
                            const keyLevelScore = hasKeyLevel ? parseFloat(swing.keyLevelProximity || 0) : 0;
                            
                            if (clarity > volumeScore && clarity > momentumScore && clarity > keyLevelScore) {
                                if (clarity >= 0.8) {
                                    overallColor = '#10b981'; // Green for high clarity
                                } else if (clarity >= 0.6) {
                                    overallColor = '#3b82f6'; // Blue for good clarity
                                } else if (clarity >= 0.4) {
                                    overallColor = '#f59e0b'; // Orange for moderate clarity
                                } else {
                                    overallColor = '#ef4444'; // Red for low clarity
                                }
                            }
                        }
                    }
                    
                    if (hasStructure) {
                        const structure = parseFloat(swing.structure);
                        if (!isNaN(structure) && structure >= 0 && structure <= 1) {
                            const structurePercent = Math.round(structure * 100);
                            textLines.push(`Structure: ${structurePercent}%`);
                            
                            // Use structure color if it's the strongest indicator
                            const volumeScore = hasVolume ? parseFloat(swing.volumeReaction || 0) : 0;
                            const momentumScore = hasMomentum ? parseFloat(swing.momentumReaction || 0) : 0;
                            const keyLevelScore = hasKeyLevel ? parseFloat(swing.keyLevelProximity || 0) : 0;
                            const clarityScore = hasClarity ? parseFloat(swing.clarity || 0) : 0;
                            
                            if (structure > volumeScore && structure > momentumScore && structure > keyLevelScore && structure > clarityScore) {
                                if (structure >= 1.0) {
                                    overallColor = '#10b981'; // Green for CHOCH (100%)
                                } else if (structure >= 0.75) {
                                    overallColor = '#3b82f6'; // Blue for BOS (75%)
                                } else {
                                    overallColor = '#6b7280'; // Gray for default (50%)
                                }
                            }
                        }
                    }
                    
                    if (hasExpandingMomentum) {
                        const expandingMomentum = parseFloat(swing.expandingMomentum);
                        if (!isNaN(expandingMomentum) && expandingMomentum >= 0 && expandingMomentum <= 1) {
                            const expandingMomentumPercent = Math.round(expandingMomentum * 100);
                            textLines.push(`Exp Momentum: ${expandingMomentumPercent}%`);
                        }
                    }
                    
                    if (hasExpandingVolume) {
                        const expandingVolume = parseFloat(swing.expandingVolume);
                        if (!isNaN(expandingVolume) && expandingVolume >= 0 && expandingVolume <= 1) {
                            const expandingVolumePercent = Math.round(expandingVolume * 100);
                            textLines.push(`Exp Volume: ${expandingVolumePercent}%`);
                        }
                    }
                    
                    if (textLines.length > 0) {
                        // Combine text lines with line breaks for vertical display
                        const combinedText = textLines.join('<br>');
                        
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
                        
                        // Combined quality scores label (vertical format)
                        const qualityLabel = {
                            x: swing.timestamp,
                            y: swing.price,
                            text: combinedText,
                            showarrow: false,
                            bgcolor: bgColorRgba,
                            bordercolor: overallColor,
                            borderwidth: 1.5,
                            font: {
                                color: '#ffffff',
                                size: swing.isHigherTF ? 11 : 10,
                                family: 'Arial, sans-serif',
                                weight: 'bold'
                            },
                            ax: 0,
                            // Position quality label on opposite side from main label
                            ay: swing.type === 'high' ? 50 : -50, // Below for highs, above for lows
                            name: `swing-quality-${index}`,
                            xref: 'x',
                            yref: 'y'
                        };
                        
                        chartLayout.annotations.push(qualityLabel);
                        labels.push(qualityLabel);
                    }
                }
            }

            // Add BOS label if this swing has a BOS
            if (showBOS && swing.bos) {
                const bosLabel = {
                    x: swing.timestamp,
                    y: swing.price,
                    text: 'BOS',
                    showarrow: false,
                    bgcolor: 'rgba(139, 92, 246, 0.9)', // Purple background
                    bordercolor: '#8b5cf6',
                    borderwidth: 2,
                    font: {
                        color: '#ffffff',
                        size: swing.isHigherTF ? 16 : 14,
                        family: 'Arial, sans-serif',
                        weight: 'bold'
                    },
                    ax: 0,
                    ay: swing.type === 'high' ? -60 : 60, // Further offset for BOS
                    name: `bos-${index}`,
                    xref: 'x',
                    yref: 'y'
                };
                
                chartLayout.annotations.push(bosLabel);
                labels.push(bosLabel);
            }

            // Add CHOCH label if this swing has a CHOCH
            if (showCHOCH && swing.choch) {
                const chochLabel = {
                    x: swing.timestamp,
                    y: swing.price,
                    text: 'CHOCH',
                    showarrow: false,
                    bgcolor: 'rgba(236, 72, 153, 0.9)', // Pink background
                    bordercolor: '#ec4899',
                    borderwidth: 2,
                    font: {
                        color: '#ffffff',
                        size: swing.isHigherTF ? 16 : 14,
                        family: 'Arial, sans-serif',
                        weight: 'bold'
                    },
                    ax: 0,
                    ay: swing.type === 'high' ? -60 : 60, // Further offset for CHOCH
                    name: `choch-${index}`,
                    xref: 'x',
                    yref: 'y'
                };
                
                chartLayout.annotations.push(chochLabel);
                labels.push(chochLabel);
            }
        });
    }

    // Draw price range rectangles for swings with priceRange data
    const priceRangeRects = [];
    if (showPriceRanges) {
        // Calculate time width for 100px
        // Estimate based on swing timestamps - use average time between swings
        let timeWidthMs = 4 * 60 * 60 * 1000; // Default: 4 hours in milliseconds
        
        if (swings.length >= 2) {
            // Calculate average time between consecutive swings
            const timeDiffs = [];
            for (let i = 1; i < Math.min(swings.length, 10); i++) {
                const prevTime = new Date(swings[i-1].timestamp).getTime();
                const currTime = new Date(swings[i].timestamp).getTime();
                if (prevTime && currTime && currTime > prevTime) {
                    timeDiffs.push(currTime - prevTime);
                }
            }
            if (timeDiffs.length > 0) {
                const avgTimeDiff = timeDiffs.reduce((a, b) => a + b, 0) / timeDiffs.length;
                // Use approximately 2-3 swing intervals for 100px width
                timeWidthMs = avgTimeDiff * 2.5;
                // Clamp to reasonable bounds (30 minutes to 24 hours)
                timeWidthMs = Math.max(30 * 60 * 1000, Math.min(timeWidthMs, 24 * 60 * 60 * 1000));
            }
        }
        
        swings.forEach((swing, index) => {
            if (!swing.timestamp || swing.price == null || !swing.priceRange) {
                return;
            }

            const priceRange = swing.priceRange;
            const rangeMin = priceRange.min;
            const rangeMax = priceRange.max;
            
            if (rangeMin == null || rangeMax == null || rangeMin >= rangeMax) {
                return;
            }

            // Convert timestamp to milliseconds if needed
            let timestampMs = swing.timestamp;
            if (typeof timestampMs === 'string') {
                timestampMs = new Date(timestampMs).getTime();
            } else if (timestampMs instanceof Date) {
                timestampMs = timestampMs.getTime();
            }

            // Calculate rectangle bounds
            const halfWidth = timeWidthMs / 2;
            const x0 = timestampMs - halfWidth;
            const x1 = timestampMs + halfWidth;
            const y0 = rangeMin;
            const y1 = rangeMax;

            // Determine color based on structure (same as swing lines)
            let rectColor = 'rgba(156, 163, 175, 0.2)'; // Default gray with transparency
            let borderColor = '#9ca3af';
            if (swing.structure === 'HH' || swing.structure === 'hh') {
                rectColor = 'rgba(16, 185, 129, 0.15)'; // Green
                borderColor = '#10b981';
            } else if (swing.structure === 'HL' || swing.structure === 'hl') {
                rectColor = 'rgba(59, 130, 246, 0.15)'; // Blue
                borderColor = '#3b82f6';
            } else if (swing.structure === 'LH' || swing.structure === 'lh') {
                rectColor = 'rgba(245, 158, 11, 0.15)'; // Orange
                borderColor = '#f59e0b';
            } else if (swing.structure === 'LL' || swing.structure === 'll') {
                rectColor = 'rgba(239, 68, 68, 0.15)'; // Red
                borderColor = '#ef4444';
            }

            // Add rectangle shape for price range
            const priceRangeRect = {
                type: 'rect',
                xref: 'x',
                yref: 'y',
                x0: x0,
                y0: y0,
                x1: x1,
                y1: y1,
                fillcolor: rectColor,
                line: {
                    color: borderColor,
                    width: 1,
                    dash: 'dot'
                },
                layer: 'below',
                name: `swing-range-${index}`
            };

            chartLayout.shapes.push(priceRangeRect);
            priceRangeRects.push(priceRangeRect);
        });
    }

    return {
        lines,
        labels,
        priceRanges: priceRangeRects,
        count: lines.length + labels.length + priceRangeRects.length
    };
}

/**
 * Remove existing swing drawings from chart layout
 * @param {Object} chartLayout - Plotly chart layout object
 */
function removeSwingDrawings(chartLayout) {
    if (!chartLayout) return;

    // Remove swing lines and price range rectangles
    if (chartLayout.shapes) {
        chartLayout.shapes = chartLayout.shapes.filter(shape => 
            !shape.name || (!shape.name.startsWith('swing-line-') && !shape.name.startsWith('swing-range-'))
        );
    }
    
    // Remove swing labels, BOS, CHOCH, and quality scores annotations
    if (chartLayout.annotations) {
        chartLayout.annotations = chartLayout.annotations.filter(ann => 
            !ann.name || (!ann.name.startsWith('swing-') && !ann.name.startsWith('bos-') && !ann.name.startsWith('choch-') && !ann.name.startsWith('swing-quality-'))
        );
    }
}

// Export functions
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        renderSwings,
        removeSwingDrawings
    };
}

// Also make available globally if not using modules
if (typeof window !== 'undefined') {
    window.SwingRenderer = {
        renderSwings,
        removeSwingDrawings
    };
}
