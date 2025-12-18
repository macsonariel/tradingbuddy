/**
 * Volatility Detection Rendering Module (D3.js Version - Enhanced)
 * 
 * IMPROVEMENTS:
 * - Separate volatility panel (like volume/momentum)
 * - Background shading for regimes
 * - Squeeze indicators
 * - Breakout markers
 * - ATR line plot
 * - Percentile indicators
 * - Data joins for performance
 * - Viewport filtering
 * 
 * Version: 2.0 (Complete Rewrite)
 */

/**
 * Filter volatility data to visible viewport
 */
function filterVisibleVolatilityData(volatilityResults, chartData, xScale) {
    if (!volatilityResults || !chartData || !chartData.x) return [];
    
    const xDomain = xScale.domain();
    const xMin = xDomain[0].getTime();
    const xMax = xDomain[1].getTime();
    
    const xMarginMs = (xMax - xMin) * 0.05;
    
    return volatilityResults.filter(vol => {
        if (vol.index < 0 || vol.index >= chartData.x.length) return false;
        
        const timestamp = new Date(chartData.x[vol.index]);
        const timeMs = timestamp.getTime();
        
        return timeMs >= (xMin - xMarginMs) && timeMs <= (xMax + xMarginMs);
    });
}

/**
 * Render volatility analysis with complete visualization
 */
