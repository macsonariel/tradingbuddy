/**
 * Volatility Detection Rendering Module
 * Renders volatility detection results from Python backend (volatility_detection.py) on the chart
 * 
 * This module handles visualization only - all detection logic is in volatility_detection.py
 */

/**
 * Volatility regime color configuration
 */
const VOLATILITY_COLORS = {
    'LOW_VOL': 'rgba(147, 197, 253, 0.20)',      // Light blue - low volatility
    'NORMAL_VOL': 'rgba(156, 163, 175, 0.15)',   // Gray - normal volatility
    'HIGH_VOL': 'rgba(239, 68, 68, 0.25)',      // Red - high volatility
    'UNKNOWN': 'rgba(128, 128, 128, 0.10)'      // Gray - unknown
};

/**
 * Volatility event colors
 */
const VOLATILITY_EVENT_COLORS = {
    'compression': 'rgba(59, 130, 246, 0.30)',   // Blue - compression
    'expansion': 'rgba(239, 68, 68, 0.30)',      // Red - expansion
    'breakout': 'rgba(245, 158, 11, 0.40)'       // Orange - volatility breakout
};

/**
 * Render volatility detection results on the chart
 * @param {Array} volatilityResults - Array of volatility result objects
 * @param {Object} chartData - Chart data with x, high, low, close arrays
 * @param {Object} chartLayout - Plotly chart layout object
 * @param {Object} options - Rendering options
 * @returns {Object} Rendering result with counts and shapes/annotations
 */
