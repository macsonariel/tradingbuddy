/**
 * Chart Renderer - Canvas-based chart rendering for the Learning Chart Lab
 * Handles drawing candles, swing points, FVGs, levels, and structure
 */

class ChartRenderer {
    constructor(canvasId) {
        this.canvas = document.getElementById(canvasId);
        this.ctx = this.canvas.getContext('2d');

        // Data
        this.candles = [];
        this.swingPoints = [];
        this.fvgs = [];
        this.keyLevels = [];
        this.structureBreaks = [];

        // View settings
        this.padding = { top: 40, right: 70, bottom: 50, left: 20 };
        this.candleWidth = 8;
        this.candleSpacing = 2;

        // Crosshair state
        this.showCrosshair = true;

        // Colors
        this.colors = {
            background: '#0d1117',
            grid: '#21262d',
            candleBullish: '#26a69a',
            candleBearish: '#ef5350',
            wick: '#6e7681',
            swingHigh: '#ff9800',
            swingLow: '#2196f3',
            swingLine: 'rgba(150, 150, 150, 0.6)',
            // Structure-based swing colors
            higherHigh: '#4caf50',      // Green for HH
            higherLow: '#81c784',       // Light green for HL
            lowerHigh: '#e57373',       // Light red for LH
            lowerLow: '#f44336',        // Red for LL
            fvgBullish: 'rgba(38, 166, 154, 0.25)',
            fvgBearish: 'rgba(239, 83, 80, 0.25)',
            fvgBullishBorder: 'rgba(38, 166, 154, 0.6)',
            fvgBearishBorder: 'rgba(239, 83, 80, 0.6)',
            keyLevel: '#9c27b0',
            bosLine: '#58a6ff',
            chochLine: '#f0883e',
            text: '#8b949e',
            textMuted: '#6e7681',
            highlightGlow: 'rgba(88, 166, 255, 0.5)',
            // Axis styling
            axisBackground: 'rgba(13, 17, 23, 0.95)',
            axisBorder: '#30363d',
            tickMark: '#30363d',
            crosshairLine: 'rgba(139, 148, 158, 0.4)',
            crosshairLabelBg: '#30363d',
            crosshairLabelText: '#e6edf3',
            currentPriceBullish: '#26a69a',
            currentPriceBearish: '#ef5350'
        };

        // Layer visibility
        this.layers = {
            candles: true,
            'swing-points': true,
            'swing-lines': false,
            fvgs: false,
            'key-levels': false,
            structure: false
        };

        // Highlight state
        this.highlightMode = null;
        this.highlightedElements = [];

        // Mouse tracking
        this.mouseX = 0;
        this.mouseY = 0;
        this.hoveredElement = null;

        // Zoom and pan state
        this.zoomX = 1;
        this.zoomY = 1;
        this.panX = 0;
        this.panY = 0;

        // External tools (will be set by app.js)
        this.highlightTool = null;
        this.annotationTool = null;

        // Bind resize handler
        this.resizeHandler = this.handleResize.bind(this);
        window.addEventListener('resize', this.resizeHandler);

        // Initial setup
        this.handleResize();
        this.setupMouseTracking();
    }

    handleResize() {
        const container = this.canvas.parentElement;
        const rect = container.getBoundingClientRect();

        // Set canvas size with device pixel ratio for sharp rendering
        const dpr = window.devicePixelRatio || 1;
        this.canvas.width = rect.width * dpr;
        this.canvas.height = rect.height * dpr;
        this.canvas.style.width = rect.width + 'px';
        this.canvas.style.height = rect.height + 'px';

        this.ctx.scale(dpr, dpr);
        this.width = rect.width;
        this.height = rect.height;

        this.render();
    }

    setupMouseTracking() {
        this.canvas.addEventListener('mousemove', (e) => {
            const rect = this.canvas.getBoundingClientRect();
            this.mouseX = e.clientX - rect.left;
            this.mouseY = e.clientY - rect.top;
            this.updateHoveredElement();
            this.render();
        });

        this.canvas.addEventListener('mouseleave', () => {
            this.hoveredElement = null;
            this.render();
        });
    }

