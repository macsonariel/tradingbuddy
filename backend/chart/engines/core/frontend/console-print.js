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
%c  ConsolePrint.all()            %c- All analyses

%c  Optional parameters:
%c  ConsolePrint.smcNarrative('BTCUSDT', '1h', 100)
        `,
            'font-weight: bold; font-size: 14px; color: #3b82f6',
            'color: #22c55e', 'color: #94a3b8',
            'color: #22c55e', 'color: #94a3b8',
            'color: #22c55e', 'color: #94a3b8',
            'color: #22c55e', 'color: #94a3b8',
            'color: #22c55e', 'color: #94a3b8',
            'color: #22c55e', 'color: #94a3b8',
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
     * Print 8-Section Price Action Market Analysis
     */
    async function printPriceActionAnalysis(symbol, timeframe, periods) {
        const params = { ...getChartParams(), ...(symbol && { symbol }), ...(timeframe && { timeframe }), ...(periods && { periods }) };

        console.log('\n');
        console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #00ff00; font-weight: bold');
        console.log('%c           📊 8-SECTION MARKET ANALYSIS           ', 'font-size: 16px; font-weight: bold; color: #00ff00; background: #1e293b; padding: 4px;');
        console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #00ff00; font-weight: bold');

        try {
            const response = await fetch(`/api/price-action/analysis?symbol=${params.symbol}&timeframe=${params.timeframe}&periods=${params.periods}`);
            const data = await response.json();

            if (!data.success) {
                console.error('❌ Analysis failed:', data.error);
                return null;
            }

            console.log(`%c\n📈 ${params.symbol} ${params.timeframe} | Price: ${data.current_price.toLocaleString()}`, 'color: #00ffff; font-weight: bold');

            // Section 1: Context
            const s1 = data.section_1_context;
            console.log('\n%c┌─────────────────────────────────────────────────────────────┐', 'color: #ffff00');
            console.log('%c│ SECTION 1: MARKET CONTEXT — "Where am I?"                  │', 'color: #ffff00; font-weight: bold');
            console.log('%c└─────────────────────────────────────────────────────────────┘', 'color: #ffff00');
            console.log(`  HTF Direction:   %c${s1.htf_direction?.toUpperCase() || 'N/A'}`, 'color: #ffffff; font-weight: bold');
            console.log(`  Detail:          ${s1.htf_direction_detail || ''}`);
            console.log(`  External Range:  ${s1.external_range || 'N/A'}`);
            console.log(`  HTF Leg:         ${s1.htf_leg?.toUpperCase() || 'N/A'}`);

            // Section 2: Structure
            const s2 = data.section_2_structure;
            console.log('\n%c┌─────────────────────────────────────────────────────────────┐', 'color: #ffff00');
            console.log('%c│ SECTION 2: STRUCTURE — "How is price moving?"              │', 'color: #ffff00; font-weight: bold');
            console.log('%c└─────────────────────────────────────────────────────────────┘', 'color: #ffff00');
            const structColor = s2.local_structure === 'bullish' ? '#00ff00' : s2.local_structure === 'bearish' ? '#ff0000' : '#ffffff';
            console.log(`  Local Structure: %c${s2.local_structure?.toUpperCase() || 'N/A'}`, `color: ${structColor}; font-weight: bold`);
            console.log(`  Protected (${s2.protected_count || 0}):  ${s2.protected_levels || 'None'}`);
            console.log(`  Broken (${s2.invalidated_count || 0}):    ${s2.invalidated_levels || 'None'}`);
            console.log(`  Recent Event:    ${s2.recent_event || 'N/A'}`);

            // Section 3: Liquidity
            const s3 = data.section_3_liquidity;
            console.log('\n%c┌─────────────────────────────────────────────────────────────┐', 'color: #ffff00');
            console.log('%c│ SECTION 3: LIQUIDITY — "Where are the incentives?"         │', 'color: #ffff00; font-weight: bold');
            console.log('%c└─────────────────────────────────────────────────────────────┘', 'color: #ffff00');
            console.log(`  Buy-Side:    ${s3.buy_side_liquidity || 'None'}`);
            console.log(`  Sell-Side:   ${s3.sell_side_liquidity || 'None'}`);
            console.log(`  Remaining:   ${s3.liquidity_remaining || 'N/A'}`);

            // Section 4: Levels
            const s4 = data.section_4_levels;
            console.log('\n%c┌─────────────────────────────────────────────────────────────┐', 'color: #ffff00');
            console.log('%c│ SECTION 4: IMPORTANT LEVELS — "What matters now?"          │', 'color: #ffff00; font-weight: bold');
            console.log('%c└─────────────────────────────────────────────────────────────┘', 'color: #ffff00');
            console.log(`  Valid Zones:   ${s4.valid_zones || 'N/A'}`);
            console.log(`  Invalid Zones: ${s4.invalid_zones || 'N/A'}`);
            console.log(`  Nearest:       ${s4.nearest_reaction || 'N/A'}`);

            // Section 5: Momentum
            const s5 = data.section_5_momentum;
            console.log('\n%c┌─────────────────────────────────────────────────────────────┐', 'color: #ffff00');
            console.log('%c│ SECTION 5: MOMENTUM — "How strong is the move?"            │', 'color: #ffff00; font-weight: bold');
            console.log('%c└─────────────────────────────────────────────────────────────┘', 'color: #ffff00');
            console.log(`  Impulse:     ${s5.impulse_strength || 'N/A'}`);
            console.log(`  Correction:  ${s5.correction_character || 'N/A'}`);
            console.log(`  Volatility:  ${s5.volatility_trend || 'N/A'}`);
            console.log(`  Aligned:     ${s5.momentum_aligned || 'N/A'}`);

            // Section 6: Direction
            const s6 = data.section_6_direction;
            console.log('\n%c┌─────────────────────────────────────────────────────────────┐', 'color: #ffff00');
            console.log('%c│ SECTION 6: DIRECTION — "What is price leaning toward?"     │', 'color: #ffff00; font-weight: bold');
            console.log('%c└─────────────────────────────────────────────────────────────┘', 'color: #ffff00');
            console.log(`  Bias:        %c${s6.directional_bias || 'N/A'}`, 'color: #00ffff; font-weight: bold');
            console.log(`  Reasoning:   ${s6.bias_reasoning || 'N/A'}`);
            console.log(`  Path:        ${s6.path_of_least_resistance || 'N/A'}`);
            console.log(`  Confidence:  ${s6.confidence_level || 'N/A'}`);

            // Section 7: Invalidation
            const s7 = data.section_7_invalidation;
            console.log('\n%c┌─────────────────────────────────────────────────────────────┐', 'color: #ffff00');
            console.log('%c│ SECTION 7: INVALIDATION — "What would prove this wrong?"   │', 'color: #ffff00; font-weight: bold');
            console.log('%c└─────────────────────────────────────────────────────────────┘', 'color: #ffff00');
            console.log(`  Swing:       ${s7.invalidation_swing || 'N/A'}`);
            console.log(`  Signal:      ${s7.structural_shift_signal || 'N/A'}`);

            // Section 8: Projection
            const s8 = data.section_8_projection;
            console.log('\n%c┌─────────────────────────────────────────────────────────────┐', 'color: #ffff00');
            console.log('%c│ SECTION 8: PROJECTION — "What could we learn next?"        │', 'color: #ffff00; font-weight: bold');
            console.log('%c└─────────────────────────────────────────────────────────────┘', 'color: #ffff00');
            console.log(`  If Reaches:    ${s8.if_price_reaches || 'N/A'}`);
            console.log(`  Next Area:     ${s8.next_area_of_interest || 'N/A'}`);
            console.log(`  Bullish Case:  ${s8.bullish_scenario || 'N/A'}`);
            console.log(`  Bearish Case:  ${s8.bearish_scenario || 'N/A'}`);

            // Summary
            console.log('\n%c═══════════════════════════════════════════════════════════════════════', 'color: #00ff00; font-weight: bold');
            console.log(`%cSTATE: ${data.market_state} | CLARITY: ${data.clarity_score}%`, 'color: #00ffff; font-weight: bold');
            console.log(`%c${data.summary}`, 'color: #ffffff');
            console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #00ff00; font-weight: bold');

            // Legs
            if (data.legs && data.legs.length > 0) {
                console.log(`\n%c📊 LEGS: ${data.legs.length}`, 'color: #ff00ff; font-weight: bold');
                data.legs.forEach((leg, i) => {
                    const arrow = leg.direction === 'bullish' ? '↗' : '↘';
                    const color = leg.direction === 'bullish' ? '#00ff00' : '#ff0000';
                    console.log(`  %c${i + 1}. ${arrow} ${leg.direction.toUpperCase()} ${leg.type} | ${leg.start_price.toLocaleString()} → ${leg.end_price.toLocaleString()} | ${leg.candle_count} candles`, `color: ${color}`);
                });
            }

            // Patterns
            if (data.patterns && data.patterns.length > 0) {
                console.log(`\n%c🕯️ PATTERNS: ${data.patterns.length}`, 'color: #ff00ff; font-weight: bold');
                data.patterns.forEach(p => {
                    const icon = p.signal === 'bullish' ? '🟢' : p.signal === 'bearish' ? '🔴' : '⚪';
                    const color = p.signal === 'bullish' ? '#00ff00' : p.signal === 'bearish' ? '#ff0000' : '#ffffff';
                    console.log(`  %c${icon} ${p.type.toUpperCase()} (${p.signal}) at ${p.price.toLocaleString()}`, `color: ${color}`);
                    console.log(`     ${p.description}`);
                });
            }

            console.log('\n');
            return data;

        } catch (error) {
            console.error('❌ Error fetching analysis:', error);
            return null;
        }
    }

    /**
     * Print Core 8-Section Analysis (bypasses PA/SMC engines)
     * Uses viewport-based lookback (2x visible candles) for consistent analysis
     */
    async function printCoreAnalysis(symbol, timeframe, periods) {
        const params = { ...getChartParams(), ...(symbol && { symbol }), ...(timeframe && { timeframe }) };

        // Get viewport candles from chart if available (for viewport×2 calculation)
        let viewportCandles = null;
        if (typeof window.getViewportCandleCapacity === 'function') {
            viewportCandles = window.getViewportCandleCapacity();
        }

        console.log('\n');
        console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #0ea5e9; font-weight: bold');
        console.log('%c           🔬 CORE ENGINE ANALYSIS (DIRECT)           ', 'font-size: 16px; font-weight: bold; color: #0ea5e9; background: #1e293b; padding: 4px;');
        console.log('%c═══════════════════════════════════════════════════════════════════════', 'color: #0ea5e9; font-weight: bold');

        try {
            // Build URL with viewport_candles (preferred) or periods (override)
            let url = `/api/core/analysis?symbol=${params.symbol}&timeframe=${params.timeframe}`;
            if (periods) {
                // Explicit override
                url += `&periods=${periods}`;
                console.log(`  📊 Using explicit periods: ${periods}`);
            } else if (viewportCandles) {
                // Viewport-based (API will multiply by 2)
                url += `&viewport_candles=${viewportCandles}`;
                console.log(`  📊 Using viewport×2: ${viewportCandles} visible → ${viewportCandles * 2} analyzed`);
            } else {
                console.log(`  📊 Using default: 300 periods`);
            }

            const response = await fetch(url);
            const data = await response.json();

            if (!data.success) {
                console.error('❌ Core analysis failed:', data.error);
                return null;
            }

            console.log(`%c\n📈 ${params.symbol} ${params.timeframe} | Price: ${data.current_price.toLocaleString()} | Source: CORE ENGINE`, 'color: #0ea5e9; font-weight: bold');

            // Section 1: Context
            const s1 = data.section_1_context;
            console.log('\n%c┌─────────────────────────────────────────────────────────────┐', 'color: #0ea5e9');
            console.log('%c│ SECTION 1: MARKET CONTEXT — "Where am I?"                  │', 'color: #0ea5e9; font-weight: bold');
            console.log('%c└─────────────────────────────────────────────────────────────┘', 'color: #0ea5e9');
            console.log(`  HTF Direction:   %c${s1.htf_direction?.toUpperCase() || 'N/A'}`, 'color: #ffffff; font-weight: bold');
            console.log(`  Detail:          ${s1.htf_direction_detail || ''}`);
            console.log(`  External Range:  ${s1.external_range || 'N/A'}`);
            console.log(`  HTF Leg:         ${s1.htf_leg?.toUpperCase() || 'N/A'}`);

            // Section 2: Structure
            const s2 = data.section_2_structure;
            console.log('\n%c┌─────────────────────────────────────────────────────────────┐', 'color: #0ea5e9');
            console.log('%c│ SECTION 2: STRUCTURE — "How is price moving?"              │', 'color: #0ea5e9; font-weight: bold');
            console.log('%c└─────────────────────────────────────────────────────────────┘', 'color: #0ea5e9');
            const structColor = s2.local_structure === 'bullish' ? '#00ff00' : s2.local_structure === 'bearish' ? '#ff0000' : '#ffffff';
            console.log(`  Local Structure: %c${s2.local_structure?.toUpperCase() || 'N/A'}`, `color: ${structColor}; font-weight: bold`);
            console.log(`  Protected (${s2.protected_count || 0}):  ${s2.protected_levels || 'None'}`);
            console.log(`  Broken (${s2.invalidated_count || 0}):    ${s2.invalidated_count || 0} broken levels`);
            console.log(`  Recent Event:    ${s2.recent_event || 'N/A'}`);

            // Section 3: Liquidity
            const s3 = data.section_3_liquidity;
            console.log('\n%c┌─────────────────────────────────────────────────────────────┐', 'color: #0ea5e9');
            console.log('%c│ SECTION 3: LIQUIDITY — "Where are the incentives?"         │', 'color: #0ea5e9; font-weight: bold');
            console.log('%c└─────────────────────────────────────────────────────────────┘', 'color: #0ea5e9');
            console.log(`  Buy-Side:    ${s3.buy_side_liquidity || 'None'}`);
            console.log(`  Sell-Side:   ${s3.sell_side_liquidity || 'None'}`);
            console.log(`  Remaining:   ${s3.liquidity_remaining || 'N/A'}`);
            console.log(`  Next Target: ${s3.next_target || 'None'}`);
            console.log(`  Trend Liq:   ${s3.trend_liquidity || 'N/A'}`);

            // Core Data Summary
            const core = data.core_data;
            console.log('\n%c┌─────────────────────────────────────────────────────────────┐', 'color: #f59e0b');
            console.log('%c│ CORE DATA SUMMARY                                           │', 'color: #f59e0b; font-weight: bold');
            console.log('%c└─────────────────────────────────────────────────────────────┘', 'color: #f59e0b');
            console.log(`  Swings:          ${core.swing_count} total (${core.external_swings} external, ${core.internal_swings} internal)`);
            console.log(`  Breaks:          ${core.structure_breaks} structure breaks, ${core.character_changes} character changes`);
            console.log(`  Legs:            ${core.legs}`);
            console.log(`  Protected:       ${core.protected_levels} levels`);
            console.log(`  FVGs:            ${core.fair_value_gaps}`);
            console.log(`  Liquidity Pools: ${core.liquidity_pools.total} (${core.liquidity_pools.buy_side} buy-side, ${core.liquidity_pools.sell_side} sell-side)`);
            console.log(`  Pool Status:     ${core.liquidity_pools.intact} intact, ${core.liquidity_pools.swept} swept`);

            // HTF Direction Swings - EXTERNAL swings only (structural)
            const htfDir = data.htf_direction_swings;
            if (htfDir && htfDir.swings && htfDir.swings.length > 0) {
                const dirColor = htfDir.direction === 'bullish' ? '#00ff00' : htfDir.direction === 'bearish' ? '#ff0000' : '#888';
                console.log('\n%c┌─────────────────────────────────────────────────────────────┐', 'color: #22c55e');
                console.log('%c│ HTF DIRECTION (External/Structural Swings)                  │', 'color: #22c55e; font-weight: bold');
                console.log('%c└─────────────────────────────────────────────────────────────┘', 'color: #22c55e');
                console.log(`  %cHTF Direction: ${htfDir.direction.toUpperCase()}`, `color: ${dirColor}; font-weight: bold`);
                console.log(`  External swings: ${htfDir.external_count} / ${htfDir.total_swings} total`);
                htfDir.swings.forEach((s, i) => {
                    const arrow = s.kind === 'high' ? '▲' : '▼';
                    const color = s.label.includes('H') && s.kind === 'low' ? '#00ff00' :
                        s.label.includes('L') && s.kind === 'high' ? '#ff0000' :
                            s.kind === 'high' ? '#00aaff' : '#ffaa00';
                    console.log(`    %c${i + 1}. ${arrow} ${s.label.padEnd(2)} @ ${s.price.toLocaleString()} %c(external, idx: ${s.index})`, `color: ${color}; font-weight: bold`, 'color: #888');
                });
            }

            // Current Direction Swings - last 4 swings (recent action)
            const currDir = data.current_direction_swings;
            if (currDir && currDir.swings && currDir.swings.length > 0) {
                const dirColor = currDir.direction === 'bullish' ? '#00ff00' : currDir.direction === 'bearish' ? '#ff0000' : '#888';
                console.log('\n%c┌─────────────────────────────────────────────────────────────┐', 'color: #0ea5e9');
                console.log('%c│ CURRENT DIRECTION (Last 4 Swings - Recent Action)           │', 'color: #0ea5e9; font-weight: bold');
                console.log('%c└─────────────────────────────────────────────────────────────┘', 'color: #0ea5e9');
                console.log(`  %cCurrent Direction: ${currDir.direction.toUpperCase()}`, `color: ${dirColor}; font-weight: bold`);
                currDir.swings.forEach((s, i) => {
                    const arrow = s.kind === 'high' ? '▲' : '▼';
                    const color = s.label.includes('H') && s.kind === 'low' ? '#00ff00' :
                        s.label.includes('L') && s.kind === 'high' ? '#ff0000' :
                            s.kind === 'high' ? '#00aaff' : '#ffaa00';
                    console.log(`    %c${i + 1}. ${arrow} ${s.label.padEnd(2)} @ ${s.price.toLocaleString()} %c(${s.degree}, idx: ${s.index})`, `color: ${color}; font-weight: bold`, 'color: #888');
                });
            }

            // Liquidity Detail
            const liq = data.liquidity_pools_detail;
            console.log('\n%c┌─────────────────────────────────────────────────────────────┐', 'color: #a855f7');
            console.log('%c│ LIQUIDITY POOLS DETAIL                                      │', 'color: #a855f7; font-weight: bold');
            console.log('%c└─────────────────────────────────────────────────────────────┘', 'color: #a855f7');
            console.log(`  Current Price: ${liq.current_price?.toLocaleString() || data.current_price?.toLocaleString() || 'N/A'}`);
            console.log('%c  BUY-SIDE (Above Current Price):', 'color: #00ff00');
            if (liq.buy_side && liq.buy_side.length > 0) {
                liq.buy_side.forEach(p => {
                    const status = p.swept ? '✗ SWEPT' : '✓ INTACT';
                    console.log(`    ${p.price.toLocaleString()} | ${p.type} | strength: ${p.strength.toFixed(2)} | ${status}`);
                });
            } else {
                console.log('    (No buy-side pools above current price)');
            }
            console.log('%c  SELL-SIDE (Below Current Price):', 'color: #ff0000');
            if (liq.sell_side && liq.sell_side.length > 0) {
                liq.sell_side.forEach(p => {
                    const status = p.swept ? '✗ SWEPT' : '✓ INTACT';
                    console.log(`    ${p.price.toLocaleString()} | ${p.type} | strength: ${p.strength.toFixed(2)} | ${status}`);
                });
            } else {
                console.log('    (No sell-side pools below current price)');
            }

            // S/R Zones Display
            const sr = data.sr_zones;
            if (sr) {
                console.log('\n%c┌─────────────────────────────────────────────────────────────┐', 'color: #06b6d4');
                console.log('%c│ S/R ZONES (Clustered Support/Resistance)                    │', 'color: #06b6d4; font-weight: bold');
                console.log('%c└─────────────────────────────────────────────────────────────┘', 'color: #06b6d4');

                console.log(`  Current Price: ${data.current_price?.toLocaleString() || 'N/A'}`);
                console.log(`  Nearest Support: ${sr.nearest_support?.toLocaleString() || 'None'}`);
                console.log(`  Nearest Resistance: ${sr.nearest_resistance?.toLocaleString() || 'None'}`);

                console.log('%c  RESISTANCE ZONES (Above):', 'color: #ff6b6b');
                if (sr.resistance_zones && sr.resistance_zones.length > 0) {
                    sr.resistance_zones.forEach(z => {
                        const status = z.intact ? '✓ INTACT' : '✗ BROKEN';
                        console.log(`    ${z.low.toLocaleString()} - ${z.high.toLocaleString()} | strength: ${z.strength.toFixed(2)} | ${z.touches} touches | ${status}`);
                    });
                } else {
                    console.log('    (No resistance zones detected)');
                }

                console.log('%c  SUPPORT ZONES (Below):', 'color: #4ade80');
                if (sr.support_zones && sr.support_zones.length > 0) {
                    sr.support_zones.forEach(z => {
                        const status = z.intact ? '✓ INTACT' : '✗ BROKEN';
                        console.log(`    ${z.low.toLocaleString()} - ${z.high.toLocaleString()} | strength: ${z.strength.toFixed(2)} | ${z.touches} touches | ${status}`);
                    });
                } else {
                    console.log('    (No support zones detected)');
                }
            }

            console.log('\n%c═══════════════════════════════════════════════════════════════════════', 'color: #0ea5e9; font-weight: bold');
            console.log('\n');
            return data;

        } catch (error) {
            console.error('❌ Error fetching core analysis:', error);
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
        priceActionAnalysis: printPriceActionAnalysis,
        coreAnalysis: printCoreAnalysis,
        all: printAll,
        help: help
    };
})();

// Log availability on load
console.log('%c✅ ConsolePrint loaded! Type ConsolePrint.help() for usage.', 'color: #22c55e; font-weight: bold');
