/**
 * EMA Detection Rendering Module (D3.js Version - Optimized)
 * 
 * FEATURES:
 * - Viewport filtering (only renders visible data)
 * - Data joins (updates instead of recreate)
 * - Persistent on zoom/pan
 * - Smooth 60fps updates
 * - Memory efficient
 */

/**
 * Filter EMA data to visible viewport
 */
function filterVisibleEMAData(emaData, chartData, xScale) {
    if (!emaData || !chartData || !chartData.x) return { ema1: [], ema2: [] };
    
    const xDomain = xScale.domain();
    const xMin = xDomain[0].getTime();
    const xMax = xDomain[1].getTime();
    
    // Add margin to ensure smooth line at edges
    const xMarginMs = (xMax - xMin) * 0.05; // 5% margin
    
    const visibleEma1 = [];
    const visibleEma2 = [];
    
    for (let i = 0; i < chartData.x.length; i++) {
        const timestamp = new Date(chartData.x[i]);
        const timeMs = timestamp.getTime();
        
        // Include data within viewport + margin
        if (timeMs >= (xMin - xMarginMs) && timeMs <= (xMax + xMarginMs)) {
            if (emaData.ema1 && emaData.ema1[i] != null && !isNaN(emaData.ema1[i])) {
                visibleEma1.push({
                    timestamp: timestamp,
                    value: emaData.ema1[i],
                    index: i
                });
            }
            
            if (emaData.ema2 && emaData.ema2[i] != null && !isNaN(emaData.ema2[i])) {
                visibleEma2.push({
                    timestamp: timestamp,
                    value: emaData.ema2[i],
                    index: i
                });
            }
        }
    }
    
    return { ema1: visibleEma1, ema2: visibleEma2 };
}

/**
 * Optimized EMA rendering with data joins
 */
function renderEMAsD3Optimized(emaData, chartData, overlay, xScale, yScale, options = {}) {
    const {
        clearExisting = false,  // Changed: use updates instead
        showEMA_A = true,
        showEMA_B = true,
        viewportFilter = true   // NEW: Enable viewport filtering
    } = options;
    
    if (!emaData || (!emaData.ema1 && !emaData.ema2)) {
        // Clear if no data
        overlay.selectAll('.ema-layer').remove();
        return { count: 0 };
    }
    
    // Filter to visible data if enabled
    const visibleData = viewportFilter ? 
        filterVisibleEMAData(emaData, chartData, xScale) :
        {
            ema1: emaData.ema1 ? chartData.x.map((x, i) => ({
                timestamp: new Date(x),
                value: emaData.ema1[i],
                index: i
            })).filter(d => d.value != null && !isNaN(d.value)) : [],
            ema2: emaData.ema2 ? chartData.x.map((x, i) => ({
                timestamp: new Date(x),
                value: emaData.ema2[i],
                index: i
            })).filter(d => d.value != null && !isNaN(d.value)) : []
        };
    
    // Create or get EMA layer
    let emaLayer = overlay.select('.ema-layer');
    if (emaLayer.empty()) {
        emaLayer = overlay.append('g')
            .attr('class', 'ema-layer');
    }
    
    // Line generators
    const lineGenerator = d3.line()
        .x(d => xScale(d.timestamp))
        .y(d => yScale(d.value))
        .defined(d => d.value != null && !isNaN(d.value));
    
    // ========================================
    // RENDER EMA A (using data join)
    // ========================================
    if (showEMA_A && visibleData.ema1.length > 0) {
        // Use data join with single-element array
        const emaAPath = emaLayer.selectAll('.ema-line.ema-a')
            .data([visibleData.ema1], () => 'ema-a');
        
        // Exit
        emaAPath.exit().remove();
        
        // Enter + Update
        emaAPath.enter()
            .append('path')
            .attr('class', 'ema-line ema-a')
            .attr('fill', 'none')
            .attr('stroke', '#3b82f6')
            .attr('stroke-width', 2)
            .style('pointer-events', 'none')
            .merge(emaAPath)
            .attr('d', lineGenerator);
    } else {
        emaLayer.selectAll('.ema-line.ema-a').remove();
    }
    
    // ========================================
    // RENDER EMA B (using data join)
    // ========================================
    if (showEMA_B && visibleData.ema2.length > 0) {
        // Use data join with single-element array
        const emaBPath = emaLayer.selectAll('.ema-line.ema-b')
            .data([visibleData.ema2], () => 'ema-b');
        
        // Exit
        emaBPath.exit().remove();
        
        // Enter + Update
        emaBPath.enter()
            .append('path')
            .attr('class', 'ema-line ema-b')
            .attr('fill', 'none')
            .attr('stroke', '#f59e0b')
            .attr('stroke-width', 2)
            .style('pointer-events', 'none')
            .merge(emaBPath)
            .attr('d', lineGenerator);
    } else {
        emaLayer.selectAll('.ema-line.ema-b').remove();
    }
    
    return {
        count: (showEMA_A && visibleData.ema1.length > 0 ? 1 : 0) + 
               (showEMA_B && visibleData.ema2.length > 0 ? 1 : 0)
    };
}

/**
 * Setup auto-update for EMAs on zoom/pan
 */
function setupEMAAutoUpdate(emaData, chartData, overlay, xScale, yScale, zoom, options = {}) {
    // Store data
    let cachedEmaData = emaData;
    let cachedChartData = chartData;
    let cachedOptions = options;
    
    // Update function
    const update = () => {
        renderEMAsD3Optimized(cachedEmaData, cachedChartData, overlay, xScale, yScale, cachedOptions);
    };
    
    // Listen to zoom events
    zoom.on('zoom.emas', () => {
        // Use immediate update since EMAs are lightweight
        update();
    });
    
    // Initial render
    update();
    
    // Return controller
    return {
        update: () => update(),
        setData: (newEmaData, newChartData) => {
            cachedEmaData = newEmaData;
            if (newChartData) cachedChartData = newChartData;
            update();
        },
        setOptions: (newOptions) => {
            cachedOptions = { ...cachedOptions, ...newOptions };
            update();
        }
    };
}

/**
 * Backward compatible - works like old version
 */
function renderEMAsD3(emaData, chartData, overlay, xScale, yScale, options = {}) {
    return renderEMAsD3Optimized(emaData, chartData, overlay, xScale, yScale, options);
}

// Export
if (typeof window !== 'undefined') {
    window.renderEMAsD3 = renderEMAsD3;
    window.renderEMAsD3Optimized = renderEMAsD3Optimized;
    window.setupEMAAutoUpdate = setupEMAAutoUpdate;
}

if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        renderEMAsD3,
        renderEMAsD3Optimized,
        setupEMAAutoUpdate
    };
}