    // ==================== Data Methods ====================

    setCandles(candles) {
        this.candles = candles;
        this.calculateScales();
        this.render();
    }

    setSwingPoints(swingPoints) {
        this.swingPoints = swingPoints;
        this.render();
    }

    setFVGs(fvgs) {
        this.fvgs = fvgs;
        this.render();
    }

    setKeyLevels(levels) {
        this.keyLevels = levels;
        this.render();
    }

    setStructureBreaks(breaks) {
        this.structureBreaks = breaks;
        this.render();
    }

    // ==================== Scale Calculations ====================

    calculateScales() {
        if (this.candles.length === 0) return;

        // Find price range
        let minPrice = Infinity;
        let maxPrice = -Infinity;

        for (const candle of this.candles) {
            minPrice = Math.min(minPrice, candle.low);
            maxPrice = Math.max(maxPrice, candle.high);
        }

        // Add padding to price range
        const priceRange = maxPrice - minPrice;
        const pricePadding = priceRange * 0.1;

        this.priceMin = minPrice - pricePadding;
        this.priceMax = maxPrice + pricePadding;
        this.priceRange = this.priceMax - this.priceMin;

        // Calculate chart dimensions
        this.chartWidth = this.width - this.padding.left - this.padding.right;
        this.chartHeight = this.height - this.padding.top - this.padding.bottom;

        // Calculate candle width based on data
        const totalWidth = this.candles.length * (this.candleWidth + this.candleSpacing);
        if (totalWidth > this.chartWidth) {
            this.candleWidth = Math.max(2, (this.chartWidth / this.candles.length) - this.candleSpacing);
        }
    }

    priceToY(price) {
        return this.padding.top + this.chartHeight - ((price - this.priceMin) / this.priceRange) * this.chartHeight;
    }

    yToPrice(y) {
        return this.priceMin + ((this.padding.top + this.chartHeight - y) / this.chartHeight) * this.priceRange;
    }

    indexToX(index) {
        return this.padding.left + index * (this.candleWidth + this.candleSpacing) + this.candleWidth / 2;
    }

    xToIndex(x) {
        return Math.floor((x - this.padding.left) / (this.candleWidth + this.candleSpacing));
    }

    // ==================== Layer Control ====================

    setLayerVisibility(layer, visible) {
        this.layers[layer] = visible;
        this.render();
    }

    setHighlightMode(mode) {
        this.highlightMode = mode;
        this.updateHighlightedElements();
        this.render();
    }

    updateHighlightedElements() {
        this.highlightedElements = [];

        if (!this.highlightMode) return;

        switch (this.highlightMode) {
            case 'latest-swing':
                if (this.swingPoints.length > 0) {
                    this.highlightedElements = [this.swingPoints[this.swingPoints.length - 1]];
                }
                break;
            case 'all-highs':
                this.highlightedElements = this.swingPoints.filter(s => s.type === 'high');
                break;
            case 'all-lows':
                this.highlightedElements = this.swingPoints.filter(s => s.type === 'low');
                break;
            case 'unfilled-fvgs':
                this.highlightedElements = this.fvgs.filter(f => !f.filled);
                break;
        }
    }

    // ==================== Zoom & Pan Control ====================

    setZoom(zoomX, zoomY) {
        this.zoomX = zoomX;
        this.zoomY = zoomY;
    }

    setPan(panX, panY) {
        this.panX = panX;
        this.panY = panY;
    }

    setViewport(viewport) {
        if (!viewport) return;

        // Calculate zoom and pan to show the specified viewport
        const { startIndex, endIndex, priceMin, priceMax } = viewport;

        if (startIndex !== undefined && endIndex !== undefined) {
            const visibleCandles = endIndex - startIndex;
            this.zoomX = this.candles.length / visibleCandles;
            this.panX = -startIndex * (this.candleWidth + this.candleSpacing) * this.zoomX;
        }

        if (priceMin !== undefined && priceMax !== undefined) {
            const viewRange = priceMax - priceMin;
            const fullRange = this.priceMax - this.priceMin;
            this.zoomY = fullRange / viewRange;
        }
    }

