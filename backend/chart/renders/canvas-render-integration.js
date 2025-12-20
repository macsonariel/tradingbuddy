/**
 * Canvas Render Integration Helper
 * Provides seamless integration of Canvas-based renderers with existing D3 SVG code
 *
 * This module acts as a bridge between the D3-based chart and Canvas renderers
 * It handles:
 * - Canvas layer creation and management
 * - Scale updates during zoom/pan
 * - Render throttling and caching
 * - Memory cleanup
 */

/**
 * Global registry of canvas renderers
 */
window._canvasRenderers = window._canvasRenderers || {
    macro: null,
    micro: null
};

/**
 * Initialize canvas layers for optimized rendering
 * Call this once during chart initialization
 *
 * @param {SVGElement} svgElement - The main SVG chart element
 * @param {Object} container - D3 selection of chart container
 * @param {number} width - Chart width
 * @param {number} height - Chart height
 */
function initializeCanvasLayers(svgElement, container, width, height) {
    // Get the chart canvas container
    const chartCanvas = document.getElementById('chartCanvas');
    if (!chartCanvas) {
        console.error('Chart canvas container not found');
        return;
    }

    // Create canvas container if it doesn't exist
    let canvasContainer = chartCanvas.querySelector('.canvas-overlay-container');
    if (!canvasContainer) {
        canvasContainer = document.createElement('div');
        canvasContainer.className = 'canvas-overlay-container';
        canvasContainer.style.cssText = `
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            pointer-events: none;
            z-index: 5;
        `;
        chartCanvas.appendChild(canvasContainer);
    }

    console.log('✅ Canvas layers initialized');
}

/**
 * Render macro swings using Canvas (replaces D3 SVG render)
 *
 * @param {Array} swings - Swing data
 * @param {Object} chartData - Chart data with x, open, high, low, close
 * @param {Object} container - D3 selection or DOM element
 * @param {Function} xScale - D3 scale for x-axis
 * @param {Function} yScale - D3 scale for y-axis
 * @param {Object} options - Render options
 */
function renderMacroSwingsOptimized(swings, chartData, container, xScale, yScale, options = {}) {
    // Use Canvas renderer if available, otherwise fall back to SVG
    if (typeof renderMacroSwingsCanvas === 'function') {
        try {
            // Get canvas container
            const chartCanvas = document.getElementById('chartCanvas');
            const canvasContainer = chartCanvas ? chartCanvas.querySelector('.canvas-overlay-container') : null;

            if (canvasContainer) {
                // Wrap DOM element in D3 selection if needed
                const containerSelection = container.node ? container : d3.select(container);

                // Use Canvas renderer
                return renderMacroSwingsCanvas(swings, chartData, containerSelection, xScale, yScale, options);
            }
        } catch (error) {
            console.error('Canvas render failed, falling back to SVG:', error);
        }
    }

    // Fallback to SVG renderer
    if (typeof renderMacroSwingsD3 === 'function') {
        return renderMacroSwingsD3(swings, container, xScale, yScale, {
            ...options,
            chartData: chartData
        });
    }

    return { lines: [], labels: [], count: 0 };
}

/**
 * Render micro swings using Canvas (replaces D3 SVG render)
 *
 * @param {Array} swings - Swing data
 * @param {Object} chartData - Chart data with x, open, high, low, close
 * @param {Object} container - D3 selection or DOM element
 * @param {Function} xScale - D3 scale for x-axis
 * @param {Function} yScale - D3 scale for y-axis
 * @param {Object} options - Render options
 */
function renderMicroSwingsOptimized(swings, chartData, container, xScale, yScale, options = {}) {
    // Use Canvas renderer if available, otherwise fall back to SVG
    if (typeof renderMicroSwingsCanvas === 'function') {
        try {
            // Get canvas container
            const chartCanvas = document.getElementById('chartCanvas');
            const canvasContainer = chartCanvas ? chartCanvas.querySelector('.canvas-overlay-container') : null;

            if (canvasContainer) {
                // Wrap DOM element in D3 selection if needed
                const containerSelection = container.node ? container : d3.select(container);

                // Use Canvas renderer
                return renderMicroSwingsCanvas(swings, chartData, containerSelection, xScale, yScale, options);
            }
        } catch (error) {
            console.error('Canvas render failed, falling back to SVG:', error);
        }
    }

    // Fallback to SVG renderer
    if (typeof renderMicroSwingsD3 === 'function') {
        return renderMicroSwingsD3(swings, container, xScale, yScale, {
            ...options,
            chartData: chartData
        });
    }

    return { lines: [], labels: [], count: 0 };
}

