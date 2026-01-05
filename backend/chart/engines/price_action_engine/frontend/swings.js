/**
 * Swings Renderer - draws swing points, swing lines, and labels
 */

const SwingsRenderer = (function () {
    'use strict';

    // Layer reference
    let layer = null;
    let xScale = null;
    let yScale = null;

    // Cached data for re-rendering on pan/zoom
    let cachedSwings = null;

    // Colors
    const colors = {
        high: '#ef4444',      // Red
        low: '#22c55e',       // Green
        lineUp: '#22c55e',
        lineDown: '#ef4444',
        HH: '#22c55e',        // Higher High - green
        HL: '#22c55e',        // Higher Low - green
        LH: '#ef4444',        // Lower High - red
        LL: '#ef4444'         // Lower Low - red
    };

    /**
     * Initialize the renderer
     */
    function init(chartGroup, x, y) {
        xScale = x;
        yScale = y;

        // Remove existing layer
        chartGroup.selectAll('.pae-swings').remove();

        // Create layer
        layer = chartGroup.append('g')
            .attr('class', 'pae-layer pae-swings');

        console.log('✅ SwingsRenderer initialized');
    }

    /**
     * Update scales and re-render positions
     */
    function updateScales(x, y) {
        xScale = x;
        yScale = y;
        // Re-render with cached data if available - call synchronously
        if (cachedSwings && cachedSwings.length > 0 && layer) {
            console.log('[SwingsRenderer] updateScales -> updatePositions with', cachedSwings.length, 'swings');
            updatePositions();
        } else {
            console.log('[SwingsRenderer] updateScales - no cached data or layer', {
                hasCachedSwings: !!cachedSwings,
                swingsLength: cachedSwings?.length,
                hasLayer: !!layer
            });
        }
    }

    /**
     * Update element positions without re-binding data (for pan/zoom)
     */
    function updatePositions() {
        if (!layer || !xScale || !yScale || !cachedSwings) {
            console.log('[SwingsRenderer] updatePositions - early exit', {
                hasLayer: !!layer,
                hasXScale: !!xScale,
                hasYScale: !!yScale,
                hasCachedSwings: !!cachedSwings
            });
            return;
        }

        const groups = layer.selectAll('.pae-swing-group');
        if (groups.empty()) {
            console.log('[SwingsRenderer] updatePositions - no groups found');
            return;
        }
        
        console.log('[SwingsRenderer] updatePositions - updating', groups.size(), 'groups');

        // Update swing groups (points + labels)
        groups.attr('transform', function(d) {
            if (!d || !d.timestamp || d.price === undefined) return null;
            const x = xScale(new Date(d.timestamp));
            const y = yScale(d.price);
            return `translate(${x}, ${y})`;
        });

        // Update swing lines
        layer.selectAll('.pae-swing-line')
            .attr('x1', function(d) { return d ? xScale(new Date(d.x1)) : 0; })
            .attr('y1', function(d) { return d ? yScale(d.y1) : 0; })
            .attr('x2', function(d) { return d ? xScale(new Date(d.x2)) : 0; })
            .attr('y2', function(d) { return d ? yScale(d.y2) : 0; });
    }

    /**
     * Render swing points with labels
     */
    function renderPoints(swings) {
        if (!layer || !xScale || !yScale) return;

        // Bind data for groups (point + label)
        const groups = layer.selectAll('.pae-swing-group')
            .data(swings, d => d.id);

        // Enter
        const groupEnter = groups.enter()
            .append('g')
            .attr('class', d => `pae-swing-group pae-swing-${d.kind} pae-swing-${d.degree}`)
            .attr('transform', d => `translate(${xScale(new Date(d.timestamp))}, ${yScale(d.price)})`)
            .style('cursor', 'pointer')
            .on('mouseenter', function (event, d) {
                d3.select(this).select('circle').attr('r', d.degree === 'internal' ? 6 : 8);
                showTooltip(event, d);
            })
            .on('mouseleave', function (event, d) {
                d3.select(this).select('circle').attr('r', d.degree === 'internal' ? 4 : 6);
                hideTooltip();
            });

        // Circle
        groupEnter.append('circle')
            .attr('class', 'pae-swing-point')
            .attr('r', d => d.degree === 'internal' ? 4 : 6)
            .attr('fill', d => d.kind === 'high' ? colors.high : colors.low)
            .attr('stroke', '#ffffff')
            .attr('stroke-width', 1)
            .style('opacity', 0)
            .transition()
            .duration(300)
            .style('opacity', 1);

        // Label text (HH, HL, LH, LL)
        groupEnter.append('text')
            .attr('class', 'pae-swing-label')
            .attr('x', 0)
            .attr('y', d => d.kind === 'high' ? -12 : 18)
            .attr('text-anchor', 'middle')
            .attr('font-size', d => d.degree === 'external' ? 11 : 9)
            .attr('font-weight', 'bold')
            .attr('fill', d => {
                if (d.label) {
                    return colors[d.label] || (d.kind === 'high' ? colors.high : colors.low);
                }
                return d.kind === 'high' ? colors.high : colors.low;
            })
            .attr('stroke', 'rgba(0,0,0,0.5)')
            .attr('stroke-width', 0.5)
            .text(d => d.label || (d.kind === 'high' ? 'H' : 'L'))
            .style('opacity', 0)
            .transition()
            .duration(300)
            .style('opacity', 1);

        // Update
        groups.attr('transform', d => `translate(${xScale(new Date(d.timestamp))}, ${yScale(d.price)})`);

        // Exit
        groups.exit()
            .transition()
            .duration(200)
            .style('opacity', 0)
            .remove();
    }

    /**
     * Render swing lines (zigzag pattern)
     */
    function renderLines(swings) {
        if (!layer || !xScale || !yScale) return;

        // Sort swings by index
        const sortedSwings = [...swings].sort((a, b) => a.index - b.index);

        if (sortedSwings.length < 2) {
            layer.selectAll('.pae-swing-line').remove();
            return;
        }

        // Create line data
        const lineData = [];
        for (let i = 1; i < sortedSwings.length; i++) {
            const prev = sortedSwings[i - 1];
            const curr = sortedSwings[i];
            lineData.push({
                id: `sl_${prev.id}_${curr.id}`,
                x1: prev.timestamp,
                y1: prev.price,
                x2: curr.timestamp,
                y2: curr.price,
                color: curr.price > prev.price ? colors.lineUp : colors.lineDown
            });
        }

        // Bind data
        const lines = layer.selectAll('.pae-swing-line')
            .data(lineData, d => d.id);

        // Enter
        lines.enter()
            .append('line')
            .attr('class', 'pae-swing-line')
            .attr('x1', d => xScale(new Date(d.x1)))
            .attr('y1', d => yScale(d.y1))
            .attr('x2', d => xScale(new Date(d.x2)))
            .attr('y2', d => yScale(d.y2))
            .attr('stroke', d => d.color)
            .attr('stroke-width', 1.5)
            .style('opacity', 0.7);

        // Update
        lines
            .attr('x1', d => xScale(new Date(d.x1)))
            .attr('y1', d => yScale(d.y1))
            .attr('x2', d => xScale(new Date(d.x2)))
            .attr('y2', d => yScale(d.y2));

        // Exit
        lines.exit().remove();
    }

    /**
     * Render both points and lines
     */
    function render(swings) {
        cachedSwings = swings; // Cache for pan/zoom updates
        renderLines(swings);
        renderPoints(swings);
    }

    /**
     * Show tooltip
     */
    function showTooltip(event, swing) {
        let tooltip = d3.select('.pae-swing-tooltip');
        if (tooltip.empty()) {
            tooltip = d3.select('body').append('div')
                .attr('class', 'pae-swing-tooltip pae-tooltip');
        }

        const labelDisplay = swing.label || (swing.kind === 'high' ? 'Swing High' : 'Swing Low');

        tooltip.html(`
            <div class="pae-tooltip-title">${labelDisplay}</div>
            <div class="pae-tooltip-row">
                <span class="pae-tooltip-label">Price:</span>
                <span class="pae-tooltip-value">${swing.price.toFixed(2)}</span>
            </div>
            <div class="pae-tooltip-row">
                <span class="pae-tooltip-label">Type:</span>
                <span class="pae-tooltip-value">${swing.degree === 'external' ? 'Major' : 'Minor'}</span>
            </div>
            <div class="pae-tooltip-row">
                <span class="pae-tooltip-label">Strength:</span>
                <span class="pae-tooltip-value">${(swing.strength * 100).toFixed(0)}%</span>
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
        d3.select('.pae-swing-tooltip').style('display', 'none');
    }

    /**
     * Clear all
     */
    function clear() {
        cachedSwings = null;
        if (layer) {
            layer.selectAll('*').remove();
        }
    }

    /**
     * Toggle visibility
     */
    function toggle(visible) {
        if (layer) {
            layer.style('display', visible ? null : 'none');
        }
    }

    // Public API
    return {
        init,
        updateScales,
        render,
        renderPoints,
        renderLines,
        clear,
        toggle
    };
})();

// Export
if (typeof module !== 'undefined' && module.exports) {
    module.exports = SwingsRenderer;
}
