/**
 * Chart Narrator Render
 * 
 * Renders step-by-step analysis popup cards on the chart.
 * Highlights relevant chart elements and provides navigation.
 */

export class ChartNarratorRender {
    constructor(chart, config = {}) {
        this.chart = chart;
        this.config = {
            autoplay: false,
            autoplayInterval: 5000, // ms between steps
            showToggleButton: true,
            initiallyVisible: false,
            miniMode: false,
            onStepChange: null, // Callback when step changes
            ...config
        };

        this.steps = [];
        this.currentStepIndex = 0;
        this.isVisible = this.config.initiallyVisible;
        this.isPlaying = false;
        this.autoplayTimer = null;
        this.highlightGroup = null;
        this.macroSwingRender = null; // Reference to macro swing render for highlighting

        // DOM elements
        this.container = null;
        this.toggleBtn = null;
        this.card = null;

        // Bind methods
        this.handleKeydown = this.handleKeydown.bind(this);
    }

    /**
     * Initialize the narrator UI
     */
    async init(overlay, xScale, yScale) {
        this.overlay = overlay;
        this.xScale = xScale;
        this.yScale = yScale;

        // Create highlight group in SVG
        this.highlightGroup = overlay.append('g')
            .attr('class', 'narrator-highlights');

        // Create UI container
        this.createUI();

        // Add keyboard navigation
        document.addEventListener('keydown', this.handleKeydown);

        return this;
    }

    /**
     * Create the narrator UI elements
     */
    createUI() {
        // Find chart container
        const chartContainer = document.querySelector('.chart-container') || 
                              document.querySelector('#chart') ||
                              document.body;

        // Create toggle button
        if (this.config.showToggleButton) {
            this.toggleBtn = document.createElement('button');
            this.toggleBtn.className = 'narrator-toggle-btn';
            this.toggleBtn.innerHTML = '💡';
            this.toggleBtn.title = 'Toggle Chart Analysis';
            this.toggleBtn.onclick = () => this.toggle();
            chartContainer.appendChild(this.toggleBtn);
        }

        // Create narrator container
        this.container = document.createElement('div');
        this.container.className = 'chart-narrator-container';
        if (!this.isVisible) {
            this.container.classList.add('narrator-hidden');
        }
        chartContainer.appendChild(this.container);

        // Create card structure
        this.card = document.createElement('div');
        this.card.className = 'narrator-card';
        if (this.config.miniMode) {
            this.card.classList.add('mini');
        }
        this.container.appendChild(this.card);

        // Initial empty state
        this.renderEmptyState();
    }

    /**
     * Render empty/loading state
     */
    renderEmptyState() {
        this.card.innerHTML = `
            <div class="narrator-loading">
                <div class="narrator-loading-spinner"></div>
                <span>Analyzing chart patterns...</span>
            </div>
        `;
    }

    /**
     * Load narration steps from API or direct data
     */
    async loadSteps(stepsData) {
        console.log('📥 loadSteps called with:', stepsData);
        
        if (Array.isArray(stepsData)) {
            this.steps = stepsData;
        } else if (stepsData && stepsData.steps) {
            this.steps = stepsData.steps;
        } else {
            this.steps = [];
        }

        console.log(`📊 Loaded ${this.steps.length} steps into narrator`);
        this.currentStepIndex = 0;

        if (this.steps.length > 0) {
            console.log('🎬 Rendering first step...');
            this.renderCurrentStep();
            this.show(); // Make sure narrator is visible
            console.log('✅ Narrator should now be visible');
        } else {
            console.log('⚠️ No steps to display');
            this.card.innerHTML = `
                <div class="narrator-card-body">
                    <p class="narrator-description">No significant patterns detected in the current view.</p>
                </div>
            `;
        }

        return this;
    }