    pixelToChartCoords(x, y, width, height) {
        // Convert pixel rectangle to chart coordinates (index and price)
        const startIndex = this.xToIndex(x);
        const endIndex = this.xToIndex(x + width);
        const priceMax = this.yToPrice(y);
        const priceMin = this.yToPrice(y + height);

        return {
            startIndex,
            endIndex,
            priceMin,
            priceMax
        };
    }

    setHighlightTool(tool) {
        this.highlightTool = tool;
    }

    setAnnotationTool(tool) {
        this.annotationTool = tool;
    }

    // ==================== Hover Detection ====================

    updateHoveredElement() {
        this.hoveredElement = null;

        // Check swing points
        for (const swing of this.swingPoints) {
            const x = this.indexToX(swing.index);
            const y = this.priceToY(swing.price);
            const dist = Math.sqrt((this.mouseX - x) ** 2 + (this.mouseY - y) ** 2);

            if (dist < 15) {
                this.hoveredElement = { type: 'swing', data: swing };
                return;
            }
        }

        // Check candles
        const candleIndex = this.xToIndex(this.mouseX);
        if (candleIndex >= 0 && candleIndex < this.candles.length) {
            const candle = this.candles[candleIndex];
            const y = this.mouseY;
            const yHigh = this.priceToY(candle.high);
            const yLow = this.priceToY(candle.low);

            if (y >= yHigh && y <= yLow) {
                this.hoveredElement = { type: 'candle', data: candle, index: candleIndex };
            }
        }
    }

    // ==================== Rendering ====================

    render() {
        if (!this.ctx) return;

        // Clear canvas
        this.ctx.fillStyle = this.colors.background;
        this.ctx.fillRect(0, 0, this.width, this.height);

        if (this.candles.length === 0) return;

        // Save context state before applying zoom
        this.ctx.save();

        // Apply zoom and pan transformation
        // Center the zoom on the chart area
        const centerX = this.padding.left + this.chartWidth / 2;
        const centerY = this.padding.top + this.chartHeight / 2;

        this.ctx.translate(centerX + this.panX, centerY + this.panY);
        this.ctx.scale(this.zoomX, this.zoomY);
        this.ctx.translate(-centerX, -centerY);

        // Draw grid
        this.drawGrid();

        // Draw layers in order
        if (this.layers['fvgs']) this.drawFVGs();
        if (this.layers['key-levels']) this.drawKeyLevels();
        if (this.layers['candles']) this.drawCandles();
        if (this.layers['swing-lines']) this.drawSwingLines();
        if (this.layers['swing-points']) this.drawSwingPoints();
        if (this.layers['structure']) this.drawStructure();

        // Restore context before drawing UI elements (not affected by zoom)
        this.ctx.restore();

        // Draw highlights (in screen coordinates)
        this.drawHighlights();

        // Draw annotations
        this.drawAnnotations();

        // Draw axes (fixed position, with backgrounds)
        this.drawPriceAxis();
        this.drawTimeAxis();

        // Draw current price indicator
        this.drawCurrentPriceIndicator();

        // Draw crosshair
        if (this.showCrosshair && this.mouseX > this.padding.left &&
            this.mouseX < this.width - this.padding.right &&
            this.mouseY > this.padding.top &&
            this.mouseY < this.height - this.padding.bottom) {
            this.drawCrosshair();
        }

        // Draw hover info
        if (this.hoveredElement) {
            this.drawHoverInfo();
        }
    }

    drawGrid() {
        this.ctx.strokeStyle = this.colors.grid;
        this.ctx.lineWidth = 1;

        // Horizontal grid lines (price levels)
        const priceStep = this.calculateNiceStep(this.priceRange, 6);
        const startPrice = Math.ceil(this.priceMin / priceStep) * priceStep;

        for (let price = startPrice; price <= this.priceMax; price += priceStep) {
            const y = this.priceToY(price);
            this.ctx.beginPath();
            this.ctx.moveTo(this.padding.left, y);
            this.ctx.lineTo(this.width - this.padding.right, y);
            this.ctx.stroke();
        }
    }

