/**
 * User Macro Swing Render
 *
 * User-specific rendering for macro swings.
 * Uses core logic with custom animations, smoother appearance, and user-friendly styling.
 */

import { MacroSwingRenderCore } from '../core/macro-swing-render-core.js';
import { Easing, lerp } from '../core/base-render.js';

export class UserMacroSwingRender extends MacroSwingRenderCore {
    constructor(chart, config = {}) {
        super(chart, {
            // User defaults - animated, smoother, less technical
            showLabels: true,
            showBOS: true,
            showCHOCH: true,
            showLines: true,
            showBreakLines: true,
            clearExisting: true,
            animationDuration: 800, // ms
            animationDelay: 0, // ms before starting
            enableAnimations: true,
            ...config
        });
    }

    /**
     * Override render to add animation support
     */
    async render(swings, chartData, overlay, xScale, yScale) {
        if (!this.config.enableAnimations) {
            // No animations - use default render
            return super.render(swings, chartData, overlay, xScale, yScale);
        }

        // Wait for animation delay
        if (this.config.animationDelay > 0) {
            await this.delay(this.config.animationDelay);
        }

        // Render with animations
        return this.renderAnimated(swings, chartData, overlay, xScale, yScale);
    }

    /**
     * Render with animations
     */
    async renderAnimated(swings, chartData, overlay, xScale, yScale) {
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

        // Draw break lines with fade-in animation
        if (this.config.showBreakLines) {
            await this.drawBreakLinesAnimated(swings, chartData, swingsGroup, xScale, yScale);
        }

        // Draw swing lines with draw animation
        if (this.config.showLines) {
            await this.drawSwingLinesAnimated(swings, swingsGroup, xScale, yScale, lines);
        }

        // Draw swing labels with pop-in animation
        if (this.config.showLabels) {
            await this.drawSwingLabelsAnimated(swings, swingsGroup, xScale, yScale, labels);
        }

        this.isRendered = true;
        return { lines, labels, count: swings.length };
    }

    /**
     * Draw break lines with fade-in animation
     */
    async drawBreakLinesAnimated(swings, chartData, swingsGroup, xScale, yScale) {
        const breakLinesGroup = swingsGroup.append('g').attr('class', 'break-lines-group');
        const duration = this.config.animationDuration * 0.6; // 60% of total duration

        swings.forEach((swing, swingIndex) => {
            if (swing.brokenSwingIndex == null || swing.breakLevel == null) return;

            const isCHOCH = swing.choch && this.config.showCHOCH;
            const isBOS = swing.bos && this.config.showBOS;
            if (!isCHOCH && !isBOS) return;

            // If both are true, CHoCH takes visual priority
            const renderAsCHOCH = isCHOCH;
            const renderAsBOS = isBOS && !isCHOCH;

            const brokenSwing = swings[swing.brokenSwingIndex];
            if (!brokenSwing || !brokenSwing.timestamp) return;

            const { startTime, endTime, breakLevel } = this.calculateBreakLineCoordinates(
                swing, brokenSwing, chartData
            );

            const x1 = xScale(startTime);
            const x2 = xScale(endTime);
            const y = yScale(breakLevel);
            const styling = this.getBreakLineStyling(renderAsCHOCH, renderAsBOS, swing.type);

            // Animate horizontal line with fade-in
            const line = breakLinesGroup.append('line')
                .attr('class', renderAsCHOCH ? 'swing-choch' : 'swing-bos')
                .attr('x1', x1)
                .attr('y1', y)
                .attr('x2', x1) // Start collapsed
                .attr('y2', y)
                .attr('stroke', styling.color)
                .attr('stroke-width', styling.strokeWidth)
                .attr('stroke-dasharray', styling.dashArray)
                .attr('opacity', 0); // Start invisible

            // Expand line and fade in
            line.transition()
                .duration(duration)
                .ease(d3.easeCubicOut)
                .attr('x2', x2)
                .attr('opacity', styling.opacity);

            // Add tick and label after line is drawn
            setTimeout(() => {
                this.drawBreakTick(breakLinesGroup, x2, y, swing.type, styling);
                this.drawBreakLineLabel(breakLinesGroup, swing, x2, y, renderAsCHOCH, styling);

                // Fade in tick and label
                breakLinesGroup.selectAll('.break-tick, .break-line-label, .break-line-label-bg')
                    .filter((d, i, nodes) => nodes[i].getAttribute('x') == x2 || nodes[i].getAttribute('cx') == x2)
                    .attr('opacity', 0)
                    .transition()
                    .duration(200)
                    .attr('opacity', d => d3.select(this).attr('opacity') || styling.opacity);
            }, duration);
        });
    }