    /**
     * Render the current step
     */
    renderCurrentStep() {
        if (this.steps.length === 0) return;

        const step = this.steps[this.currentStepIndex];
        const isFirst = this.currentStepIndex === 0;
        const isLast = this.currentStepIndex === this.steps.length - 1;
        
        console.log(`🎬 Rendering narrator step ${step.id}: ${step.title}`);

        // Build importance badge
        let importanceBadge = '';
        if (step.importance === 'critical') {
            importanceBadge = '<span class="importance-badge critical">Critical</span>';
        } else if (step.importance === 'high') {
            importanceBadge = '<span class="importance-badge high">Important</span>';
        }

        // Build progress dots (limit to 10 visible)
        const maxDots = 10;
        const startDot = Math.max(0, this.currentStepIndex - Math.floor(maxDots / 2));
        const endDot = Math.min(this.steps.length, startDot + maxDots);
        
        let progressDots = '';
        for (let i = startDot; i < endDot; i++) {
            const isActive = i === this.currentStepIndex;
            const isCompleted = i < this.currentStepIndex;
            progressDots += `<div class="progress-dot ${isActive ? 'active' : ''} ${isCompleted ? 'completed' : ''}"></div>`;
        }

        // Render card
        this.card.innerHTML = `
            <div class="narrator-card-header">
                <div class="narrator-step-indicator">
                    <span class="step-number">Step ${step.id} of ${this.steps.length}</span>
                    <span class="step-category ${step.category}">${this.formatCategory(step.category)}</span>
                </div>
                <button class="narrator-close-btn" title="Close">×</button>
            </div>
            <div class="narrator-card-body">
                <h3 class="narrator-title">${step.title}${importanceBadge}</h3>
                <p class="narrator-description">${this.formatDescription(step.description)}</p>
            </div>
            <div class="narrator-card-footer">
                <button class="narrator-nav-btn" ${isFirst ? 'disabled' : ''} data-action="prev">
                    ← Prev
                </button>
                <div class="narrator-autoplay">
                    <button class="autoplay-btn ${this.isPlaying ? 'playing' : ''}" data-action="autoplay" title="${this.isPlaying ? 'Pause' : 'Autoplay'}">
                        ${this.isPlaying ? '⏸' : '▶'}
                    </button>
                    <div class="narrator-progress">${progressDots}</div>
                </div>
                <button class="narrator-nav-btn primary" ${isLast ? 'disabled' : ''} data-action="next">
                    Next →
                </button>
            </div>
        `;

        // Add event listeners
        this.card.querySelector('[data-action="prev"]')?.addEventListener('click', () => this.prev());
        this.card.querySelector('[data-action="next"]')?.addEventListener('click', () => this.next());
        this.card.querySelector('[data-action="autoplay"]')?.addEventListener('click', () => this.toggleAutoplay());
        this.card.querySelector('.narrator-close-btn')?.addEventListener('click', () => this.hide());

        // Update highlights
        this.updateHighlights(step);
        
        // Highlight specific swings if macro swing render is available
        this.highlightSwingsForStep(step);
        
        // Trigger step change callback
        if (this.config.onStepChange) {
            this.config.onStepChange(step, this.currentStepIndex);
        }
    }

    /**
     * Format category for display
     */
    formatCategory(category) {
        const labels = {
            structure: '📊 Structure',
            momentum: '📈 Momentum',
            volume: '📊 Volume',
            range: '📦 Range',
            phase: '🔄 Phase',
            overview: '🌐 Overview'
        };
        return labels[category] || category;
    }

    /**
     * Format description - convert **text** to <strong>text</strong>
     */
    formatDescription(text) {
        return text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    }

    /**
     * Highlight specific swings mentioned in the current step
     */
    highlightSwingsForStep(step) {
        console.log('🎯 highlightSwingsForStep called for step:', step.title);
        
        if (!step.highlights || step.highlights.length === 0) {
            console.log('  ⚠️ No highlights for this step');
            return;
        }
        
        console.log('  📊 Step has', step.highlights.length, 'highlight objects');
        
        // Extract swing indices from highlights and attempt to collect timestamps (ms)
        const swingIndices = [];
        const swingTimestamps = []; // in milliseconds
        step.highlights.forEach((highlight, idx) => {
            console.log(`  📍 Highlight ${idx}:`, highlight);
            if (highlight.indices && Array.isArray(highlight.indices)) {
                console.log(`    Found indices:`, highlight.indices);
                swingIndices.push(...highlight.indices);
            } else {
                console.log(`    No valid indices array`);
            }

            // Prefer timestamps from step if available. Use timestamp_end for single-index highlights,
            // or timestamp_start/timestamp_end pair for two-point highlights (BOS/CHoCH lines).
            try {
                const tsStart = step.timestamp_start;
                const tsEnd = step.timestamp_end;
                if (tsStart && tsEnd && highlight.indices && highlight.indices.length >= 2) {
                    // push both as ms
                    swingTimestamps.push(tsStart * 1000);
                    swingTimestamps.push(tsEnd * 1000);
                } else if ((tsEnd || tsStart) && highlight.indices && highlight.indices.length >= 1) {
                    const ts = tsEnd || tsStart;
                    swingTimestamps.push(ts * 1000);
                }
            } catch (e) {
                // ignore
            }
        });
        
        if (swingIndices.length === 0) {
            console.log('  ⚠️ No swing indices extracted from highlights');
            return;
        }
        
        console.log(`  🎯 Emitting event to highlight ${swingIndices.length} swing points:`, swingIndices);
        
        // Emit event for external listeners (like macro-swing-render)
        const eventDetail = {
            indices: swingIndices,
            timestamps: swingTimestamps,
            step: step,
            stepIndex: this.currentStepIndex
        };

        const event = new CustomEvent('narrator-highlight-swings', { detail: eventDetail });
        window.dispatchEvent(event);
        console.log('  ✅ Event dispatched');
    }

