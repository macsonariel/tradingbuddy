/**
 * Order Blocks Renderer - draws demand/supply zones
 */

const OrderBlocksRenderer = (function () {
    'use strict';

    let layer = null;
    let xScale = null;
    let yScale = null;
    let cachedData = null;

    const colors = {
        demand: { fill: 'rgba(34, 197, 94, 0.15)', stroke: '#22c55e' },
        supply: { fill: 'rgba(239, 68, 68, 0.15)', stroke: '#ef4444' }
    };

    function init(chartGroup, x, y) {
        xScale = x;
        yScale = y;
        chartGroup.selectAll('.smc-order-blocks').remove();
        layer = chartGroup.append('g').attr('class', 'smc-layer smc-order-blocks');
        console.log('✅ OrderBlocksRenderer initialized');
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

        layer.selectAll('.smc-order-block .smc-ob-box')
            .attr('x', d => xScale(new Date(d.timestamp)))
            .attr('y', d => yScale(d.high))
            .attr('width', d => d.is_fresh ? xEnd - xScale(new Date(d.timestamp)) : 50)
            .attr('height', d => Math.abs(yScale(d.low) - yScale(d.high)));

        layer.selectAll('.smc-order-block .smc-ob-label')
            .attr('x', d => xScale(new Date(d.timestamp)) + 5)
            .attr('y', d => yScale(d.high) + 14);

        layer.selectAll('.smc-order-block .smc-ob-midline')
            .attr('x1', d => xScale(new Date(d.timestamp)))
            .attr('y1', d => yScale(d.midpoint))
            .attr('x2', d => d.is_fresh ? xEnd : xScale(new Date(d.timestamp)) + 50)
            .attr('y2', d => yScale(d.midpoint));
    }

    function render(orderBlocks) {
        if (!layer || !xScale || !yScale) return;
        cachedData = orderBlocks;

        const xDomain = xScale.domain();
        const xEnd = xScale(xDomain[1]);

        const groups = layer.selectAll('.smc-order-block')
            .data(orderBlocks, d => d.id);

        const groupEnter = groups.enter()
            .append('g')
            .attr('class', d => `smc-order-block smc-ob-${d.direction} ${d.is_fresh ? 'smc-ob-fresh' : 'smc-ob-mitigated'} smc-ob-conf-${d.confidence_rating || 'medium'}`)
            .style('cursor', 'pointer')
            .style('opacity', d => d.draw?.opacity || 1.0)
            .on('mouseenter', (event, d) => showTooltip(event, d))
            .on('mouseleave', hideTooltip);

        // Box
        groupEnter.append('rect')
            .attr('class', 'smc-ob-box')
            .attr('x', d => xScale(new Date(d.timestamp)))
            .attr('y', d => yScale(d.high))
            .attr('width', d => d.is_fresh ? xEnd - xScale(new Date(d.timestamp)) : 50)
            .attr('height', d => Math.abs(yScale(d.low) - yScale(d.high)))
            .attr('fill', d => d.direction === 'bullish' ? colors.demand.fill : colors.supply.fill)
            .attr('stroke', d => d.direction === 'bullish' ? colors.demand.stroke : colors.supply.stroke)
            .attr('stroke-width', d => d.is_fresh ? 2 : 1)
            .attr('stroke-dasharray', d => d.is_fresh ? null : '4,4');

        // Midline
        groupEnter.append('line')
            .attr('class', 'smc-ob-midline')
            .attr('x1', d => xScale(new Date(d.timestamp)))
            .attr('y1', d => yScale(d.midpoint))
            .attr('x2', d => d.is_fresh ? xEnd : xScale(new Date(d.timestamp)) + 50)
            .attr('y2', d => yScale(d.midpoint))
            .attr('stroke', d => d.direction === 'bullish' ? colors.demand.stroke : colors.supply.stroke)
            .attr('stroke-width', 1)
            .attr('stroke-dasharray', '2,2')
            .style('opacity', 0.5);

        // Label with confidence
        groupEnter.append('text')
            .attr('class', 'smc-ob-label')
            .attr('x', d => xScale(new Date(d.timestamp)) + 5)
            .attr('y', d => yScale(d.high) + 14)
            .attr('font-size', 10)
            .attr('font-weight', '500')
            .attr('fill', d => d.direction === 'bullish' ? colors.demand.stroke : colors.supply.stroke)
            .text(d => `${d.label || (d.direction === 'bullish' ? 'Demand OB' : 'Supply OB')} ${d.confidence_score ? `(${Math.round(d.confidence_score)}%)` : ''}`);

        // Confidence badge for high confidence zones
        groupEnter.filter(d => d.confidence_rating === 'high')
            .append('circle')
            .attr('class', 'smc-ob-conf-badge')
            .attr('cx', d => xScale(new Date(d.timestamp)) + 8)
            .attr('cy', d => yScale(d.high) - 8)
            .attr('r', 5)
            .attr('fill', '#22c55e')
            .attr('stroke', '#fff')
            .attr('stroke-width', 1);

        groups.exit().remove();
    }

    function showTooltip(event, ob) {
        let tooltip = d3.select('.smc-ob-tooltip');
        if (tooltip.empty()) {
            tooltip = d3.select('body').append('div').attr('class', 'smc-ob-tooltip smc-tooltip');
        }
        const confRating = ob.confidence_rating ? ob.confidence_rating.toUpperCase() : 'N/A';
        const confScore = ob.confidence_score ? ob.confidence_score.toFixed(1) + '%' : 'N/A';

        tooltip.html(`
            <div class="smc-tooltip-title">${ob.direction === 'bullish' ? 'Demand' : 'Supply'} Order Block</div>
            <div class="smc-tooltip-row"><span class="smc-tooltip-label">Confidence:</span><span class="smc-tooltip-value ${ob.confidence_rating}">${confScore} (${confRating})</span></div>
            <div class="smc-tooltip-row"><span class="smc-tooltip-label">Status:</span><span class="smc-tooltip-value">${ob.status}</span></div>
            <div class="smc-tooltip-row"><span class="smc-tooltip-label">Mitigated:</span><span class="smc-tooltip-value">${ob.mitigated_percent.toFixed(0)}%</span></div>
            <div class="smc-tooltip-row"><span class="smc-tooltip-label">Touches:</span><span class="smc-tooltip-value">${ob.touches}</span></div>
        `)
            .style('left', (event.pageX + 10) + 'px')
            .style('top', (event.pageY - 10) + 'px')
            .style('display', 'block');
    }

    function hideTooltip() {
        d3.select('.smc-ob-tooltip').style('display', 'none');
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
    module.exports = OrderBlocksRenderer;
}