    calculateNiceStep(range, targetLines) {
        const rough = range / targetLines;
        const magnitude = Math.pow(10, Math.floor(Math.log10(rough)));
        const residual = rough / magnitude;

        let nice;
        if (residual <= 1.5) nice = 1;
        else if (residual <= 3) nice = 2;
        else if (residual <= 7) nice = 5;
        else nice = 10;

        return nice * magnitude;
    }

    drawCandles() {
        for (let i = 0; i < this.candles.length; i++) {
            const candle = this.candles[i];
            const x = this.indexToX(i);
            const isBullish = candle.close >= candle.open;

            const yOpen = this.priceToY(candle.open);
            const yClose = this.priceToY(candle.close);
            const yHigh = this.priceToY(candle.high);
            const yLow = this.priceToY(candle.low);

            const color = isBullish ? this.colors.candleBullish : this.colors.candleBearish;

            // Draw wick
            this.ctx.strokeStyle = color;
            this.ctx.lineWidth = 1;
            this.ctx.beginPath();
            this.ctx.moveTo(x, yHigh);
            this.ctx.lineTo(x, yLow);
            this.ctx.stroke();

            // Draw body
            const bodyTop = Math.min(yOpen, yClose);
            const bodyHeight = Math.max(1, Math.abs(yOpen - yClose));

            this.ctx.fillStyle = color;
            this.ctx.fillRect(
                x - this.candleWidth / 2,
                bodyTop,
                this.candleWidth,
                bodyHeight
            );
        }
    }

    drawSwingPoints() {
        for (const swing of this.swingPoints) {
            const x = this.indexToX(swing.index);
            const y = this.priceToY(swing.price);
            const isHigh = swing.type === 'high';

            const isHighlighted = this.highlightedElements.includes(swing);
            const isHovered = this.hoveredElement?.data === swing;

            // Determine color based on structure classification
            let color;
            switch (swing.structure) {
                case 'higher_high':
                    color = this.colors.higherHigh;
                    break;
                case 'higher_low':
                    color = this.colors.higherLow;
                    break;
                case 'lower_high':
                    color = this.colors.lowerHigh;
                    break;
                case 'lower_low':
                    color = this.colors.lowerLow;
                    break;
                default:
                    color = isHigh ? this.colors.swingHigh : this.colors.swingLow;
            }

            // Draw glow if highlighted or hovered
            if (isHighlighted || isHovered) {
                this.ctx.beginPath();
                this.ctx.arc(x, y, 12, 0, Math.PI * 2);
                this.ctx.fillStyle = this.colors.highlightGlow;
                this.ctx.fill();
            }

            // Draw swing marker
            const size = 6;

            this.ctx.beginPath();
            if (isHigh) {
                // Triangle pointing up
                this.ctx.moveTo(x, y - size - 5);
                this.ctx.lineTo(x - size, y - 5);
                this.ctx.lineTo(x + size, y - 5);
            } else {
                // Triangle pointing down
                this.ctx.moveTo(x, y + size + 5);
                this.ctx.lineTo(x - size, y + 5);
                this.ctx.lineTo(x + size, y + 5);
            }
            this.ctx.closePath();
            this.ctx.fillStyle = color;
            this.ctx.fill();

            // Draw label with structure-based color
            if (swing.label) {
                this.ctx.fillStyle = color;
                this.ctx.font = 'bold 11px Inter';
                this.ctx.textAlign = 'center';
                const labelY = isHigh ? y - size - 12 : y + size + 20;
                this.ctx.fillText(swing.label, x, labelY);
            }
        }
    }