    /**
     * Update chart highlights for current step
     */
    updateHighlights(step) {
        // Clear existing highlights
        this.clearHighlights();

        if (!step.highlights || step.highlights.length === 0) return;
        if (!this.overlay || !this.xScale || !this.yScale) return;

        const chartData = this.chart?.chartData;
        if (!chartData) return;

        for (const highlight of step.highlights) {
            this.drawHighlight(highlight, chartData);
        }
    }

    /**
     * Draw a single highlight
     */
    drawHighlight(highlight, chartData) {
        const { type, indices, price_levels, color, pulse } = highlight;
        
        // Get x positions from indices
        const xPositions = indices.map(idx => {
            if (chartData.x && idx < chartData.x.length) {
                return this.xScale(chartData.x[idx]);
            }
            return null;
        }).filter(x => x !== null);

        // Get y positions from price levels
        const yPositions = price_levels.map(price => this.yScale(price));

        const group = this.highlightGroup.append('g')
            .attr('class', `narrator-highlight ${pulse ? 'narrator-highlight-pulse' : ''}`)
            .style('color', color);

        switch (type) {
            case 'swing_high':
            case 'swing_low':
                // Draw circle around swing point
                if (xPositions.length > 0 && yPositions.length > 0) {
                    group.append('circle')
                        .attr('class', 'narrator-highlight-circle')
                        .attr('cx', xPositions[0])
                        .attr('cy', yPositions[0])
                        .attr('r', 20)
                        .attr('stroke', color)
                        .attr('fill', 'none');
                }
                break;

            case 'bos_line':
            case 'choch_line':
                // Draw line connecting broken swing to new swing
                if (xPositions.length >= 2 && yPositions.length >= 2) {
                    group.append('line')
                        .attr('class', 'narrator-highlight-line')
                        .attr('x1', xPositions[0])
                        .attr('y1', yPositions[0])
                        .attr('x2', xPositions[1])
                        .attr('y2', yPositions[1])
                        .attr('stroke', color);
                } else if (xPositions.length >= 1 && yPositions.length >= 1) {
                    // Single point - draw horizontal line
                    const rangeWidth = this.xScale.range();
                    group.append('line')
                        .attr('class', 'narrator-highlight-line')
                        .attr('x1', rangeWidth[0])
                        .attr('y1', yPositions[0])
                        .attr('x2', rangeWidth[1])
                        .attr('y2', yPositions[0])
                        .attr('stroke', color)
                        .attr('stroke-dasharray', '10,5');
                }
                break;

            case 'range_zone':
                // Draw rectangle for range zone
                if (xPositions.length >= 2 && yPositions.length >= 2) {
                    const x1 = Math.min(...xPositions);
                    const x2 = Math.max(...xPositions);
                    const y1 = Math.min(...yPositions);
                    const y2 = Math.max(...yPositions);
                    
                    group.append('rect')
                        .attr('x', x1)
                        .attr('y', y1)
                        .attr('width', x2 - x1)
                        .attr('height', y2 - y1)
                        .attr('fill', color)
                        .attr('fill-opacity', 0.15)
                        .attr('stroke', color)
                        .attr('stroke-width', 2)
                        .attr('stroke-dasharray', '5,3');
                }
                break;

            case 'volume_bar':
            case 'momentum_zone':
                // Draw vertical band at index
                if (xPositions.length > 0) {
                    const barWidth = 20;
                    const yRange = this.yScale.range();
                    
                    group.append('rect')
                        .attr('x', xPositions[0] - barWidth / 2)
                        .attr('y', Math.min(...yRange))
                        .attr('width', barWidth)
                        .attr('height', Math.abs(yRange[1] - yRange[0]))
                        .attr('fill', color)
                        .attr('fill-opacity', 0.2)
                        .attr('stroke', color)
                        .attr('stroke-width', 1);
                }
                break;

            case 'price_range':
                // Draw horizontal band across chart
                if (xPositions.length >= 2) {
                    const xRange = this.xScale.range();
                    const x1 = Math.min(...xPositions);
                    const x2 = Math.max(...xPositions);
                    const yRange = this.yScale.range();
                    
                    group.append('rect')
                        .attr('x', x1)
                        .attr('y', Math.min(...yRange))
                        .attr('width', x2 - x1)
                        .attr('height', Math.abs(yRange[1] - yRange[0]))
                        .attr('fill', color)
                        .attr('fill-opacity', 0.1);
                }
                break;
        }
    }