function renderVolatilityD3Optimized(volatilityResults, chartData, overlay, xScale, yScale, options = {}) {
    const {
        clearExisting = false,
        viewportFilter = true,
        showRegimeShading = true,
        showATRLine = true,
        showSqueezeMarkers = true,
        showBreakoutMarkers = true,
        panelHeight = 0.20  // 20% of chart
    } = options;
    
    if (!volatilityResults || volatilityResults.length === 0) {
        overlay.selectAll('.volatility-layer').remove();
        return { count: 0 };
    }
    
    // Filter to visible
    const visibleData = viewportFilter ?
        filterVisibleVolatilityData(volatilityResults, chartData, xScale) :
        volatilityResults;
    
    if (visibleData.length === 0) {
        overlay.selectAll('.volatility-layer').remove();
        return { count: 0 };
    }
    
    // Create or get layer
    let volatilityLayer = overlay.select('.volatility-layer');
    if (volatilityLayer.empty()) {
        volatilityLayer = overlay.append('g')
            .attr('class', 'volatility-layer');
    }
    
    // ========================================
    // SETUP VOLATILITY PANEL
    // ========================================
    const chartHeight = Math.abs(yScale.range()[0] - yScale.range()[1]);
    const chartBottom = Math.max(yScale.range()[0], yScale.range()[1]);
    const volPanelHeight = chartHeight * panelHeight;
    const volPanelTop = chartBottom - volPanelHeight;
    
    // Find ATR range for scaling
    const atrValues = visibleData
        .map(v => v.atrPct)
        .filter(v => v != null && !isNaN(v));
    
    if (atrValues.length === 0) {
        overlay.selectAll('.volatility-layer').remove();
        return { count: 0 };
    }
    
    const maxATR = Math.max(...atrValues);
    const minATR = Math.min(...atrValues);
    
    // ATR scale
    const atrScale = d3.scaleLinear()
        .domain([minATR * 0.9, maxATR * 1.1])
        .range([chartBottom, volPanelTop]);
    
    // ========================================
    // DRAW REGIME BACKGROUND SHADING
    // ========================================
    if (showRegimeShading) {
        // Group consecutive candles by regime
        const regimeRuns = [];
        let currentRun = null;
        
        visibleData.forEach((vol, idx) => {
            const regime = vol.volRegime || 'NORMAL_VOL';
            
            if (!currentRun || currentRun.regime !== regime) {
                if (currentRun) {
                    regimeRuns.push(currentRun);
                }
                currentRun = {
                    regime,
                    startIndex: vol.index,
                    endIndex: vol.index,
                    data: [vol]
                };
            } else {
                currentRun.endIndex = vol.index;
                currentRun.data.push(vol);
            }
        });
        
        if (currentRun) {
            regimeRuns.push(currentRun);
        }
        
        // Draw shading for each regime run
        const regimeShading = volatilityLayer.selectAll('.vol-regime-shade')
            .data(regimeRuns, d => `${d.startIndex}-${d.endIndex}`);
        
        regimeShading.exit().remove();
        
        regimeShading.enter()
            .append('rect')
            .attr('class', 'vol-regime-shade')
            .style('pointer-events', 'none')
            .merge(regimeShading)
            .attr('x', d => {
                const startTime = new Date(chartData.x[d.startIndex]);
                return xScale(startTime);
            })
            .attr('y', volPanelTop)
            .attr('width', d => {
                const startTime = new Date(chartData.x[d.startIndex]);
                const endTime = new Date(chartData.x[d.endIndex]);
                return Math.max(1, xScale(endTime) - xScale(startTime));
            })
            .attr('height', volPanelHeight)
            .attr('fill', d => {
                if (d.regime === 'LOW_VOL') return 'rgba(34, 197, 94, 0.1)';  // Green
                if (d.regime === 'HIGH_VOL') return 'rgba(239, 68, 68, 0.1)';  // Red
                return 'rgba(156, 163, 175, 0.05)';  // Gray
            });
    } else {
        volatilityLayer.selectAll('.vol-regime-shade').remove();
    }
    
    // ========================================
    // DRAW ATR LINE
    // ========================================
    if (showATRLine) {
        // Prepare data for line
        const atrLineData = visibleData
            .filter(v => v.atrPct != null && !isNaN(v.atrPct))
            .map(v => ({
                timestamp: new Date(chartData.x[v.index]),
                value: v.atrPct
            }));
        
        const lineGenerator = d3.line()
            .x(d => xScale(d.timestamp))
            .y(d => atrScale(d.value))
            .defined(d => d.value != null && !isNaN(d.value));
        
        const atrLine = volatilityLayer.selectAll('.vol-atr-line')
            .data([atrLineData]);
        
        atrLine.exit().remove();
        
        atrLine.enter()
            .append('path')
            .attr('class', 'vol-atr-line')
            .attr('fill', 'none')
            .attr('stroke', '#3b82f6')
            .attr('stroke-width', 2)
            .style('pointer-events', 'none')
            .merge(atrLine)
            .attr('d', lineGenerator);
    } else {
        volatilityLayer.selectAll('.vol-atr-line').remove();
    }
    
    // ========================================
    // DRAW SQUEEZE MARKERS
    // ========================================
    if (showSqueezeMarkers) {
        const squeezeData = visibleData.filter(v => v.squeeze);
        
        const squeezeMarkers = volatilityLayer.selectAll('.vol-squeeze')
            .data(squeezeData, d => d.index);
        
        squeezeMarkers.exit().remove();
        
        squeezeMarkers.enter()
            .append('circle')
            .attr('class', 'vol-squeeze')
            .attr('r', 4)
            .attr('fill', '#f59e0b')
            .attr('stroke', '#fff')
            .attr('stroke-width', 1)
            .style('pointer-events', 'none')
            .merge(squeezeMarkers)
            .attr('cx', d => xScale(new Date(chartData.x[d.index])))
            .attr('cy', volPanelTop + volPanelHeight / 2);
    } else {
        volatilityLayer.selectAll('.vol-squeeze').remove();
    }
    
    // ========================================
    // DRAW BREAKOUT MARKERS
    // ========================================
    if (showBreakoutMarkers) {
        const breakoutData = visibleData.filter(v => v.volatilityBreakout);
        
        const breakoutMarkers = volatilityLayer.selectAll('.vol-breakout')
            .data(breakoutData, d => d.index);
        
        breakoutMarkers.exit().remove();
        
        const breakoutEnter = breakoutMarkers.enter()
            .append('g')
            .attr('class', 'vol-breakout');
        
        // Arrow pointing up
        breakoutEnter.append('path')
            .attr('d', 'M 0,-8 L 4,0 L -4,0 Z')
            .attr('fill', '#ef4444')
            .attr('stroke', '#fff')
            .attr('stroke-width', 1);
        
        // Label
        breakoutEnter.append('text')
            .attr('y', -12)
            .attr('text-anchor', 'middle')
            .attr('fill', '#ef4444')
            .attr('font-size', 9)
            .attr('font-weight', 'bold')
            .text('BO');
        
        breakoutEnter.merge(breakoutMarkers)
            .attr('transform', d => {
                const x = xScale(new Date(chartData.x[d.index]));
                const y = volPanelTop - 10;
                return `translate(${x}, ${y})`;
            });
    } else {
        volatilityLayer.selectAll('.vol-breakout').remove();
    }
    
    // ========================================
    // DRAW REGIME LABELS
    // ========================================
    const currentRegime = visibleData[visibleData.length - 1];
    if (currentRegime) {
        const regimeLabel = volatilityLayer.selectAll('.vol-regime-label')
            .data([currentRegime]);
        
        regimeLabel.enter()
            .append('text')
            .attr('class', 'vol-regime-label')
            .attr('text-anchor', 'start')
            .attr('font-size', 11)
            .attr('font-weight', 'bold')
            .merge(regimeLabel)
            .attr('x', xScale.range()[0] + 5)
            .attr('y', volPanelTop + 15)
            .attr('fill', d => {
                if (d.volRegime === 'LOW_VOL') return '#22c55e';
                if (d.volRegime === 'HIGH_VOL') return '#ef4444';
                return '#9ca3af';
            })
            .text(d => {
                const regime = d.volRegime || 'NORMAL';
                const atr = d.atrPct ? (d.atrPct * 100).toFixed(2) + '%' : 'N/A';
                return `${regime} | ATR: ${atr}`;
            });
    }
    
    return {
        count: visibleData.length,
        currentRegime: currentRegime?.volRegime,
        squeeze: currentRegime?.squeeze,
        breakout: currentRegime?.volatilityBreakout
    };
}

