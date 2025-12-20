/**
 * Optimized Canvas-based Micro Swing Renderer
 * High-performance rendering using HTML5 Canvas API
 * Features:
 * - Canvas rendering for smooth 60fps performance
 * - Data aggregation and viewport culling
 * - Memory-efficient caching
 * - Throttled updates during zoom/pan
 * - Persistent rendering (no disappearing on zoom/pan)
 */

/**
 * Canvas-based swing renderer with performance optimizations
 */
class MicroSwingCanvasRenderer {
    constructor(canvas, xScale, yScale, options = {}) {
        this.canvas = canvas;
        this.ctx = canvas.getContext('2d', { alpha: true });
        this.xScale = xScale;
        this.yScale = yScale;
        this.options = {
            showLabels: true,
            showBOS: true,
            showCHOCH: true,
            showLines: true,
            showBreakLines: true,
            ...options
        };

        // Cache for rendered data
        this.cache = {
            swings: null,
            chartData: null,
            viewportBounds: null,
            renderTime: 0
        };

        // Performance settings
        this.throttleDelay = 16; // ~60fps
        this.lastRenderTime = 0;
        this.pendingRender = null;

        // Enable crisp rendering
        this.ctx.imageSmoothingEnabled = false;

        // DPR handling for retina displays
        this.dpr = window.devicePixelRatio || 1;
    }

    /**
     * Update scales (called during zoom/pan)
     */
    updateScales(xScale, yScale) {
        this.xScale = xScale;
        this.yScale = yScale;
    }

    /**
     * Throttled render - prevents excessive re-renders during zoom/pan
     */
    render(swings, chartData, immediate = false) {
        const now = performance.now();

        // Cancel pending render if exists
        if (this.pendingRender) {
            cancelAnimationFrame(this.pendingRender);
            this.pendingRender = null;
        }

        // Immediate render or throttle check
        if (immediate || (now - this.lastRenderTime) >= this.throttleDelay) {
            this.renderImmediate(swings, chartData);
            this.lastRenderTime = now;
        } else {
            // Schedule render for next available frame
            this.pendingRender = requestAnimationFrame(() => {
                this.renderImmediate(swings, chartData);
                this.lastRenderTime = performance.now();
                this.pendingRender = null;
            });
        }
    }

    /**
     * Immediate render without throttling
     */
    renderImmediate(swings, chartData) {
        if (!swings || swings.length === 0) {
            this.clear();
            return;
        }

        const startTime = performance.now();

        // Update cache
        this.cache.swings = swings;
        this.cache.chartData = chartData;

        // Clear canvas
        this.clear();

        // Get viewport bounds for culling
        const viewportBounds = this.getViewportBounds();
        this.cache.viewportBounds = viewportBounds;

        // Filter swings to only visible ones (viewport culling)
        const visibleSwings = this.cullSwingsToViewport(swings, viewportBounds);

        // Configure canvas for crisp rendering
        this.ctx.save();

        // Draw in order: break lines -> swing lines -> labels
        if (this.options.showBreakLines) {
            this.renderBreakLines(visibleSwings, chartData);
        }

        if (this.options.showLines) {
            this.renderSwingLines(visibleSwings);
        }

        if (this.options.showLabels) {
            this.renderSwingLabels(visibleSwings);
        }

        this.ctx.restore();

        // Track render time
        this.cache.renderTime = performance.now() - startTime;

        // Debug performance (only warn if slow)
        if (this.cache.renderTime > 16) {
            console.warn(`[MICRO Canvas] Slow render: ${this.cache.renderTime.toFixed(2)}ms (${visibleSwings.length}/${swings.length} swings visible)`);
        }
    }

    /**
     * Get current viewport bounds in data coordinates
     */
    getViewportBounds() {
        const xDomain = this.xScale.domain();
        const yDomain = this.yScale.domain();

        return {
            minTime: xDomain[0].getTime(),
            maxTime: xDomain[1].getTime(),
            minPrice: Math.min(yDomain[0], yDomain[1]),
            maxPrice: Math.max(yDomain[0], yDomain[1])
        };
    }