    drawSwingLines() {
        if (this.swingPoints.length < 2) return;

        // Sort by index
        const sorted = [...this.swingPoints].sort((a, b) => a.index - b.index);

        // Draw lines connecting consecutive swing points
        this.ctx.strokeStyle = this.colors.swingLine;
        this.ctx.lineWidth = 1;
        this.ctx.setLineDash([4, 4]);

        this.ctx.beginPath();
        const first = sorted[0];
        this.ctx.moveTo(this.indexToX(first.index), this.priceToY(first.price));

        for (let i = 1; i < sorted.length; i++) {
            const swing = sorted[i];
            this.ctx.lineTo(this.indexToX(swing.index), this.priceToY(swing.price));
        }

        this.ctx.stroke();
        this.ctx.setLineDash([]);
    }

    drawFVGs() {
        for (const fvg of this.fvgs) {
            const x1 = this.indexToX(fvg.startIndex) - this.candleWidth / 2;
            const x2 = fvg.endIndex ? this.indexToX(fvg.endIndex) + this.candleWidth / 2 : this.width - this.padding.right;
            const yTop = this.priceToY(fvg.high);
            const yBottom = this.priceToY(fvg.low);

            const isBullish = fvg.type === 'bullish';
            const isHighlighted = this.highlightedElements.includes(fvg);

            // Fill
            this.ctx.fillStyle = isBullish ? this.colors.fvgBullish : this.colors.fvgBearish;
            if (isHighlighted) {
                this.ctx.globalAlpha = 0.6;
            }
            this.ctx.fillRect(x1, yTop, x2 - x1, yBottom - yTop);
            this.ctx.globalAlpha = 1;

            // Border
            this.ctx.strokeStyle = isBullish ? this.colors.fvgBullishBorder : this.colors.fvgBearishBorder;
            this.ctx.lineWidth = 1;
            this.ctx.strokeRect(x1, yTop, x2 - x1, yBottom - yTop);
        }
    }

    drawKeyLevels() {
        for (const level of this.keyLevels) {
            const y = this.priceToY(level.price);

            this.ctx.strokeStyle = this.colors.keyLevel;
            this.ctx.lineWidth = 1;
            this.ctx.setLineDash([6, 4]);

            this.ctx.beginPath();
            this.ctx.moveTo(this.padding.left, y);
            this.ctx.lineTo(this.width - this.padding.right, y);
            this.ctx.stroke();

            this.ctx.setLineDash([]);

            // Label
            if (level.label) {
                this.ctx.fillStyle = this.colors.keyLevel;
                this.ctx.font = '10px Inter';
                this.ctx.textAlign = 'left';
                this.ctx.fillText(level.label, this.padding.left + 5, y - 4);
            }
        }
    }

    drawStructure() {
        for (const brk of this.structureBreaks) {
            const x = this.indexToX(brk.index);
            const y = this.priceToY(brk.price);

            const color = brk.type === 'BOS' ? this.colors.bosLine : this.colors.chochLine;

            // Draw horizontal line from break point
            this.ctx.strokeStyle = color;
            this.ctx.lineWidth = 1;
            this.ctx.setLineDash([3, 3]);

            this.ctx.beginPath();
            this.ctx.moveTo(x, y);
            this.ctx.lineTo(this.width - this.padding.right, y);
            this.ctx.stroke();

            this.ctx.setLineDash([]);

            // Label
            this.ctx.fillStyle = color;
            this.ctx.font = 'bold 9px Inter';
            this.ctx.textAlign = 'center';
            this.ctx.fillText(brk.type, x, y - 6);
        }
    }

    drawHighlights() {
        // Draw highlights from the highlight tool
        if (this.highlightTool) {
            this.highlightTool.drawHighlights();
        }
    }

    drawAnnotations() {
        // Draw annotations from the annotation tool
        if (this.annotationTool) {
            this.annotationTool.draw(this.ctx);
        }
    }

