/**
 * Console Print Utilities - Web Console Functions
 * 
 * Usage from browser console:
 *   ConsolePrint.core()      - Print core analysis
 *   ConsolePrint.priceAction() - Print price action
 *   ConsolePrint.smc()       - Print SMC analysis
 *   ConsolePrint.all()       - Print all three
 */

const ConsolePrint = (function () {
    'use strict';

    // Helper to get current chart state
    function getChartParams() {
        // Try to get from chart state
        if (window.chart && window.chart.selectedSymbol) {
            return {
                symbol: window.chart.selectedSymbol,
                timeframe: window.chart.selectedTimeframe || '1h',
                periods: 100
            };
        }
        // Fallback defaults
        return {
            symbol: window.currentSymbol || 'BTCUSDT',
            timeframe: window.currentTimeframe || '1h',
            periods: 100
        };
    }

    /**
     * Print Core Analysis (neutral terminology)
     */
    async function printCore(symbol, timeframe, periods) {
        const params = { ...getChartParams(), ...(symbol && { symbol }), ...(timeframe && { timeframe }), ...(periods && { periods }) };

        console.log('\n');
        console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #3b82f6');
        console.log('%c                        📊 CORE MARKET STRUCTURE                       ', 'font-size: 16px; font-weight: bold; color: #3b82f6; background: #1e293b; padding: 4px;');
        console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #3b82f6');

        try {
            const response = await fetch(`/api/core/analyze?symbol=${params.symbol}&timeframe=${params.timeframe}&periods=${params.periods}`);
            const result = await response.json();
            const data = result.data;

            if (!data) {
                console.error('❌ No data returned from API');
                return null;
            }

            // Chart Info
            console.log('%c\n📈 CHART INFO', 'font-weight: bold; color: #22c55e');
            console.log(`   Symbol:        ${params.symbol}`);
            console.log(`   Timeframe:     ${params.timeframe}`);
            console.log(`   Current Price: ${data.current_price?.toLocaleString() || 'N/A'}`);
            console.log(`   Bias:          ${data.bias?.toUpperCase() || 'NEUTRAL'}`);

            // Structural Box
            console.log('%c\n📦 STRUCTURAL BOX', 'font-weight: bold; color: #f59e0b');
            if (data.external_high) {
                console.log(`   External High: ${data.external_high.price?.toLocaleString()}`);
            } else {
                console.log('   External High: Not detected');
            }
            if (data.external_low) {
                console.log(`   External Low:  ${data.external_low.price?.toLocaleString()}`);
            } else {
                console.log('   External Low:  Not detected');
            }

            // Swings - DETAILED
            console.log('%c\n🔄 SWINGS', 'font-weight: bold; color: #8b5cf6');
            const allSwings = data.swings || [];
            const extSwings = allSwings.filter(s => s.degree === 'external');
            const intSwings = allSwings.filter(s => s.degree === 'internal');
            const highSwings = allSwings.filter(s => s.kind === 'high');
            const lowSwings = allSwings.filter(s => s.kind === 'low');

            console.log(`   Total: ${allSwings.length}`);
            console.log(`   ⬆️ Highs: ${highSwings.length} | ⬇️ Lows: ${lowSwings.length}`);
            console.log(`   External: ${extSwings.length} | Internal: ${intSwings.length}`);

            if (extSwings.length > 0) {
                console.log('\n   🔥 External Swings (Key Structure):');
                extSwings.forEach(s => {
                    const type = s.kind === 'high' ? '⬆️ High' : '⬇️ Low';
                    const label = s.label ? ` [${s.label}]` : '';
                    console.log(`      ${type} @ ${s.price?.toFixed(2)}${label}`);
                });
            }

            // Structure Events - DETAILED WITH LISTS
            console.log('%c\n📐 STRUCTURE EVENTS', 'font-weight: bold; color: #ef4444');

            const sbBullish = data.structure_breaks?.filter(sb => sb.direction === 'up') || [];
            const sbBearish = data.structure_breaks?.filter(sb => sb.direction === 'down') || [];
            console.log(`   Structure Breaks: ${data.structure_breaks?.length || 0}`);
            console.log(`   🟢 Bullish BOS: ${sbBullish.length}`);
            console.log(`   🔴 Bearish BOS: ${sbBearish.length}`);

            if (sbBullish.length > 0) {
                console.log('\n   🟢 Bullish Structure Breaks:');
                sbBullish.slice(-3).forEach(sb => {
                    console.log(`      ↑ BOS @ ${sb.break_price?.toFixed(2)}`);
                });
            }
            if (sbBearish.length > 0) {
                console.log('\n   🔴 Bearish Structure Breaks:');
                sbBearish.slice(-3).forEach(sb => {
                    console.log(`      ↓ BOS @ ${sb.break_price?.toFixed(2)}`);
                });
            }

            const ccBullish = data.character_changes?.filter(cc => cc.direction === 'up') || [];
            const ccBearish = data.character_changes?.filter(cc => cc.direction === 'down') || [];
            console.log(`\n   Character Changes: ${data.character_changes?.length || 0}`);
            console.log(`   🟢 Bullish CHoCH: ${ccBullish.length}`);
            console.log(`   🔴 Bearish CHoCH: ${ccBearish.length}`);

            // Legs - DETAILED
            console.log('%c\n🦵 LEGS', 'font-weight: bold; color: #06b6d4');
            const allLegs = data.legs || [];
            const impulseLegs = allLegs.filter(l => l.leg_type === 'impulse');
            const correctiveLegs = allLegs.filter(l => l.leg_type === 'corrective');
            const bullishLegs = allLegs.filter(l => l.direction === 'up' || l.direction === 'bullish');
            const bearishLegs = allLegs.filter(l => l.direction === 'down' || l.direction === 'bearish');

            console.log(`   Total: ${allLegs.length}`);
            console.log(`   ⚡ Impulse: ${impulseLegs.length} | 〰️ Corrective: ${correctiveLegs.length}`);
            console.log(`   🟢 Bullish: ${bullishLegs.length} | 🔴 Bearish: ${bearishLegs.length}`);

            // FVGs - DETAILED WITH HISTORICAL
            console.log('%c\n📊 FAIR VALUE GAPS', 'font-weight: bold; color: #ec4899');
            const allFvgs = data.fair_value_gaps || [];
            const unfilledFvgs = allFvgs.filter(f => !f.filled);
            const filledFvgs = allFvgs.filter(f => f.filled);
            const bullishFvg = allFvgs.filter(f => f.direction === 'bullish');
            const bearishFvg = allFvgs.filter(f => f.direction === 'bearish');
            const freshBullishFvg = unfilledFvgs.filter(f => f.direction === 'bullish');
            const freshBearishFvg = unfilledFvgs.filter(f => f.direction === 'bearish');

            console.log(`   Total: ${allFvgs.length} | Unfilled: ${unfilledFvgs.length} | Filled: ${filledFvgs.length}`);
            console.log(`   🟢 Bullish FVGs: ${bullishFvg.length} (Unfilled: ${freshBullishFvg.length})`);
            console.log(`   🔴 Bearish FVGs: ${bearishFvg.length} (Unfilled: ${freshBearishFvg.length})`);

            if (freshBullishFvg.length > 0) {
                console.log('\n   💎 Unfilled Bullish FVGs:');
                freshBullishFvg.slice(-3).forEach(f => {
                    console.log(`      🟢 ${f.low?.toFixed(2)} - ${f.high?.toFixed(2)}`);
                });
            }
            if (freshBearishFvg.length > 0) {
                console.log('\n   💎 Unfilled Bearish FVGs:');
                freshBearishFvg.slice(-3).forEach(f => {
                    console.log(`      🔴 ${f.low?.toFixed(2)} - ${f.high?.toFixed(2)}`);
                });
            }

            // Historical FVGs
            if (filledFvgs.length > 0) {
                console.log('\n   📜 Historical (Filled):');
                const filledBull = filledFvgs.filter(f => f.direction === 'bullish').length;
                const filledBear = filledFvgs.filter(f => f.direction === 'bearish').length;
                console.log(`      ⚪ ${filledBull} bullish FVGs filled`);
                console.log(`      ⚪ ${filledBear} bearish FVGs filled`);
            }

            // Protected Levels
            console.log('%c\n🛡️ PROTECTED LEVELS', 'font-weight: bold; color: #14b8a6');
            const allLevels = data.protected_levels || [];
            const activeLevels = allLevels.filter(l => !l.broken);
            const brokenLevels = allLevels.filter(l => l.broken);
            const protHighs = allLevels.filter(l => l.kind === 'high');
            const protLows = allLevels.filter(l => l.kind === 'low');

            console.log(`   Total: ${allLevels.length} | Active: ${activeLevels.length} | Broken: ${brokenLevels.length}`);
            console.log(`   Protected Highs: ${protHighs.length} | Protected Lows: ${protLows.length}`);

            if (activeLevels.length > 0) {
                console.log('\n   🔥 Active Protected Levels:');
                activeLevels.forEach(l => {
                    const type = l.kind === 'high' ? '↑ High' : '↓ Low';
                    console.log(`      ${type} @ ${l.price?.toFixed(2)}`);
                });
            }

            if (brokenLevels.length > 0) {
                console.log('\n   📜 Historical (Broken):');
                console.log(`      ⚪ ${brokenLevels.filter(l => l.kind === 'high').length} highs broken`);
                console.log(`      ⚪ ${brokenLevels.filter(l => l.kind === 'low').length} lows broken`);
            }

            // Liquidity  
            console.log('%c\n💧 LIQUIDITY', 'font-weight: bold; color: #a855f7');
            const allPools = data.liquidity_pools || [];
            const allSweeps = data.recent_sweeps || [];
            console.log(`   Pools: ${allPools.length} | Recent Sweeps: ${allSweeps.length}`);

            // Summary - ACTIVE
            console.log('%c\n📋 ACTIVE CORE SUMMARY', 'font-weight: bold; color: #22c55e');
            const summaryItems = [];
            if (extSwings.length > 0) summaryItems.push(`🔄 ${extSwings.length} external swings`);
            if (sbBullish.length > 0) summaryItems.push(`🟢 ${sbBullish.length} bullish BOS`);
            if (sbBearish.length > 0) summaryItems.push(`🔴 ${sbBearish.length} bearish BOS`);
            if (unfilledFvgs.length > 0) summaryItems.push(`📊 ${unfilledFvgs.length} unfilled FVGs`);
            if (activeLevels.length > 0) summaryItems.push(`🛡️ ${activeLevels.length} protected levels`);

            if (summaryItems.length > 0) {
                summaryItems.forEach(item => console.log(`   ${item}`));
            } else {
                console.log('   No active setups');
            }

            // Summary - HISTORICAL
            console.log('%c\n📜 HISTORICAL CORE SUMMARY', 'font-weight: bold; color: #6b7280');
            const historyItems = [];
            if (filledFvgs.length > 0) historyItems.push(`⚪ ${filledFvgs.length} FVGs filled`);
            if (brokenLevels.length > 0) historyItems.push(`⚪ ${brokenLevels.length} levels broken`);

            if (historyItems.length > 0) {
                historyItems.forEach(item => console.log(`   ${item}`));
            } else {
                console.log('   No historical data');
            }

            console.log('%c\n═══════════════════════════════════════════════════════════════════════', 'color: #3b82f6');

            return data;
        } catch (error) {
            console.error('❌ Error fetching core analysis:', error);
            console.log('%c💡 Tip: Make sure the /api/core/analyze endpoint exists', 'color: #f59e0b');
            return null;
        }
    }

    /**
     * Print Price Action Analysis
     */
    async function printPriceAction(symbol, timeframe, periods) {
        const params = { ...getChartParams(), ...(symbol && { symbol }), ...(timeframe && { timeframe }), ...(periods && { periods }) };

        console.log('\n');
        console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #22c55e');
        console.log('%c                        📈 PRICE ACTION ANALYSIS                       ', 'font-size: 16px; font-weight: bold; color: #22c55e; background: #1e293b; padding: 4px;');
        console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #22c55e');

        try {
            const response = await fetch(`/api/price-action/annotations?symbol=${params.symbol}&timeframe=${params.timeframe}&periods=${params.periods}`);
            const result = await response.json();
            const data = result.data || result;

            if (!data) {
                console.error('❌ No data returned from API');
                return null;
            }

            // Chart Info
            console.log('%c\n📊 CHART INFO', 'font-weight: bold; color: #22c55e');
            console.log(`   Symbol:        ${params.symbol}`);
            console.log(`   Timeframe:     ${params.timeframe}`);
            console.log(`   Current Price: ${data.meta?.current_price?.toLocaleString() || 'N/A'}`);

            // Swings - DETAILED
            console.log('%c\n🔄 SWING STRUCTURE', 'font-weight: bold; color: #f59e0b');
            const allSwings = data.swings || [];
            const highs = allSwings.filter(s => s.kind === 'high');
            const lows = allSwings.filter(s => s.kind === 'low');
            const ext = allSwings.filter(s => s.degree === 'external');
            const int = allSwings.filter(s => s.degree === 'internal');

            console.log(`   Total: ${allSwings.length}`);
            console.log(`   ⬆️ Highs: ${highs.length} | ⬇️ Lows: ${lows.length}`);
            console.log(`   External: ${ext.length} | Internal: ${int.length}`);

            if (ext.length > 0) {
                console.log('\n   🔥 External Swings (Key Structure):');
                ext.forEach(s => {
                    const type = s.kind === 'high' ? '⬆️ High' : '⬇️ Low';
                    const label = s.label ? ` [${s.label}]` : '';
                    console.log(`      ${type} @ ${s.price?.toFixed(2)}${label}`);
                });
            }

            if (int.length > 0) {
                console.log(`\n   📜 Internal Swings: ${int.length} (within structure)`);
            }

            // Structure Breaks - DETAILED WITH LISTS
            console.log('%c\n⚡ STRUCTURE BREAKS', 'font-weight: bold; color: #ef4444');
            const allBreaks = data.structure_breaks || [];
            const bullishBreaks = allBreaks.filter(sb => sb.direction === 'up');
            const bearishBreaks = allBreaks.filter(sb => sb.direction === 'down');

            console.log(`   Total: ${allBreaks.length}`);
            console.log(`   🟢 Bullish BOS: ${bullishBreaks.length}`);
            console.log(`   🔴 Bearish BOS: ${bearishBreaks.length}`);

            if (bullishBreaks.length > 0) {
                console.log('\n   🟢 Bullish Structure Breaks:');
                bullishBreaks.slice(-3).forEach(sb => {
                    console.log(`      ↑ BOS @ ${sb.break_price?.toFixed(2) || sb.level?.toFixed(2)}`);
                });
            }
            if (bearishBreaks.length > 0) {
                console.log('\n   🔴 Bearish Structure Breaks:');
                bearishBreaks.slice(-3).forEach(sb => {
                    console.log(`      ↓ BOS @ ${sb.break_price?.toFixed(2) || sb.level?.toFixed(2)}`);
                });
            }

            // Protected Levels - DETAILED
            console.log('%c\n🛡️ PROTECTED LEVELS', 'font-weight: bold; color: #8b5cf6');
            const allLevels = data.protected_levels || [];
            const activeLevels = allLevels.filter(l => !l.broken);
            const brokenLevels = allLevels.filter(l => l.broken);
            const protHighs = allLevels.filter(l => l.kind === 'high');
            const protLows = allLevels.filter(l => l.kind === 'low');

            console.log(`   Total: ${allLevels.length} | Active: ${activeLevels.length} | Broken: ${brokenLevels.length}`);
            console.log(`   Protected Highs: ${protHighs.length} | Protected Lows: ${protLows.length}`);

            if (activeLevels.length > 0) {
                console.log('\n   🔥 Active Protected Levels:');
                activeLevels.forEach(l => {
                    const type = l.kind === 'high' ? '↑ High' : '↓ Low';
                    console.log(`      ${type} @ ${l.price?.toFixed(2)}`);
                });
            }

            if (brokenLevels.length > 0) {
                console.log('\n   📜 Historical (Broken):');
                const brokenHighs = brokenLevels.filter(l => l.kind === 'high').length;
                const brokenLowsCount = brokenLevels.filter(l => l.kind === 'low').length;
                console.log(`      ⚪ ${brokenHighs} highs broken`);
                console.log(`      ⚪ ${brokenLowsCount} lows broken`);
            }

            // FVGs - DETAILED
            console.log('%c\n📦 FAIR VALUE GAPS', 'font-weight: bold; color: #06b6d4');
            const allFvgs = data.fvgs || [];
            const unfilledFvgs = allFvgs.filter(f => !f.filled);
            const filledFvgs = allFvgs.filter(f => f.filled);
            const bullishFvg = allFvgs.filter(f => f.direction === 'bullish');
            const bearishFvg = allFvgs.filter(f => f.direction === 'bearish');
            const freshBullFvg = unfilledFvgs.filter(f => f.direction === 'bullish');
            const freshBearFvg = unfilledFvgs.filter(f => f.direction === 'bearish');

            console.log(`   Total: ${allFvgs.length} | Unfilled: ${unfilledFvgs.length} | Filled: ${filledFvgs.length}`);
            console.log(`   🟢 Bullish FVGs: ${bullishFvg.length} (Unfilled: ${freshBullFvg.length})`);
            console.log(`   🔴 Bearish FVGs: ${bearishFvg.length} (Unfilled: ${freshBearFvg.length})`);

            if (freshBullFvg.length > 0) {
                console.log('\n   💎 Unfilled Bullish FVGs:');
                freshBullFvg.slice(-3).forEach(f => {
                    console.log(`      🟢 ${f.low?.toFixed(2)} - ${f.high?.toFixed(2)}`);
                });
            }
            if (freshBearFvg.length > 0) {
                console.log('\n   💎 Unfilled Bearish FVGs:');
                freshBearFvg.slice(-3).forEach(f => {
                    console.log(`      🔴 ${f.low?.toFixed(2)} - ${f.high?.toFixed(2)}`);
                });
            }

            if (filledFvgs.length > 0) {
                console.log('\n   📜 Historical (Filled):');
                const filledBull = filledFvgs.filter(f => f.direction === 'bullish').length;
                const filledBear = filledFvgs.filter(f => f.direction === 'bearish').length;
                console.log(`      ⚪ ${filledBull} bullish FVGs filled`);
                console.log(`      ⚪ ${filledBear} bearish FVGs filled`);
            }

            // Liquidity - DETAILED
            console.log('%c\n💧 LIQUIDITY POOLS', 'font-weight: bold; color: #ec4899');
            const allPools = data.liquidity_pools || [];
            const activePools = allPools.filter(p => !p.swept);
            const sweptPools = allPools.filter(p => p.swept);
            const buySide = allPools.filter(p => p.type === 'high' || p.liquidity_type === 'buy_side');
            const sellSide = allPools.filter(p => p.type === 'low' || p.liquidity_type === 'sell_side');

            console.log(`   Total: ${allPools.length} | Active: ${activePools.length} | Swept: ${sweptPools.length}`);
            console.log(`   ↑ Buy-Side Liquidity: ${buySide.length}`);
            console.log(`   ↓ Sell-Side Liquidity: ${sellSide.length}`);

            if (sweptPools.length > 0) {
                console.log('\n   📜 Historical (Swept):');
                console.log(`      ⚪ ${sweptPools.length} pools swept`);
            }

            // Summary - ACTIVE
            console.log('%c\n📋 ACTIVE PA SUMMARY', 'font-weight: bold; color: #22c55e');
            const summaryItems = [];
            if (ext.length > 0) summaryItems.push(`🔄 ${ext.length} external swings`);
            if (bullishBreaks.length > 0) summaryItems.push(`🟢 ${bullishBreaks.length} bullish BOS`);
            if (bearishBreaks.length > 0) summaryItems.push(`🔴 ${bearishBreaks.length} bearish BOS`);
            if (activeLevels.length > 0) summaryItems.push(`🛡️ ${activeLevels.length} protected levels`);
            if (unfilledFvgs.length > 0) summaryItems.push(`📦 ${unfilledFvgs.length} unfilled FVGs`);
            if (activePools.length > 0) summaryItems.push(`💧 ${activePools.length} liquidity pools`);

            if (summaryItems.length > 0) {
                summaryItems.forEach(item => console.log(`   ${item}`));
            } else {
                console.log('   No active setups');
            }

            // Summary - HISTORICAL
            console.log('%c\n📜 HISTORICAL PA SUMMARY', 'font-weight: bold; color: #6b7280');
            const historyItems = [];
            if (brokenLevels.length > 0) historyItems.push(`⚪ ${brokenLevels.length} levels broken`);
            if (filledFvgs.length > 0) historyItems.push(`⚪ ${filledFvgs.length} FVGs filled`);
            if (sweptPools.length > 0) historyItems.push(`⚪ ${sweptPools.length} pools swept`);

            if (historyItems.length > 0) {
                historyItems.forEach(item => console.log(`   ${item}`));
            } else {
                console.log('   No historical data');
            }

            console.log('%c\n═══════════════════════════════════════════════════════════════════════', 'color: #22c55e');

            return data;
        } catch (error) {
            console.error('❌ Error fetching price action:', error);
            return null;
        }
    }

    /**
     * Print SMC Analysis
     */
    async function printSMC(symbol, timeframe, periods) {
        const params = { ...getChartParams(), ...(symbol && { symbol }), ...(timeframe && { timeframe }), ...(periods && { periods }) };

        console.log('\n');
        console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #8b5cf6');
        console.log('%c                           🔷 SMC ANALYSIS                             ', 'font-size: 16px; font-weight: bold; color: #8b5cf6; background: #1e293b; padding: 4px;');
        console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #8b5cf6');

        try {
            const response = await fetch(`/api/smc/analyze?symbol=${params.symbol}&timeframe=${params.timeframe}&periods=${params.periods}`);
            const result = await response.json();

            // Handle different response structures
            const data = result.data || result;

            if (!data) {
                console.error('❌ No data returned from API');
                console.log('%c💡 Check if /api/smc/analyze endpoint exists', 'color: #f59e0b');
                return null;
            }

            // Chart Info
            console.log('%c\n📊 CHART INFO', 'font-weight: bold; color: #22c55e');
            console.log(`   Symbol:        ${params.symbol}`);
            console.log(`   Timeframe:     ${params.timeframe}`);
            console.log(`   Current Price: ${data.current_price?.toLocaleString() || 'N/A'}`);

            // Kill Zones
            console.log('%c\n⏰ KILL ZONES', 'font-weight: bold; color: #f59e0b');
            const killZones = data.kill_zones || [];
            const activeKZ = killZones.filter(kz => kz.active);
            if (activeKZ.length > 0) {
                activeKZ.forEach(kz => {
                    console.log(`   🔥 ACTIVE: ${kz.display_name || kz.name}`);
                });
            } else {
                console.log('   ⚪ No active kill zone');
            }
            console.log(`   Total: ${killZones.length}`);
            if (killZones.length > 0) {
                killZones.forEach(kz => {
                    const status = kz.active ? '🔥' : '⚪';
                    console.log(`      ${status} ${kz.display_name || kz.name} (${kz.start_hour_utc}:00 - ${kz.end_hour_utc}:00 UTC)`);
                });
            }

            // Order Blocks - DETAILED BREAKDOWN
            const orderBlocks = data.order_blocks || [];
            console.log('%c\n📦 ORDER BLOCKS (Demand/Supply Zones)', 'font-weight: bold; color: #3b82f6');

            const demandZones = orderBlocks.filter(ob => ob.direction === 'bullish');
            const supplyZones = orderBlocks.filter(ob => ob.direction === 'bearish');
            const freshDemand = demandZones.filter(ob => !ob.mitigated && ob.is_fresh);
            const freshSupply = supplyZones.filter(ob => !ob.mitigated && ob.is_fresh);

            console.log(`   Total: ${orderBlocks.length}`);
            console.log(`   🟢 DEMAND (Bullish): ${demandZones.length} (Fresh: ${freshDemand.length})`);
            console.log(`   🔴 SUPPLY (Bearish): ${supplyZones.length} (Fresh: ${freshSupply.length})`);

            if (freshDemand.length > 0) {
                console.log('\n   💎 Fresh Demand Zones (Bullish OBs):');
                freshDemand.forEach(ob => {
                    const strength = (ob.strength * 100).toFixed(0);
                    console.log(`      🟢 ${ob.low?.toFixed(2)} - ${ob.high?.toFixed(2)} (strength: ${strength}%)`);
                });
            }

            if (freshSupply.length > 0) {
                console.log('\n   💎 Fresh Supply Zones (Bearish OBs):');
                freshSupply.forEach(ob => {
                    const strength = (ob.strength * 100).toFixed(0);
                    console.log(`      🔴 ${ob.low?.toFixed(2)} - ${ob.high?.toFixed(2)} (strength: ${strength}%)`);
                });
            }

            // Historical: Mitigated Order Blocks
            const mitigatedDemand = demandZones.filter(ob => ob.mitigated || !ob.is_fresh);
            const mitigatedSupply = supplyZones.filter(ob => ob.mitigated || !ob.is_fresh);
            if (mitigatedDemand.length > 0 || mitigatedSupply.length > 0) {
                console.log('\n   📜 Historical (Mitigated):');
                if (mitigatedDemand.length > 0) {
                    console.log(`      ⚪ ${mitigatedDemand.length} demand zones mitigated`);
                }
                if (mitigatedSupply.length > 0) {
                    console.log(`      ⚪ ${mitigatedSupply.length} supply zones mitigated`);
                }
            }

            if (orderBlocks.length === 0) {
                console.log('   No order blocks detected');
            }

            // Breaker Blocks - WITH DIRECTION
            const breakerBlocks = data.breaker_blocks || [];
            console.log('%c\n⚡ BREAKER BLOCKS', 'font-weight: bold; color: #ef4444');

            const bullishBreakers = breakerBlocks.filter(bb => bb.direction === 'bullish');
            const bearishBreakers = breakerBlocks.filter(bb => bb.direction === 'bearish');

            console.log(`   Total: ${breakerBlocks.length}`);
            if (breakerBlocks.length > 0) {
                console.log(`   🟢 Bullish Breakers: ${bullishBreakers.length}`);
                console.log(`   🔴 Bearish Breakers: ${bearishBreakers.length}`);

                breakerBlocks.slice(-5).forEach(bb => {
                    const dir = bb.direction === 'bullish' ? '🟢' : '🔴';
                    console.log(`      ${dir} ${bb.direction?.toUpperCase()} ${bb.low?.toFixed(2)} - ${bb.high?.toFixed(2)}`);
                });
            }

            // Inducement - WITH DIRECTION
            const inducements = data.inducements || [];
            const activeInducements = data.active_inducements || inducements.filter(i => !i.swept);
            const sweptInducements = inducements.filter(i => i.swept);
            console.log('%c\n🎣 INDUCEMENT (Liquidity Traps)', 'font-weight: bold; color: #ec4899');

            const buySideInducements = inducements.filter(i => i.direction === 'above');
            const sellSideInducements = inducements.filter(i => i.direction === 'below');

            console.log(`   Total: ${inducements.length} | Active: ${activeInducements.length} | Swept: ${sweptInducements.length}`);
            console.log(`   ↑ Buy-Side (Above): ${buySideInducements.length}`);
            console.log(`   ↓ Sell-Side (Below): ${sellSideInducements.length}`);

            if (activeInducements.length > 0) {
                console.log('\n   🎯 Active Inducement Levels:');
                activeInducements.forEach(ind => {
                    const dir = ind.direction === 'above' ? '↑ BSL' : '↓ SSL';
                    console.log(`      ${dir} @ ${ind.price?.toFixed(2)} (strength: ${(ind.strength * 100).toFixed(0)}%)`);
                });
            }

            // Historical: Swept Inducements
            if (sweptInducements.length > 0) {
                console.log('\n   📜 Historical (Swept):');
                sweptInducements.slice(-5).forEach(ind => {
                    const dir = ind.direction === 'above' ? '↑ BSL' : '↓ SSL';
                    console.log(`      ⚪ ${dir} @ ${ind.price?.toFixed(2)} - SWEPT`);
                });
            }

            // OTE Zones - WITH DIRECTION
            const oteZones = data.ote_zones || [];
            console.log('%c\n🎯 OTE ZONES (Optimal Trade Entry)', 'font-weight: bold; color: #14b8a6');

            const bullishOTE = oteZones.filter(ote => ote.direction === 'bullish');
            const bearishOTE = oteZones.filter(ote => ote.direction === 'bearish');
            const activeOTEs = oteZones.filter(ote => ote.active);
            const inactiveOTEs = oteZones.filter(ote => !ote.active);

            console.log(`   Total: ${oteZones.length} | Active: ${activeOTEs.length} | Inactive: ${inactiveOTEs.length}`);
            console.log(`   🟢 Bullish OTE: ${bullishOTE.length}`);
            console.log(`   🔴 Bearish OTE: ${bearishOTE.length}`);

            if (activeOTEs.length > 0) {
                console.log('\n   🔥 Active OTE Zones:');
                activeOTEs.forEach(ote => {
                    const dir = ote.direction === 'bullish' ? '🟢 BULLISH' : '🔴 BEARISH';
                    console.log(`      ${dir}`);
                    console.log(`         Zone: ${ote.low?.toFixed(2)} - ${ote.high?.toFixed(2)}`);
                    console.log(`         Swing Range: ${ote.swing_low_price?.toFixed(2)} - ${ote.swing_high_price?.toFixed(2)}`);
                });
            }

            // Historical: Inactive OTEs
            if (inactiveOTEs.length > 0) {
                console.log('\n   📜 Historical (Invalidated/Expired):');
                const bullishInactive = inactiveOTEs.filter(o => o.direction === 'bullish').length;
                const bearishInactive = inactiveOTEs.filter(o => o.direction === 'bearish').length;
                console.log(`      ⚪ ${bullishInactive} bullish OTEs expired`);
                console.log(`      ⚪ ${bearishInactive} bearish OTEs expired`);
            }

            // Summary - ACTIVE
            console.log('%c\n📋 ACTIVE SMC SUMMARY', 'font-weight: bold; color: #22c55e');
            const summaryItems = [];
            if (freshDemand.length > 0) summaryItems.push(`🟢 ${freshDemand.length} fresh demand zones`);
            if (freshSupply.length > 0) summaryItems.push(`🔴 ${freshSupply.length} fresh supply zones`);
            if (activeInducements.length > 0) summaryItems.push(`🎣 ${activeInducements.length} active inducement levels`);
            if (activeOTEs.length > 0) summaryItems.push(`🎯 ${activeOTEs.length} active OTE zones`);
            if (activeKZ.length > 0) summaryItems.push(`⏰ In ${activeKZ.map(k => k.display_name || k.name).join(', ')}`);

            if (summaryItems.length > 0) {
                summaryItems.forEach(item => console.log(`   ${item}`));
            } else {
                console.log('   No active SMC setups detected');
            }

            // Summary - HISTORICAL
            console.log('%c\n📜 HISTORICAL SMC SUMMARY', 'font-weight: bold; color: #6b7280');
            const historyItems = [];
            if (mitigatedDemand.length > 0) historyItems.push(`⚪ ${mitigatedDemand.length} demand zones mitigated`);
            if (mitigatedSupply.length > 0) historyItems.push(`⚪ ${mitigatedSupply.length} supply zones mitigated`);
            if (sweptInducements.length > 0) historyItems.push(`⚪ ${sweptInducements.length} inducements swept`);
            if (inactiveOTEs.length > 0) historyItems.push(`⚪ ${inactiveOTEs.length} OTEs expired`);

            if (historyItems.length > 0) {
                historyItems.forEach(item => console.log(`   ${item}`));
            } else {
                console.log('   No historical data');
            }

            console.log('%c\n═══════════════════════════════════════════════════════════════════════', 'color: #8b5cf6');

            return data;
        } catch (error) {
            console.error('❌ Error fetching SMC analysis:', error);
            console.log('%c💡 Tip: Check if /api/smc/analyze endpoint exists and is working', 'color: #f59e0b');
            return null;
        }
    }

    /**
     * Print all three analyses
     */
    async function printAll(symbol, timeframe, periods) {
        await printCore(symbol, timeframe, periods);
        await printPriceAction(symbol, timeframe, periods);
        await printSMC(symbol, timeframe, periods);
    }

    /**
     * Print Narrative Analysis (Human-friendly)
     */
    async function printNarrative(symbol, timeframe, periods) {
        const params = { ...getChartParams(), ...(symbol && { symbol }), ...(timeframe && { timeframe }), ...(periods && { periods }) };

        console.log('\n');
        console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #a855f7');
        console.log('%c                     📖 NARRATIVE ANALYSIS                              ', 'font-size: 16px; font-weight: bold; color: #a855f7; background: #1e293b; padding: 4px;');
        console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #a855f7');

        try {
            const response = await fetch(`/api/narrative?symbol=${params.symbol}&timeframe=${params.timeframe}&periods=${params.periods}`);
            const result = await response.json();
            const data = result.data;

            if (!data) {
                console.error('❌ No data returned from API');
                return null;
            }

            // Header
            console.log('%c\n📊 MARKET SCENARIO', 'font-weight: bold; color: #22c55e');
            const biasEmoji = data.bias === 'bullish' ? '🟢' : data.bias === 'bearish' ? '🔴' : '⚪';
            console.log(`   Symbol:     ${data.symbol} ${data.timeframe}`);
            console.log(`   Scenario:   ${data.scenario.toUpperCase()}`);
            console.log(`   Bias:       ${biasEmoji} ${data.bias.toUpperCase()}`);
            console.log(`   Confidence: ${data.confidence}%`);

            // Factors
            if (data.factors && data.factors.length > 0) {
                console.log('%c\n📐 KEY FACTORS', 'font-weight: bold; color: #f59e0b');
                data.factors.forEach(f => {
                    console.log(`   • ${f}`);
                });
            }

            // Summary
            console.log('%c\n📝 SUMMARY', 'font-weight: bold; color: #3b82f6');
            console.log(data.summary);

            // Details
            console.log('%c\n📊 DETAILS', 'font-weight: bold; color: #8b5cf6');
            console.log(data.details);

            // Action
            console.log('%c\n🎯 ACTION', 'font-weight: bold; color: #22c55e');
            console.log(data.action);

            // Risk
            console.log('%c\n⚠️ RISK', 'font-weight: bold; color: #ef4444');
            console.log(data.risk);

            // Price Context (NEW)
            if (data.price_context) {
                console.log('%c\n📍 CURRENT PRICE ACTION', 'font-weight: bold; color: #14b8a6');
                console.log(data.price_context);
            }

            // Key Levels
            if (data.key_levels && Object.keys(data.key_levels).length > 0) {
                console.log('%c\n🎯 KEY LEVELS', 'font-weight: bold; color: #f59e0b');
                for (const [name, level] of Object.entries(data.key_levels)) {
                    if (level) {
                        console.log(`   ${name.replace(/_/g, ' ')}: ${level.toLocaleString()}`);
                    }
                }
            }

            // Insights
            if (data.insights && data.insights.length > 0) {
                console.log('%c\n💡 INSIGHTS', 'font-weight: bold; color: #ec4899');
                const high = data.insights.filter(i => i.priority === 'high');
                const medium = data.insights.filter(i => i.priority === 'medium');

                if (high.length > 0) {
                    console.log('   🔥 HIGH PRIORITY:');
                    high.forEach(i => console.log(`      • ${i.message}`));
                }
                if (medium.length > 0) {
                    console.log('   📌 MEDIUM PRIORITY:');
                    medium.forEach(i => console.log(`      • ${i.message}`));
                }
            }

            console.log('%c\n═══════════════════════════════════════════════════════════════════════', 'color: #a855f7');

            return data;
        } catch (error) {
            console.error('❌ Error fetching narrative:', error);
            console.log('%c💡 Tip: Make sure the /api/narrative endpoint exists', 'color: #f59e0b');
            return null;
        }
    }

    /**
     * Quick help
     */
    function help() {
        console.log(`
%c📖 ConsolePrint Usage:

%c  ConsolePrint.core()           %c- Core analysis (neutral)
%c  ConsolePrint.priceAction()    %c- Price Action analysis
%c  ConsolePrint.smc()            %c- SMC analysis
%c  ConsolePrint.narrative()      %c- Core human-friendly narrative
%c  ConsolePrint.paNarrative()    %c- PA human-friendly narrative
%c  ConsolePrint.smcNarrative()   %c- SMC human-friendly narrative
%c  ConsolePrint.importance()     %c- 🆕 8-Layer Pipeline with Importance Scoring
%c  ConsolePrint.all()            %c- All analyses

%c  Optional parameters:
%c  ConsolePrint.importance('BTCUSDT', '1h', 100)
        `,
            'font-weight: bold; font-size: 14px; color: #3b82f6',
            'color: #22c55e', 'color: #94a3b8',
            'color: #22c55e', 'color: #94a3b8',
            'color: #22c55e', 'color: #94a3b8',
            'color: #22c55e', 'color: #94a3b8',
            'color: #22c55e', 'color: #94a3b8',
            'color: #22c55e', 'color: #94a3b8',
            'color: #8b5cf6', 'color: #94a3b8',
            'color: #22c55e', 'color: #94a3b8',
            'color: #f59e0b',
            'color: #94a3b8'
        );
    }

    /**
     * Print PA Narrative (Human-friendly Price Action)
     */
    async function printPANarrative(symbol, timeframe, periods) {
        const params = { ...getChartParams(), ...(symbol && { symbol }), ...(timeframe && { timeframe }), ...(periods && { periods }) };

        console.log('\n');
        console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #22c55e');
        console.log('%c                  📈 PRICE ACTION NARRATIVE                             ', 'font-size: 16px; font-weight: bold; color: #22c55e; background: #1e293b; padding: 4px;');
        console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #22c55e');

        try {
            const response = await fetch(`/api/price-action/narrative?symbol=${params.symbol}&timeframe=${params.timeframe}&periods=${params.periods}`);
            const result = await response.json();
            const data = result.data;

            if (!data) {
                console.error('❌ No data returned from API');
                return null;
            }

            // Header
            const trendEmoji = data.trend === 'bullish' ? '🟢' : data.trend === 'bearish' ? '🔴' : '⚪';
            console.log('%c\n📊 SCENARIO', 'font-weight: bold; color: #22c55e');
            console.log(`   Symbol:     ${data.symbol} ${data.timeframe}`);
            console.log(`   Scenario:   ${data.scenario.toUpperCase()}`);
            console.log(`   Trend:      ${trendEmoji} ${data.trend.toUpperCase()}`);
            console.log(`   Confidence: ${data.confidence.toFixed(0)}%`);

            // Summary
            console.log('%c\n📝 SUMMARY', 'font-weight: bold; color: #3b82f6');
            console.log(data.summary);

            // Structure
            console.log('%c\n📐 STRUCTURE', 'font-weight: bold; color: #f59e0b');
            console.log(data.structure);

            // Levels
            console.log('%c\n📍 LEVELS', 'font-weight: bold; color: #8b5cf6');
            console.log(data.levels);

            // Action
            console.log('%c\n🎯 ACTION', 'font-weight: bold; color: #22c55e');
            console.log(data.action);

            // Price Context (NEW)
            if (data.price_context) {
                console.log('%c\n📍 WHAT PRICE IS DOING NOW', 'font-weight: bold; color: #14b8a6');
                console.log(data.price_context);
            }

            // Insights
            if (data.insights && data.insights.length > 0) {
                console.log('%c\n💡 INSIGHTS', 'font-weight: bold; color: #ec4899');
                const high = data.insights.filter(i => i.priority === 'high');
                const medium = data.insights.filter(i => i.priority === 'medium');

                if (high.length > 0) {
                    console.log('   🔥 HIGH:');
                    high.forEach(i => console.log(`      • ${i.message}`));
                }
                if (medium.length > 0) {
                    console.log('   📌 MEDIUM:');
                    medium.forEach(i => console.log(`      • ${i.message}`));
                }
            }

            console.log('%c\n═══════════════════════════════════════════════════════════════════════', 'color: #22c55e');
            return data;
        } catch (error) {
            console.error('❌ Error fetching PA narrative:', error);
            return null;
        }
    }

    /**
     * Print SMC Narrative (Human-friendly Smart Money Concepts)
     */
    async function printSMCNarrative(symbol, timeframe, periods) {
        const params = { ...getChartParams(), ...(symbol && { symbol }), ...(timeframe && { timeframe }), ...(periods && { periods }) };

        console.log('\n');
        console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #f59e0b');
        console.log('%c                    💎 SMC NARRATIVE                                    ', 'font-size: 16px; font-weight: bold; color: #f59e0b; background: #1e293b; padding: 4px;');
        console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #f59e0b');

        try {
            const response = await fetch(`/api/smc/narrative?symbol=${params.symbol}&timeframe=${params.timeframe}&periods=${params.periods}`);
            const result = await response.json();
            const data = result.data;

            if (!data) {
                console.error('❌ No data returned from API');
                return null;
            }

            // Header
            const biasEmoji = data.bias === 'bullish' ? '🟢' : data.bias === 'bearish' ? '🔴' : '⚪';
            console.log('%c\n📊 SCENARIO', 'font-weight: bold; color: #f59e0b');
            console.log(`   Symbol:     ${data.symbol} ${data.timeframe}`);
            console.log(`   Scenario:   ${data.scenario.toUpperCase()}`);
            console.log(`   Bias:       ${biasEmoji} ${data.bias.toUpperCase()}`);
            console.log(`   Confidence: ${data.confidence.toFixed(0)}%`);

            // Summary
            console.log('%c\n📝 SUMMARY', 'font-weight: bold; color: #3b82f6');
            console.log(data.summary);

            // Institutional
            console.log('%c\n🏦 INSTITUTIONAL ACTIVITY', 'font-weight: bold; color: #a855f7');
            console.log(data.institutional);

            // Zones
            console.log('%c\n📦 SMC ZONES', 'font-weight: bold; color: #14b8a6');
            console.log(data.zones);

            // Execution
            console.log('%c\n🎯 EXECUTION PLAN', 'font-weight: bold; color: #22c55e');
            console.log(data.execution);

            // Price Context (NEW)
            if (data.price_context) {
                console.log('%c\n📍 WHAT PRICE IS DOING NOW', 'font-weight: bold; color: #14b8a6');
                console.log(data.price_context);
            }

            // Insights
            if (data.insights && data.insights.length > 0) {
                console.log('%c\n💡 SMC INSIGHTS', 'font-weight: bold; color: #ec4899');
                const high = data.insights.filter(i => i.priority === 'high');
                const medium = data.insights.filter(i => i.priority === 'medium');

                if (high.length > 0) {
                    console.log('   🔥 HIGH:');
                    high.forEach(i => console.log(`      • ${i.message}`));
                }
                if (medium.length > 0) {
                    console.log('   📌 MEDIUM:');
                    medium.forEach(i => console.log(`      • ${i.message}`));
                }
            }

            console.log('%c\n═══════════════════════════════════════════════════════════════════════', 'color: #f59e0b');
            return data;
        } catch (error) {
            console.error('❌ Error fetching SMC narrative:', error);
            return null;
        }
    }

    /**
     * Print 8-Layer Pipeline Analysis with Importance Scoring
     */
    async function printImportance(symbol, timeframe, periods) {
        const params = { ...getChartParams(), ...(symbol && { symbol }), ...(timeframe && { timeframe }), ...(periods && { periods }) };

        console.log('\n');
        console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #8b5cf6');
        console.log('%c            🎯 8-LAYER PIPELINE - IMPORTANCE SCORING                   ', 'font-size: 16px; font-weight: bold; color: #8b5cf6; background: #1e293b; padding: 4px;');
        console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #8b5cf6');

        try {
            const response = await fetch(`/api/core/analyze-v2?symbol=${params.symbol}&timeframe=${params.timeframe}&periods=${params.periods}`);
            const result = await response.json();
            const data = result.data;

            if (!data) {
                console.error('❌ No data returned from API');
                return null;
            }

            // Market State (Layer 5)
            console.log('%c\n🔮 MARKET STATE', 'font-weight: bold; color: #f59e0b');
            const state = data.state;
            const stateEmoji = state.market_state === 'STRUCTURE_SHIFT' ? '⚡' :
                state.market_state === 'PULLBACK' ? '↩️' :
                    state.market_state === 'CONTINUATION' ? '➡️' :
                        state.market_state === 'RANGING' ? '↔️' : '❓';
            const biasEmoji = state.market_bias === 'BULLISH' ? '🟢' :
                state.market_bias === 'BEARISH' ? '🔴' : '⚪';

            console.log(`   ${stateEmoji} State:      ${state.market_state}`);
            console.log(`   ${biasEmoji} Bias:       ${state.market_bias}`);
            console.log(`   📊 Phase:      ${state.market_phase}`);
            console.log(`   🎯 Confidence: ${(state.confidence * 100).toFixed(0)}%`);
            console.log(`   💬 Reason:     ${state.reason}`);

            // Structure Skeleton (Layer 1)
            console.log('%c\n🦴 STRUCTURE SKELETON', 'font-weight: bold; color: #22c55e');
            const skeleton = data.skeleton;
            if (skeleton) {
                console.log(`   External High:     ${skeleton.external_high?.toLocaleString() || 'N/A'}`);
                console.log(`   External Low:      ${skeleton.external_low?.toLocaleString() || 'N/A'}`);
                console.log(`   Structural Bias:   ${skeleton.structural_bias?.toUpperCase()}`);
                console.log(`   Range Size:        ${skeleton.range_size?.toLocaleString()}`);
                console.log(`   Equilibrium:       ${skeleton.equilibrium?.toLocaleString()}`);
                console.log(`   Premium Zone:      ${skeleton.premium_zone?.[0]?.toLocaleString()} - ${skeleton.premium_zone?.[1]?.toLocaleString()}`);
                console.log(`   Discount Zone:     ${skeleton.discount_zone?.[0]?.toLocaleString()} - ${skeleton.discount_zone?.[1]?.toLocaleString()}`);
            }

            // Current Section (Layer 2)
            if (data.current_section) {
                console.log('%c\n📑 CURRENT SECTION', 'font-weight: bold; color: #3b82f6');
                const section = data.current_section;
                console.log(`   Type:      ${section.section_type?.toUpperCase()}`);
                console.log(`   Direction: ${section.direction?.toUpperCase()}`);
                console.log(`   Momentum:  ${section.momentum}`);
                console.log(`   Length:    ${section.length} candles`);
                console.log(`   Start:     ${section.start_event}`);
                console.log(`   End:       ${section.end_event}`);
            }

            // Summary Stats
            console.log('%c\n📊 FILTERING SUMMARY', 'font-weight: bold; color: #14b8a6');
            const summary = data.summary;
            const filterRate = ((summary.excluded_elements / summary.total_elements) * 100).toFixed(0);
            console.log(`   Total Detected:    ${summary.total_elements}`);
            console.log(`   ✅ Included:        ${summary.included_elements}`);
            console.log(`   ❌ Filtered Out:    ${summary.excluded_elements} (${filterRate}% reduction)`);

            // Important Elements (Layer 6-8)
            console.log('%c\n⭐ IMPORTANT ELEMENTS (Ranked by Score)', 'font-weight: bold; color: #ec4899');
            const elements = data.important_elements || [];

            if (elements.length === 0) {
                console.log('   No elements passed importance threshold');
            } else {
                // Group by visual priority
                const critical = elements.filter(e => e.visual?.priority === 'critical');
                const high = elements.filter(e => e.visual?.priority === 'high');
                const medium = elements.filter(e => e.visual?.priority === 'medium');
                const low = elements.filter(e => e.visual?.priority === 'low');

                if (critical.length > 0) {
                    console.log('\n   🔥 CRITICAL:');
                    critical.forEach(e => {
                        console.log(`      [${e.importance_score.toFixed(1)}] ${e.type}`);
                        console.log(`           ${e.explanation}`);
                    });
                }

                if (high.length > 0) {
                    console.log('\n   ⚡ HIGH:');
                    high.forEach(e => {
                        console.log(`      [${e.importance_score.toFixed(1)}] ${e.type}`);
                        console.log(`           ${e.explanation}`);
                    });
                }

                if (medium.length > 0) {
                    console.log('\n   📌 MEDIUM:');
                    medium.forEach(e => {
                        console.log(`      [${e.importance_score.toFixed(1)}] ${e.type}`);
                        console.log(`           ${e.explanation}`);
                    });
                }

                if (low.length > 0) {
                    console.log('\n   📎 LOW:');
                    low.forEach(e => {
                        console.log(`      [${e.importance_score.toFixed(1)}] ${e.type} - ${e.explanation}`);
                    });
                }
            }

            // Score Breakdown (for first element)
            if (elements.length > 0) {
                console.log('%c\n📊 SCORE BREAKDOWN (Top Element)', 'font-weight: bold; color: #a855f7');
                const top = elements[0];
                console.log(`   Element:              ${top.type}`);
                console.log(`   Final Score:          ${top.importance_score}`);
                console.log(`   Lifecycle:            ${top.lifecycle}`);
                if (top.dimensions) {
                    console.log(`   Structural Relevance: ${top.dimensions.structural_relevance} (40%)`);
                    console.log(`   Recency:              ${top.dimensions.recency} (25%)`);
                    console.log(`   Validation:           ${top.dimensions.validation} (20%)`);
                    console.log(`   Proximity:            ${top.dimensions.proximity} (15%)`);
                }
            }

            console.log('%c\n═══════════════════════════════════════════════════════════════════════', 'color: #8b5cf6');
            console.log('%c💡 Tip: Only elements that can be explained in one sentence are shown!', 'color: #94a3b8; font-style: italic');

            return data;
        } catch (error) {
            console.error('❌ Error fetching importance data:', error);
            console.log('%c💡 Tip: Make sure the /api/core/analyze-v2 endpoint exists', 'color: #f59e0b');
            return null;
        }
    }

    // Public API
    return {
        core: printCore,
        priceAction: printPriceAction,
        smc: printSMC,
        narrative: printNarrative,
        paNarrative: printPANarrative,
        smcNarrative: printSMCNarrative,
        importance: printImportance,
        all: printAll,
        help: help
    };
})();

// Log availability on load
console.log('%c✅ ConsolePrint loaded! Type ConsolePrint.help() for usage.', 'color: #22c55e; font-weight: bold');

