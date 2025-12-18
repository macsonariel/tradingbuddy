/**
 * Key Levels Detection Rendering Module (D3.js Version)
 * Renders key price levels (immediate support/resistance and structural highs/lows) on D3.js charts
 */

/**
 * Key level color configuration
 */
const KEY_LEVEL_COLORS_D3 = {
    'immediateResistance': 'rgba(239, 68, 68, 0.8)',      // Red - resistance
    'immediateSupport': 'rgba(34, 197, 94, 0.8)',         // Green - support
    'structuralHigh': 'rgba(168, 85, 247, 0.9)',         // Purple - structural high
    'structuralLow': 'rgba(59, 130, 246, 0.9)'           // Blue - structural low
};

/**
 * Render key levels on D3.js chart
 * @param {Object} keyLevelsData - Key levels data from backend
 * @param {Object} chartData - Chart data with x, high, low, close arrays
 * @param {Object} overlay - D3.js selection for the overlay group
 * @param {Object} xScale - D3.js x scale (time scale)
 * @param {Object} yScale - D3.js y scale (linear scale)
 * @param {Object} options - Rendering options
 * @returns {Object} Rendering result with counts
 */
function renderKeyLevelsD3(keyLevelsData, chartData, overlay, xScale, yScale, options = {}) {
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
            structuralLow: 0
        };
    }

    // Clear existing key level elements
    if (clearExisting) {
        overlay.selectAll('.key-level-line').remove();
        overlay.selectAll('.key-level-label').remove();
    }

    const keyLevels = keyLevelsData.keyLevels;
    let totalCount = 0;
    let resistanceCount = 0;
    let supportCount = 0;
    let structuralHighCount = 0;
    let structuralLowCount = 0;

    // Get end timestamp (right edge of chart - last data point)
    const endTimestamp = chartData.x && chartData.x.length > 0 
        ? new Date(chartData.x[chartData.x.length - 1])
        : null;
    const xEnd = endTimestamp ? xScale(endTimestamp) : xScale.range()[1];

    // Create container for key levels
    const keyLevelsGroup = overlay.append('g')
        .attr('class', 'key-levels-group');

    // Helper function to create a key level line
    const createKeyLevelLine = (level, levelType, lineColor, lineWidthValue, labelText) => {
        // Get start timestamp from level origin (where it was first detected)
        if (!chartData || !chartData.x || level.index < 0 || level.index >= chartData.x.length) {
            return; // Skip invalid levels
        }

        const startTimestamp = new Date(chartData.x[level.index]);
        const price = level.price;
        const xStart = xScale(startTimestamp);
        
        // Only draw if start is within visible range or before it
        // (lines can start off-screen to the left)
        if (xStart > xEnd) {
            return; // Skip if origin is beyond right edge
        }
        
        // Draw horizontal line from origin to right edge
        keyLevelsGroup.append('line')
            .attr('class', `key-level-line key-level-${levelType}`)
            .attr('x1', Math.max(0, xStart)) // Clamp to visible area
            .attr('x2', xEnd)
            .attr('y1', yScale(price))
            .attr('y2', yScale(price))
            .attr('stroke', lineColor)
            .attr('stroke-width', lineWidthValue)
            .attr('stroke-dasharray', levelType.includes('structural') ? '0' : '5,5')
            .style('pointer-events', 'none');
        
        // Add label at the end of the line (right edge)
        if (showLabels && labelText) {
            const labelFontSize = levelType.includes('structural') ? fontSize + 1 : fontSize;
            keyLevelsGroup.append('text')
                .attr('class', `key-level-label key-level-${levelType}-label`)
                .attr('x', xEnd + 5)
                .attr('y', yScale(price))
                .attr('dy', '0.35em')
                .attr('fill', lineColor)
                .attr('font-size', labelFontSize)
                .attr('font-weight', 'bold')
                .attr('text-anchor', 'start')
                .style('pointer-events', 'none')
                .text(labelText);
        }
    };

    // Render immediate resistance levels
    if (showImmediateResistance && keyLevels.immediateResistance) {
        keyLevels.immediateResistance.forEach((level) => {
            const price = level.price;
            const opacity = 0.5 + (level.strength || 0.5) * 0.5;
            const color = KEY_LEVEL_COLORS_D3['immediateResistance'].replace(/[\d.]+\)$/, `${opacity})`);
            
            createKeyLevelLine(level, 'immediateResistance', color, lineWidth, `RES ${price.toFixed(2)}`);
            
            totalCount++;
            resistanceCount++;
        });
    }

    // Render immediate support levels
    if (showImmediateSupport && keyLevels.immediateSupport) {
        keyLevels.immediateSupport.forEach((level) => {
            const price = level.price;
            const opacity = 0.5 + (level.strength || 0.5) * 0.5;
            const color = KEY_LEVEL_COLORS_D3['immediateSupport'].replace(/[\d.]+\)$/, `${opacity})`);
            
            createKeyLevelLine(level, 'immediateSupport', color, lineWidth, `SUP ${price.toFixed(2)}`);
            
            totalCount++;
            supportCount++;
        });
    }

    // Render structural highs
    if (showStructuralHigh && keyLevels.structuralHigh) {
        keyLevels.structuralHigh.forEach((level) => {
            const price = level.price;
            const opacity = 0.5 + (level.strength || 0.5) * 0.5;
            const color = KEY_LEVEL_COLORS_D3['structuralHigh'].replace(/[\d.]+\)$/, `${opacity})`);
            
            createKeyLevelLine(level, 'structuralHigh', color, lineWidth + 1, `HIGH ${price.toFixed(2)}`);
            
            totalCount++;
            structuralHighCount++;
        });
    }

    // Render structural lows
    if (showStructuralLow && keyLevels.structuralLow) {
        keyLevels.structuralLow.forEach((level) => {
            const price = level.price;
            const opacity = 0.5 + (level.strength || 0.5) * 0.5;
            const color = KEY_LEVEL_COLORS_D3['structuralLow'].replace(/[\d.]+\)$/, `${opacity})`);
            
            createKeyLevelLine(level, 'structuralLow', color, lineWidth + 1, `LOW ${price.toFixed(2)}`);
            
            totalCount++;
            structuralLowCount++;
        });
    }

    return {
        count: totalCount,
        immediateResistance: resistanceCount,
        immediateSupport: supportCount,
        structuralHigh: structuralHighCount,
        structuralLow: structuralLowCount
    };
}

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        renderKeyLevelsD3
    };
}

// Make available globally
if (typeof window !== 'undefined') {
    window.renderKeyLevelsD3 = renderKeyLevelsD3;
}

