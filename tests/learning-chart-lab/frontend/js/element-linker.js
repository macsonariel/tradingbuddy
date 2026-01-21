/**
 * Element Linker - Links chart elements to explanation text for hover sync
 */

class ElementLinker {
    constructor(chartRenderer) {
        this.chart = chartRenderer;
        this.isLinking = false;
        this.pendingContentId = null;

        // Element hover tracking
        this.hoveredElementId = null;

        this.initCanvasEvents();
    }

    initCanvasEvents() {
        const canvas = this.chart.canvas;

        // Click to link
        canvas.addEventListener('click', (e) => {
            if (!this.isLinking) return;

            const rect = canvas.getBoundingClientRect();
            const x = e.clientX - rect.left;
            const y = e.clientY - rect.top;

            const element = this.findElementAt(x, y);
            if (element) {
                this.completeLink(element);
            }
        });

        // Hover to highlight linked text
        canvas.addEventListener('mousemove', (e) => {
            const rect = canvas.getBoundingClientRect();
            const x = e.clientX - rect.left;
            const y = e.clientY - rect.top;

            const element = this.findElementAt(x, y);
            const newHoveredId = element?.id || null;

            if (newHoveredId !== this.hoveredElementId) {
                this.hoveredElementId = newHoveredId;
                this.highlightLinkedContent(newHoveredId);
            }
        });

        canvas.addEventListener('mouseleave', () => {
            this.hoveredElementId = null;
            this.highlightLinkedContent(null);
        });
    }

    findElementAt(x, y) {
        // Check swing points
        for (const swing of this.chart.swingPoints) {
            const sx = this.chart.indexToX(swing.index);
            const sy = this.chart.priceToY(swing.price);
            const dist = Math.sqrt((x - sx) ** 2 + (y - sy) ** 2);

            if (dist < 15) {
                return { type: 'swing', id: swing.id, data: swing };
            }
        }

        // Check FVGs
        for (let i = 0; i < this.chart.fvgs.length; i++) {
            const fvg = this.chart.fvgs[i];
            const fx = this.chart.indexToX(fvg.startIndex);
            const fyTop = this.chart.priceToY(fvg.high);
            const fyBottom = this.chart.priceToY(fvg.low);
            const fWidth = (this.chart.candleWidth + this.chart.candleSpacing) * 3;

            if (x >= fx && x <= fx + fWidth && y >= fyTop && y <= fyBottom) {
                return { type: 'fvg', id: `fvg_${i}`, data: fvg };
            }
        }

        // Check key levels
        for (let i = 0; i < this.chart.keyLevels.length; i++) {
            const level = this.chart.keyLevels[i];
            const ly = this.chart.priceToY(level.price);

            if (Math.abs(y - ly) < 10) {
                return { type: 'level', id: `level_${i}`, data: level };
            }
        }

        return null;
    }

    // Start linking mode
    startLinking(contentId) {
        this.isLinking = true;
        this.pendingContentId = contentId;
        this.chart.canvas.style.cursor = 'pointer';

        // Show visual feedback
        this.showLinkingOverlay();
    }

    // Complete the link
    completeLink(element) {
        if (!this.pendingContentId || !element) return;

        // Notify step manager
        if (window.app?.stepManager) {
            window.app.stepManager.linkContentToElement(this.pendingContentId, element.id);
        }

        this.cancelLinking();
    }

    // Cancel linking mode
    cancelLinking() {
        this.isLinking = false;
        this.pendingContentId = null;
        this.chart.canvas.style.cursor = 'default';
        this.hideLinkingOverlay();
    }

    showLinkingOverlay() {
        let overlay = document.getElementById('linking-overlay');
        if (!overlay) {
            overlay = document.createElement('div');
            overlay.id = 'linking-overlay';
            overlay.innerHTML = `
                <p>Click a chart element to link it</p>
                <button id="cancel-linking-btn">Cancel</button>
            `;
            document.body.appendChild(overlay);

            document.getElementById('cancel-linking-btn').addEventListener('click', () => {
                this.cancelLinking();
            });
        }
        overlay.classList.add('visible');
    }

    hideLinkingOverlay() {
        const overlay = document.getElementById('linking-overlay');
        if (overlay) {
            overlay.classList.remove('visible');
        }
    }

    // Highlight linked content when hovering element
    highlightLinkedContent(elementId) {
        // Clear all highlights first
        document.querySelectorAll('.content-item.hover-highlight').forEach(el => {
            el.classList.remove('hover-highlight');
        });

        if (!elementId) return;

        // Find content linked to this element
        const step = window.app?.stepManager?.getCurrentStep();
        if (!step) return;

        step.content.forEach(c => {
            if (c.linkedElementId === elementId) {
                const contentEl = document.querySelector(`.content-item[data-id="${c.id}"]`);
                if (contentEl) {
                    contentEl.classList.add('hover-highlight');
                }
            }
        });
    }

    // Draw spotlight effect on linked elements
    drawSpotlight(ctx, elementIds) {
        if (!elementIds || elementIds.length === 0) return;

        // Draw semi-transparent overlay
        ctx.fillStyle = 'rgba(13, 17, 23, 0.7)';
        ctx.fillRect(0, 0, this.chart.width, this.chart.height);

        // Cut out circles for highlighted elements
        ctx.globalCompositeOperation = 'destination-out';

        for (const elementId of elementIds) {
            const pos = this.getElementPosition(elementId);
            if (pos) {
                ctx.beginPath();
                ctx.arc(pos.x, pos.y, 30, 0, Math.PI * 2);
                ctx.fill();
            }
        }

        ctx.globalCompositeOperation = 'source-over';
    }

    getElementPosition(elementId) {
        // Find swing by ID
        const swing = this.chart.swingPoints.find(s => s.id === elementId);
        if (swing) {
            return {
                x: this.chart.indexToX(swing.index),
                y: this.chart.priceToY(swing.price)
            };
        }

        return null;
    }
}

// Export
window.ElementLinker = ElementLinker;
