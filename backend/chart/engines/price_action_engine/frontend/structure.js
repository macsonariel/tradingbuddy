/**
 * Structure Renderer - draws BOS, CHoCH, protected levels
 */

const StructureRenderer = (function () {
    'use strict';

    // Layer references
    let labelLayer = null;
    let levelLayer = null;
    let xScale = null;
    let yScale = null;

    // Cached data for re-rendering on pan/zoom
    let cachedData = null;

    // Colors
    const colors = {
        bos_up: '#22c55e',
        bos_down: '#ef4444',
        choch_up: '#3b82f6',
        choch_down: '#f97316',
        protected_high: '#fbbf24',
        protected_low: '#a855f7'
    };

    /**
     * Initialize the renderer
     */
    function init(chartGroup, x, y) {
        xScale = x;
        yScale = y;

        // Remove existing layers
        chartGroup.selectAll('.pae-structure-levels').remove();
        chartGroup.selectAll('.pae-structure-labels').remove();

        // Create layers (levels behind labels)
        levelLayer = chartGroup.append('g')
            .attr('class', 'pae-layer pae-structure-levels');
        labelLayer = chartGroup.append('g')
            .attr('class', 'pae-layer pae-structure-labels');

        console.log('✅ StructureRenderer initialized');
    }

    /**
     * Update scales and re-render positions
     */
    function updateScales(x, y) {
        xScale = x;
        yScale = y;
        // Re-render with cached data if available
        if (cachedData && (labelLayer || levelLayer)) {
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

        // Update break labels
        if (labelLayer) {
            labelLayer.selectAll('.pae-break-label')
                .attr('transform', function(d) {
                    if (!d || !d.timestamp) return null;
                    const x = xScale(new Date(d.timestamp));
                    const y = yScale(d.level);
                    return `translate(${x}, ${y})`;
                });
        }

        // Update protected level lines and labels
        if (levelLayer) {
            levelLayer.selectAll('.pae-protected-line line')
                .attr('x1', function(d) { return d ? xScale(new Date(d.timestamp)) : 0; })
                .attr('y1', function(d) { return d ? yScale(d.price) : 0; })
                .attr('x2', xEnd)
                .attr('y2', function(d) { return d ? yScale(d.price) : 0; });

            levelLayer.selectAll('.pae-protected-line text')
                .attr('x', xEnd + 5)
                .attr('y', function(d) { return d ? yScale(d.price) + 4 : 0; });

            // Update break level lines
            levelLayer.selectAll('.pae-break-level')
                .attr('x1', function(d) { return d ? xScale(new Date(d.timestamp)) : 0; })
                .attr('y1', function(d) { return d ? yScale(d.level) : 0; })
                .attr('x2', xEnd)
                .attr('y2', function(d) { return d ? yScale(d.level) : 0; });
        }
    }

    /**
     * Render BOS/CHoCH labels
     */
    function renderLabels(breaks) {
        if (!labelLayer || !xScale || !yScale) return;

        // Bind data
        const labels = labelLayer.selectAll('.pae-break-label')
            .data(breaks, d => d.id);

        // Enter
        const labelEnter = labels.enter()
            .append('g')
            .attr('class', d => `pae-break-label pae-${d.type.toLowerCase()}-${d.direction}`)
            .attr('transform', d => {
                const x = xScale(new Date(d.timestamp));
                const y = yScale(d.level);
                return `translate(${x}, ${y})`;
            })
            .style('cursor', 'pointer')
            .on('mouseenter', function (event, d) {
                showTooltip(event, d);
            })
            .on('mouseleave', hideTooltip);

        // Background
        labelEnter.append('rect')
            .attr('class', 'pae-label-bg')
            .attr('rx', 3)
            .attr('ry', 3)
            .attr('x', -18)
            .attr('y', d => d.direction === 'up' ? -22 : 6)
            .attr('width', 36)
            .attr('height', 16)
            .attr('fill', d => getColor(d.type, d.direction) + '30');

        // Text
        labelEnter.append('text')
            .attr('class', 'pae-label-text')
            .attr('text-anchor', 'middle')
            .attr('y', d => d.direction === 'up' ? -10 : 18)
            .attr('font-size', 10)
            .attr('font-weight', 'bold')
            .attr('fill', d => getColor(d.type, d.direction))
            .text(d => d.type);

        // Update
        labels.attr('transform', d => {
            const x = xScale(new Date(d.timestamp));
            const y = yScale(d.level);
            return `translate(${x}, ${y})`;
        });

        // Exit
        labels.exit().remove();
    }

    /**
     * Render protected levels as horizontal lines
     */
    function renderLevels(levels) {
        if (!levelLayer || !xScale || !yScale) return;

        // Filter unbroken only
        const unbroken = levels.filter(l => !l.broken);

        // Get visible x range
        const xDomain = xScale.domain();
        const xEnd = xScale(xDomain[1]);

        // Bind data
        const lines = levelLayer.selectAll('.pae-protected-line')
            .data(unbroken, d => d.id);

        // Enter
        const lineEnter = lines.enter()
            .append('g')
            .attr('class', d => `pae-protected-line pae-level-${d.kind}`);

        // Line
        lineEnter.append('line')
            .attr('x1', d => xScale(new Date(d.timestamp)))
            .attr('y1', d => yScale(d.price))
            .attr('x2', xEnd)
            .attr('y2', d => yScale(d.price))
            .attr('stroke', d => d.kind === 'high' ? colors.protected_high : colors.protected_low)
            .attr('stroke-width', 1)
            .attr('stroke-dasharray', '4,2')
            .style('opacity', 0.6);

        // Price label on right
        lineEnter.append('text')
            .attr('x', xEnd + 5)
            .attr('y', d => yScale(d.price) + 4)
            .attr('font-size', 9)
            .attr('fill', d => d.kind === 'high' ? colors.protected_high : colors.protected_low)
            .text(d => d.price.toFixed(2));

        // Update
        lines.select('line')
            .attr('x1', d => xScale(new Date(d.timestamp)))
            .attr('y1', d => yScale(d.price))
            .attr('x2', xEnd)
            .attr('y2', d => yScale(d.price));

        lines.select('text')
            .attr('x', xEnd + 5)
            .attr('y', d => yScale(d.price) + 4);

        // Exit
        lines.exit().remove();
    }

    /**
     * Render structure break levels (horizontal lines at break points)
     */
    function renderBreakLevels(breaks) {
        if (!levelLayer || !xScale || !yScale) return;

        const xDomain = xScale.domain();
        const xEnd = xScale(xDomain[1]);

        // Bind data
        const lines = levelLayer.selectAll('.pae-break-level')
            .data(breaks, d => d.id);

        // Enter
        lines.enter()
            .append('line')
            .attr('class', d => `pae-break-level pae-break-${d.type.toLowerCase()}`)
            .attr('x1', d => xScale(new Date(d.timestamp)))
            .attr('y1', d => yScale(d.level))
            .attr('x2', xEnd)
            .attr('y2', d => yScale(d.level))
            .attr('stroke', d => getColor(d.type, d.direction))
            .attr('stroke-width', 1)
            .style('opacity', 0.3);

        // Update
        lines
            .attr('x1', d => xScale(new Date(d.timestamp)))
            .attr('y1', d => yScale(d.level))
            .attr('x2', xEnd)
            .attr('y2', d => yScale(d.level));

        // Exit
        lines.exit().remove();
    }

    /**
     * Render all structure elements
     */
    function render(data) {
        cachedData = data; // Cache for pan/zoom updates
        if (data.structure_breaks) {
            renderBreakLevels(data.structure_breaks);
            renderLabels(data.structure_breaks);
        }
        if (data.protected_levels) {
            renderLevels(data.protected_levels);
        }
    }

    /**
     * Get color for break type
     */
    function getColor(type, direction) {
        if (type === 'BOS') {
            return direction === 'up' ? colors.bos_up : colors.bos_down;
        } else {
            return direction === 'up' ? colors.choch_up : colors.choch_down;
        }
    }

    /**
     * Show tooltip
     */
    function showTooltip(event, brk) {
        let tooltip = d3.select('.pae-structure-tooltip');
        if (tooltip.empty()) {
            tooltip = d3.select('body').append('div')
                .attr('class', 'pae-structure-tooltip pae-tooltip');
        }

        const typeLabel = brk.type === 'BOS' ? 'Break of Structure' : 'Change of Character';
        const dirLabel = brk.direction === 'up' ? '↑ Bullish' : '↓ Bearish';

        tooltip.html(`
            <div class="pae-tooltip-title">${brk.type} - ${typeLabel}</div>
            <div class="pae-tooltip-row">
                <span class="pae-tooltip-label">Direction:</span>
                <span class="pae-tooltip-value ${brk.direction === 'up' ? 'bullish' : 'bearish'}">${dirLabel}</span>
            </div>
            <div class="pae-tooltip-row">
                <span class="pae-tooltip-label">Level:</span>
                <span class="pae-tooltip-value">${brk.level.toFixed(2)}</span>
            </div>
            <div class="pae-tooltip-row">
                <span class="pae-tooltip-label">Break Price:</span>
                <span class="pae-tooltip-value">${brk.break_price.toFixed(2)}</span>
            </div>
            <div class="pae-tooltip-row">
                <span class="pae-tooltip-label">Strength:</span>
                <span class="pae-tooltip-value">${(brk.strength * 100).toFixed(0)}%</span>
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
        d3.select('.pae-structure-tooltip').style('display', 'none');
    }

    /**
     * Clear all
     */
    function clear() {
        cachedData = null;
        if (labelLayer) labelLayer.selectAll('*').remove();
        if (levelLayer) levelLayer.selectAll('*').remove();
    }

    /**
     * Toggle visibility
     */
    function toggle(visible) {
        if (labelLayer) labelLayer.style('display', visible ? null : 'none');
        if (levelLayer) levelLayer.style('display', visible ? null : 'none');
    }

    // Public API
    return {
        init,
        updateScales,
        render,
        renderLabels,
        renderLevels,
        renderBreakLevels,
        clear,
        toggle
    };
})();

// Export
if (typeof module !== 'undefined' && module.exports) {
    module.exports = StructureRenderer;
}