    drawPriceAxis() {
        const axisX = this.width - this.padding.right;
        const axisWidth = this.padding.right;

        // Draw axis background
        this.ctx.fillStyle = this.colors.axisBackground;
        this.ctx.fillRect(axisX, this.padding.top, axisWidth, this.chartHeight);

        // Draw axis border
        this.ctx.strokeStyle = this.colors.axisBorder;
        this.ctx.lineWidth = 1;
        this.ctx.beginPath();
        this.ctx.moveTo(axisX, this.padding.top);
        this.ctx.lineTo(axisX, this.height - this.padding.bottom);
        this.ctx.stroke();

        const priceStep = this.calculateNiceStep(this.priceRange, 6);
        const startPrice = Math.ceil(this.priceMin / priceStep) * priceStep;

        this.ctx.font = '11px Inter, -apple-system, sans-serif';
        this.ctx.textAlign = 'left';

        for (let price = startPrice; price <= this.priceMax; price += priceStep) {
            const y = this.priceToY(price);

            // Skip if outside chart area
            if (y < this.padding.top || y > this.height - this.padding.bottom) continue;

            // Draw tick mark
            this.ctx.strokeStyle = this.colors.tickMark;
            this.ctx.beginPath();
            this.ctx.moveTo(axisX, y);
            this.ctx.lineTo(axisX + 5, y);
            this.ctx.stroke();

            // Draw price label
            const formatted = this.formatPrice(price);
            this.ctx.fillStyle = this.colors.text;
            this.ctx.fillText(formatted, axisX + 8, y + 4);
        }
    }

    drawTimeAxis() {
        const axisY = this.height - this.padding.bottom;
        const axisHeight = this.padding.bottom;

        // Draw axis background
        this.ctx.fillStyle = this.colors.axisBackground;
        this.ctx.fillRect(this.padding.left, axisY, this.chartWidth, axisHeight);

        // Draw axis border
        this.ctx.strokeStyle = this.colors.axisBorder;
        this.ctx.lineWidth = 1;
        this.ctx.beginPath();
        this.ctx.moveTo(this.padding.left, axisY);
        this.ctx.lineTo(this.width - this.padding.right, axisY);
        this.ctx.stroke();

        if (this.candles.length === 0) return;

        // Calculate label spacing based on candle width
        const minLabelSpacing = 80; // Minimum pixels between labels
        const candleTotalWidth = this.candleWidth + this.candleSpacing;
        const labelInterval = Math.max(1, Math.ceil(minLabelSpacing / candleTotalWidth));

        this.ctx.font = '10px Inter, -apple-system, sans-serif';
        this.ctx.textAlign = 'center';
        this.ctx.fillStyle = this.colors.textMuted;

        for (let i = 0; i < this.candles.length; i += labelInterval) {
            const candle = this.candles[i];
            const x = this.indexToX(i);

            // Skip if outside chart area
            if (x < this.padding.left || x > this.width - this.padding.right) continue;

            // Draw tick mark
            this.ctx.strokeStyle = this.colors.tickMark;
            this.ctx.beginPath();
            this.ctx.moveTo(x, axisY);
            this.ctx.lineTo(x, axisY + 5);
            this.ctx.stroke();

            // Format and draw time label
            const timeLabel = this.formatTime(candle.time || candle.timestamp, i);
            this.ctx.fillStyle = this.colors.textMuted;
            this.ctx.fillText(timeLabel, x, axisY + 18);
        }
    }

