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
        const { startTime, endTime } = this.getVisibleRange(xScale, 100);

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

            // Check if line is visible (skip animation for off-screen)
            const swingTime = new Date(swing.timestamp);
            const isVisible = swingTime >= startTime && swingTime <= endTime;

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
                .attr('opacity', isVisible ? 0 : styling.opacity); // Start invisible only if visible

            // Expand line and fade in (skip animation if off-screen)
            if (isVisible) {
                line.transition()
                    .duration(duration)
                    .ease(d3.easeCubicOut)
                    .attr('x2', x2)
                    .attr('opacity', styling.opacity);
            } else {
                // Render instantly for off-screen elements
                line.attr('x2', x2);
            }

            // Add tick and label after line is drawn
            const tickDelay = isVisible ? duration : 0;
            setTimeout(() => {
                this.drawBreakTick(breakLinesGroup, x2, y, swing.type, styling);
                this.drawBreakLineLabel(breakLinesGroup, swing, x2, y, renderAsCHOCH, styling);

                // Fade in tick and label (skip animation if off-screen)
                if (isVisible) {
                    breakLinesGroup.selectAll('.break-tick, .break-line-label, .break-line-label-bg')
                        .filter((d, i, nodes) => nodes[i].getAttribute('x') == x2 || nodes[i].getAttribute('cx') == x2)
                        .attr('opacity', 0)
                        .transition()
                        .duration(200)
                        .attr('opacity', d => d3.select(this).attr('opacity') || styling.opacity);
                } else {
                    // Instantly show for off-screen
                    breakLinesGroup.selectAll('.break-tick, .break-line-label, .break-line-label-bg')
                        .filter((d, i, nodes) => nodes[i].getAttribute('x') == x2 || nodes[i].getAttribute('cx') == x2)
                        .attr('opacity', styling.opacity);
                }
            }, tickDelay);
        });
    }

    /**
     * Draw swing lines with draw animation (line grows from point to point)
     */
    async drawSwingLinesAnimated(swings, swingsGroup, xScale, yScale, lines) {
        const linesGroup = swingsGroup.append('g').attr('class', 'swing-lines-group');
        // Make line drawing twice as fast: use half the previous duration
        const duration = this.config.animationDuration * 0.25; // 25% of total (2x speed)
        const delayBetweenLines = 50; // ms between each line
        const { startTime, endTime } = this.getVisibleRange(xScale, 100);

        for (let i = 1; i < swings.length; i++) {
            const prevSwing = swings[i - 1];
            const currSwing = swings[i];
            if (!prevSwing.timestamp || !currSwing.timestamp) continue;

            const x1 = xScale(new Date(prevSwing.timestamp));
            const y1 = yScale(prevSwing.price);
            const x2 = xScale(new Date(currSwing.timestamp));
            const y2 = yScale(currSwing.price);
            const styling = this.getSwingLineStyling(currSwing);

            // Check if line is in visible range
            const currTime = new Date(currSwing.timestamp);
            const isVisible = currTime >= startTime && currTime <= endTime;

            // Create line starting from first point
            const line = linesGroup.append('line')
                .attr('class', 'swing-line')
                .attr('x1', x1)
                .attr('y1', y1)
                .attr('x2', isVisible ? x1 : x2) // Start at same point only if visible
                .attr('y2', isVisible ? y1 : y2)
                .attr('stroke', styling.color)
                .attr('stroke-width', styling.strokeWidth)
                .attr('opacity', isVisible ? 0 : styling.opacity);

            // Animate line drawing (only for visible lines)
            if (isVisible) {
                await this.delay(delayBetweenLines);

                // Start transition
                line.transition()
                    .duration(duration)
                    .ease(d3.easeQuadOut)
                    .attr('x2', x2)
                    .attr('y2', y2)
                    .attr('opacity', styling.opacity);

                // Headstart next line when this one is ~80% complete
                const headstartMs = Math.max(0, Math.floor(duration * 0.8));
                await new Promise(resolve => setTimeout(resolve, headstartMs));
            }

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
        const { startTime, endTime } = this.getVisibleRange(xScale, 100);

        for (const swing of swings) {
            if (!swing.timestamp) continue;

            const x = xScale(new Date(swing.timestamp));
            const y = yScale(swing.price);
            const labelText = swing.structure || (swing.type === 'high' ? 'H' : 'L');
            const styling = this.getSwingLabelStyling(swing);

            // Check if label is visible
            const swingTime = new Date(swing.timestamp);
            const isVisible = swingTime >= startTime && swingTime <= endTime;

            // Circle - starts small and grows
            const circle = labelsGroup.append('circle')
                .attr('class', 'swing-label')
                .attr('cx', x)
                .attr('cy', y)
                .attr('r', isVisible ? 0 : 5) // Start at 0 only if visible
                .attr('fill', styling.fillColor)
                .attr('stroke', styling.strokeColor)
                .attr('stroke-width', 1.5)
                .attr('opacity', isVisible ? 0 : styling.opacity);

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
                .attr('opacity', isVisible ? 0 : 1)
                .text(labelText);

            // Animate pop-in with bounce effect (only for visible labels)
            if (isVisible) {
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
            }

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
     * Get visible x-range with buffer (for viewport filtering)
     */
    getVisibleRange(xScale, buffer = 50) {
        const domain = xScale.domain();
        const range = xScale.range();
        
        // Add buffer (pixels) to each side
        const startX = Math.min(...range) - buffer;
        const endX = Math.max(...range) + buffer;
        
        // Convert back to time domain
        const startTime = xScale.invert(startX);
        const endTime = xScale.invert(endX);
        
        return { startTime, endTime, startX, endX };
    }

    /**
     * Check if swing is in visible viewport (with buffer)
     */
    isSwingVisible(swing, xScale, buffer = 50) {
        if (!swing.timestamp) return false;
        
        const swingTime = new Date(swing.timestamp);
        const { startTime, endTime } = this.getVisibleRange(xScale, buffer);
        
        return swingTime >= startTime && swingTime <= endTime;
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
