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
        showBOS = true,
        showCHOCH = true,
        showLines = true,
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

    return {
        lines,
        labels,
        count: lines.length + labels.length
    };
}

/**
 * Remove existing swing drawings from chart layout
 * @param {Object} chartLayout - Plotly chart layout object
 */
function removeSwingDrawings(chartLayout) {
    if (!chartLayout) return;

    // Remove swing lines
    if (chartLayout.shapes) {
        chartLayout.shapes = chartLayout.shapes.filter(shape => 
            !shape.name || !shape.name.startsWith('swing-line-')
        );
    }

    // Remove swing labels, BOS, and CHOCH annotations
    if (chartLayout.annotations) {
        chartLayout.annotations = chartLayout.annotations.filter(ann => 
            !ann.name || (!ann.name.startsWith('swing-') && !ann.name.startsWith('bos-') && !ann.name.startsWith('choch-'))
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
