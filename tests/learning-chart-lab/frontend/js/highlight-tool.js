/**
 * Highlight Tool - Draw highlight regions on the chart
 */

class HighlightTool {
    constructor(chartRenderer) {
        this.renderer = chartRenderer;
        this.isActive = false;
        this.isDrawing = false;

        // Current drawing state
        this.startPoint = null;
        this.endPoint = null;

        // Stored highlights
        this.highlights = [];

        // Color options
        this.highlightColor = 'rgba(88, 166, 255, 0.3)';
        this.highlightBorder = '#58a6ff';

        // Bind controls
        this.initControls();
    }

    initControls() {
        const highlightBtn = document.getElementById('highlight-tool-btn');
        const cropBtn = document.getElementById('crop-tool-btn');
        const clearBtn = document.getElementById('clear-highlights-btn');

        if (highlightBtn) {
            highlightBtn.addEventListener('click', () => this.toggleActive());
        }

        if (cropBtn) {
            cropBtn.addEventListener('click', () => this.cropToLastHighlight());
        }

        if (clearBtn) {
            clearBtn.addEventListener('click', () => this.clearHighlights());
        }

        // Canvas drawing events
        this.initCanvasEvents();
    }

    initCanvasEvents() {
        const canvas = this.renderer.canvas;

        canvas.addEventListener('mousedown', (e) => {
            if (!this.isActive) return;

            this.isDrawing = true;
            this.startPoint = this.getCanvasPoint(e);
            this.endPoint = null;
        });

        canvas.addEventListener('mousemove', (e) => {
            if (!this.isActive || !this.isDrawing) return;

            this.endPoint = this.getCanvasPoint(e);
            this.renderer.render(); // Re-render to show preview
            this.drawPreviewHighlight();
        });

        canvas.addEventListener('mouseup', (e) => {
            if (!this.isActive || !this.isDrawing) return;

            this.endPoint = this.getCanvasPoint(e);
            this.isDrawing = false;

            // Only add if there's actual area
            if (this.startPoint && this.endPoint) {
                const width = Math.abs(this.endPoint.x - this.startPoint.x);
                const height = Math.abs(this.endPoint.y - this.startPoint.y);

                if (width > 5 && height > 5) {
                    this.addHighlight();
                }
            }

            this.startPoint = null;
            this.endPoint = null;
            this.renderer.render();
        });
    }

    getCanvasPoint(e) {
        const rect = this.renderer.canvas.getBoundingClientRect();
        return {
            x: e.clientX - rect.left,
            y: e.clientY - rect.top
        };
    }

    toggleActive() {
        this.isActive = !this.isActive;

        const btn = document.getElementById('highlight-tool-btn');
        if (btn) {
            btn.classList.toggle('active', this.isActive);
        }

        // Change cursor
        this.renderer.canvas.style.cursor = this.isActive ? 'crosshair' : 'default';
    }

    drawPreviewHighlight() {
        if (!this.startPoint || !this.endPoint) return;

        const ctx = this.renderer.ctx;
        const x = Math.min(this.startPoint.x, this.endPoint.x);
        const y = Math.min(this.startPoint.y, this.endPoint.y);
        const width = Math.abs(this.endPoint.x - this.startPoint.x);
        const height = Math.abs(this.endPoint.y - this.startPoint.y);

        // Draw preview with dashed border
        ctx.save();
        ctx.fillStyle = 'rgba(88, 166, 255, 0.2)';
        ctx.fillRect(x, y, width, height);
        ctx.strokeStyle = '#58a6ff';
        ctx.lineWidth = 2;
        ctx.setLineDash([5, 5]);
        ctx.strokeRect(x, y, width, height);
        ctx.restore();
    }

    addHighlight() {
        const x = Math.min(this.startPoint.x, this.endPoint.x);
        const y = Math.min(this.startPoint.y, this.endPoint.y);
        const width = Math.abs(this.endPoint.x - this.startPoint.x);
        const height = Math.abs(this.endPoint.y - this.startPoint.y);

        // Convert to chart coordinates (price/index)
        const chartCoords = this.renderer.pixelToChartCoords(x, y, width, height);

        const highlight = {
            id: `hl_${Date.now()}`,
            // Pixel coords (for drawing)
            px: { x, y, width, height },
            // Chart coords (for persistence)
            chart: chartCoords,
            color: this.highlightColor,
            borderColor: this.highlightBorder,
            createdAt: Date.now()
        };

        this.highlights.push(highlight);
        this.updateHighlightList();
        this.renderer.render();
    }

    updateHighlightList() {
        const listEl = document.getElementById('highlight-list');
        if (!listEl) return;

        if (this.highlights.length === 0) {
            listEl.innerHTML = '<p class="placeholder">No highlights</p>';
            return;
        }

        listEl.innerHTML = this.highlights.map((hl, i) => `
            <div class="highlight-item" data-id="${hl.id}">
                <span>Region ${i + 1}</span>
                <button class="delete-highlight" data-id="${hl.id}">×</button>
            </div>
        `).join('');

        // Bind delete buttons
        listEl.querySelectorAll('.delete-highlight').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const id = e.target.dataset.id;
                this.removeHighlight(id);
            });
        });
    }

    removeHighlight(id) {
        this.highlights = this.highlights.filter(h => h.id !== id);
        this.updateHighlightList();
        this.renderer.render();
    }

    clearHighlights() {
        this.highlights = [];
        this.updateHighlightList();
        this.renderer.render();
    }

    cropToLastHighlight() {
        if (this.highlights.length === 0) {
            console.warn('No highlights to crop to');
            return;
        }

        const lastHighlight = this.highlights[this.highlights.length - 1];

        // Use the chart coordinates to set a new viewport
        if (lastHighlight.chart) {
            this.renderer.setViewport(lastHighlight.chart);
            this.renderer.render();
        }
    }

    drawHighlights() {
        const ctx = this.renderer.ctx;

        for (const hl of this.highlights) {
            ctx.save();
            ctx.fillStyle = hl.color;
            ctx.fillRect(hl.px.x, hl.px.y, hl.px.width, hl.px.height);
            ctx.strokeStyle = hl.borderColor;
            ctx.lineWidth = 2;
            ctx.strokeRect(hl.px.x, hl.px.y, hl.px.width, hl.px.height);
            ctx.restore();
        }
    }

    getHighlights() {
        return this.highlights;
    }

    setHighlights(highlights) {
        this.highlights = highlights || [];
        this.updateHighlightList();
    }
}

// Export for use
window.HighlightTool = HighlightTool;