    /**
     * Cull swings to only those visible in viewport (performance optimization)
     */
    cullSwingsToViewport(swings, bounds) {
        return swings.filter(swing => {
            if (!swing.timestamp || swing.price == null) return false;

            const swingTime = new Date(swing.timestamp).getTime();

            // Add 10% margin for smooth scrolling
            const timeMargin = (bounds.maxTime - bounds.minTime) * 0.1;
            const priceMargin = (bounds.maxPrice - bounds.minPrice) * 0.1;

            return swingTime >= (bounds.minTime - timeMargin) &&
                   swingTime <= (bounds.maxTime + timeMargin) &&
                   swing.price >= (bounds.minPrice - priceMargin) &&
                   swing.price <= (bounds.maxPrice + priceMargin);
        });
    }

    /**
     * Render BOS/CHoCH break lines on canvas
     */
    renderBreakLines(swings, chartData) {
        const ctx = this.ctx;

        swings.forEach((swing, swingIndex) => {
            // Skip if no break data
            if (swing.brokenSwingIndex == null || swing.breakLevel == null) return;

            // Check BOS/CHoCH flags
            const isCHOCH = swing.choch && this.options.showCHOCH;
            const isBOS = swing.bos && this.options.showBOS && !swing.choch;

            if (!isCHOCH && !isBOS) return;

            // Get broken swing
            const brokenSwing = swings[swing.brokenSwingIndex];
            if (!brokenSwing || !brokenSwing.timestamp) return;

            // Calculate positions
            const startTime = new Date(brokenSwing.timestamp);
            const breakLevel = swing.breakLevel;

            // Find break confirmation candle
            let endTime = new Date(swing.timestamp);

            if (chartData && chartData.x && chartData.close) {
                const brokenSwingTime = new Date(brokenSwing.timestamp).getTime();
                let brokenSwingCandleIndex = -1;

                for (let i = 0; i < chartData.x.length; i++) {
                    const candleTime = new Date(chartData.x[i]).getTime();
                    if (candleTime === brokenSwingTime) {
                        brokenSwingCandleIndex = i;
                        break;
                    }
                }

                if (brokenSwingCandleIndex !== -1) {
                    const isBreakingUp = swing.type === 'high';

                    for (let i = brokenSwingCandleIndex + 1; i < chartData.x.length; i++) {
                        const candleClose = chartData.close[i];

                        if (isBreakingUp && candleClose > breakLevel) {
                            endTime = new Date(chartData.x[i]);
                            break;
                        } else if (!isBreakingUp && candleClose < breakLevel) {
                            endTime = new Date(chartData.x[i]);
                            break;
                        }
                    }
                }
            }

            // Convert to canvas coordinates
            const x1 = this.xScale(startTime);
            const x2 = this.xScale(endTime);
            const y = this.yScale(breakLevel);

            // Determine style (slightly different colors for micro vs macro)
            let lineColor, bgColor, label;

            if (isCHOCH) {
                const isBullish = swing.type === 'high';
                lineColor = isBullish ? '#f59e0b' : '#3b82f6';
                bgColor = isBullish ? '#fef3c7' : '#dbeafe';
                label = 'CHoCH';
            } else {
                const isBullish = swing.type === 'high';
                lineColor = isBullish ? '#22c55e' : '#ef4444';
                bgColor = isBullish ? '#dcfce7' : '#fee2e2';
                label = 'BOS';
            }

            // Draw dashed horizontal line with crisp rendering
            ctx.save();
            ctx.strokeStyle = lineColor;
            ctx.lineWidth = 2.5;
            ctx.globalAlpha = 0.8;
            ctx.setLineDash([5, 3]);

            // Align to half-pixel for crisp lines
            const crispY = Math.floor(y) + 0.5;
            ctx.beginPath();
            ctx.moveTo(x1, crispY);
            ctx.lineTo(x2, crispY);
            ctx.stroke();
            ctx.restore();

            // Draw label at 80% position
            const labelX = x1 + (x2 - x1) * 0.8;
            const labelPadding = 4;
            const labelWidth = ctx.measureText(label).width + labelPadding * 2;
            const labelHeight = 16;

            // Draw label background
            ctx.fillStyle = bgColor;
            ctx.strokeStyle = lineColor;
            ctx.lineWidth = 1;
            ctx.globalAlpha = 0.95;

            this.roundRect(ctx,
                labelX - labelWidth / 2,
                crispY - labelHeight / 2,
                labelWidth,
                labelHeight,
                3
            );

            // Draw label text
            ctx.fillStyle = lineColor;
            ctx.globalAlpha = 1;
            ctx.font = 'bold 10px sans-serif';
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            ctx.fillText(label, labelX, crispY);

            // Draw vertical tick at break point
            const tickHeight = 8;
            ctx.strokeStyle = lineColor;
            ctx.lineWidth = 2.5;
            ctx.globalAlpha = 0.8;
            ctx.setLineDash([]);

            ctx.beginPath();
            ctx.moveTo(x2, crispY - tickHeight);
            ctx.lineTo(x2, crispY + tickHeight);
            ctx.stroke();
        });
    }

