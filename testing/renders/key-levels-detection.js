/**
 * Key Levels Detection Rendering Module
 * Renders key price levels (immediate support/resistance and structural highs/lows) on the chart
 */

/**
 * Key level color configuration
 */
const KEY_LEVEL_COLORS = {
    'immediateResistance': 'rgba(239, 68, 68, 0.8)',      // Red - resistance
    'immediateSupport': 'rgba(34, 197, 94, 0.8)',         // Green - support
    'structuralHigh': 'rgba(168, 85, 247, 0.9)',         // Purple - structural high
    'structuralLow': 'rgba(59, 130, 246, 0.9)'           // Blue - structural low
};

/**
 * Create a horizontal line shape for a key level
 * @param {Object} level - Key level object with price, index, timestamp, etc.
 * @param {Object} chartData - Chart data with x, high, low arrays
 * @param {string} levelType - Type of level (immediateResistance, immediateSupport, etc.)
 * @param {Object} options - Rendering options
 * @returns {Object|null} Plotly shape and annotation or null if invalid
 */
function createKeyLevelLine(level, chartData, levelType, options = {}) {
    const {
        lineWidth = 2,
        lineStyle = 'solid',
        showLabels = true,
        fontSize = 11,
        labelOffset = 0.02
    } = options;

    if (!chartData || !chartData.x || level.index < 0 || level.index >= chartData.x.length) {
        return null;
    }

    const startTimestamp = new Date(chartData.x[level.index]);
    const price = level.price;
    
    // Get the end timestamp (right edge of chart - last data point)
    const endTimestamp = chartData.x && chartData.x.length > 0 
        ? new Date(chartData.x[chartData.x.length - 1])
        : startTimestamp;
    
    // Determine line color and label based on level type
    let lineColor = 'rgba(128, 128, 128, 0.6)';
    let labelText = '';
    let dashStyle = 'solid';
    
    if (levelType === 'immediateResistance') {
        lineColor = KEY_LEVEL_COLORS['immediateResistance'];
        labelText = `RES ${price.toFixed(2)}`;
        dashStyle = 'dash';
    } else if (levelType === 'immediateSupport') {
        lineColor = KEY_LEVEL_COLORS['immediateSupport'];
        labelText = `SUP ${price.toFixed(2)}`;
        dashStyle = 'dash';
    } else if (levelType === 'structuralHigh') {
        lineColor = KEY_LEVEL_COLORS['structuralHigh'];
        labelText = `HIGH ${price.toFixed(2)}`;
        dashStyle = 'solid';
    } else if (levelType === 'structuralLow') {
        lineColor = KEY_LEVEL_COLORS['structuralLow'];
        labelText = `LOW ${price.toFixed(2)}`;
        dashStyle = 'solid';
    }

    // Adjust opacity based on strength
    const opacity = 0.5 + (level.strength || 0.5) * 0.5;
    const rgbaMatch = lineColor.match(/rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)/);
    if (rgbaMatch) {
        lineColor = `rgba(${rgbaMatch[1]}, ${rgbaMatch[2]}, ${rgbaMatch[3]}, ${opacity})`;
    }

    // Create horizontal line shape from level's origin to right edge
    const shape = {
        type: 'line',
        xref: 'x',  // Use actual timestamps instead of paper coordinates
        yref: 'y',
        x0: startTimestamp,  // Start from where the level was first detected
        y0: price,
        x1: endTimestamp,    // Extend to the right edge of the chart
        y1: price,
        line: {
            color: lineColor,
            width: lineWidth,
            dash: dashStyle
        },
        layer: 'below',
        name: `key-level-${levelType}-${level.index}`,
        opacity: opacity
    };

    // Create label annotation
    const annotations = [];
    if (showLabels && labelText) {
        // Position label at the end of the line (right edge)
        annotations.push({
            xref: 'x',  // Use actual timestamp
            yref: 'y',
            x: endTimestamp,  // Position at the end of the line (right edge)
            y: price,
            text: labelText,
            showarrow: false,
            font: {
                color: lineColor,
                size: fontSize,
                weight: 'bold'
            },
            bgcolor: 'rgba(255, 255, 255, 0.85)',
            bordercolor: lineColor,
            borderwidth: 1,
            borderpad: 3,
            xanchor: 'left',  // Anchor to left so text appears to the right of the line end
            yanchor: 'middle',
            name: `key-level-label-${levelType}-${level.index}`
        });
    }

    return { shape, annotations };
}

