/**
 * SMC Engine - Main Integration Module
 * Orchestrates all SMC renderers for the D3 chart with hybrid filtering
 */

const SMCEngine = (function () {
    'use strict';

    let initialized = false;
    let currentSymbol = null;
    let currentTimeframe = null;
    let candleCount = 200;

    let chartGroup = null;
    let xScale = null;
    let yScale = null;

    // Filter configuration
    let filterPreset = 'balanced';  // minimal, balanced, detailed, all
    let minConfidence = null;       // Override for min confidence
    let maxZones = null;            // Override for max zones per type

    // Cached data (all data before filtering - for frontend re-filtering)
    let cachedResponse = null;

    const visibility = {
        order_blocks: false,
        breaker_blocks: false,
        inducement: false,
        ote_zones: false
    };

    function init(config) {
        chartGroup = config.chartGroup;
        xScale = config.xScale;
        yScale = config.yScale;
        currentSymbol = config.symbol || 'BTCUSDT';
        currentTimeframe = config.timeframe || '1h';
        candleCount = config.candleCount || 200;
        filterPreset = config.filterPreset || 'balanced';

        OrderBlocksRenderer.init(chartGroup, xScale, yScale);
        BreakerBlocksRenderer.init(chartGroup, xScale, yScale);
        InducementRenderer.init(chartGroup, xScale, yScale);
        OTEZonesRenderer.init(chartGroup, xScale, yScale);

        initialized = true;
        console.log(`✅ SMCEngine initialized for ${currentSymbol} ${currentTimeframe} (filter: ${filterPreset})`);

        loadAnalysis();
    }

    async function loadAnalysis(periods) {
        if (!initialized) {
            console.warn('SMCEngine not initialized');
            return;
        }

        const numPeriods = periods || candleCount;

        try {
            console.log(`📊 Loading SMC for ${currentSymbol} ${currentTimeframe} (${numPeriods} candles, filter: ${filterPreset})...`);

            // Build API URL with filter params
            let url = `${window.BACKEND_API_BASE || 'http://127.0.0.1:8000'}/api/smc/annotations`;
            url += `?symbol=${currentSymbol}&timeframe=${currentTimeframe}&periods=${numPeriods}`;
            url += `&filter_preset=${filterPreset}`;
            if (minConfidence !== null) url += `&min_confidence=${minConfidence}`;
            if (maxZones !== null) url += `&max_zones=${maxZones}`;

            const response = await fetch(url);
            const result = await response.json();

            if (!result.success) {
                throw new Error(result.detail || 'Failed to load SMC data');
            }

            // Cache entire response for potential re-filtering
            cachedResponse = result;
            const data = result.data;

            // Render filtered data
            renderData(data);

            // Log filter stats
            console.log(`✅ SMC rendered:`, {
                filtered: result.filtered_counts,
                total: result.all_counts,
                excluded: result.filter_stats
            });

            window.dispatchEvent(new CustomEvent('smcLoaded', {
                detail: {
                    symbol: currentSymbol,
                    timeframe: currentTimeframe,
                    data,
                    filteredCounts: result.filtered_counts,
                    allCounts: result.all_counts,
                    filterConfig: result.filter_config
                }
            }));

        } catch (error) {
            console.error('Failed to load SMC:', error);
        }
    }

    function renderData(data) {
        if (visibility.order_blocks && data.order_blocks) {
            OrderBlocksRenderer.render(data.order_blocks);
        }
        if (visibility.breaker_blocks && data.breaker_blocks) {
            BreakerBlocksRenderer.render(data.breaker_blocks);
        }
        if (visibility.inducement && data.inducements) {
            InducementRenderer.render(data.inducements);
        }
        if (visibility.ote_zones && data.ote_zones) {
            OTEZonesRenderer.render(data.ote_zones);
        }
    }

    // Filter control methods
    function setFilterPreset(preset) {
        if (!['minimal', 'balanced', 'detailed', 'all'].includes(preset)) {
            console.warn('Invalid filter preset:', preset);
            return;
        }
        filterPreset = preset;
        minConfidence = null;  // Reset overrides
        maxZones = null;
        console.log(`🔧 Filter preset changed to: ${preset}`);
        loadAnalysis();
    }

    function setMinConfidence(value) {
        minConfidence = Math.max(0, Math.min(100, value));
        console.log(`🔧 Min confidence override: ${minConfidence}%`);
        loadAnalysis();
    }

    function setMaxZones(value) {
        maxZones = Math.max(0, value);
        console.log(`🔧 Max zones override: ${maxZones}`);
        loadAnalysis();
    }

    function setSymbol(symbol) {
        if (currentSymbol === symbol) return;
        currentSymbol = symbol;
        cachedResponse = null;
        loadAnalysis();
    }

    function setTimeframe(timeframe) {
        if (currentTimeframe === timeframe) return;
        currentTimeframe = timeframe;
        cachedResponse = null;
        loadAnalysis();
    }

    function updateScales(x, y) {
        if (!initialized) return;
        xScale = x;
        yScale = y;

        OrderBlocksRenderer.updateScales(x, y);
        BreakerBlocksRenderer.updateScales(x, y);
        InducementRenderer.updateScales(x, y);
        OTEZonesRenderer.updateScales(x, y);
    }

    function toggleLayer(layer, visible) {
        visibility[layer] = visible;

        switch (layer) {
            case 'order_blocks':
                OrderBlocksRenderer.toggle(visible);
                break;
            case 'breaker_blocks':
                BreakerBlocksRenderer.toggle(visible);
                break;
            case 'inducement':
                InducementRenderer.toggle(visible);
                break;
            case 'ote_zones':
                OTEZonesRenderer.toggle(visible);
                break;
        }
    }

    function clear() {
        OrderBlocksRenderer.clear();
        BreakerBlocksRenderer.clear();
        InducementRenderer.clear();
        OTEZonesRenderer.clear();
        cachedResponse = null;
    }

    function getState() {
        return {
            initialized,
            symbol: currentSymbol,
            timeframe: currentTimeframe,
            candleCount,
            filterPreset,
            minConfidence,
            maxZones,
            visibility: { ...visibility },
            cachedCounts: cachedResponse ? {
                filtered: cachedResponse.filtered_counts,
                all: cachedResponse.all_counts
            } : null
        };
    }

    function getFilterStats() {
        return cachedResponse ? {
            filterConfig: cachedResponse.filter_config,
            filtered: cachedResponse.filtered_counts,
            total: cachedResponse.all_counts,
            excluded: cachedResponse.filter_stats
        } : null;
    }

    return {
        init,
        loadAnalysis,
        setSymbol,
        setTimeframe,
        updateScales,
        toggleLayer,
        clear,
        getState,
        // Filter controls
        setFilterPreset,
        setMinConfidence,
        setMaxZones,
        getFilterStats
    };
})();

if (typeof module !== 'undefined' && module.exports) {
    module.exports = SMCEngine;
}