    /**
     * Render swing connecting lines on canvas
     */
    renderSwingLines(swings) {
        const ctx = this.ctx;

        for (let i = 1; i < swings.length; i++) {
            const prevSwing = swings[i - 1];
            const currSwing = swings[i];

            if (!prevSwing || !currSwing || !prevSwing.timestamp || !currSwing.timestamp) {
                continue;
            }

            // Determine line color based on structure
            let lineColor = '#9ca3af';
            const structure = currSwing.structure;

            if (structure === 'HH' || structure === 'hh') lineColor = '#10b981';
            else if (structure === 'HL' || structure === 'hl') lineColor = '#3b82f6';
            else if (structure === 'LH' || structure === 'lh') lineColor = '#f59e0b';
            else if (structure === 'LL' || structure === 'll') lineColor = '#ef4444';

            // Convert to canvas coordinates
            const x0 = this.xScale(new Date(prevSwing.timestamp));
            const y0 = this.yScale(prevSwing.price);
            const x1 = this.xScale(new Date(currSwing.timestamp));
            const y1 = this.yScale(currSwing.price);

            // Draw line (slightly thinner for micro swings)
            ctx.strokeStyle = lineColor;
            ctx.lineWidth = currSwing.isHigherTF ? 2.5 : 1.5;
            ctx.setLineDash([]);

            ctx.beginPath();
            ctx.moveTo(x0, y0);
            ctx.lineTo(x1, y1);
            ctx.stroke();
        }
    }

    /**
     * Render swing labels on canvas
     */
    renderSwingLabels(swings) {
        const ctx = this.ctx;

        swings.forEach(swing => {
            if (!swing.timestamp || swing.price == null) return;

            const x = this.xScale(new Date(swing.timestamp));
            const y = this.yScale(swing.price);

            // Get label
            let label = swing.label;
            if (!label && swing.structure) {
                label = typeof swing.structure === 'string' ? swing.structure :
                        (swing.type === 'high' ? 'h' : 'l'); // lowercase for micro
            }
            if (!label) {
                label = swing.type === 'high' ? 'h' : 'l';
            }

            // Get color
            let color = '#666';
            const structure = swing.structure;
            if (structure === 'HH' || structure === 'hh') color = '#10b981';
            else if (structure === 'HL' || structure === 'hl') color = '#3b82f6';
            else if (structure === 'LH' || structure === 'lh') color = '#f59e0b';
            else if (structure === 'LL' || structure === 'll') color = '#ef4444';
            else color = '#6b7280';

            // Draw label (slightly smaller for micro swings)
            const offsetY = swing.type === 'high' ? -25 : 25;
            const emphasize = swing.isHigherTF;

            ctx.fillStyle = color;
            ctx.font = emphasize ? 'bold 12px sans-serif' : 'bold 10px sans-serif';
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            ctx.fillText(label, x, y + offsetY);
        });
    }

