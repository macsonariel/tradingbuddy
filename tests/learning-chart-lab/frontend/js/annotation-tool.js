/**
 * Annotation Tool - Draw callouts and arrows on chart elements
 */

class AnnotationTool {
    constructor(chartRenderer) {
        this.chart = chartRenderer;
        this.annotations = [];
        this.isActive = false;
        this.currentMode = null; // 'callout', 'arrow'
        this.pendingAnnotation = null;

        this.colors = {
            callout: '#58a6ff',
            arrow: '#f0883e',
            text: '#e6edf3'
        };

        this.initUI();
        this.initCanvasEvents();
    }

    initUI() {
        const calloutBtn = document.getElementById('callout-tool-btn');
        const arrowBtn = document.getElementById('arrow-tool-btn');

        if (calloutBtn) {
            calloutBtn.addEventListener('click', () => this.setMode('callout'));
        }

        if (arrowBtn) {
            arrowBtn.addEventListener('click', () => this.setMode('arrow'));
        }
    }

    initCanvasEvents() {
        const canvas = this.chart.canvas;

        canvas.addEventListener('click', (e) => {
            if (!this.isActive || !this.currentMode) return;

            const rect = canvas.getBoundingClientRect();
            const x = e.clientX - rect.left;
            const y = e.clientY - rect.top;

            // Find element at click position
            const element = this.findElementAt(x, y);

            if (this.currentMode === 'callout') {
                this.addCallout(x, y, element);
            } else if (this.currentMode === 'arrow') {
                this.handleArrowClick(x, y, element);
            }
        });
    }

    setMode(mode) {
        if (this.currentMode === mode) {
            // Toggle off
            this.currentMode = null;
            this.isActive = false;
        } else {
            this.currentMode = mode;
            this.isActive = true;
        }

        // Update button states
        document.getElementById('callout-tool-btn')?.classList.toggle('active', this.currentMode === 'callout');
        document.getElementById('arrow-tool-btn')?.classList.toggle('active', this.currentMode === 'arrow');

        // Update cursor
        this.chart.canvas.style.cursor = this.isActive ? 'crosshair' : 'default';

        // Reset pending
        this.pendingAnnotation = null;
    }

    findElementAt(x, y) {
        // Check swing points
        for (const swing of this.chart.swingPoints) {
            const sx = this.chart.indexToX(swing.index);
            const sy = this.chart.priceToY(swing.price);
            const dist = Math.sqrt((x - sx) ** 2 + (y - sy) ** 2);

            if (dist < 15) {
                return { type: 'swing', id: swing.id, data: swing, x: sx, y: sy };
            }
        }

        // Check FVGs (click within zone)
        for (const fvg of this.chart.fvgs) {
            const fx = this.chart.indexToX(fvg.startIndex);
            const fyTop = this.chart.priceToY(fvg.high);
            const fyBottom = this.chart.priceToY(fvg.low);
            const fWidth = (this.chart.candleWidth + this.chart.candleSpacing) * 3;

            if (x >= fx && x <= fx + fWidth && y >= fyTop && y <= fyBottom) {
                return { type: 'fvg', id: `fvg_${fvg.startIndex}`, data: fvg, x: fx + fWidth / 2, y: (fyTop + fyBottom) / 2 };
            }
        }

        return null;
    }

    addCallout(x, y, element) {
        const text = prompt('Enter callout text:');
        if (!text) return;

        const annotation = {
            id: `ann_${Date.now()}`,
            type: 'callout',
            x,
            y,
            text,
            targetElementId: element?.id || null,
            targetType: element?.type || null,
            color: this.colors.callout,
            position: y < 100 ? 'below' : 'above' // Auto-position
        };

        this.annotations.push(annotation);
        this.chart.render();
        this.syncToStep();
    }

    handleArrowClick(x, y, element) {
        if (!this.pendingAnnotation) {
            // First click - set arrow start
            this.pendingAnnotation = {
                id: `ann_${Date.now()}`,
                type: 'arrow',
                startX: x,
                startY: y,
                startElementId: element?.id || null
            };
        } else {
            // Second click - complete arrow
            this.pendingAnnotation.endX = x;
            this.pendingAnnotation.endY = y;
            this.pendingAnnotation.endElementId = element?.id || null;
            this.pendingAnnotation.color = this.colors.arrow;

            this.annotations.push(this.pendingAnnotation);
            this.pendingAnnotation = null;
            this.chart.render();
            this.syncToStep();
        }
    }

