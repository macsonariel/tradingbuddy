/**
 * Breaker Blocks Renderer - draws broken order blocks
 */

const BreakerBlocksRenderer = (function () {
    'use strict';

    let layer = null;
    let xScale = null;
    let yScale = null;
    let cachedData = null;

    function init(chartGroup, x, y) {
        xScale = x;
        yScale = y;
        chartGroup.selectAll('.smc-breaker-blocks').remove();
        layer = chartGroup.append('g').attr('class', 'smc-layer smc-breaker-blocks');
        console.log('✅ BreakerBlocksRenderer initialized');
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

        layer.selectAll('.smc-breaker-block .smc-bb-box')
            .attr('x', d => xScale(new Date(d.timestamp)))
            .attr('y', d => yScale(d.high))
            .attr('width', d => xEnd - xScale(new Date(d.timestamp)))
            .attr('height', d => Math.abs(yScale(d.low) - yScale(d.high)));

        layer.selectAll('.smc-breaker-block .smc-bb-label')
            .attr('x', d => xScale(new Date(d.timestamp)) + 5)
            .attr('y', d => yScale(d.high) + 12);
    }

    function render(breakerBlocks) {
        if (!layer || !xScale || !yScale) return;
        cachedData = breakerBlocks;

        const xDomain = xScale.domain();
        const xEnd = xScale(xDomain[1]);

        const groups = layer.selectAll('.smc-breaker-block')
            .data(breakerBlocks, d => d.id);

        const groupEnter = groups.enter()
            .append('g')
            .attr('class', d => `smc-breaker-block smc-bb-${d.direction}`)
            .style('cursor', 'pointer');

        groupEnter.append('rect')
            .attr('class', 'smc-bb-box')
            .attr('x', d => xScale(new Date(d.timestamp)))
            .attr('y', d => yScale(d.high))
            .attr('width', d => xEnd - xScale(new Date(d.timestamp)))
            .attr('height', d => Math.abs(yScale(d.low) - yScale(d.high)));

        groupEnter.append('text')
            .attr('class', 'smc-bb-label')
            .attr('x', d => xScale(new Date(d.timestamp)) + 5)
            .attr('y', d => yScale(d.high) + 12)
            .text(d => d.label || 'Breaker');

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
    module.exports = BreakerBlocksRenderer;
}