    /**
     * Draw rounded rectangle (helper)
     */
    roundRect(ctx, x, y, width, height, radius) {
        ctx.beginPath();
        ctx.moveTo(x + radius, y);
        ctx.lineTo(x + width - radius, y);
        ctx.arcTo(x + width, y, x + width, y + radius, radius);
        ctx.lineTo(x + width, y + height - radius);
        ctx.arcTo(x + width, y + height, x + width - radius, y + height, radius);
        ctx.lineTo(x + radius, y + height);
        ctx.arcTo(x, y + height, x, y + height - radius, radius);
        ctx.lineTo(x, y + radius);
        ctx.arcTo(x, y, x + radius, y, radius);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
    }

    /**
     * Clear canvas
     */
    clear() {
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
    }

    /**
     * Destroy renderer and clean up resources
     */
    destroy() {
        if (this.pendingRender) {
            cancelAnimationFrame(this.pendingRender);
            this.pendingRender = null;
        }
        this.clear();
        this.cache = null;
    }
}

/**
 * Create or get canvas layer for swing rendering
 */
function getOrCreateCanvasLayer(container, layerId, width, height) {
    let canvas = container.querySelector(`#${layerId}`);

    if (!canvas) {
        canvas = document.createElement('canvas');
        canvas.id = layerId;
        canvas.style.position = 'absolute';
        canvas.style.top = '0';
        canvas.style.left = '0';
        canvas.style.pointerEvents = 'none';
        canvas.style.zIndex = '9'; // Below macro swings
        container.appendChild(canvas);
    }

    // Set canvas size accounting for DPR
    const dpr = window.devicePixelRatio || 1;
    canvas.width = width * dpr;
    canvas.height = height * dpr;
    canvas.style.width = `${width}px`;
    canvas.style.height = `${height}px`;

    // Scale context for DPR
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);

    return canvas;
}

/**
 * Main render function - Canvas-based (replaces D3 SVG version)
 */
function renderMicroSwingsCanvas(swings, chartData, container, xScale, yScale, options = {}) {
    if (!swings || swings.length === 0) {
        return { lines: [], labels: [], count: 0 };
    }

    // Get chart dimensions from xScale/yScale ranges
    const xRange = xScale.range();
    const yRange = yScale.range();
    const width = Math.abs(xRange[1] - xRange[0]);
    const height = Math.abs(yRange[0] - yRange[1]);

    // Get or create canvas layer
    const canvas = getOrCreateCanvasLayer(container.node(), 'micro-swings-canvas', width, height);

    // Create or reuse renderer
    if (!window._microSwingRenderer || window._microSwingRenderer.canvas !== canvas) {
        if (window._microSwingRenderer) {
            window._microSwingRenderer.destroy();
        }
        window._microSwingRenderer = new MicroSwingCanvasRenderer(canvas, xScale, yScale, options);
    } else {
        // Update scales for zoom/pan
        window._microSwingRenderer.updateScales(xScale, yScale);
    }

    // Render swings
    window._microSwingRenderer.render(swings, chartData);

    return { lines: [], labels: [], count: swings.length };
}

// Export functions
if (typeof window !== 'undefined') {
    window.renderMicroSwingsCanvas = renderMicroSwingsCanvas;
    window.MicroSwingCanvasRenderer = MicroSwingCanvasRenderer;
}

if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        renderMicroSwingsCanvas,
        MicroSwingCanvasRenderer
    };
}
