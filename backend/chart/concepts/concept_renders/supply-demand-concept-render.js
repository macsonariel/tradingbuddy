/**
 * Supply/Demand Concept Render (D3)
 *
 * Renders order-block style supply (red) and demand (green) zones as
 * horizontal boxes over the candlestick chart. Input format matches the
 * Python `detect_supply_demand_zones` output:
 *
 *   {
 *     timeframe: "1h",
 *     zones: [
 *       {
 *         kind: "demand" | "supply",
 *         direction: "bullish" | "bearish",
 *         start_index: number,
 *         end_index: number,
 *         top: number,
 *         bottom: number,
 *         ob_volume: number,
 *         breaker: boolean,
 *         break_index: number | null,
 *         is_active: boolean
 *       },
 *       ...
 *     ]
 *   }
 */

function renderSupplyDemandConceptD3(sdData, chartData, overlay, xScale, yScale, options = {}) {
    const {
        showZones = true,
        showLabels = true,
        clearExisting = true,
        // Colors roughly matching common OB / supply-demand styling
        demandColor = 'rgba(34, 197, 94, 0.35)',      // green fill
        supplyColor = 'rgba(239, 68, 68, 0.35)',      // red fill
        inactiveOpacity = 0.25,
        borderOpacity = 0.2,
    } = options;

    if (!sdData || !chartData || !Array.isArray(chartData.x)) {
        return { zoneCount: 0 };
    }

    if (clearExisting) {
        overlay.selectAll('.supply-demand').remove();
        overlay.selectAll('.supply-demand-concept-group').remove();
    }

    const root = overlay.append('g')
        .attr('class', 'supply-demand supply-demand-concept-group');

    const zones = Array.isArray(sdData.zones) ? sdData.zones : [];
    if (!showZones || zones.length === 0) {
        return { zoneCount: 0 };
    }

    const zonesGroup = root.append('g').attr('class', 'supply-demand-group');
    let zoneCount = 0;

    zones.forEach((zone) => {
        const startIndex = zone.start_index ?? zone.startIndex;
        const endIndex = zone.end_index ?? zone.endIndex ?? startIndex;

        if (startIndex == null || endIndex == null) return;
        if (startIndex < 0 || endIndex < 0) return;
        if (startIndex >= chartData.x.length || endIndex >= chartData.x.length) return;

        const startTime = new Date(chartData.x[startIndex]);
        const endTime = new Date(chartData.x[endIndex]);
        const x1 = xScale(startTime);
        const x2 = xScale(endTime);
        if (!Number.isFinite(x1) || !Number.isFinite(x2) || x2 <= x1) return;

        const topPrice = zone.top;
        const bottomPrice = zone.bottom;
        if (topPrice == null || bottomPrice == null) return;

        const yTop = yScale(topPrice);
        const yBottom = yScale(bottomPrice);
        if (!Number.isFinite(yTop) || !Number.isFinite(yBottom) || yBottom <= yTop) return;

        const x = x1;
        const width = x2 - x1;
        const y = yTop;
        const height = yBottom - yTop;
        if (width <= 0 || height <= 0) return;

        const kind = (zone.kind || '').toLowerCase();
        const isDemand = kind === 'demand' || zone.direction === 'bullish';
        const isActive = zone.is_active !== false && !zone.breaker;

        const fillColor = isDemand ? demandColor : supplyColor;
        const baseOpacity = isActive ? 1.0 : inactiveOpacity;
        const strokeColor = isDemand ? 'rgba(34, 197, 94, 1)' : 'rgba(239, 68, 68, 1)';

        // Zone rectangle
        zonesGroup.append('rect')
            .attr('class', `supply-demand-zone ${isDemand ? 'demand' : 'supply'} ${isActive ? 'active' : 'inactive'}`)
            .attr('x', x)
            .attr('y', y)
            .attr('width', width)
            .attr('height', height)
            .attr('fill', fillColor)
            .attr('opacity', baseOpacity)
            .attr('stroke', strokeColor)
            .attr('stroke-width', 1)
            .attr('stroke-opacity', borderOpacity)
            .style('pointer-events', 'none');

        if (showLabels) {
            const labelX = x + width / 2;
            const labelY = y + height / 2;

            const labelText = isDemand ? 'Demand' : 'Supply';

            zonesGroup.append('text')
                .attr('class', 'supply-demand-label')
                .attr('x', labelX)
                .attr('y', labelY + 3)
                .attr('text-anchor', 'middle')
                .attr('font-size', 10)
                .attr('font-weight', '600')
                .attr('fill', isDemand ? '#16a34a' : '#dc2626')
                .attr('opacity', 0.9)
                .style('pointer-events', 'none')
                .text(labelText);
        }

        zoneCount++;
    });

    return { zoneCount };
}

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        renderSupplyDemandConceptD3,
    };
}