    /**
     * Clear all highlights
     */
    clearHighlights() {
        if (this.highlightGroup) {
            this.highlightGroup.selectAll('*').remove();
        }
    }

    /**
     * Navigate to next step
     */
    next() {
        if (this.currentStepIndex < this.steps.length - 1) {
            this.currentStepIndex++;
            this.renderCurrentStep();
        } else if (this.isPlaying) {
            this.stopAutoplay();
        }
    }

    /**
     * Navigate to previous step
     */
    prev() {
        if (this.currentStepIndex > 0) {
            this.currentStepIndex--;
            this.renderCurrentStep();
        }
    }

    /**
     * Go to specific step
     */
    goToStep(index) {
        if (index >= 0 && index < this.steps.length) {
            this.currentStepIndex = index;
            this.renderCurrentStep();
        }
    }

    /**
     * Toggle autoplay
     */
    toggleAutoplay() {
        if (this.isPlaying) {
            this.stopAutoplay();
        } else {
            this.startAutoplay();
        }
    }

    /**
     * Start autoplay
     */
    startAutoplay() {
        if (this.isPlaying) return;
        
        this.isPlaying = true;
        this.autoplayTimer = setInterval(() => {
            if (this.currentStepIndex < this.steps.length - 1) {
                this.next();
            } else {
                this.stopAutoplay();
            }
        }, this.config.autoplayInterval);
        
        // Update button state
        this.renderCurrentStep();
    }

    /**
     * Stop autoplay
     */
    stopAutoplay() {
        this.isPlaying = false;
        if (this.autoplayTimer) {
            clearInterval(this.autoplayTimer);
            this.autoplayTimer = null;
        }
        // Update button state
        this.renderCurrentStep();
    }

    /**
     * Show narrator
     */
    show() {
        this.isVisible = true;
        this.container?.classList.remove('narrator-hidden');
        this.toggleBtn?.classList.add('active');
        
        // Re-render current step to show highlights
        if (this.steps.length > 0) {
            this.renderCurrentStep();
        }
    }

    /**
     * Hide narrator
     */
    hide() {
        this.isVisible = false;
        this.container?.classList.add('narrator-hidden');
        this.toggleBtn?.classList.remove('active');
        this.stopAutoplay();
        this.clearHighlights();
        
        // Clear narrator swing highlights
        const event = new CustomEvent('narrator-clear-highlights');
        window.dispatchEvent(event);
    }

    /**
     * Toggle visibility
     */
    toggle() {
        if (this.isVisible) {
            this.hide();
        } else {
            this.show();
        }
    }

    /**
     * Handle keyboard navigation
     */
    handleKeydown(e) {
        if (!this.isVisible) return;
        
        // Don't capture if user is typing in input
        if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;

        switch (e.key) {
            case 'ArrowLeft':
                e.preventDefault();
                this.prev();
                break;
            case 'ArrowRight':
                e.preventDefault();
                this.next();
                break;
            case 'Escape':
                e.preventDefault();
                this.hide();
                break;
            case ' ':
                e.preventDefault();
                this.toggleAutoplay();
                break;
        }
    }

    /**
     * Update scales (call when chart resizes)
     */
    updateScales(xScale, yScale) {
        this.xScale = xScale;
        this.yScale = yScale;
        
        // Re-render highlights with new scales
        if (this.isVisible && this.steps.length > 0) {
            this.updateHighlights(this.steps[this.currentStepIndex]);
        }
    }

    /**
     * Cleanup
     */
    destroy() {
        document.removeEventListener('keydown', this.handleKeydown);
        this.stopAutoplay();
        this.clearHighlights();
        this.container?.remove();
        this.toggleBtn?.remove();
    }
}

// Export singleton for easy access
let narratorInstance = null;

export function getNarratorInstance(chart, config) {
    if (!narratorInstance) {
        narratorInstance = new ChartNarratorRender(chart, config);
    }
    return narratorInstance;
}

export default ChartNarratorRender;
