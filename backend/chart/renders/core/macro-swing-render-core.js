/**
 * Core Macro Swing Render Logic
 *
 * This contains the shared drawing logic for macro swings.
 * Admin and user versions extend this with custom styling/animations.
 */

import { BaseRender } from './base-render.js';

export class MacroSwingRenderCore extends BaseRender {
    constructor(chart, config = {}) {
        super(chart, {
            showLabels: true,
            showBOS: true,
            showCHOCH: true,
            showLines: true,
            showBreakLines: true,
            clearExisting: true,
            ...config
        });
    }

    /**
     * Main render method - draws swings on the chart
     * @param {Array} swings - Macro swing data
     * @param {Object} chartData - OHLCV data
     * @param {Object} overlay - D3 overlay group
     * @param {Function} xScale - D3 x scale function
     * @param {Function} yScale - D3 y scale function
     * @returns {Object} - Rendered elements metadata
     */
    async render(swings, chartData, overlay, xScale, yScale) {
        if (!swings || swings.length === 0) {
            return { lines: [], labels: [], count: 0 };
        }

        // Clear existing elements
        if (this.config.clearExisting) {
            this.clearOverlay(overlay);
        }

        const swingsGroup = overlay.append('g').attr('class', 'swings-group');
        const lines = [];
        const labels = [];

        // Draw break lines (BOS/CHOCH horizontal lines)
        if (this.config.showBreakLines) {
            this.drawBreakLines(swings, chartData, swingsGroup, xScale, yScale);
        }

        // Draw swing connection lines
        if (this.config.showLines) {
            this.drawSwingLines(swings, swingsGroup, xScale, yScale, lines);
        }

        // Draw swing labels
        if (this.config.showLabels) {
            this.drawSwingLabels(swings, swingsGroup, xScale, yScale, labels);
        }

        this.isRendered = true;
        return { lines, labels, count: swings.length };
    }

    /**
     * Clear all swing overlays
     */
    clearOverlay(overlay) {
        overlay.selectAll('.swing-line').remove();
        overlay.selectAll('.swing-label').remove();
        overlay.selectAll('.swing-bos').remove();
        overlay.selectAll('.swing-choch').remove();
        overlay.selectAll('.swing-break-line').remove();
        overlay.selectAll('.break-line-label').remove();
        overlay.selectAll('.break-line-label-bg').remove();
        overlay.selectAll('.break-tick').remove();
    }

    /**
     * Draw BOS/CHOCH break lines
     */
    drawBreakLines(swings, chartData, swingsGroup, xScale, yScale) {
        const breakLinesGroup = swingsGroup.append('g').attr('class', 'break-lines-group');

        // Debug: Log BOS/CHoCH counts
        const bosCount = swings.filter(s => s.bos && !s.choch).length;
        const chochCount = swings.filter(s => s.choch).length;
        const bothCount = swings.filter(s => s.bos && s.choch).length;
        console.log(`📊 Swing break analysis: ${bosCount} BOS-only, ${chochCount} CHoCH (${bothCount} had both flags), ${swings.length} total swings`);

        swings.forEach((swing, swingIndex) => {
            // Skip if no break data
            if (swing.brokenSwingIndex == null || swing.breakLevel == null) return;

            // PRIORITY: CHoCH takes priority over BOS
            const isCHOCH = swing.choch && this.config.showCHOCH;
            const isBOS = swing.bos && this.config.showBOS;

            if (!isCHOCH && !isBOS) return;

            // If both are true, CHoCH takes visual priority
            const renderAsCHOCH = isCHOCH;
            const renderAsBOS = isBOS && !isCHOCH;

            // Get the broken swing (start of horizontal level)
            const brokenSwing = swings[swing.brokenSwingIndex];
            if (!brokenSwing || !brokenSwing.timestamp) return;

            // Calculate line coordinates
            const { startTime, endTime, breakLevel } = this.calculateBreakLineCoordinates(
                swing, brokenSwing, chartData
            );

            const x1 = xScale(startTime);
            const x2 = xScale(endTime);
            const y = yScale(breakLevel);

            // Get styling based on type
            const styling = this.getBreakLineStyling(renderAsCHOCH, renderAsBOS, swing.type);

            // Draw the horizontal line
            breakLinesGroup.append('line')
                .attr('class', renderAsCHOCH ? 'swing-choch' : 'swing-bos')
                .attr('x1', x1)
                .attr('y1', y)
                .attr('x2', x2)
                .attr('y2', y)
                .attr('stroke', styling.color)
                .attr('stroke-width', styling.strokeWidth)
                .attr('stroke-dasharray', styling.dashArray)
                .attr('opacity', styling.opacity);

            // Draw end tick mark
            this.drawBreakTick(breakLinesGroup, x2, y, swing.type, styling);

            // Draw label
            this.drawBreakLineLabel(breakLinesGroup, swing, x2, y, renderAsCHOCH, styling);
        });
    }

    /**
     * Calculate break line start/end coordinates
     */
    calculateBreakLineCoordinates(swing, brokenSwing, chartData) {
        const startTime = new Date(brokenSwing.timestamp);
        const breakLevel = swing.breakLevel;
        let endTime = new Date(swing.timestamp); // fallback

        // Find the exact candle that closes above/below the break level
        if (chartData && chartData.x && chartData.close) {
            const brokenSwingTime = new Date(brokenSwing.timestamp).getTime();
            let brokenSwingCandleIndex = -1;

            // Find broken swing candle index
            for (let i = 0; i < chartData.x.length; i++) {
                if (new Date(chartData.x[i]).getTime() === brokenSwingTime) {
                    brokenSwingCandleIndex = i;
                    break;
                }
            }

            if (brokenSwingCandleIndex !== -1) {
                const isBreakingUp = swing.type === 'high';

                // Search forward for break candle
                for (let i = brokenSwingCandleIndex + 1; i < chartData.x.length; i++) {
                    const candleClose = chartData.close[i];

                    if (isBreakingUp ? candleClose > breakLevel : candleClose < breakLevel) {
                        endTime = new Date(chartData.x[i]);
                        break;
                    }
                }
            }
        }

        return { startTime, endTime, breakLevel };
    }