    /**
     * Draw swing lines with draw animation (line grows from point to point)
     */
    async drawSwingLinesAnimated(swings, swingsGroup, xScale, yScale, lines) {
        const linesGroup = swingsGroup.append('g').attr('class', 'swing-lines-group');
        const duration = this.config.animationDuration * 0.5; // 50% of total
        const delayBetweenLines = 50; // ms between each line

        for (let i = 1; i < swings.length; i++) {
            const prevSwing = swings[i - 1];
            const currSwing = swings[i];
            if (!prevSwing.timestamp || !currSwing.timestamp) continue;

            const x1 = xScale(new Date(prevSwing.timestamp));
            const y1 = yScale(prevSwing.price);
            const x2 = xScale(new Date(currSwing.timestamp));
            const y2 = yScale(currSwing.price);
            const styling = this.getSwingLineStyling(currSwing);

            // Create line starting from first point
            const line = linesGroup.append('line')
                .attr('class', 'swing-line')
                .attr('x1', x1)
                .attr('y1', y1)
                .attr('x2', x1) // Start at same point
                .attr('y2', y1)
                .attr('stroke', styling.color)
                .attr('stroke-width', styling.strokeWidth)
                .attr('opacity', 0);

            // Animate line drawing
            await this.delay(delayBetweenLines);
            line.transition()
                .duration(duration)
                .ease(d3.easeQuadOut)
                .attr('x2', x2)
                .attr('y2', y2)
                .attr('opacity', styling.opacity);

            lines.push(line);
        }
    }

    /**
     * Draw swing labels with pop-in animation
     */
    async drawSwingLabelsAnimated(swings, swingsGroup, xScale, yScale, labels) {
        const labelsGroup = swingsGroup.append('g').attr('class', 'swing-labels-group');
        const duration = 300; // Quick pop-in
        const delayBetweenLabels = 30; // ms between each label

        for (const swing of swings) {
            if (!swing.timestamp) continue;

            const x = xScale(new Date(swing.timestamp));
            const y = yScale(swing.price);
            const labelText = swing.structure || (swing.type === 'high' ? 'H' : 'L');
            const styling = this.getSwingLabelStyling(swing);

            // Circle - starts small and grows
            const circle = labelsGroup.append('circle')
                .attr('class', 'swing-label')
                .attr('cx', x)
                .attr('cy', y)
                .attr('r', 0) // Start at 0
                .attr('fill', styling.fillColor)
                .attr('stroke', styling.strokeColor)
                .attr('stroke-width', 1.5)
                .attr('opacity', 0);

            // Text - starts invisible
            const textY = swing.type === 'high' ? y - 12 : y + 18;
            const text = labelsGroup.append('text')
                .attr('class', 'swing-label')
                .attr('x', x)
                .attr('y', textY)
                .attr('text-anchor', 'middle')
                .attr('fill', styling.textColor)
                .attr('font-size', '10px')
                .attr('font-weight', 'bold')
                .attr('opacity', 0)
                .text(labelText);

            // Animate pop-in with bounce effect
            await this.delay(delayBetweenLabels);
            circle.transition()
                .duration(duration)
                .ease(d3.easeBackOut.overshoot(1.5))
                .attr('r', 5)
                .attr('opacity', styling.opacity);

            text.transition()
                .duration(duration)
                .ease(d3.easeBackOut)
                .attr('opacity', 1);

            labels.push({ x, y, text: labelText });
        }
    }

    /**
     * User-specific break line styling (softer colors, more appealing)
     */
    getBreakLineStyling(isCHOCH, isBOS, swingType) {
        if (isCHOCH) {
            return {
                color: swingType === 'high' ? '#10b981' : '#f43f5e', // Softer green/red
                strokeWidth: 2.5,
                dashArray: '6,4',
                opacity: 0.85
            };
        } else {
            return {
                color: swingType === 'high' ? '#6366f1' : '#f59e0b', // Softer blue/orange
                strokeWidth: 2,
                dashArray: '3,3',
                opacity: 0.7
            };
        }
    }

    /**
     * User-specific swing line styling (thicker, gradient-like appearance)
     */
    getSwingLineStyling(swing) {
        return {
            color: swing.type === 'high' ? '#a78bfa' : '#f472b6', // Lighter purple/pink
            strokeWidth: 2.5,
            opacity: 0.75
        };
    }

    /**
     * User-specific label styling (larger, more prominent)
     */
    getSwingLabelStyling(swing) {
        return {
            fillColor: swing.type === 'high' ? '#a78bfa' : '#f472b6',
            strokeColor: '#ffffff',
            textColor: swing.type === 'high' ? '#7c3aed' : '#ec4899',
            opacity: 1.0
        };
    }

    /**
     * Utility: Delay helper for animations
     */
    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }
}

/**
 * Legacy function wrapper for backward compatibility
 */
export function renderSwingsD3Enhanced(swings, chartData, overlay, xScale, yScale, options = {}) {
    const renderer = new UserMacroSwingRender(null, options);
    return renderer.render(swings, chartData, overlay, xScale, yScale);
}