/**
 * Update canvas renderers during zoom/pan
 * This is called frequently, so it uses throttled rendering
 *
 * @param {Function} xScale - Updated x-scale
 * @param {Function} yScale - Updated y-scale
 */
function updateCanvasScales(xScale, yScale) {
    // Update macro swing renderer
    if (window._macroSwingRenderer && typeof window._macroSwingRenderer.updateScales === 'function') {
        window._macroSwingRenderer.updateScales(xScale, yScale);

        // Trigger throttled re-render with cached data
        if (window._macroSwingRenderer.cache && window._macroSwingRenderer.cache.swings) {
            window._macroSwingRenderer.render(
                window._macroSwingRenderer.cache.swings,
                window._macroSwingRenderer.cache.chartData,
                false // Use throttling
            );
        }
    }

    // Update micro swing renderer
    if (window._microSwingRenderer && typeof window._microSwingRenderer.updateScales === 'function') {
        window._microSwingRenderer.updateScales(xScale, yScale);

        // Trigger throttled re-render with cached data
        if (window._microSwingRenderer.cache && window._microSwingRenderer.cache.swings) {
            window._microSwingRenderer.render(
                window._microSwingRenderer.cache.swings,
                window._microSwingRenderer.cache.chartData,
                false // Use throttling
            );
        }
    }
}

/**
 * Clear all canvas renderers
 */
function clearCanvasRenderers() {
    if (window._macroSwingRenderer) {
        window._macroSwingRenderer.clear();
    }

    if (window._microSwingRenderer) {
        window._microSwingRenderer.clear();
    }
}

/**
 * Destroy canvas renderers and free memory
 */
function destroyCanvasRenderers() {
    if (window._macroSwingRenderer) {
        window._macroSwingRenderer.destroy();
        window._macroSwingRenderer = null;
    }

    if (window._microSwingRenderer) {
        window._microSwingRenderer.destroy();
        window._microSwingRenderer = null;
    }
}

/**
 * Get performance stats from canvas renderers
 */
function getCanvasRenderStats() {
    const stats = {
        macro: null,
        micro: null
    };

    if (window._macroSwingRenderer && window._macroSwingRenderer.cache) {
        stats.macro = {
            renderTime: window._macroSwingRenderer.cache.renderTime,
            swingCount: window._macroSwingRenderer.cache.swings ? window._macroSwingRenderer.cache.swings.length : 0,
            viewport: window._macroSwingRenderer.cache.viewportBounds
        };
    }

    if (window._microSwingRenderer && window._microSwingRenderer.cache) {
        stats.micro = {
            renderTime: window._microSwingRenderer.cache.renderTime,
            swingCount: window._microSwingRenderer.cache.swings ? window._microSwingRenderer.cache.swings.length : 0,
            viewport: window._microSwingRenderer.cache.viewportBounds
        };
    }

    return stats;
}

// Export functions globally
if (typeof window !== 'undefined') {
    window.initializeCanvasLayers = initializeCanvasLayers;
    window.renderMacroSwingsOptimized = renderMacroSwingsOptimized;
    window.renderMicroSwingsOptimized = renderMicroSwingsOptimized;
    window.updateCanvasScales = updateCanvasScales;
    window.clearCanvasRenderers = clearCanvasRenderers;
    window.destroyCanvasRenderers = destroyCanvasRenderers;
    window.getCanvasRenderStats = getCanvasRenderStats;
}

// Export for modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        initializeCanvasLayers,
        renderMacroSwingsOptimized,
        renderMicroSwingsOptimized,
        updateCanvasScales,
        clearCanvasRenderers,
        destroyCanvasRenderers,
        getCanvasRenderStats
    };
}
