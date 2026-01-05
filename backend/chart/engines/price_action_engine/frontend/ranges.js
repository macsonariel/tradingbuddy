/**
 * Ranges Renderer - draws consolidation ranges, equilibrium, premium/discount zones
 */

const RangesRenderer = (function () {
    'use strict';

    // Layer reference
    let layer = null;
    let xScale = null;
    let yScale = null;

    // Cached data for re-rendering on pan/zoom
    let cachedRanges = null;

    // Colors
    const colors = {
        range: '#6b7280',
        premium: 'rgba(239, 68, 68, 0.12)',
        discount: 'rgba(34, 197, 94, 0.12)',
        equilibrium: '#6b7280'
    };

    /**
     * Initialize the renderer
     */
    function init(chartGroup, x, y) {
        xScale = x;
        yScale = y;

        // Remove existing layer
        chartGroup.selectAll('.pae-ranges').remove();

        // Create layer
        layer = chartGroup.append('g')
            .attr('class', 'pae-layer pae-ranges');

        console.log('✅ RangesRenderer initialized');
    }

    /**
     * Update scales and re-render positions
     */
    function updateScales(x, y) {
        xScale = x;
        yScale = y;
        // Re-render with cached data if available
        if (cachedRanges && cachedRanges.length > 0 && layer) {
            updatePositions();
        }
    }

    /**
     * Update element positions without re-binding data (for pan/zoom)
     */
    function updatePositions() {
        if (!layer || !xScale || !yScale || !cachedRanges) return;

        const xDomain = xScale.domain();
        const xEnd = xScale(xDomain[1]);

        // Update range boxes
        layer.selectAll('.pae-range-box .pae-range-main')
            .attr('x', function(d) { return d ? xScale(new Date(d.start_timestamp)) : 0; })
            .attr('y', function(d) { return d ? yScale(d.high) : 0; })
            .attr('width', function(d) {
                if (!d) return 0;
                const endX = d.active ? xEnd : xScale(new Date(d.end_timestamp));
                return Math.max(0, endX - xScale(new Date(d.start_timestamp)));
            })
            .attr('height', function(d) { return d ? Math.abs(yScale(d.low) - yScale(d.high)) : 0; });

        layer.selectAll('.pae-range-box .pae-range-label')
            .attr('x', function(d) { return d ? xScale(new Date(d.start_timestamp)) + 5 : 0; })
            .attr('y', function(d) { return d ? yScale(d.high) + 14 : 0; });

        // Update premium zones
        layer.selectAll('.pae-premium-group .pae-premium-zone')
            .attr('x', function(d) { return d ? xScale(new Date(d.x)) : 0; })
            .attr('y', function(d) { return d ? yScale(d.high) : 0; })
            .attr('width', function(d) { return d ? xEnd - xScale(new Date(d.x)) : 0; })
            .attr('height', function(d) { return d ? Math.abs(yScale(d.low) - yScale(d.high)) : 0; });

        layer.selectAll('.pae-premium-group .pae-zone-label')
            .attr('x', xEnd - 5)
            .attr('y', function(d) { return d ? yScale(d.high) + 12 : 0; });

        // Update discount zones
        layer.selectAll('.pae-discount-group .pae-discount-zone')
            .attr('x', function(d) { return d ? xScale(new Date(d.x)) : 0; })
            .attr('y', function(d) { return d ? yScale(d.high) : 0; })
            .attr('width', function(d) { return d ? xEnd - xScale(new Date(d.x)) : 0; })
            .attr('height', function(d) { return d ? Math.abs(yScale(d.low) - yScale(d.high)) : 0; });

        layer.selectAll('.pae-discount-group .pae-zone-label')
            .attr('x', xEnd - 5)
            .attr('y', function(d) { return d ? yScale(d.low) - 4 : 0; });

        // Update equilibrium lines
        layer.selectAll('.pae-eq-line line')
            .attr('x1', function(d) { return d ? xScale(new Date(d.x)) : 0; })
            .attr('y1', function(d) { return d ? yScale(d.price) : 0; })
            .attr('x2', xEnd)
            .attr('y2', function(d) { return d ? yScale(d.price) : 0; });

        layer.selectAll('.pae-eq-line text')
            .attr('x', xEnd - 5)
            .attr('y', function(d) { return d ? yScale(d.price) - 4 : 0; });
    }

    /**
     * Render range boxes with labels
     */
    function renderBoxes(ranges) {
        if (!layer || !xScale || !yScale) return;

        const xDomain = xScale.domain();
        const xEnd = xScale(xDomain[1]);

        // Bind data
        const boxes = layer.selectAll('.pae-range-box')
            .data(ranges, d => d.id);

        // Enter
        const boxEnter = boxes.enter()
            .append('g')
            .attr('class', d => `pae-range-box ${d.active ? 'pae-range-active' : ''}`);

        // Main rectangle
        boxEnter.append('rect')
            .attr('class', 'pae-range-main')
            .attr('x', d => xScale(new Date(d.start_timestamp)))
            .attr('y', d => yScale(d.high))
            .attr('width', d => {
                const endX = d.active ? xEnd : xScale(new Date(d.end_timestamp));
                return Math.max(0, endX - xScale(new Date(d.start_timestamp)));
            })
            .attr('height', d => Math.abs(yScale(d.low) - yScale(d.high)))
            .attr('fill', 'rgba(107, 114, 128, 0.1)')
            .attr('stroke', colors.range)
            .attr('stroke-width', 1);

        // Range label (top left corner)
        boxEnter.append('text')
            .attr('class', 'pae-range-label')
            .attr('x', d => xScale(new Date(d.start_timestamp)) + 5)
            .attr('y', d => yScale(d.high) + 14)
            .attr('font-size', 10)
            .attr('font-weight', '500')
            .attr('fill', colors.range)
            .text(d => d.active ? 'RANGE (Active)' : 'RANGE');

        // Update
        boxes.select('.pae-range-main')
            .attr('x', d => xScale(new Date(d.start_timestamp)))
            .attr('y', d => yScale(d.high))
            .attr('width', d => {
                const endX = d.active ? xEnd : xScale(new Date(d.end_timestamp));
                return Math.max(0, endX - xScale(new Date(d.start_timestamp)));
            })
            .attr('height', d => Math.abs(yScale(d.low) - yScale(d.high)));

        boxes.select('.pae-range-label')
            .attr('x', d => xScale(new Date(d.start_timestamp)) + 5)
            .attr('y', d => yScale(d.high) + 14);

        // Exit
        boxes.exit().remove();
    }

    /**
     * Render premium/discount zones with labels
     */
    function renderZones(ranges) {
        if (!layer || !xScale || !yScale) return;

        // Only active ranges
        const activeRanges = ranges.filter(r => r.active);
        const xDomain = xScale.domain();
        const xEnd = xScale(xDomain[1]);

        // Premium zones
        const premiumData = activeRanges.map(r => ({
            id: `prm_${r.id}`,
            x: r.start_timestamp,
            high: r.high,
            low: r.premium_zone
        }));

        const premiumZones = layer.selectAll('.pae-premium-group')
            .data(premiumData, d => d.id);

        const premiumEnter = premiumZones.enter()
            .append('g')
            .attr('class', 'pae-premium-group');

        premiumEnter.append('rect')
            .attr('class', 'pae-premium-zone')
            .attr('x', d => xScale(new Date(d.x)))
            .attr('y', d => yScale(d.high))
            .attr('width', d => xEnd - xScale(new Date(d.x)))
            .attr('height', d => Math.abs(yScale(d.low) - yScale(d.high)))
            .attr('fill', colors.premium);

        premiumEnter.append('text')
            .attr('class', 'pae-zone-label')
            .attr('x', d => xEnd - 5)
            .attr('y', d => yScale(d.high) + 12)
            .attr('text-anchor', 'end')
            .attr('font-size', 9)
            .attr('fill', '#ef4444')
            .text('PREMIUM');

        premiumZones.select('.pae-premium-zone')
            .attr('x', d => xScale(new Date(d.x)))
            .attr('y', d => yScale(d.high))
            .attr('width', d => xEnd - xScale(new Date(d.x)))
            .attr('height', d => Math.abs(yScale(d.low) - yScale(d.high)));

        premiumZones.select('.pae-zone-label')
            .attr('x', xEnd - 5)
            .attr('y', d => yScale(d.high) + 12);

        premiumZones.exit().remove();

        // Discount zones
        const discountData = activeRanges.map(r => ({
            id: `dsc_${r.id}`,
            x: r.start_timestamp,
            high: r.discount_zone,
            low: r.low
        }));

        const discountZones = layer.selectAll('.pae-discount-group')
            .data(discountData, d => d.id);

        const discountEnter = discountZones.enter()
            .append('g')
            .attr('class', 'pae-discount-group');

        discountEnter.append('rect')
            .attr('class', 'pae-discount-zone')
            .attr('x', d => xScale(new Date(d.x)))
            .attr('y', d => yScale(d.high))
            .attr('width', d => xEnd - xScale(new Date(d.x)))
            .attr('height', d => Math.abs(yScale(d.low) - yScale(d.high)))
            .attr('fill', colors.discount);

        discountEnter.append('text')
            .attr('class', 'pae-zone-label')
            .attr('x', d => xEnd - 5)
            .attr('y', d => yScale(d.low) - 4)
            .attr('text-anchor', 'end')
            .attr('font-size', 9)
            .attr('fill', '#22c55e')
            .text('DISCOUNT');

        discountZones.select('.pae-discount-zone')
            .attr('x', d => xScale(new Date(d.x)))
            .attr('y', d => yScale(d.high))
            .attr('width', d => xEnd - xScale(new Date(d.x)))
            .attr('height', d => Math.abs(yScale(d.low) - yScale(d.high)));

        discountZones.select('.pae-zone-label')
            .attr('x', xEnd - 5)
            .attr('y', d => yScale(d.low) - 4);

        discountZones.exit().remove();
    }

    /**
     * Render equilibrium lines
     */
    function renderEquilibrium(ranges) {
        if (!layer || !xScale || !yScale) return;

        // Only active ranges
        const activeRanges = ranges.filter(r => r.active);
        const xDomain = xScale.domain();
        const xEnd = xScale(xDomain[1]);

        const eqData = activeRanges.map(r => ({
            id: `eq_${r.id}`,
            x: r.start_timestamp,
            price: r.equilibrium
        }));

        // Lines
        const eqLines = layer.selectAll('.pae-eq-line')
            .data(eqData, d => d.id);

        const eqEnter = eqLines.enter()
            .append('g')
            .attr('class', 'pae-eq-line');

        eqEnter.append('line')
            .attr('x1', d => xScale(new Date(d.x)))
            .attr('y1', d => yScale(d.price))
            .attr('x2', xEnd)
            .attr('y2', d => yScale(d.price))
            .attr('stroke', colors.equilibrium)
            .attr('stroke-width', 1)
            .attr('stroke-dasharray', '4,4')
            .style('opacity', 0.7);

        eqEnter.append('text')
            .attr('x', xEnd - 5)
            .attr('y', d => yScale(d.price) - 4)
            .attr('text-anchor', 'end')
            .attr('font-size', 9)
            .attr('font-weight', 'bold')
            .attr('fill', colors.equilibrium)
            .text('EQ 50%');

        // Update
        eqLines.select('line')
            .attr('x1', d => xScale(new Date(d.x)))
            .attr('y1', d => yScale(d.price))
            .attr('x2', xEnd)
            .attr('y2', d => yScale(d.price));

        eqLines.select('text')
            .attr('x', xEnd - 5)
            .attr('y', d => yScale(d.price) - 4);

        // Exit
        eqLines.exit().remove();
    }

    /**
     * Render all range elements
     */
    function render(ranges) {
        cachedRanges = ranges; // Cache for pan/zoom updates
        renderBoxes(ranges);
        renderZones(ranges);
        renderEquilibrium(ranges);
    }

    /**
     * Clear all
     */
    function clear() {
        cachedRanges = null;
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
        renderBoxes,
        renderZones,
        renderEquilibrium,
        clear,
        toggle
    };
})();

// Export
if (typeof module !== 'undefined' && module.exports) {
    module.exports = RangesRenderer;
}