function renderVolatility(volatilityResults, chartData, chartLayout, options = {}) {
    const {
        showRegimeHighlights = true,
        showCompression = true,
        showExpansion = true,
        showBreakout = true,
        showLabels = true,
        opacity = 0.3,
        paddingPercent = 2
    } = options;

    if (!volatilityResults || volatilityResults.length === 0) {
        console.warn('No volatility results to render');
        return { count: 0, shapes: [], annotations: [] };
    }

    if (!chartData || !chartData.x || !chartLayout) {
        console.warn('Invalid chart data or layout for volatility rendering');
        return { count: 0, shapes: [], annotations: [] };
    }

    // Initialize arrays if they don't exist
    if (!chartLayout.shapes) {
        chartLayout.shapes = [];
    }
    if (!chartLayout.annotations) {
        chartLayout.annotations = [];
    }

    const shapes = [];
    const annotations = [];
    let regimeCount = 0;
    let compressionCount = 0;
    let expansionCount = 0;
    let breakoutCount = 0;

    // Group consecutive candles with same regime/events for efficient rendering
    let currentRegime = null;
    let currentRegimeStart = null;
    let currentCompressionStart = null;
    let currentExpansionStart = null;
    let currentBreakoutStart = null;

    for (let i = 0; i < volatilityResults.length; i++) {
        const result = volatilityResults[i];
        const index = result.index;
        
        if (index < 0 || index >= chartData.x.length) {
            continue;
        }

        const timestamp = new Date(chartData.x[index]);
        const close = chartData.close[index];
        const high = chartData.high[index];
        const low = chartData.low[index];

        if (!timestamp || close === undefined) {
            continue;
        }

        // Handle regime highlights
        if (showRegimeHighlights) {
            const regime = result.volRegime || 'UNKNOWN';
            
            if (regime !== currentRegime) {
                // End previous regime
                if (currentRegime !== null && currentRegimeStart !== null) {
                    const regimeEnd = i - 1;
                    if (regimeEnd >= currentRegimeStart) {
                        createRegimeHighlight(
                            volatilityResults.slice(currentRegimeStart, regimeEnd + 1),
                            chartData,
                            currentRegime,
                            shapes,
                            paddingPercent,
                            opacity
                        );
                        regimeCount++;
                    }
                }
                
                // Start new regime
                currentRegime = regime;
                currentRegimeStart = i;
            }
        }

        // Handle compression highlights
        if (showCompression && result.volCompression) {
            if (currentCompressionStart === null) {
                currentCompressionStart = i;
            }
        } else {
            if (currentCompressionStart !== null) {
                const compressionEnd = i - 1;
                if (compressionEnd >= currentCompressionStart) {
                    createEventHighlight(
                        volatilityResults.slice(currentCompressionStart, compressionEnd + 1),
                        chartData,
                        'compression',
                        shapes,
                        paddingPercent,
                        opacity
                    );
                    compressionCount++;
                }
                currentCompressionStart = null;
            }
        }

        // Handle expansion highlights
        if (showExpansion && result.volExpansion) {
            if (currentExpansionStart === null) {
                currentExpansionStart = i;
            }
        } else {
            if (currentExpansionStart !== null) {
                const expansionEnd = i - 1;
                if (expansionEnd >= currentExpansionStart) {
                    createEventHighlight(
                        volatilityResults.slice(currentExpansionStart, expansionEnd + 1),
                        chartData,
                        'expansion',
                        shapes,
                        paddingPercent,
                        opacity
                    );
                    expansionCount++;
                }
                currentExpansionStart = null;
            }
        }

        // Handle volatility breakout highlights
        if (showBreakout && result.volatilityBreakout) {
            if (currentBreakoutStart === null) {
                currentBreakoutStart = i;
            }
        } else {
            if (currentBreakoutStart !== null) {
                const breakoutEnd = i - 1;
                if (breakoutEnd >= currentBreakoutStart) {
                    createEventHighlight(
                        volatilityResults.slice(currentBreakoutStart, breakoutEnd + 1),
                        chartData,
                        'breakout',
                        shapes,
                        paddingPercent,
                        opacity * 1.3 // Slightly more visible for breakouts
                    );
                    breakoutCount++;
                }
                currentBreakoutStart = null;
            }
        }

        // Add labels for significant events
        if (showLabels) {
            if (result.volatilityBreakout) {
                annotations.push(createVolatilityLabel(
                    timestamp,
                    high,
                    result,
                    'BREAKOUT',
                    VOLATILITY_EVENT_COLORS.breakout
                ));
            } else if (result.volExpansion && i === currentExpansionStart) {
                annotations.push(createVolatilityLabel(
                    timestamp,
                    high,
                    result,
                    'EXPANSION',
                    VOLATILITY_EVENT_COLORS.expansion
                ));
            } else if (result.volCompression && i === currentCompressionStart) {
                annotations.push(createVolatilityLabel(
                    timestamp,
                    low,
                    result,
                    'COMPRESSION',
                    VOLATILITY_EVENT_COLORS.compression
                ));
            }
        }
    }

    // Handle final regimes/events
    if (currentRegime !== null && currentRegimeStart !== null) {
        const regimeEnd = volatilityResults.length - 1;
        if (regimeEnd >= currentRegimeStart) {
            createRegimeHighlight(
                volatilityResults.slice(currentRegimeStart, regimeEnd + 1),
                chartData,
                currentRegime,
                shapes,
                paddingPercent,
                opacity
            );
            regimeCount++;
        }
    }

    if (currentCompressionStart !== null) {
        const compressionEnd = volatilityResults.length - 1;
        if (compressionEnd >= currentCompressionStart) {
            createEventHighlight(
                volatilityResults.slice(currentCompressionStart, compressionEnd + 1),
                chartData,
                'compression',
                shapes,
                paddingPercent,
                opacity
            );
            compressionCount++;
        }
    }

    if (currentExpansionStart !== null) {
        const expansionEnd = volatilityResults.length - 1;
        if (expansionEnd >= currentExpansionStart) {
            createEventHighlight(
                volatilityResults.slice(currentExpansionStart, expansionEnd + 1),
                chartData,
                'expansion',
                shapes,
                paddingPercent,
                opacity
            );
            expansionCount++;
        }
    }

    if (currentBreakoutStart !== null) {
        const breakoutEnd = volatilityResults.length - 1;
        if (breakoutEnd >= currentBreakoutStart) {
            createEventHighlight(
                volatilityResults.slice(currentBreakoutStart, breakoutEnd + 1),
                chartData,
                'breakout',
                shapes,
                paddingPercent,
                opacity * 1.3
            );
            breakoutCount++;
        }
    }

    // Add shapes and annotations to chart layout
    chartLayout.shapes.push(...shapes);
    chartLayout.annotations.push(...annotations);

    return {
        count: regimeCount + compressionCount + expansionCount + breakoutCount,
        regimeCount,
        compressionCount,
        expansionCount,
        breakoutCount,
        shapes,
        annotations
    };
}

