/**
 * Base Render Class
 *
 * Provides common utilities and interface for all render classes.
 * All specific renders (macro-swing, micro-swing, etc.) should extend this.
 */

export class BaseRender {
    constructor(chart, config = {}) {
        this.chart = chart;
        this.config = {
            enabled: true,
            visible: true,
            zIndex: 0,
            ...config
        };
        this.elements = []; // Track created elements for cleanup
        this.isRendered = false;
    }

    /**
     * Main render method - must be implemented by subclasses
     * @param {Object} data - The data to render
     * @returns {Promise<void>}
     */
    async render(data) {
        throw new Error('render() must be implemented by subclass');
    }

    /**
     * Clear all rendered elements
     */
    clear() {
        this.elements.forEach(element => {
            if (element && element.remove) {
                element.remove();
            }
        });
        this.elements = [];
        this.isRendered = false;
    }

    /**
     * Update configuration
     * @param {Object} newConfig - New configuration options
     */
    updateConfig(newConfig) {
        this.config = { ...this.config, ...newConfig };
    }

    /**
     * Show/hide the render
     * @param {boolean} visible - Whether to show the render
     */
    setVisibility(visible) {
        this.config.visible = visible;
        this.elements.forEach(element => {
            if (element && element.applyOptions) {
                element.applyOptions({ visible });
            }
        });
    }

    /**
     * Enable/disable the render
     * @param {boolean} enabled - Whether the render is enabled
     */
    setEnabled(enabled) {
        this.config.enabled = enabled;
        if (!enabled) {
            this.clear();
        }
    }

    /**
     * Get canvas context with proper scaling
     * @param {HTMLCanvasElement} canvas
     * @returns {CanvasRenderingContext2D}
     */
    getScaledContext(canvas) {
        const ctx = canvas.getContext('2d');
        const dpr = window.devicePixelRatio || 1;

        // Set canvas size with device pixel ratio
        const rect = canvas.getBoundingClientRect();
        canvas.width = rect.width * dpr;
        canvas.height = rect.height * dpr;

        // Scale context to match
        ctx.scale(dpr, dpr);

        return ctx;
    }

    /**
     * Convert timestamp to chart coordinate
     * @param {number} timestamp
     * @returns {number|null}
     */
    timestampToCoordinate(timestamp) {
        if (!this.chart || !this.chart.timeScale) return null;
        return this.chart.timeScale().timeToCoordinate(timestamp);
    }

    /**
     * Convert price to chart coordinate
     * @param {number} price
     * @returns {number|null}
     */
    priceToCoordinate(price) {
        if (!this.chart || !this.chart.series) return null;
        const series = this.chart.series;
        if (series.length === 0) return null;
        return series[0].priceToCoordinate(price);
    }
}

/**
 * Utility: Calculate distance between two points
 */
export function distance(x1, y1, x2, y2) {
    return Math.sqrt(Math.pow(x2 - x1, 2) + Math.pow(y2 - y1, 2));
}

/**
 * Utility: Linear interpolation
 */
export function lerp(start, end, t) {
    return start + (end - start) * t;
}

/**
 * Utility: Easing functions for animations
 */
export const Easing = {
    linear: t => t,
    easeInQuad: t => t * t,
    easeOutQuad: t => t * (2 - t),
    easeInOutQuad: t => t < 0.5 ? 2 * t * t : -1 + (4 - 2 * t) * t,
    easeInCubic: t => t * t * t,
    easeOutCubic: t => (--t) * t * t + 1,
    easeInOutCubic: t => t < 0.5 ? 4 * t * t * t : (t - 1) * (2 * t - 2) * (2 * t - 2) + 1
};
