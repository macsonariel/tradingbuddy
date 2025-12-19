/**
 * User Render Orchestrator
 *
 * Controls the rendering of multiple chart elements:
 * - Determines render order
 * - Manages timing and delays
 * - Coordinates animations
 * - Handles visibility and z-index
 */

export class UserRenderOrchestrator {
    constructor(chart, config = {}) {
        this.chart = chart;
        this.config = {
            enableAnimations: true,
            globalAnimationDelay: 0, // Initial delay before any rendering
            ...config
        };

        this.renderers = new Map(); // Store all registered renderers
        this.renderQueue = []; // Queue of renders to execute
        this.isRendering = false;
    }

    /**
     * Register a renderer with a unique ID
     * @param {string} id - Unique identifier
     * @param {BaseRender} renderer - Renderer instance
     * @param {Object} options - Rendering options
     */
    register(id, renderer, options = {}) {
        this.renderers.set(id, {
            renderer,
            options: {
                enabled: true,
                zIndex: 0,
                delay: 0, // Delay before this specific renderer starts
                priority: 0, // Higher priority renders first
                animationDuration: 800,
                ...options
            }
        });
    }

    /**
     * Unregister a renderer
     */
    unregister(id) {
        const entry = this.renderers.get(id);
        if (entry && entry.renderer) {
            entry.renderer.clear();
        }
        this.renderers.delete(id);
    }

    /**
     * Enable/disable a specific renderer
     */
    setRendererEnabled(id, enabled) {
        const entry = this.renderers.get(id);
        if (entry) {
            entry.options.enabled = enabled;
            if (!enabled) {
                entry.renderer.clear();
            }
        }
    }

    /**
     * Update renderer options
     */
    updateRendererOptions(id, newOptions) {
        const entry = this.renderers.get(id);
        if (entry) {
            entry.options = { ...entry.options, ...newOptions };
        }
    }

    /**
     * Render all registered renderers in order
     * @param {Object} dataByRenderer - Data for each renderer { rendererId: data }
     * @param {Object} sharedContext - Shared context (overlay, scales, etc.)
     */
    async renderAll(dataByRenderer, sharedContext = {}) {
        if (this.isRendering) {
            console.warn('Orchestrator is already rendering. Skipping...');
            return;
        }

        this.isRendering = true;

        try {
            // Global delay before starting
            if (this.config.globalAnimationDelay > 0) {
                await this.delay(this.config.globalAnimationDelay);
            }

            // Build render queue sorted by priority (higher first) and delay
            this.renderQueue = Array.from(this.renderers.entries())
                .filter(([id, entry]) => entry.options.enabled)
                .sort((a, b) => {
                    // Sort by priority (descending), then by delay (ascending)
                    if (b[1].options.priority !== a[1].options.priority) {
                        return b[1].options.priority - a[1].options.priority;
                    }
                    return a[1].options.delay - b[1].options.delay;
                });

            // Execute renders in sequence
            for (const [id, entry] of this.renderQueue) {
                const { renderer, options } = entry;
                const data = dataByRenderer[id];

                if (!data) {
                    console.warn(`No data provided for renderer: ${id}`);
                    continue;
                }

                // Wait for this renderer's specific delay
                if (options.delay > 0) {
                    await this.delay(options.delay);
                }

                // Render with shared context - unpack parameters
                try {
                    await renderer.render(
                        data,
                        sharedContext.chartData,
                        sharedContext.overlay,
                        sharedContext.xScale,
                        sharedContext.yScale
                    );
                } catch (error) {
                    console.error(`Error rendering ${id}:`, error);
                }
            }

        } finally {
            this.isRendering = false;
        }
    }

    /**
     * Render specific renderers by ID
     */
    async renderSpecific(rendererIds, dataByRenderer, sharedContext = {}) {
        if (this.isRendering) {
            console.warn('Orchestrator is already rendering. Skipping...');
            return;
        }

        this.isRendering = true;

        try {
            for (const id of rendererIds) {
                const entry = this.renderers.get(id);
                if (!entry || !entry.options.enabled) {
                    console.warn(`Renderer not found or disabled: ${id}`);
                    continue;
                }

                const data = dataByRenderer[id];
                if (!data) {
                    console.warn(`No data provided for renderer: ${id}`);
                    continue;
                }

                // Wait for renderer's delay
                if (entry.options.delay > 0) {
                    await this.delay(entry.options.delay);
                }

                // Render - unpack shared context
                try {
                    await entry.renderer.render(
                        data,
                        sharedContext.chartData,
                        sharedContext.overlay,
                        sharedContext.xScale,
                        sharedContext.yScale
                    );
                } catch (error) {
                    console.error(`Error rendering ${id}:`, error);
                }
            }
        } finally {
            this.isRendering = false;
        }
    }

    /**
     * Clear all renderers
     */
    clearAll() {
        for (const [id, entry] of this.renderers.entries()) {
            entry.renderer.clear();
        }
    }

    /**
     * Clear specific renderers
     */
    clearSpecific(rendererIds) {
        for (const id of rendererIds) {
            const entry = this.renderers.get(id);
            if (entry) {
                entry.renderer.clear();
            }
        }
    }

    /**
     * Get render status
     */
    getStatus() {
        return {
            isRendering: this.isRendering,
            totalRenderers: this.renderers.size,
            enabledRenderers: Array.from(this.renderers.entries())
                .filter(([id, entry]) => entry.options.enabled)
                .map(([id]) => id),
            queueLength: this.renderQueue.length
        };
    }

    /**
     * Delay helper
     */
    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }
}

/**
 * Example Usage:
 *
 * // Initialize orchestrator
 * const orchestrator = new UserRenderOrchestrator(chart, {
 *     enableAnimations: true,
 *     globalAnimationDelay: 200
 * });
 *
 * // Register renderers
 * const macroSwingRenderer = new UserMacroSwingRender(chart);
 * const microSwingRenderer = new UserMicroSwingRender(chart);
 *
 * orchestrator.register('macro-swings', macroSwingRenderer, {
 *     priority: 10,  // Render first
 *     delay: 0,      // No additional delay
 *     zIndex: 1
 * });
 *
 * orchestrator.register('micro-swings', microSwingRenderer, {
 *     priority: 5,   // Render after macro
 *     delay: 400,    // Wait 400ms after macro starts
 *     zIndex: 2
 * });
 *
 * // Render all
 * await orchestrator.renderAll({
 *     'macro-swings': macroSwingsData,
 *     'micro-swings': microSwingsData
 * }, {
 *     overlay: d3Overlay,
 *     xScale: xScale,
 *     yScale: yScale,
 *     chartData: ohlcvData
 * });
 */
