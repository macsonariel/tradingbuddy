/**
 * Inducement Renderer - draws minor liquidity traps
 */

const InducementRenderer = (function () {
    'use strict';

    let layer = null;
    let xScale = null;
    let yScale = null;
    let cachedData = null;

    function init(chartGroup, x, y) {
        xScale = x;
        yScale = y;
        chartGroup.selectAll('.smc-inducements').remove();
        layer = chartGroup.append('g').attr('class', 'smc-layer smc-inducements');
        console.log('✅ InducementRenderer initialized');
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

        layer.selectAll('.smc-inducement .smc-ind-line')
            .attr('x1', d => xScale(new Date(d.timestamp)))
            .attr('y1', d => yScale(d.price))
            .attr('x2', d => d.swept ? xScale(new Date(d.timestamp)) + 30 : xEnd)
            .attr('y2', d => yScale(d.price));

        layer.selectAll('.smc-inducement .smc-ind-label')
            .attr('x', d => xScale(new Date(d.timestamp)) + 5)
            .attr('y', d => yScale(d.price) - 4);
    }

    function render(inducements) {
        if (!layer || !xScale || !yScale) return;
        cachedData = inducements;

        const xDomain = xScale.domain();
        const xEnd = xScale(xDomain[1]);

        // Limit to recent unswept inducements
        const activeInducements = inducements.filter(i => !i.swept).slice(-10);

        const groups = layer.selectAll('.smc-inducement')
            .data(activeInducements, d => d.id);

        const groupEnter = groups.enter()
            .append('g')
            .attr('class', d => `smc-inducement ${d.swept ? 'smc-ind-swept' : ''}`);

        groupEnter.append('line')
            .attr('class', 'smc-ind-line')
            .attr('x1', d => xScale(new Date(d.timestamp)))
            .attr('y1', d => yScale(d.price))
            .attr('x2', d => d.swept ? xScale(new Date(d.timestamp)) + 30 : xEnd)
            .attr('y2', d => yScale(d.price));

        groupEnter.append('text')
            .attr('class', 'smc-ind-label')
            .attr('x', d => xScale(new Date(d.timestamp)) + 5)
            .attr('y', d => yScale(d.price) - 4)
            .text(d => d.label || 'IDM');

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
    module.exports = InducementRenderer;
}