    removeAnnotation(id) {
        this.annotations = this.annotations.filter(a => a.id !== id);
        this.chart.render();
        this.syncToStep();
    }

    clearAnnotations() {
        this.annotations = [];
        this.chart.render();
        this.syncToStep();
    }

    syncToStep() {
        // Sync annotations to current step
        if (window.app?.stepManager) {
            const step = window.app.stepManager.getCurrentStep();
            if (step) {
                step.annotations = [...this.annotations];
            }
        }
    }

    // Called by step manager when switching steps
    setAnnotations(annotations) {
        this.annotations = annotations || [];
        this.chart.render();
    }

    getAnnotations() {
        return this.annotations;
    }

    // Draw all annotations
    draw(ctx) {
        for (const ann of this.annotations) {
            if (ann.type === 'callout') {
                this.drawCallout(ctx, ann);
            } else if (ann.type === 'arrow') {
                this.drawArrow(ctx, ann);
            }
        }

        // Draw pending arrow preview
        if (this.pendingAnnotation && this.pendingAnnotation.type === 'arrow') {
            ctx.save();
            ctx.strokeStyle = this.colors.arrow;
            ctx.lineWidth = 2;
            ctx.setLineDash([5, 5]);
            ctx.beginPath();
            ctx.moveTo(this.pendingAnnotation.startX, this.pendingAnnotation.startY);
            ctx.lineTo(this.chart.mouseX, this.chart.mouseY);
            ctx.stroke();
            ctx.restore();
        }
    }

    drawCallout(ctx, ann) {
        const padding = 8;
        const fontSize = 12;
        ctx.font = `${fontSize}px Inter`;
        const textWidth = ctx.measureText(ann.text).width;

        const boxWidth = textWidth + padding * 2;
        const boxHeight = fontSize + padding * 2;

        // Position box
        let boxX = ann.x - boxWidth / 2;
        let boxY = ann.position === 'above' ? ann.y - boxHeight - 20 : ann.y + 20;

        // Draw connecting line
        ctx.strokeStyle = ann.color;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(ann.x, ann.y);
        ctx.lineTo(ann.x, boxY + (ann.position === 'above' ? boxHeight : 0));
        ctx.stroke();

        // Draw box
        ctx.fillStyle = 'rgba(22, 27, 34, 0.95)';
        ctx.strokeStyle = ann.color;
        ctx.lineWidth = 2;

        this.roundRect(ctx, boxX, boxY, boxWidth, boxHeight, 4);
        ctx.fill();
        ctx.stroke();

        // Draw text
        ctx.fillStyle = this.colors.text;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(ann.text, boxX + boxWidth / 2, boxY + boxHeight / 2);
    }

    drawArrow(ctx, ann) {
        const headLength = 10;
        const angle = Math.atan2(ann.endY - ann.startY, ann.endX - ann.startX);

        ctx.strokeStyle = ann.color;
        ctx.fillStyle = ann.color;
        ctx.lineWidth = 2;

        // Draw line
        ctx.beginPath();
        ctx.moveTo(ann.startX, ann.startY);
        ctx.lineTo(ann.endX, ann.endY);
        ctx.stroke();

        // Draw arrowhead
        ctx.beginPath();
        ctx.moveTo(ann.endX, ann.endY);
        ctx.lineTo(
            ann.endX - headLength * Math.cos(angle - Math.PI / 6),
            ann.endY - headLength * Math.sin(angle - Math.PI / 6)
        );
        ctx.lineTo(
            ann.endX - headLength * Math.cos(angle + Math.PI / 6),
            ann.endY - headLength * Math.sin(angle + Math.PI / 6)
        );
        ctx.closePath();
        ctx.fill();
    }

    roundRect(ctx, x, y, width, height, radius) {
        ctx.beginPath();
        ctx.moveTo(x + radius, y);
        ctx.lineTo(x + width - radius, y);
        ctx.quadraticCurveTo(x + width, y, x + width, y + radius);
        ctx.lineTo(x + width, y + height - radius);
        ctx.quadraticCurveTo(x + width, y + height, x + width - radius, y + height);
        ctx.lineTo(x + radius, y + height);
        ctx.quadraticCurveTo(x, y + height, x, y + height - radius);
        ctx.lineTo(x, y + radius);
        ctx.quadraticCurveTo(x, y, x + radius, y);
        ctx.closePath();
    }
}

// Export
window.AnnotationTool = AnnotationTool;
