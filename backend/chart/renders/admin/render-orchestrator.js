/**
 * Admin Render Orchestrator
 *
 * Simpler orchestrator for admin side - focuses on immediate rendering
 * without animations, prioritizing speed and technical accuracy.
 */

export class AdminRenderOrchestrator {
    constructor(chart, config = {}) {
        this.chart = chart;
        this.config = {
            enableAnimations: false, // Admin = no animations by default
            ...config
        };

        this.renderers = new Map();
    }

    /**
     * Register a renderer
     */
    register(id, renderer, options = {}) {
        this.renderers.set(id, {
            renderer,
            options: {
                enabled: true,
                zIndex: 0,
                priority: 0,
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
     * Enable/disable a renderer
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
     * Render all - immediate, no delays
     */
    renderAll(dataByRenderer, sharedContext = {}) {
        const sorted = Array.from(this.renderers.entries())
            .filter(([id, entry]) => entry.options.enabled)
            .sort((a, b) => b[1].options.priority - a[1].options.priority);

        for (const [id, entry] of sorted) {
            const data = dataByRenderer[id];
            if (!data) continue;

            try {
                entry.renderer.render(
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
    }

    /**
     * Render specific renderers
     */
    renderSpecific(rendererIds, dataByRenderer, sharedContext = {}) {
        for (const id of rendererIds) {
            const entry = this.renderers.get(id);
            if (!entry || !entry.options.enabled) continue;

            const data = dataByRenderer[id];
            if (!data) continue;

            try {
                entry.renderer.render(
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
    }

    /**
     * Clear all
     */
    clearAll() {
        for (const [id, entry] of this.renderers.entries()) {
            entry.renderer.clear();
        }
    }

    /**
     * Clear specific
     */
    clearSpecific(rendererIds) {
        for (const id of rendererIds) {
            const entry = this.renderers.get(id);
            if (entry) {
                entry.renderer.clear();
            }
        }
    }
}
