/**
 * Price Action Engine - Main Integration Module
 * Orchestrates all renderers for the D3 chart
 */

const PriceActionEngine = (function () {
    'use strict';

    // State
    let initialized = false;
    let currentSymbol = null;
    let currentTimeframe = null;
    let autoRefresh = false;
    let refreshInterval = null;
    let candleCount = 300; // Default candle count - can be overridden

    // Chart references
    let chartGroup = null;
    let xScale = null;
    let yScale = null;

    // Visibility states
    const visibility = {
        swings: false,
        structure: false,
        ranges: false,
        liquidity: false,
        fvgs: false
    };

    // Importance filtering mode - when true, only shows importance-scored elements
    let importanceMode = false;
    let lastImportanceData = null;

    /**
     * Initialize the price action engine
     * @param {Object} config - Configuration
     */
    function init(config) {
        chartGroup = config.chartGroup;
        xScale = config.xScale;
        yScale = config.yScale;
        currentSymbol = config.symbol || 'BTCUSDT';
        currentTimeframe = config.timeframe || '1h';
        autoRefresh = config.autoRefresh || false;
        candleCount = config.candleCount || 300; // Use 300 candles by default

        // Initialize all renderers
        SwingsRenderer.init(chartGroup, xScale, yScale);
        StructureRenderer.init(chartGroup, xScale, yScale);
        RangesRenderer.init(chartGroup, xScale, yScale);
        LiquidityRenderer.init(chartGroup, xScale, yScale);

        initialized = true;
        console.log(`✅ PriceActionEngine initialized for ${currentSymbol} ${currentTimeframe} (${candleCount} candles)`);

        // Initial load - use importance mode if enabled
        if (importanceMode) {
            loadImportant();
        } else {
            loadAnalysis();
        }

        // Setup auto refresh
        if (autoRefresh) {
            startAutoRefresh();
        }
    }

    /**
     * Load and render analysis
     * @param {number} periods - Optional number of candles to analyze
     */
    async function loadAnalysis(periods) {
        if (!initialized) {
            console.warn('PriceActionEngine not initialized');
            return;
        }

        const numPeriods = periods || candleCount;

        try {
            console.log(`📊 Loading price action for ${currentSymbol} ${currentTimeframe} (${numPeriods} candles)...`);

            const data = await PriceActionAPI.getAnnotations(
                currentSymbol,
                currentTimeframe,
                numPeriods
            );

            // Render each module
            if (visibility.swings && data.swings) {
                SwingsRenderer.render(data.swings);
            }
            if (visibility.structure) {
                StructureRenderer.render(data);
            }
            if (visibility.ranges && data.ranges) {
                RangesRenderer.render(data.ranges);
            }
            // Render liquidity (pools, sweeps) OR just FVGs depending on visibility
            if (visibility.liquidity || visibility.fvgs) {
                // Pass data to LiquidityRenderer - it will render what's available
                LiquidityRenderer.render(data);
                // Toggle sublayers based on individual visibility
                LiquidityRenderer.togglePools(visibility.liquidity);
                LiquidityRenderer.toggleSweeps(visibility.liquidity);
                LiquidityRenderer.toggleFVGs(visibility.fvgs);
            }

            const counts = {
                swings: data.swings?.length || 0,
                breaks: data.structure_breaks?.length || 0,
                levels: data.protected_levels?.length || 0,
                pools: data.liquidity_pools?.length || 0,
                fvgs: data.fvgs?.length || 0
            };

            console.log(`✅ Price action rendered:`, counts);

            // Dispatch event
            window.dispatchEvent(new CustomEvent('priceActionLoaded', {
                detail: { symbol: currentSymbol, timeframe: currentTimeframe, data, counts }
            }));

        } catch (error) {
            console.error('Failed to load price action:', error);
        }
    }

    /**
     * Set candle count for analysis
     */
    function setCandleCount(count) {
        candleCount = count;
        loadAnalysis();
    }

    /**
     * Update symbol
     */
    function setSymbol(symbol) {
        if (currentSymbol === symbol) return;
        currentSymbol = symbol;
        loadAnalysis();
    }

    /**
     * Update timeframe
     */
    function setTimeframe(timeframe) {
        if (currentTimeframe === timeframe) return;
        currentTimeframe = timeframe;
        loadAnalysis();
    }

    /**
     * Update scales (call on zoom/pan) - just update positions, don't refetch
     */
    function updateScales(x, y) {
        if (!initialized) {
            console.log('[PriceActionEngine] updateScales - not initialized');
            return;
        }

        console.log('[PriceActionEngine] updateScales called');
        xScale = x;
        yScale = y;

        // Always update all renderers - they'll check their own cached data
        SwingsRenderer.updateScales(x, y);
        StructureRenderer.updateScales(x, y);
        RangesRenderer.updateScales(x, y);
        LiquidityRenderer.updateScales(x, y);
    }

    /**
     * Toggle layer visibility
     */
    function toggleLayer(layer, visible) {
        visibility[layer] = visible;

        switch (layer) {
            case 'swings':
                SwingsRenderer.toggle(visible);
                break;
            case 'structure':
                StructureRenderer.toggle(visible);
                break;
            case 'ranges':
                RangesRenderer.toggle(visible);
                break;
            case 'liquidity':
                LiquidityRenderer.toggle(visible);
                break;
            case 'fvgs':
                LiquidityRenderer.toggleFVGs(visible);
                break;
        }
    }

    /**
     * Start auto refresh
     */
    function startAutoRefresh(intervalMs = 60000) {
        if (refreshInterval) {
            clearInterval(refreshInterval);
        }
        refreshInterval = setInterval(loadAnalysis, intervalMs);
        autoRefresh = true;
    }

    /**
     * Stop auto refresh
     */
    function stopAutoRefresh() {
        if (refreshInterval) {
            clearInterval(refreshInterval);
            refreshInterval = null;
        }
        autoRefresh = false;
    }

    /**
     * Clear all
     */
    function clear() {
        SwingsRenderer.clear();
        StructureRenderer.clear();
        RangesRenderer.clear();
        LiquidityRenderer.clear();
    }

    /**
     * Get current state
     */
    function getState() {
        return {
            initialized,
            symbol: currentSymbol,
            timeframe: currentTimeframe,
            candleCount,
            autoRefresh,
            visibility: { ...visibility }
        };
    }

    /**
     * Print narrative to browser console
     * Shows a structured story of detected price action
     */
    async function printNarrative() {
        if (!initialized) {
            console.warn('PriceActionEngine not initialized');
            return;
        }

        try {
            const data = await PriceActionAPI.getAnnotations(
                currentSymbol,
                currentTimeframe,
                candleCount
            );

            console.log('%c📊 PRICE ACTION NARRATIVE', 'font-size: 16px; font-weight: bold; color: #3b82f6');
            console.log('═'.repeat(70));

            // Chart Info
            console.log('%c📈 CHART INFO', 'font-weight: bold; color: #22c55e');
            console.log(`   Symbol: ${currentSymbol}`);
            console.log(`   Timeframe: ${currentTimeframe}`);
            console.log(`   Candles Requested: ${candleCount}`);
            console.log(`   Candles Scanned: ${data.meta?.candle_count || candleCount}`);
            console.log(`   Current Price: ${data.meta?.current_price?.toFixed(2) || 'N/A'}`);
            console.log('─'.repeat(70));

            // Swings - FULL LIST
            if (data.swings && data.swings.length > 0) {
                const highs = data.swings.filter(s => s.kind === 'high');
                const lows = data.swings.filter(s => s.kind === 'low');
                const external = data.swings.filter(s => s.degree === 'external');
                const internal = data.swings.filter(s => s.degree === 'internal');

                console.log('%c🔄 SWING STRUCTURE', 'font-weight: bold; color: #f59e0b');
                console.log(`   Total: ${data.swings.length} | Highs: ${highs.length} | Lows: ${lows.length}`);
                console.log(`   External: ${external.length} | Internal: ${internal.length}`);
                console.log('');

                data.swings.forEach((s, i) => {
                    const type = s.kind === 'high' ? '⬆️ H' : '⬇️ L';
                    const deg = s.degree === 'external' ? 'EXT' : 'INT';
                    const label = s.label || '';
                    console.log(`   ${String(i + 1).padStart(2)}. ${type} @ ${s.price?.toFixed(2).padStart(10)} [${deg}] ${label}`);
                });
                console.log('─'.repeat(70));
            }

            // Structure Breaks - FULL LIST
            if (data.structure_breaks && data.structure_breaks.length > 0) {
                const bullish = data.structure_breaks.filter(b => b.direction === 'up');
                const bearish = data.structure_breaks.filter(b => b.direction === 'down');
                const bosBreaks = data.structure_breaks.filter(b => (b.break_type || b.type) === 'BOS');
                const chochBreaks = data.structure_breaks.filter(b => (b.break_type || b.type) === 'CHoCH');

                console.log('%c⚡ STRUCTURE BREAKS', 'font-weight: bold; color: #ef4444');
                console.log(`   Total: ${data.structure_breaks.length} | Bullish: ${bullish.length} | Bearish: ${bearish.length}`);
                console.log(`   BOS: ${bosBreaks.length} | CHoCH: ${chochBreaks.length}`);
                console.log('');

                data.structure_breaks.forEach((b, i) => {
                    const type = (b.break_type || b.type || 'BOS').padEnd(5);
                    const dir = b.direction === 'up' ? '↑ BULL' : '↓ BEAR';
                    console.log(`   ${String(i + 1).padStart(2)}. ${type} ${dir} @ ${b.break_price?.toFixed(2) || b.level?.toFixed(2)}`);
                });
                console.log('─'.repeat(70));
            }

            // Protected Levels
            if (data.protected_levels && data.protected_levels.length > 0) {
                const protHighs = data.protected_levels.filter(l => l.kind === 'high');
                const protLows = data.protected_levels.filter(l => l.kind === 'low');
                const broken = data.protected_levels.filter(l => l.broken);
                const active = data.protected_levels.filter(l => !l.broken);

                console.log('%c🛡️ PROTECTED LEVELS', 'font-weight: bold; color: #8b5cf6');
                console.log(`   Total: ${data.protected_levels.length} | Highs: ${protHighs.length} | Lows: ${protLows.length}`);
                console.log(`   Active: ${active.length} | Broken: ${broken.length}`);
                console.log('');

                data.protected_levels.forEach((l, i) => {
                    const type = l.kind === 'high' ? 'HIGH' : 'LOW ';
                    const status = l.broken ? '✗ BROKEN' : '✓ ACTIVE';
                    console.log(`   ${String(i + 1).padStart(2)}. ${type} @ ${l.price?.toFixed(2).padStart(10)} ${status}`);
                });
                console.log('─'.repeat(70));
            }

            // FVGs - FULL LIST
            if (data.fvgs && data.fvgs.length > 0) {
                const activeFvgs = data.fvgs.filter(f => !f.filled);
                const filledFvgs = data.fvgs.filter(f => f.filled);
                const bullishFvgs = data.fvgs.filter(f => f.direction === 'bullish');
                const bearishFvgs = data.fvgs.filter(f => f.direction === 'bearish');

                console.log('%c📦 FAIR VALUE GAPS', 'font-weight: bold; color: #06b6d4');
                console.log(`   Total: ${data.fvgs.length} | Bullish: ${bullishFvgs.length} | Bearish: ${bearishFvgs.length}`);
                console.log(`   Unfilled (Active): ${activeFvgs.length} | Filled (Mitigated): ${filledFvgs.length}`);
                console.log('');

                data.fvgs.forEach((f, i) => {
                    const dir = f.direction === 'bullish' ? '↑ BULL' : '↓ BEAR';
                    const status = f.filled ? '✗ FILLED' : '✓ ACTIVE';
                    const fillPct = f.fill_percentage ? ` (${f.fill_percentage.toFixed(0)}%)` : '';
                    console.log(`   ${String(i + 1).padStart(2)}. ${dir} ${f.low?.toFixed(2)} - ${f.high?.toFixed(2)} ${status}${fillPct}`);
                });
                console.log('─'.repeat(70));
            }

            // Liquidity Pools
            if (data.liquidity_pools && data.liquidity_pools.length > 0) {
                const activePools = data.liquidity_pools.filter(p => !p.swept);
                const sweptPools = data.liquidity_pools.filter(p => p.swept);

                console.log('%c💧 LIQUIDITY POOLS', 'font-weight: bold; color: #ec4899');
                console.log(`   Total: ${data.liquidity_pools.length} | Active: ${activePools.length} | Swept: ${sweptPools.length}`);
                console.log('');

                data.liquidity_pools.forEach((p, i) => {
                    const type = (p.type === 'high' ? 'BUY-SIDE ' : 'SELL-SIDE');
                    const status = p.swept ? '✓ SWEPT' : '⏳ ACTIVE';
                    console.log(`   ${String(i + 1).padStart(2)}. ${type} @ ${p.price?.toFixed(2).padStart(10)} ${status}`);
                });
                console.log('─'.repeat(70));
            }

            // Ranges
            if (data.ranges && data.ranges.length > 0) {
                const activeRanges = data.ranges.filter(r => r.active);
                const brokenRanges = data.ranges.filter(r => !r.active);

                console.log('%c📊 RANGES', 'font-weight: bold; color: #14b8a6');
                console.log(`   Total: ${data.ranges.length} | Active: ${activeRanges.length} | Broken: ${brokenRanges.length}`);
                console.log('');

                data.ranges.forEach((r, i) => {
                    const status = r.active ? '✓ ACTIVE' : '✗ BROKEN';
                    console.log(`   ${String(i + 1).padStart(2)}. ${r.low?.toFixed(2)} - ${r.high?.toFixed(2)} ${status}`);
                });
                console.log('─'.repeat(70));
            }

            // Summary Statistics
            console.log('%c📋 SUMMARY', 'font-weight: bold; color: #10b981');
            console.log('═'.repeat(70));

            const swingHighs = data.swings?.filter(s => s.kind === 'high').length || 0;
            const swingLows = data.swings?.filter(s => s.kind === 'low').length || 0;
            const bullBreaks = data.structure_breaks?.filter(b => b.direction === 'up').length || 0;
            const bearBreaks = data.structure_breaks?.filter(b => b.direction === 'down').length || 0;
            const activeFvgs = data.fvgs?.filter(f => !f.filled).length || 0;
            const filledFvgs = data.fvgs?.filter(f => f.filled).length || 0;

            console.log(`   Swings: ${data.swings?.length || 0} total (${swingHighs} highs, ${swingLows} lows)`);
            console.log(`   Structure Breaks: ${data.structure_breaks?.length || 0} total (${bullBreaks} bullish, ${bearBreaks} bearish)`);
            console.log(`   FVGs: ${data.fvgs?.length || 0} total (${activeFvgs} active, ${filledFvgs} filled)`);
            console.log(`   Liquidity Pools: ${data.liquidity_pools?.length || 0} total`);
            console.log(`   Ranges: ${data.ranges?.length || 0} total`);
            console.log(`   Protected Levels: ${data.protected_levels?.length || 0} total`);

            console.log('═'.repeat(70));
            console.log('%c✅ End of Price Action Narrative', 'color: #6b7280; font-style: italic');

            return data;

        } catch (error) {
            console.error('Failed to generate narrative:', error);
        }
    }

    /**
     * Load importance-filtered analysis (only important elements)
     * Uses the 8-layer pipeline with importance scoring
     */
    async function loadImportant(periods) {
        if (!initialized) {
            console.warn('PriceActionEngine not initialized');
            return;
        }

        const numPeriods = periods || candleCount;

        try {
            console.log(`🎯 Loading IMPORTANCE-FILTERED analysis for ${currentSymbol} ${currentTimeframe}...`);

            const data = await PriceActionAPI.getImportant(
                currentSymbol,
                currentTimeframe,
                numPeriods
            );

            lastImportanceData = data;

            // Clear existing drawings first
            clear();

            // IMPORTANCE MODE: Draw ALL important elements (bypass visibility settings)
            // Swings
            if (data.swings && data.swings.length > 0) {
                console.log(`   🔵 Drawing ${data.swings.length} important swings`);
                SwingsRenderer.render(data.swings);
            }

            // Structure (BOS, CHoCH, Protected Levels)
            // StructureRenderer expects structure_breaks with: id, type, direction, timestamp, level
            // Merge CHoCH into structure_breaks since renderer treats them the same
            const allBreaks = [
                ...(data.structure_breaks || []).map(b => ({
                    id: b.id,
                    type: b.type?.includes('↑') ? 'BOS' : b.type?.includes('↓') ? 'BOS' : 'BOS',
                    direction: b.direction,
                    timestamp: b.break_timestamp,
                    level: b.break_price,
                    break_price: b.break_price,
                    strength: 0.8,
                })),
                ...(data.character_changes || []).map(c => ({
                    id: c.id,
                    type: 'CHoCH',
                    direction: c.direction,
                    timestamp: c.break_timestamp,
                    level: c.break_price,
                    break_price: c.break_price,
                    strength: 1.0,
                }))
            ];

            // Protected levels need: id, kind, price, timestamp
            const protectedLevels = (data.protected_levels || []).map(p => ({
                id: p.id,
                kind: p.kind,
                price: p.price,
                timestamp: p.timestamp,
                broken: false,
            }));

            const structureData = {
                structure_breaks: allBreaks,
                protected_levels: protectedLevels,
            };

            const structureCount = allBreaks.length + protectedLevels.length;
            if (structureCount > 0) {
                console.log(`   🔵 Drawing ${structureCount} structure elements (${allBreaks.length} breaks, ${protectedLevels.length} levels)`);
                StructureRenderer.render(structureData);
            }

            // FVGs
            if (data.fvgs && data.fvgs.length > 0) {
                console.log(`   🔵 Drawing ${data.fvgs.length} important FVGs`);
                LiquidityRenderer.render({ fvgs: data.fvgs });
                LiquidityRenderer.toggleFVGs(true);
            }

            // ═══════════════════════════════════════════════════════════════════════
            // FULL ANALYSIS OUTPUT
            // ═══════════════════════════════════════════════════════════════════════
            console.log('\n');
            console.log('%c' + '═'.repeat(70), 'color: #8b5cf6');
            console.log('%c            🎯 8-LAYER PIPELINE - IMPORTANCE SCORING', 'color: #8b5cf6; font-weight: bold; font-size: 14px');
            console.log('%c' + '═'.repeat(70), 'color: #8b5cf6');

            // 🔮 MARKET STATE
            const state = data.state || {};
            console.log('\n%c🔮 MARKET STATE', 'color: #f59e0b; font-weight: bold');
            console.log(`   ⚡ State:      ${state.market_state || 'N/A'}`);
            console.log(`   ${state.market_bias === 'BULLISH' ? '🟢' : state.market_bias === 'BEARISH' ? '🔴' : '⚪'} Bias:       ${state.market_bias || 'N/A'}`);
            console.log(`   📊 Phase:      ${state.market_phase || 'N/A'}`);
            console.log(`   🎯 Confidence: ${state.confidence || 0}%`);
            console.log(`   💬 Reason:     ${state.reason || 'N/A'}`);

            // 🦴 STRUCTURE SKELETON
            const skeleton = data.skeleton || {};
            console.log('\n%c🦴 STRUCTURE SKELETON', 'color: #22c55e; font-weight: bold');
            console.log(`   External High:     ${skeleton.external_high?.toLocaleString() || 'N/A'}`);
            console.log(`   External Low:      ${skeleton.external_low?.toLocaleString() || 'N/A'}`);
            if (skeleton.premium_zone) {
                console.log(`   Premium Zone:      ${skeleton.premium_zone[0]?.toLocaleString()} - ${skeleton.premium_zone[1]?.toLocaleString()}`);
            }
            if (skeleton.discount_zone) {
                console.log(`   Discount Zone:     ${skeleton.discount_zone[0]?.toLocaleString()} - ${skeleton.discount_zone[1]?.toLocaleString()}`);
            }

            // 📍 CURRENT PRICE & SECTION
            const currentSection = data.current_section || {};
            const currentPrice = data.current_price;
            console.log('\n%c📍 CURRENT CONTEXT', 'color: #ec4899; font-weight: bold');
            if (currentPrice) {
                // Determine where price is relative to skeleton
                let priceZone = 'equilibrium';
                if (skeleton.premium_zone && currentPrice >= skeleton.premium_zone[0]) {
                    priceZone = '🔴 PREMIUM (expensive)';
                } else if (skeleton.discount_zone && currentPrice <= skeleton.discount_zone[1]) {
                    priceZone = '🟢 DISCOUNT (cheap)';
                } else {
                    priceZone = '⚪ EQUILIBRIUM';
                }
                console.log(`   💰 Current Price:  ${currentPrice.toLocaleString()}`);
                console.log(`   📍 Price Zone:     ${priceZone}`);
            }
            if (currentSection.section_type) {
                const dirEmoji = currentSection.direction === 'bullish' ? '🟢' : currentSection.direction === 'bearish' ? '🔴' : '⚪';
                console.log(`   📑 Section Type:   ${currentSection.section_type}`);
                console.log(`   ${dirEmoji} Direction:     ${currentSection.direction || 'N/A'}`);
                console.log(`   📈 Momentum:       ${currentSection.momentum || 'N/A'}`);
            }

            // 📊 FILTERING SUMMARY
            const summary = data.summary || {};
            console.log('\n%c📊 FILTERING SUMMARY', 'color: #3b82f6; font-weight: bold');
            console.log(`   Total Detected:    ${summary.total_included + summary.total_excluded}`);
            console.log(`   ✅ Included:        ${summary.total_included}`);
            console.log(`   ❌ Filtered Out:    ${summary.total_excluded} (${Math.round(summary.total_excluded / (summary.total_included + summary.total_excluded) * 100)}% reduction)`);

            // ⭐ IMPORTANT ELEMENTS
            console.log('\n%c⭐ IMPORTANT ELEMENTS (Ranked by Score)', 'color: #f59e0b; font-weight: bold');

            // Group by priority
            const allElements = [
                ...(data.swings || []).map(s => ({ ...s, _category: 'swing' })),
                ...(data.structure_breaks || []).map(b => ({ ...b, _category: 'bos' })),
                ...(data.character_changes || []).map(c => ({ ...c, _category: 'choch' })),
                ...(data.protected_levels || []).map(p => ({ ...p, _category: 'protected' })),
                ...(data.fvgs || []).map(f => ({ ...f, _category: 'fvg' })),
            ].sort((a, b) => (b.importance_score || 0) - (a.importance_score || 0));

            // Critical (80+)
            const critical = allElements.filter(e => e.importance_score >= 80);
            if (critical.length > 0) {
                console.log('\n   %c🔥 CRITICAL:', 'color: #ef4444; font-weight: bold');
                critical.forEach(e => {
                    console.log(`      [${e.importance_score?.toFixed(1)}] ${e._category.toUpperCase()}`);
                    console.log(`           ${e.explanation || ''}`);
                });
            }

            // High (60-80)
            const high = allElements.filter(e => e.importance_score >= 60 && e.importance_score < 80);
            if (high.length > 0) {
                console.log('\n   %c⚡ HIGH:', 'color: #f59e0b; font-weight: bold');
                high.forEach(e => {
                    console.log(`      [${e.importance_score?.toFixed(1)}] ${e._category.toUpperCase()}`);
                    console.log(`           ${e.explanation || ''}`);
                });
            }

            // Medium (40-60)
            const medium = allElements.filter(e => e.importance_score >= 40 && e.importance_score < 60);
            if (medium.length > 0) {
                console.log('\n   %c📊 MEDIUM:', 'color: #3b82f6; font-weight: bold');
                medium.forEach(e => {
                    console.log(`      [${e.importance_score?.toFixed(1)}] ${e._category.toUpperCase()}`);
                    console.log(`           ${e.explanation || ''}`);
                });
            }

            // Low (20-40)
            const low = allElements.filter(e => e.importance_score >= 20 && e.importance_score < 40);
            if (low.length > 0) {
                console.log('\n   %c💤 LOW:', 'color: #6b7280');
                low.forEach(e => {
                    console.log(`      [${e.importance_score?.toFixed(1)}] ${e._category}`);
                });
            }

            console.log('\n%c' + '═'.repeat(70), 'color: #8b5cf6');
            console.log('%c✅ Chart updated with importance-filtered elements', 'color: #22c55e; font-style: italic');
            console.log('\n');

            // Dispatch event
            window.dispatchEvent(new CustomEvent('importanceLoaded', {
                detail: {
                    symbol: currentSymbol,
                    timeframe: currentTimeframe,
                    data,
                    mode: 'importance',
                    state: data.state,
                }
            }));

        } catch (error) {
            console.error('Failed to load importance-filtered analysis:', error);
        }
    }

    /**
     * Toggle importance mode
     * @param {boolean} enabled - Enable importance filtering
     */
    function setImportanceMode(enabled) {
        importanceMode = enabled;
        console.log(`🎯 Importance mode: ${enabled ? 'ON' : 'OFF'}`);

        // Reload with appropriate mode
        if (enabled) {
            loadImportant();
        } else {
            loadAnalysis();
        }
    }

    /**
     * Get current importance mode state
     */
    function getImportanceMode() {
        return importanceMode;
    }

    /**
     * Get last importance data (for debugging)
     */
    function getLastImportanceData() {
        return lastImportanceData;
    }

    // Public API
    return {
        init,
        loadAnalysis,
        loadImportant,
        setImportanceMode,
        getImportanceMode,
        getLastImportanceData,
        setCandleCount,
        setSymbol,
        setTimeframe,
        updateScales,
        toggleLayer,
        startAutoRefresh,
        stopAutoRefresh,
        clear,
        getState,
        printNarrative
    };
})();

// Export
if (typeof module !== 'undefined' && module.exports) {
    module.exports = PriceActionEngine;
}