/**
 * Create a highlight rectangle for a volatility regime
 */
function createRegimeHighlight(results, chartData, regime, shapes, paddingPercent, opacity) {
    if (results.length === 0) return;

    const firstResult = results[0];
    const lastResult = results[results.length - 1];
    const startIndex = firstResult.index;
    const endIndex = lastResult.index;

    if (startIndex < 0 || endIndex >= chartData.x.length || startIndex > endIndex) {
        return;
    }

    const startTime = new Date(chartData.x[startIndex]);
    const endTime = new Date(chartData.x[endIndex]);

    // Get price range for the period
    const prices = chartData.close.slice(startIndex, endIndex + 1).filter(p => p != null);
    if (prices.length === 0) return;

    const minPrice = Math.min(...prices);
    const maxPrice = Math.max(...prices);
    const priceRange = maxPrice - minPrice;
    const padding = priceRange * (paddingPercent / 100) || (maxPrice * 0.01);

    const color = VOLATILITY_COLORS[regime] || VOLATILITY_COLORS.UNKNOWN;
    const borderColor = color.replace('0.20', '0.60').replace('0.15', '0.50').replace('0.25', '0.70');

    shapes.push({
        type: 'rect',
        xref: 'x',
        yref: 'y',
        x0: startTime,
        y0: minPrice - padding,
        x1: endTime,
        y1: maxPrice + padding,
        fillcolor: color,
        line: {
            color: borderColor,
            width: 1,
            dash: 'dot'
        },
        layer: 'below',
        name: `volatility-regime-${regime}-${startIndex}`,
        opacity: opacity
    });
}

/**
 * Create a highlight rectangle for a volatility event (compression/expansion/breakout)
 */
function createEventHighlight(results, chartData, eventType, shapes, paddingPercent, opacity) {
    if (results.length === 0) return;

    const firstResult = results[0];
    const lastResult = results[results.length - 1];
    const startIndex = firstResult.index;
    const endIndex = lastResult.index;

    if (startIndex < 0 || endIndex >= chartData.x.length || startIndex > endIndex) {
        return;
    }

    const startTime = new Date(chartData.x[startIndex]);
    const endTime = new Date(chartData.x[endIndex]);

    // Get price range for the period
    const highs = chartData.high.slice(startIndex, endIndex + 1).filter(h => h != null);
    const lows = chartData.low.slice(startIndex, endIndex + 1).filter(l => l != null);
    if (highs.length === 0 || lows.length === 0) return;

    const minPrice = Math.min(...lows);
    const maxPrice = Math.max(...highs);
    const priceRange = maxPrice - minPrice;
    const padding = priceRange * (paddingPercent / 100) || (maxPrice * 0.01);

    const color = VOLATILITY_EVENT_COLORS[eventType] || VOLATILITY_EVENT_COLORS.compression;
    const borderColor = color.replace('0.30', '0.80').replace('0.40', '0.90');

    shapes.push({
        type: 'rect',
        xref: 'x',
        yref: 'y',
        x0: startTime,
        y0: minPrice - padding,
        x1: endTime,
        y1: maxPrice + padding,
        fillcolor: color,
        line: {
            color: borderColor,
            width: 2,
            dash: 'solid'
        },
        layer: 'below',
        name: `volatility-${eventType}-${startIndex}`,
        opacity: opacity
    });
}

/**
 * Create a text label for volatility events
 */
function createVolatilityLabel(timestamp, price, result, labelText, color) {
    return {
        x: timestamp,
        y: price,
        text: labelText,
        showarrow: true,
        arrowhead: 2,
        arrowsize: 1,
        arrowwidth: 1.5,
        arrowcolor: color,
        ax: 0,
        ay: -30,
        xref: 'x',
        yref: 'y',
        xanchor: 'center',
        yanchor: 'bottom',
        font: {
            color: color,
            size: 11,
            family: 'Arial, sans-serif',
            weight: 'bold'
        },
        bgcolor: 'rgba(255, 255, 255, 0.85)',
        bordercolor: color,
        borderwidth: 1,
        borderpad: 3,
        name: `volatility-label-${result.index}`
    };
}