/**
 * Render key levels on the chart
 * @param {Object} keyLevelsData - Key levels data from backend
 * @param {Object} chartData - Chart data with x, high, low, close arrays
 * @param {Object} chartLayout - Plotly chart layout object
 * @param {Object} options - Rendering options
 * @returns {Object} Rendering result with counts and shapes/annotations
 */
function renderKeyLevels(keyLevelsData, chartData, chartLayout, options = {}) {
    const {
        clearExisting = true,
        showImmediateResistance = true,
        showImmediateSupport = true,
        showStructuralHigh = true,
        showStructuralLow = true,
        showLabels = true,
        lineWidth = 2,
        fontSize = 11
    } = options;

    if (!keyLevelsData || !keyLevelsData.keyLevels) {
        console.warn('No key levels data to render');
        return {
            count: 0,
            immediateResistance: 0,
            immediateSupport: 0,
            structuralHigh: 0,
            structuralLow: 0,
            shapes: [],
            annotations: []
        };
    }

    let shapes = chartLayout.shapes || [];
    let annotations = chartLayout.annotations || [];

    // Clear existing key level shapes and annotations
    if (clearExisting) {
        shapes = shapes.filter(s => !s.name || !s.name.startsWith('key-level-'));
        annotations = annotations.filter(a => !a.name || !a.name.startsWith('key-level-label-'));
    }

    const keyLevels = keyLevelsData.keyLevels;
    let totalCount = 0;
    let resistanceCount = 0;
    let supportCount = 0;
    let structuralHighCount = 0;
    let structuralLowCount = 0;

    // Render immediate resistance levels
    if (showImmediateResistance && keyLevels.immediateResistance) {
        keyLevels.immediateResistance.forEach((level) => {
            const renderOutput = createKeyLevelLine(level, chartData, 'immediateResistance', {
                lineWidth,
                showLabels,
                fontSize
            });
            if (renderOutput) {
                shapes.push(renderOutput.shape);
                annotations.push(...renderOutput.annotations);
                totalCount++;
                resistanceCount++;
            }
        });
    }

    // Render immediate support levels
    if (showImmediateSupport && keyLevels.immediateSupport) {
        keyLevels.immediateSupport.forEach((level) => {
            const renderOutput = createKeyLevelLine(level, chartData, 'immediateSupport', {
                lineWidth,
                showLabels,
                fontSize
            });
            if (renderOutput) {
                shapes.push(renderOutput.shape);
                annotations.push(...renderOutput.annotations);
                totalCount++;
                supportCount++;
            }
        });
    }

    // Render structural highs
    if (showStructuralHigh && keyLevels.structuralHigh) {
        keyLevels.structuralHigh.forEach((level) => {
            const renderOutput = createKeyLevelLine(level, chartData, 'structuralHigh', {
                lineWidth: lineWidth + 1, // Slightly thicker for structural levels
                showLabels,
                fontSize: fontSize + 1
            });
            if (renderOutput) {
                shapes.push(renderOutput.shape);
                annotations.push(...renderOutput.annotations);
                totalCount++;
                structuralHighCount++;
            }
        });
    }

    // Render structural lows
    if (showStructuralLow && keyLevels.structuralLow) {
        keyLevels.structuralLow.forEach((level) => {
            const renderOutput = createKeyLevelLine(level, chartData, 'structuralLow', {
                lineWidth: lineWidth + 1, // Slightly thicker for structural levels
                showLabels,
                fontSize: fontSize + 1
            });
            if (renderOutput) {
                shapes.push(renderOutput.shape);
                annotations.push(...renderOutput.annotations);
                totalCount++;
                structuralLowCount++;
            }
        });
    }

    chartLayout.shapes = shapes;
    chartLayout.annotations = annotations;

    return {
        count: totalCount,
        immediateResistance: resistanceCount,
        immediateSupport: supportCount,
        structuralHigh: structuralHighCount,
        structuralLow: structuralLowCount,
        shapes: shapes,
        annotations: annotations
    };
}

// Export functions for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        renderKeyLevels
    };
}