    /**
     * Get styling for break lines - override this in subclasses for custom styles
     */
    getBreakLineStyling(isCHOCH, isBOS, swingType) {
        if (isCHOCH) {
            return {
                color: swingType === 'high' ? '#22c55e' : '#ef4444', // Bullish/Bearish CHoCH
                strokeWidth: 1.5,
                dashArray: '5,3',
                opacity: 0.8
            };
        } else {
            return {
                color: swingType === 'high' ? '#3b82f6' : '#f59e0b', // Bullish/Bearish BOS
                strokeWidth: 1.5,
                dashArray: '2,2',
                opacity: 0.6
            };
        }
    }

    /**
     * Draw tick mark at end of break line
     */
    drawBreakTick(group, x, y, swingType, styling) {
        const tickHeight = 8;
        group.append('line')
            .attr('class', 'break-tick')
            .attr('x1', x)
            .attr('y1', y - tickHeight / 2)
            .attr('x2', x)
            .attr('y2', y + tickHeight / 2)
            .attr('stroke', styling.color)
            .attr('stroke-width', styling.strokeWidth)
            .attr('opacity', styling.opacity);
    }

    /**
     * Draw label for break line
     */
    drawBreakLineLabel(group, swing, x, y, isCHOCH, styling) {
        const labelText = isCHOCH ? 'CHoCH' : 'BOS';
        const labelOffset = swing.type === 'high' ? -12 : 12;

        // Background
        group.append('rect')
            .attr('class', 'break-line-label-bg')
            .attr('x', x + 5)
            .attr('y', y + labelOffset - 10)
            .attr('width', 45)
            .attr('height', 16)
            .attr('fill', styling.color)
            .attr('opacity', 0.9)
            .attr('rx', 3);

        // Text
        group.append('text')
            .attr('class', 'break-line-label')
            .attr('x', x + 27.5)
            .attr('y', y + labelOffset)
            .attr('text-anchor', 'middle')
            .attr('fill', '#ffffff')
            .attr('font-size', '10px')
            .attr('font-weight', 'bold')
            .text(labelText);
    }

    /**
     * Draw swing connection lines
     */
    drawSwingLines(swings, swingsGroup, xScale, yScale, lines) {
        const linesGroup = swingsGroup.append('g').attr('class', 'swing-lines-group');

        for (let i = 1; i < swings.length; i++) {
            const prevSwing = swings[i - 1];
            const currSwing = swings[i];

            if (!prevSwing.timestamp || !currSwing.timestamp) continue;

            const x1 = xScale(new Date(prevSwing.timestamp));
            const y1 = yScale(prevSwing.price);
            const x2 = xScale(new Date(currSwing.timestamp));
            const y2 = yScale(currSwing.price);

            // Get line styling
            const styling = this.getSwingLineStyling(currSwing);

            const line = linesGroup.append('line')
                .attr('class', 'swing-line')
                .attr('x1', x1)
                .attr('y1', y1)
                .attr('x2', x2)
                .attr('y2', y2)
                .attr('stroke', styling.color)
                .attr('stroke-width', styling.strokeWidth)
                .attr('opacity', styling.opacity);

            lines.push(line);
        }
    }

    /**
     * Get styling for swing connection lines - override for custom styles
     */
    getSwingLineStyling(swing) {
        return {
            color: swing.type === 'high' ? '#8b5cf6' : '#ec4899',
            strokeWidth: 1.5,
            opacity: 0.7
        };
    }

    /**
     * Draw swing point labels
     */
    drawSwingLabels(swings, swingsGroup, xScale, yScale, labels) {
        const labelsGroup = swingsGroup.append('g').attr('class', 'swing-labels-group');

        swings.forEach(swing => {
            if (!swing.timestamp) return;

            const x = xScale(new Date(swing.timestamp));
            const y = yScale(swing.price);
            const labelText = swing.structure || (swing.type === 'high' ? 'H' : 'L');

            // Get label styling
            const styling = this.getSwingLabelStyling(swing);

            // Draw label circle
            labelsGroup.append('circle')
                .attr('class', 'swing-label')
                .attr('cx', x)
                .attr('cy', y)
                .attr('r', 5)
                .attr('fill', styling.fillColor)
                .attr('stroke', styling.strokeColor)
                .attr('stroke-width', 1.5)
                .attr('opacity', styling.opacity);

            // Draw label text
            const textY = swing.type === 'high' ? y - 12 : y + 18;
            labelsGroup.append('text')
                .attr('class', 'swing-label')
                .attr('x', x)
                .attr('y', textY)
                .attr('text-anchor', 'middle')
                .attr('fill', styling.textColor)
                .attr('font-size', '10px')
                .attr('font-weight', 'bold')
                .text(labelText);

            labels.push({ x, y, text: labelText });
        });
    }

    /**
     * Get styling for swing labels - override for custom styles
     */
    getSwingLabelStyling(swing) {
        return {
            fillColor: swing.type === 'high' ? '#8b5cf6' : '#ec4899',
            strokeColor: '#ffffff',
            textColor: swing.type === 'high' ? '#8b5cf6' : '#ec4899',
            opacity: 1.0
        };
    }
}
