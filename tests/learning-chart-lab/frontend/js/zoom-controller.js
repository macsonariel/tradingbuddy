/**
 * Zoom Controller - Handles zoom and pan functionality for the chart
 */

class ZoomController {
    constructor(chartRenderer) {
        this.renderer = chartRenderer;

        // Zoom state
        this.zoomX = 1;
        this.zoomY = 1;
        this.panX = 0;
        this.panY = 0;

        // Drag state
        this.isDragging = false;
        this.dragStartX = 0;
        this.dragStartY = 0;
        this.dragStartPanX = 0;
        this.dragStartPanY = 0;

        // Bind to slider controls
        this.initSliderControls();

        // Bind to canvas for mouse wheel and drag
        this.initCanvasControls();
    }

    initSliderControls() {
        const zoomXSlider = document.getElementById('zoom-x');
        const zoomYSlider = document.getElementById('zoom-y');
        const zoomXValue = document.getElementById('zoom-x-value');
        const zoomYValue = document.getElementById('zoom-y-value');
        const resetBtn = document.getElementById('reset-zoom-btn');

        if (zoomXSlider) {
            zoomXSlider.addEventListener('input', (e) => {
                this.zoomX = parseFloat(e.target.value);
                if (zoomXValue) zoomXValue.textContent = `${Math.round(this.zoomX * 100)}%`;
                this.applyZoom();
            });
        }

        if (zoomYSlider) {
            zoomYSlider.addEventListener('input', (e) => {
                this.zoomY = parseFloat(e.target.value);
                if (zoomYValue) zoomYValue.textContent = `${Math.round(this.zoomY * 100)}%`;
                this.applyZoom();
            });
        }

        if (resetBtn) {
            resetBtn.addEventListener('click', () => this.resetView());
        }
    }

    initCanvasControls() {
        const canvas = this.renderer.canvas;

        // Mouse wheel zoom
        canvas.addEventListener('wheel', (e) => {
            e.preventDefault();

            const zoomFactor = e.deltaY > 0 ? 0.9 : 1.1;

            // Zoom both axes by default, shift for vertical only
            if (e.shiftKey) {
                this.zoomY = Math.max(0.5, Math.min(3, this.zoomY * zoomFactor));
            } else if (e.ctrlKey) {
                this.zoomX = Math.max(0.5, Math.min(3, this.zoomX * zoomFactor));
            } else {
                this.zoomX = Math.max(0.5, Math.min(3, this.zoomX * zoomFactor));
            }

            this.updateSliders();
            this.applyZoom();
        });

        // Drag to pan
        canvas.addEventListener('mousedown', (e) => {
            if (e.button === 1 || (e.button === 0 && e.altKey)) {
                // Middle mouse or alt+left click
                this.isDragging = true;
                this.dragStartX = e.clientX;
                this.dragStartY = e.clientY;
                this.dragStartPanX = this.panX;
                this.dragStartPanY = this.panY;
                canvas.style.cursor = 'grabbing';
            }
        });

        canvas.addEventListener('mousemove', (e) => {
            if (this.isDragging) {
                const dx = e.clientX - this.dragStartX;
                const dy = e.clientY - this.dragStartY;

                this.panX = this.dragStartPanX + dx;
                this.panY = this.dragStartPanY + dy;

                this.applyZoom();
            }
        });

        canvas.addEventListener('mouseup', () => {
            if (this.isDragging) {
                this.isDragging = false;
                canvas.style.cursor = 'crosshair';
            }
        });

        canvas.addEventListener('mouseleave', () => {
            if (this.isDragging) {
                this.isDragging = false;
                canvas.style.cursor = 'crosshair';
            }
        });
    }

    updateSliders() {
        const zoomXSlider = document.getElementById('zoom-x');
        const zoomYSlider = document.getElementById('zoom-y');
        const zoomXValue = document.getElementById('zoom-x-value');
        const zoomYValue = document.getElementById('zoom-y-value');

        if (zoomXSlider) zoomXSlider.value = this.zoomX;
        if (zoomYSlider) zoomYSlider.value = this.zoomY;
        if (zoomXValue) zoomXValue.textContent = `${Math.round(this.zoomX * 100)}%`;
        if (zoomYValue) zoomYValue.textContent = `${Math.round(this.zoomY * 100)}%`;
    }

    applyZoom() {
        // Update renderer zoom state
        this.renderer.setZoom(this.zoomX, this.zoomY);
        this.renderer.setPan(this.panX, this.panY);
        this.renderer.render();
    }

    resetView() {
        this.zoomX = 1;
        this.zoomY = 1;
        this.panX = 0;
        this.panY = 0;

        this.updateSliders();
        this.applyZoom();
    }

    getViewportState() {
        return {
            zoomX: this.zoomX,
            zoomY: this.zoomY,
            panX: this.panX,
            panY: this.panY
        };
    }

    setViewportState(state) {
        this.zoomX = state.zoomX || 1;
        this.zoomY = state.zoomY || 1;
        this.panX = state.panX || 0;
        this.panY = state.panY || 0;

        this.updateSliders();
        this.applyZoom();
    }
}

// Export for use
window.ZoomController = ZoomController;
