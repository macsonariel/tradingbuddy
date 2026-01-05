/**
 * OTE Zones Renderer - draws Optimal Trade Entry zones
 */

const OTEZonesRenderer = (function () {
    'use strict';

    let layer = null;
    let xScale = null;
    let yScale = null;
    let cachedData = null;

    function init(chartGroup, x, y) {
        xScale = x;
        yScale = y;
        chartGroup.selectAll('.smc-ote-zones').remove();
        layer = chartGroup.append('g').attr('class', 'smc-layer smc-ote-zones');
        console.log('✅ OTEZonesRenderer initialized');
    }

    function updateScales(x, y) {
        xScale = x;
        yScale = y;
        if (cachedData && layer) updatePositions();
    }

    function updatePositions() {
        if (!layer || !xScale || !yScale) return;
        const xDomain = xScale.domain();
        const xEnd = xScale(xDomain[1]);

        layer.selectAll('.smc-ote-zone .smc-ote-box')
            .attr('x', d => xScale(new Date(d.timestamp)))
            .attr('y', d => yScale(d.high))
            .attr('width', d => d.active ? xEnd - xScale(new Date(d.timestamp)) : 100)
            .attr('height', d => Math.abs(yScale(d.low) - yScale(d.high)));

        layer.selectAll('.smc-ote-zone .smc-ote-label')
            .attr('x', d => xScale(new Date(d.timestamp)) + 5)
            .attr('y', d => yScale(d.midpoint) + 4);

        layer.selectAll('.smc-ote-zone .smc-ote-midline')
            .attr('x1', d => xScale(new Date(d.timestamp)))
            .attr('y1', d => yScale(d.midpoint))
            .attr('x2', d => d.active ? xEnd : xScale(new Date(d.timestamp)) + 100)
            .attr('y2', d => yScale(d.midpoint));
    }

    function render(oteZones) {
        if (!layer || !xScale || !yScale) return;
        cachedData = oteZones;

        // Limit to most recent OTE zones
        const recentOTEs = oteZones.slice(-5);

        const xDomain = xScale.domain();
        const xEnd = xScale(xDomain[1]);

        const groups = layer.selectAll('.smc-ote-zone')
            .data(recentOTEs, d => d.id);

        const groupEnter = groups.enter()
            .append('g')
            .attr('class', d => `smc-ote-zone smc-ote-${d.direction} ${d.active ? 'smc-ote-active' : ''}`);

        groupEnter.append('rect')
            .attr('class', 'smc-ote-box')
            .attr('x', d => xScale(new Date(d.timestamp)))
            .attr('y', d => yScale(d.high))
            .attr('width', d => d.active ? xEnd - xScale(new Date(d.timestamp)) : 100)
            .attr('height', d => Math.abs(yScale(d.low) - yScale(d.high)));

        groupEnter.append('line')
            .attr('class', 'smc-ote-midline')
            .attr('x1', d => xScale(new Date(d.timestamp)))
            .attr('y1', d => yScale(d.midpoint))
            .attr('x2', d => d.active ? xEnd : xScale(new Date(d.timestamp)) + 100)
            .attr('y2', d => yScale(d.midpoint))
            .attr('stroke', d => d.direction === 'bullish' ? '#3b82f6' : '#f97316')
            .attr('stroke-width', 1)
            .attr('stroke-dasharray', '3,3')
            .style('opacity', 0.7);

        groupEnter.append('text')
            .attr('class', 'smc-ote-label')
            .attr('x', d => xScale(new Date(d.timestamp)) + 5)
            .attr('y', d => yScale(d.midpoint) + 4)
            .text(d => d.label || 'OTE');

        groups.exit().remove();
    }

    function clear() {
        cachedData = null;
        if (layer) layer.selectAll('*').remove();
    }

    function toggle(visible) {
        if (layer) layer.style('display', visible ? null : 'none');
    }

    return { init, updateScales, render, clear, toggle };
})();

if (typeof module !== 'undefined' && module.exports) {
    module.exports = OTEZonesRenderer;
}