    drawCrosshair() {
        const ctx = this.ctx;

        // Draw crosshair lines
        ctx.strokeStyle = this.colors.crosshairLine;
        ctx.lineWidth = 1;
        ctx.setLineDash([4, 4]);

        // Horizontal line
        ctx.beginPath();
        ctx.moveTo(this.padding.left, this.mouseY);
        ctx.lineTo(this.width - this.padding.right, this.mouseY);
        ctx.stroke();

        // Vertical line
        ctx.beginPath();
        ctx.moveTo(this.mouseX, this.padding.top);
        ctx.lineTo(this.mouseX, this.height - this.padding.bottom);
        ctx.stroke();

        ctx.setLineDash([]);

        // Draw price label on Y axis
        const price = this.yToPrice(this.mouseY);
        const priceText = this.formatPrice(price);
        const priceLabelPadding = 6;

        ctx.font = '11px Inter, -apple-system, sans-serif';
        const priceLabelWidth = ctx.measureText(priceText).width + priceLabelPadding * 2;
        const priceLabelHeight = 20;
        const priceLabelX = this.width - this.padding.right;
        const priceLabelY = this.mouseY - priceLabelHeight / 2;

        // Price label background (pill shape)
        ctx.fillStyle = this.colors.crosshairLabelBg;
        this.drawRoundedRect(priceLabelX, priceLabelY, priceLabelWidth, priceLabelHeight, 3);
        ctx.fill();

        // Price label text
        ctx.fillStyle = this.colors.crosshairLabelText;
        ctx.textAlign = 'left';
        ctx.fillText(priceText, priceLabelX + priceLabelPadding, this.mouseY + 4);

        // Draw time label on X axis
        const candleIndex = this.xToIndex(this.mouseX);
        if (candleIndex >= 0 && candleIndex < this.candles.length) {
            const candle = this.candles[candleIndex];
            const timeText = this.formatTime(candle.time || candle.timestamp, candleIndex, true);

            ctx.font = '10px Inter, -apple-system, sans-serif';
            const timeLabelWidth = ctx.measureText(timeText).width + priceLabelPadding * 2;
            const timeLabelHeight = 18;
            const timeLabelX = this.mouseX - timeLabelWidth / 2;
            const timeLabelY = this.height - this.padding.bottom;

            // Time label background
            ctx.fillStyle = this.colors.crosshairLabelBg;
            this.drawRoundedRect(timeLabelX, timeLabelY, timeLabelWidth, timeLabelHeight, 3);
            ctx.fill();

            // Time label text
            ctx.fillStyle = this.colors.crosshairLabelText;
            ctx.textAlign = 'center';
            ctx.fillText(timeText, this.mouseX, timeLabelY + 13);
        }
    }

    drawCurrentPriceIndicator() {
        if (this.candles.length === 0) return;

        const lastCandle = this.candles[this.candles.length - 1];
        const currentPrice = lastCandle.close;
        const y = this.priceToY(currentPrice);

        // Skip if outside chart area
        if (y < this.padding.top || y > this.height - this.padding.bottom) return;

        const isBullish = lastCandle.close >= lastCandle.open;
        const color = isBullish ? this.colors.currentPriceBullish : this.colors.currentPriceBearish;

        // Draw dashed line across chart
        this.ctx.strokeStyle = color;
        this.ctx.lineWidth = 1;
        this.ctx.setLineDash([3, 3]);
        this.ctx.globalAlpha = 0.6;

        this.ctx.beginPath();
        this.ctx.moveTo(this.padding.left, y);
        this.ctx.lineTo(this.width - this.padding.right, y);
        this.ctx.stroke();

        this.ctx.setLineDash([]);
        this.ctx.globalAlpha = 1;

        // Draw price badge on axis
        const priceText = this.formatPrice(currentPrice);
        const padding = 6;

        this.ctx.font = 'bold 11px Inter, -apple-system, sans-serif';
        const textWidth = this.ctx.measureText(priceText).width;
        const badgeWidth = textWidth + padding * 2;
        const badgeHeight = 20;
        const badgeX = this.width - this.padding.right;
        const badgeY = y - badgeHeight / 2;

        // Badge background with slight rounding
        this.ctx.fillStyle = color;
        this.drawRoundedRect(badgeX, badgeY, badgeWidth, badgeHeight, 3);
        this.ctx.fill();

        // Arrow pointer
        this.ctx.beginPath();
        this.ctx.moveTo(badgeX, y);
        this.ctx.lineTo(badgeX - 5, y - 5);
        this.ctx.lineTo(badgeX - 5, y + 5);
        this.ctx.closePath();
        this.ctx.fill();

        // Price text
        this.ctx.fillStyle = '#ffffff';
        this.ctx.textAlign = 'left';
        this.ctx.fillText(priceText, badgeX + padding, y + 4);
    }

