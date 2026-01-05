/**
 * Liquidity Renderer - draws liquidity pools, sweeps, and FVGs
 */

const LiquidityRenderer = (function () {
    'use strict';

    // Layer references
    let poolLayer = null;
    let fvgLayer = null;
    let sweepLayer = null;
    let xScale = null;
    let yScale = null;

    // Cached data for re-rendering on pan/zoom
    let cachedData = null;

    // Colors
    const colors = {
        equal_highs: '#ef4444',
        equal_lows: '#22c55e',
        fvg_bullish: 'rgba(34, 197, 94, 0.15)',
        fvg_bearish: 'rgba(239, 68, 68, 0.15)',
        fvg_bullish_stroke: '#22c55e',
        fvg_bearish_stroke: '#ef4444'
    };

    /**
     * Initialize the renderer
     */
    function init(chartGroup, x, y) {
        xScale = x;
        yScale = y;

        // Remove existing layers
        chartGroup.selectAll('.pae-fvgs').remove();
        chartGroup.selectAll('.pae-pools').remove();
        chartGroup.selectAll('.pae-sweeps').remove();

        // Create layers (FVGs behind, sweeps on top)
        fvgLayer = chartGroup.append('g')
            .attr('class', 'pae-layer pae-fvgs');
        poolLayer = chartGroup.append('g')
            .attr('class', 'pae-layer pae-pools');
        sweepLayer = chartGroup.append('g')
            .attr('class', 'pae-layer pae-sweeps');

        console.log('✅ LiquidityRenderer initialized');
    }

    /**
     * Update scales and re-render positions
     */
    function updateScales(x, y) {
        xScale = x;
        yScale = y;
        // Re-render with cached data if available
        if (cachedData && (poolLayer || fvgLayer || sweepLayer)) {
            updatePositions();
        }
    }

    /**
     * Update element positions without re-binding data (for pan/zoom)
     */
    function updatePositions() {
        if (!xScale || !yScale) return;

        const xDomain = xScale.domain();
        const xEnd = xScale(xDomain[1]);

        // Update pool lines and labels
        if (poolLayer) {
            poolLayer.selectAll('.pae-pool .pae-pool-line')
                .attr('x1', function (d) { return d ? xScale(new Date(d.first_timestamp)) : 0; })
                .attr('y1', function (d) { return d ? yScale(d.price) : 0; })
                .attr('x2', xEnd)
                .attr('y2', function (d) { return d ? yScale(d.price) : 0; });

            poolLayer.selectAll('.pae-pool .pae-pool-label')
                .attr('x', xEnd - 5)
                .attr('y', function (d) { return d ? yScale(d.price) - 5 : 0; });
        }

        // Update FVGs
        if (fvgLayer) {
            // Helper to get end X position
            const getEndX = (d) => {
                if (d && d.filled && d.filled_timestamp) {
                    return xScale(new Date(d.filled_timestamp));
                }
                return xEnd;
            };

            fvgLayer.selectAll('.pae-fvg .pae-fvg-box')
                .attr('x', function (d) { return d ? xScale(new Date(d.timestamp)) : 0; })
                .attr('y', function (d) { return d ? yScale(d.high) : 0; })
                .attr('width', function (d) { return d ? Math.max(10, getEndX(d) - xScale(new Date(d.timestamp))) : 0; })
                .attr('height', function (d) { return d ? Math.abs(yScale(d.low) - yScale(d.high)) : 0; });

            fvgLayer.selectAll('.pae-fvg .pae-fvg-midline')
                .attr('x1', function (d) { return d ? xScale(new Date(d.timestamp)) : 0; })
                .attr('y1', function (d) { return d ? yScale(d.midpoint) : 0; })
                .attr('x2', function (d) { return d ? getEndX(d) : xEnd; })
                .attr('y2', function (d) { return d ? yScale(d.midpoint) : 0; });

            fvgLayer.selectAll('.pae-fvg .pae-fvg-label')
                .attr('x', function (d) { return d ? xScale(new Date(d.timestamp)) + 5 : 0; })
                .attr('y', function (d) { return d ? yScale(d.midpoint) + 4 : 0; });
        }

        // Update sweeps
        if (sweepLayer) {
            sweepLayer.selectAll('.pae-sweep .pae-sweep-arrow')
                .attr('x1', function (d) { return d ? xScale(new Date(d.timestamp)) : 0; })
                .attr('y1', function (d) { return d ? yScale(d.pool_price) : 0; })
                .attr('x2', function (d) { return d ? xScale(new Date(d.timestamp)) : 0; })
                .attr('y2', function (d) { return d ? yScale(d.sweep_price) : 0; });

            sweepLayer.selectAll('.pae-sweep .pae-sweep-label')
                .attr('x', function (d) { return d ? xScale(new Date(d.timestamp)) + 5 : 0; })
                .attr('y', function (d) { return d ? yScale((d.pool_price + d.sweep_price) / 2) : 0; });
        }
    }

    /**
     * Render liquidity pools (equal highs/lows)
     */
    function renderPools(pools) {
        if (!poolLayer || !xScale || !yScale) return;

        // Filter unswept
        const activePools = pools.filter(p => !p.swept);

        const xDomain = xScale.domain();
        const xEnd = xScale(xDomain[1]);

        // Bind data
        const poolGroups = poolLayer.selectAll('.pae-pool')
            .data(activePools, d => d.id);

        // Enter
        const poolEnter = poolGroups.enter()
            .append('g')
            .attr('class', d => `pae-pool pae-pool-${d.type}`)
            .style('cursor', 'pointer')
            .on('mouseenter', function (event, d) {
                showPoolTooltip(event, d);
            })
            .on('mouseleave', hideTooltip);

        // Zone line
        poolEnter.append('line')
            .attr('class', 'pae-pool-line')
            .attr('x1', d => xScale(new Date(d.first_timestamp)))
            .attr('y1', d => yScale(d.price))
            .attr('x2', xEnd)
            .attr('y2', d => yScale(d.price))
            .attr('stroke', d => d.type === 'equal_highs' ? colors.equal_highs : colors.equal_lows)
            .attr('stroke-width', 2)
            .attr('stroke-dasharray', '4,4');

        // Touch markers
        poolEnter.selectAll('.pae-pool-touch')
            .data((d, i) => (d.swing_ids || []).slice(0, 3).map((_, idx) => ({
                poolIndex: i,
                touchIndex: idx,
                pool: d
            })))
            .enter()
            .append('circle')
            .attr('class', 'pae-pool-touch')
            .attr('r', 3)
            .attr('fill', d => d.pool.type === 'equal_highs' ? colors.equal_highs : colors.equal_lows);

        // Label
        poolEnter.append('text')
            .attr('class', 'pae-pool-label')
            .attr('x', xEnd - 5)
            .attr('y', d => yScale(d.price) - 5)
            .attr('text-anchor', 'end')
            .attr('font-size', 9)
            .attr('font-weight', '500')
            .attr('fill', d => d.type === 'equal_highs' ? colors.equal_highs : colors.equal_lows)
            .text(d => d.type === 'equal_highs' ? `EQH ×${d.touch_count}` : `EQL ×${d.touch_count}`);

        // Update
        poolGroups.select('.pae-pool-line')
            .attr('x1', d => xScale(new Date(d.first_timestamp)))
            .attr('y1', d => yScale(d.price))
            .attr('x2', xEnd)
            .attr('y2', d => yScale(d.price));

        poolGroups.select('.pae-pool-label')
            .attr('x', xEnd - 5)
            .attr('y', d => yScale(d.price) - 5);

        // Exit
        poolGroups.exit().remove();
    }

    /**
     * Render FVGs (Fair Value Gaps)
     */
    function renderFVGs(fvgs) {
        if (!fvgLayer || !xScale || !yScale) return;

        // Show all FVGs (filled and unfilled)
        const xDomain = xScale.domain();
        const xEnd = xScale(xDomain[1]);

        // Helper to calculate end X position
        const getEndX = (d) => {
            if (d.filled && d.filled_timestamp) {
                // End at the fill timestamp
                return xScale(new Date(d.filled_timestamp));
            }
            // Extend to current time
            return xEnd;
        };

        // Bind data
        const fvgGroups = fvgLayer.selectAll('.pae-fvg')
            .data(fvgs, d => d.id);

        // Enter
        const fvgEnter = fvgGroups.enter()
            .append('g')
            .attr('class', d => `pae-fvg pae-fvg-${d.direction} ${d.filled ? 'pae-fvg-filled' : ''}`)
            .style('cursor', 'pointer')
            .on('mouseenter', function (event, d) {
                showFVGTooltip(event, d);
            })
            .on('mouseleave', hideTooltip);

        // Rectangle
        fvgEnter.append('rect')
            .attr('class', 'pae-fvg-box')
            .attr('x', d => xScale(new Date(d.timestamp)))
            .attr('y', d => yScale(d.high))
            .attr('width', d => Math.max(10, getEndX(d) - xScale(new Date(d.timestamp))))
            .attr('height', d => Math.abs(yScale(d.low) - yScale(d.high)))
            .attr('fill', d => d.filled ? 'rgba(107, 114, 128, 0.1)' : (d.direction === 'bullish' ? colors.fvg_bullish : colors.fvg_bearish))
            .attr('stroke', d => d.filled ? '#6b7280' : (d.direction === 'bullish' ? colors.fvg_bullish_stroke : colors.fvg_bearish_stroke))
            .attr('stroke-width', 1)
            .attr('stroke-dasharray', d => d.filled ? '4,4' : null);

        // Midline
        fvgEnter.append('line')
            .attr('class', 'pae-fvg-midline')
            .attr('x1', d => xScale(new Date(d.timestamp)))
            .attr('y1', d => yScale(d.midpoint))
            .attr('x2', xEnd)
            .attr('y2', d => yScale(d.midpoint))
            .attr('stroke', d => d.direction === 'bullish' ? colors.fvg_bullish_stroke : colors.fvg_bearish_stroke)
            .attr('stroke-width', 1)
            .attr('stroke-dasharray', '2,2')
            .style('opacity', 0.5);

        // Label
        fvgEnter.append('text')
            .attr('class', 'pae-fvg-label')
            .attr('x', d => xScale(new Date(d.timestamp)) + 5)
            .attr('y', d => yScale(d.midpoint) + 4)
            .attr('font-size', 9)
            .attr('font-weight', '500')
            .attr('fill', d => d.direction === 'bullish' ? colors.fvg_bullish_stroke : colors.fvg_bearish_stroke)
            .text(d => d.direction === 'bullish' ? 'FVG ↑' : 'FVG ↓');

        // Update
        fvgGroups.select('.pae-fvg-box')
            .attr('x', d => xScale(new Date(d.timestamp)))
            .attr('y', d => yScale(d.high))
            .attr('width', d => xEnd - xScale(new Date(d.timestamp)))
            .attr('height', d => Math.abs(yScale(d.low) - yScale(d.high)));

        fvgGroups.select('.pae-fvg-midline')
            .attr('x1', d => xScale(new Date(d.timestamp)))
            .attr('y1', d => yScale(d.midpoint))
            .attr('x2', xEnd)
            .attr('y2', d => yScale(d.midpoint));

        fvgGroups.select('.pae-fvg-label')
            .attr('x', d => xScale(new Date(d.timestamp)) + 5)
            .attr('y', d => yScale(d.midpoint) + 4);

        // Exit
        fvgGroups.exit().remove();
    }

    /**
     * Render sweeps
     */
    function renderSweeps(sweeps) {
        if (!sweepLayer || !xScale || !yScale) return;

        // Bind data
        const sweepGroups = sweepLayer.selectAll('.pae-sweep')
            .data(sweeps, d => d.id);

        // Enter
        const sweepEnter = sweepGroups.enter()
            .append('g')
            .attr('class', d => `pae-sweep pae-sweep-${d.direction}`)
            .style('cursor', 'pointer')
            .on('mouseenter', function (event, d) {
                showSweepTooltip(event, d);
            })
            .on('mouseleave', hideTooltip);

        // Arrow line
        sweepEnter.append('line')
            .attr('class', 'pae-sweep-arrow')
            .attr('x1', d => xScale(new Date(d.timestamp)))
            .attr('y1', d => yScale(d.pool_price))
            .attr('x2', d => xScale(new Date(d.timestamp)))
            .attr('y2', d => yScale(d.sweep_price))
            .attr('stroke', d => d.direction === 'up' ? colors.equal_highs : colors.equal_lows)
            .attr('stroke-width', 2)
            .attr('marker-end', 'url(#arrow)');

        // Label
        sweepEnter.append('text')
            .attr('class', 'pae-sweep-label')
            .attr('x', d => xScale(new Date(d.timestamp)) + 5)
            .attr('y', d => yScale((d.pool_price + d.sweep_price) / 2))
            .attr('font-size', 8)
            .attr('fill', d => d.direction === 'up' ? colors.equal_highs : colors.equal_lows)
            .text(d => d.reversed ? 'SWEEP' : 'BREAK');

        // Update
        sweepGroups.select('.pae-sweep-arrow')
            .attr('x1', d => xScale(new Date(d.timestamp)))
            .attr('y1', d => yScale(d.pool_price))
            .attr('x2', d => xScale(new Date(d.timestamp)))
            .attr('y2', d => yScale(d.sweep_price));

        sweepGroups.select('.pae-sweep-label')
            .attr('x', d => xScale(new Date(d.timestamp)) + 5)
            .attr('y', d => yScale((d.pool_price + d.sweep_price) / 2));

        // Exit
        sweepGroups.exit().remove();
    }

    /**
     * Render all liquidity elements
     */
    function render(data) {
        cachedData = data; // Cache for pan/zoom updates
        if (data.fvgs) renderFVGs(data.fvgs);
        if (data.liquidity_pools) renderPools(data.liquidity_pools);
        if (data.sweeps) renderSweeps(data.sweeps);
    }

    /**
     * Show pool tooltip
     */
    function showPoolTooltip(event, pool) {
        let tooltip = d3.select('.pae-liquidity-tooltip');
        if (tooltip.empty()) {
            tooltip = d3.select('body').append('div')
                .attr('class', 'pae-liquidity-tooltip pae-tooltip');
        }

        const typeLabel = pool.type === 'equal_highs' ? 'Equal Highs' : 'Equal Lows';

        tooltip.html(`
            <div class="pae-tooltip-title">${typeLabel}</div>
            <div class="pae-tooltip-row">
                <span class="pae-tooltip-label">Price:</span>
                <span class="pae-tooltip-value">${pool.price.toFixed(2)}</span>
            </div>
            <div class="pae-tooltip-row">
                <span class="pae-tooltip-label">Touches:</span>
                <span class="pae-tooltip-value">${pool.touch_count}</span>
            </div>
            <div class="pae-tooltip-row">
                <span class="pae-tooltip-label">Strength:</span>
                <span class="pae-tooltip-value">${(pool.strength * 100).toFixed(0)}%</span>
            </div>
        `)
            .style('left', (event.pageX + 10) + 'px')
            .style('top', (event.pageY - 10) + 'px')
            .style('display', 'block');
    }

    /**
     * Show FVG tooltip
     */
    function showFVGTooltip(event, fvg) {
        let tooltip = d3.select('.pae-liquidity-tooltip');
        if (tooltip.empty()) {
            tooltip = d3.select('body').append('div')
                .attr('class', 'pae-liquidity-tooltip pae-tooltip');
        }

        tooltip.html(`
            <div class="pae-tooltip-title">Fair Value Gap (${fvg.direction})</div>
            <div class="pae-tooltip-row">
                <span class="pae-tooltip-label">High:</span>
                <span class="pae-tooltip-value">${fvg.high.toFixed(2)}</span>
            </div>
            <div class="pae-tooltip-row">
                <span class="pae-tooltip-label">Low:</span>
                <span class="pae-tooltip-value">${fvg.low.toFixed(2)}</span>
            </div>
            <div class="pae-tooltip-row">
                <span class="pae-tooltip-label">Midpoint:</span>
                <span class="pae-tooltip-value">${fvg.midpoint.toFixed(2)}</span>
            </div>
            <div class="pae-tooltip-row">
                <span class="pae-tooltip-label">Respects:</span>
                <span class="pae-tooltip-value">${fvg.respects || 0}</span>
            </div>
        `)
            .style('left', (event.pageX + 10) + 'px')
            .style('top', (event.pageY - 10) + 'px')
            .style('display', 'block');
    }

    /**
     * Show sweep tooltip
     */
    function showSweepTooltip(event, sweep) {
        let tooltip = d3.select('.pae-liquidity-tooltip');
        if (tooltip.empty()) {
            tooltip = d3.select('body').append('div')
                .attr('class', 'pae-liquidity-tooltip pae-tooltip');
        }

        tooltip.html(`
            <div class="pae-tooltip-title">Liquidity ${sweep.reversed ? 'Sweep' : 'Break'}</div>
            <div class="pae-tooltip-row">
                <span class="pae-tooltip-label">Direction:</span>
                <span class="pae-tooltip-value ${sweep.direction === 'up' ? 'bearish' : 'bullish'}">${sweep.direction === 'up' ? '↑ Stop Hunt' : '↓ Stop Hunt'}</span>
            </div>
            <div class="pae-tooltip-row">
                <span class="pae-tooltip-label">Pool Price:</span>
                <span class="pae-tooltip-value">${sweep.pool_price.toFixed(2)}</span>
            </div>
            <div class="pae-tooltip-row">
                <span class="pae-tooltip-label">Sweep Price:</span>
                <span class="pae-tooltip-value">${sweep.sweep_price.toFixed(2)}</span>
            </div>
            <div class="pae-tooltip-row">
                <span class="pae-tooltip-label">Reversed:</span>
                <span class="pae-tooltip-value">${sweep.reversed ? 'Yes ✓' : 'No'}</span>
            </div>
        `)
            .style('left', (event.pageX + 10) + 'px')
            .style('top', (event.pageY - 10) + 'px')
            .style('display', 'block');
    }

    /**
     * Hide tooltip
     */
    function hideTooltip() {
        d3.select('.pae-liquidity-tooltip').style('display', 'none');
    }

    /**
     * Clear all
     */
    function clear() {
        cachedData = null;
        if (poolLayer) poolLayer.selectAll('*').remove();
        if (fvgLayer) fvgLayer.selectAll('*').remove();
        if (sweepLayer) sweepLayer.selectAll('*').remove();
    }

    /**
     * Toggle visibility
     */
    function toggle(visible) {
        if (poolLayer) poolLayer.style('display', visible ? null : 'none');
        if (fvgLayer) fvgLayer.style('display', visible ? null : 'none');
        if (sweepLayer) sweepLayer.style('display', visible ? null : 'none');
    }

    /**
     * Toggle specific sublayer
     */
    function togglePools(visible) {
        if (poolLayer) poolLayer.style('display', visible ? null : 'none');
    }

    function toggleFVGs(visible) {
        if (fvgLayer) fvgLayer.style('display', visible ? null : 'none');
    }

    function toggleSweeps(visible) {
        if (sweepLayer) sweepLayer.style('display', visible ? null : 'none');
    }

    // Public API
    return {
        init,
        updateScales,
        render,
        renderPools,
        renderFVGs,
        renderSweeps,
        clear,
        toggle,
        togglePools,
        toggleFVGs,
        toggleSweeps
    };
})();

// Export
if (typeof module !== 'undefined' && module.exports) {
    module.exports = LiquidityRenderer;
}