/**
 * Setup auto-update for volatility on zoom/pan
 */
function setupVolatilityAutoUpdate(volatilityResults, chartData, overlay, xScale, yScale, zoom, options = {}) {
    let cachedResults = volatilityResults;
    let cachedChartData = chartData;
    let cachedOptions = options;
    
    const update = () => {
        renderVolatilityD3Optimized(
            cachedResults,
            cachedChartData,
            overlay,
            xScale,
            yScale,
            cachedOptions
        );
    };
    
    zoom.on('zoom.volatility', () => {
        update();
    });
    
    update();
    
    return {
        update: () => update(),
        setData: (newResults, newChartData) => {
            cachedResults = newResults;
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
 * Detect regime changes for alerts
 */
function detectRegimeChanges(volatilityResults) {
    if (!volatilityResults || volatilityResults.length < 2) {
        return [];
    }
    
    const changes = [];
    
    for (let i = 1; i < volatilityResults.length; i++) {
        const prev = volatilityResults[i - 1];
        const curr = volatilityResults[i];
        
        if (prev.volRegime !== curr.volRegime && 
            curr.volRegime !== 'UNKNOWN' && 
            prev.volRegime !== 'UNKNOWN') {
            changes.push({
                index: curr.index,
                from: prev.volRegime,
                to: curr.volRegime,
                timestamp: curr.timestamp
            });
        }
    }
    
    return changes;
}

/**
 * Find all squeezes in data
 */
function findSqueezes(volatilityResults) {
    if (!volatilityResults) return [];
    
    const squeezes = [];
    let inSqueeze = false;
    let squeezeStart = null;
    
    for (let i = 0; i < volatilityResults.length; i++) {
        const vol = volatilityResults[i];
        
        if (vol.squeeze && !inSqueeze) {
            // Squeeze started
            inSqueeze = true;
            squeezeStart = i;
        } else if (!vol.squeeze && inSqueeze) {
            // Squeeze ended
            inSqueeze = false;
            squeezes.push({
                startIndex: squeezeStart,
                endIndex: i - 1,
                duration: i - squeezeStart
            });
        }
    }
    
    // Handle ongoing squeeze
    if (inSqueeze) {
        squeezes.push({
            startIndex: squeezeStart,
            endIndex: volatilityResults.length - 1,
            duration: volatilityResults.length - squeezeStart,
            ongoing: true
        });
    }
    
    return squeezes;
}

/**
 * Backward compatible wrapper
 */
function renderVolatilityD3(volatilityResults, chartData, overlay, xScale, yScale, options = {}) {
    return renderVolatilityD3Optimized(volatilityResults, chartData, overlay, xScale, yScale, options);
}

// Export
if (typeof window !== 'undefined') {
    window.renderVolatilityD3 = renderVolatilityD3;
    window.renderVolatilityD3Optimized = renderVolatilityD3Optimized;
    window.setupVolatilityAutoUpdate = setupVolatilityAutoUpdate;
    window.detectRegimeChanges = detectRegimeChanges;
    window.findSqueezes = findSqueezes;
}

if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        renderVolatilityD3,
        renderVolatilityD3Optimized,
        setupVolatilityAutoUpdate,
        detectRegimeChanges,
        findSqueezes
    };
}