    drawRoundedRect(x, y, width, height, radius) {
        this.ctx.beginPath();
        this.ctx.moveTo(x + radius, y);
        this.ctx.lineTo(x + width - radius, y);
        this.ctx.quadraticCurveTo(x + width, y, x + width, y + radius);
        this.ctx.lineTo(x + width, y + height - radius);
        this.ctx.quadraticCurveTo(x + width, y + height, x + width - radius, y + height);
        this.ctx.lineTo(x + radius, y + height);
        this.ctx.quadraticCurveTo(x, y + height, x, y + height - radius);
        this.ctx.lineTo(x, y + radius);
        this.ctx.quadraticCurveTo(x, y, x + radius, y);
        this.ctx.closePath();
    }

    formatTime(timestamp, index, detailed = false) {
        if (!timestamp) {
            // Fallback to just showing index
            return `Bar ${index}`;
        }

        const date = new Date(timestamp);

        if (isNaN(date.getTime())) {
            return `Bar ${index}`;
        }

        if (detailed) {
            // Full format for crosshair
            const month = date.toLocaleString('default', { month: 'short' });
            const day = date.getDate();
            const hours = date.getHours().toString().padStart(2, '0');
            const minutes = date.getMinutes().toString().padStart(2, '0');
            return `${month} ${day}, ${hours}:${minutes}`;
        }

        // Determine format based on candle spacing (simplified)
        const hours = date.getHours().toString().padStart(2, '0');
        const minutes = date.getMinutes().toString().padStart(2, '0');

        // Show date for first candle of day or if it's midnight
        if (index === 0 || (hours === '00' && minutes === '00')) {
            const month = date.toLocaleString('default', { month: 'short' });
            const day = date.getDate();
            return `${month} ${day}`;
        }

        return `${hours}:${minutes}`;
    }

    formatPrice(price) {
        if (price >= 10000) {
            return price.toLocaleString('en-US', { maximumFractionDigits: 0 });
        } else if (price >= 1000) {
            return price.toFixed(1);
        } else if (price >= 1) {
            return price.toFixed(2);
        } else if (price >= 0.01) {
            return price.toFixed(4);
        } else {
            return price.toFixed(6);
        }
    }

    drawHoverInfo() {
        const elem = this.hoveredElement;
        if (!elem) return;

        let text = '';
        if (elem.type === 'candle') {
            const c = elem.data;
            text = `O: ${this.formatPrice(c.open)} H: ${this.formatPrice(c.high)} L: ${this.formatPrice(c.low)} C: ${this.formatPrice(c.close)}`;
        } else if (elem.type === 'swing') {
            const s = elem.data;
            text = `${s.label || s.type.toUpperCase()} @ ${this.formatPrice(s.price)}`;
        }

        // Draw tooltip
        this.ctx.fillStyle = 'rgba(22, 27, 34, 0.95)';
        this.ctx.font = '11px Inter';
        const textWidth = this.ctx.measureText(text).width;
        const padding = 8;

        let tooltipX = this.mouseX + 15;
        let tooltipY = this.mouseY - 25;

        // Keep tooltip on screen
        if (tooltipX + textWidth + padding * 2 > this.width) {
            tooltipX = this.mouseX - textWidth - padding * 2 - 15;
        }
        if (tooltipY < 0) {
            tooltipY = this.mouseY + 15;
        }

        this.ctx.fillRect(tooltipX, tooltipY, textWidth + padding * 2, 24);

        this.ctx.fillStyle = this.colors.text;
        this.ctx.fillText(text, tooltipX + padding, tooltipY + 16);
    }

    // ==================== Public API ====================

    getHoveredElement() {
        return this.hoveredElement;
    }

    setCrosshairVisible(visible) {
        this.showCrosshair = visible;
        this.render();
    }

    setAxisColors(colors) {
        Object.assign(this.colors, colors);
        this.render();
    }

    destroy() {
        window.removeEventListener('resize', this.resizeHandler);
    }
}

// Export for use
window.ChartRenderer = ChartRenderer;
