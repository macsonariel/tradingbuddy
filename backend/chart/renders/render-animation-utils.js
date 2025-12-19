/**
 * Render Animation Utilities
 * Provides helper functions for animating D3.js chart elements progressively
 */

/**
 * Animate elements progressively with stagger effect
 * @param {d3.Selection} selection - D3 selection of elements to animate
 * @param {Object} config - Animation configuration
 * @param {number} config.duration - Animation duration in ms
 * @param {number} config.staggerDelay - Delay between each element in ms
 * @param {Function} config.enterFn - Function to set initial state (before animation)
 * @param {Function} config.updateFn - Function to set final state (after animation)
 * @returns {Promise} Promise that resolves when animation completes
 */
function animateElementsProgressive(selection, config = {}) {
    const {
        duration = 800,
        staggerDelay = 50,
        enterFn = null,
        updateFn = null
    } = config;

    return new Promise((resolve) => {
        if (selection.empty()) {
            resolve();
            return;
        }

        // Set initial state
        if (enterFn) {
            selection.each(function() {
                enterFn.call(this, d3.select(this));
            });
        }

        // Animate with stagger
        selection
            .transition()
            .duration(duration)
            .delay((d, i) => i * staggerDelay)
            .on('end', function(d, i) {
                // Check if this is the last element
                if (i === selection.size() - 1) {
                    // Set final state
                    if (updateFn) {
                        selection.each(function() {
                            updateFn.call(this, d3.select(this));
                        });
                    }
                    resolve();
                }
            });

        // If no elements, resolve immediately
        if (selection.size() === 0) {
            resolve();
        }
    });
}

/**
 * Animate elements in sections (batches)
 * @param {Array} sections - Array of D3 selections, each representing a section
 * @param {Object} config - Animation configuration
 * @param {number} config.duration - Animation duration in ms
 * @param {number} config.staggerDelay - Delay between elements within a section
 * @param {number} config.sectionDelay - Delay between sections
 * @param {Function} config.enterFn - Function to set initial state
 * @param {Function} config.updateFn - Function to set final state
 * @returns {Promise} Promise that resolves when all sections are animated
 */
async function animateSectionsProgressive(sections, config = {}) {
    const {
        duration = 800,
        staggerDelay = 50,
        sectionDelay = 200,
        enterFn = null,
        updateFn = null
    } = config;

    for (let i = 0; i < sections.length; i++) {
        const section = sections[i];
        
        if (!section || section.empty()) {
            continue;
        }

        // Wait for previous section to complete (except first section)
        if (i > 0) {
            await new Promise(resolve => setTimeout(resolve, sectionDelay));
        }

        // Animate this section
        await animateElementsProgressive(section, {
            duration,
            staggerDelay,
            enterFn,
            updateFn
        });
    }
}

/**
 * Animate line drawing (draws from start to end)
 * @param {d3.Selection} lineSelection - D3 selection of line elements
 * @param {Object} config - Animation configuration
 * @param {number} config.duration - Animation duration in ms
 * @param {number} config.staggerDelay - Delay between each line
 * @returns {Promise} Promise that resolves when animation completes
 */
function animateLinesDrawing(lineSelection, config = {}) {
    const {
        duration = 600,
        staggerDelay = 50
    } = config;

    return new Promise((resolve) => {
        if (lineSelection.empty()) {
            resolve();
            return;
        }

        // Store original path lengths
        const lines = lineSelection.nodes();
        let completed = 0;

        lineSelection.each(function(d, i) {
            const line = d3.select(this);
            const x1 = parseFloat(line.attr('x1') || 0);
            const x2 = parseFloat(line.attr('x2') || 0);
            const y1 = parseFloat(line.attr('y1') || 0);
            const y2 = parseFloat(line.attr('y2') || 0);

            // Set initial state (line at start point)
            line.attr('x2', x1).attr('y2', y1);

            // Animate to end point
            line.transition()
                .duration(duration)
                .delay(i * staggerDelay)
                .attr('x2', x2)
                .attr('y2', y2)
                .on('end', function() {
                    completed++;
                    if (completed === lines.length) {
                        resolve();
                    }
                });
        });

        if (lines.length === 0) {
            resolve();
        }
    });
}

/**
 * Animate opacity fade-in
 * @param {d3.Selection} selection - D3 selection of elements
 * @param {Object} config - Animation configuration
 * @param {number} config.duration - Animation duration in ms
 * @param {number} config.staggerDelay - Delay between elements
 * @returns {Promise} Promise that resolves when animation completes
 */
function animateFadeIn(selection, config = {}) {
    const {
        duration = 400,
        staggerDelay = 30
    } = config;

    return new Promise((resolve) => {
        if (selection.empty()) {
            resolve();
            return;
        }

        // Set initial opacity
        selection.attr('opacity', 0);

        // Animate fade in
        selection
            .transition()
            .duration(duration)
            .delay((d, i) => i * staggerDelay)
            .attr('opacity', 1)
            .on('end', function(d, i) {
                if (i === selection.size() - 1) {
                    resolve();
                }
            });

        if (selection.size() === 0) {
            resolve();
        }
    });
}

// Export functions globally for browser use
if (typeof window !== 'undefined') {
    window.animateElementsProgressive = animateElementsProgressive;
    window.animateSectionsProgressive = animateSectionsProgressive;
    window.animateLinesDrawing = animateLinesDrawing;
    window.animateFadeIn = animateFadeIn;
}

// Export for Node.js/CommonJS
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        animateElementsProgressive,
        animateSectionsProgressive,
        animateLinesDrawing,
        animateFadeIn
    };
}

