/**
 * Structure Animation Orchestrator
 * Single play button that renders structure elements in sequence:
 * Phases → Swings → Events → Key Levels
 */

const StructureOrchestrator = {
    // Animation timing - longer delays for visual effect
    animationSpeed: 1200, // ms between stages (increased from 600)
    isPlaying: false,
    isRendered: false,

    // Render context - set by chart when data is loaded
    _context: null,
    
    /**
     * Store render context for orchestrated rendering
     */
    setContext(pipelineData, chartData, structureLayer, xScale, yScale, options) {
        const isNewData = !this._context || this._context.pipelineData !== pipelineData;
        this._context = { pipelineData, chartData, structureLayer, xScale, yScale, options };
        
        // Only reset isRendered when we get new data (not just scale updates)
        if (isNewData) {
            this.isRendered = false;
            console.log('[Orchestrator] Context set with new data, ready for playback');
        }
    },
    
    /**
     * Update scales only (called during pan/zoom)
     */
    updateScales(xScale, yScale) {
        if (!this._context) return;
        this._context.xScale = xScale;
        this._context.yScale = yScale;
        
        // Re-render if already rendered to update positions
        if (this.isRendered) {
            this._updateAllPositions();
        }
    },
    
    /**
     * Check if context is available
     */
    hasContext() {
        return this._context !== null && this._context.pipelineData !== null;
    },
    
    /**
     * Clear all rendered structure elements
     */
    clearAll() {
        if (typeof d3 === 'undefined') return;
        
        // Clear structure group contents from persistent layer
        d3.selectAll('.persistent-structure-layer .client-structure-group').remove();
        
        this.isRendered = false;
    },
    
    /**
     * Get or create the structure group
     * Always gets fresh reference from DOM to avoid stale references
     */
    _getStructureGroup() {
        console.log('[Orchestrator] _getStructureGroup() called');
        
        // Try multiple selectors to find the persistent layer
        let persistentLayer = d3.select('.persistent-structure-layer');
        console.log('[Orchestrator] First attempt - persistentLayer.empty():', persistentLayer.empty());
        
        // If not found, try within the main chart group
        if (persistentLayer.empty()) {
            const chartG = d3.select('#chart-container svg g');
            console.log('[Orchestrator] chartG found:', !chartG.empty());
            
            if (!chartG.empty()) {
                persistentLayer = chartG.select('.persistent-structure-layer');
                console.log('[Orchestrator] Second attempt - persistentLayer.empty():', persistentLayer.empty());
                
                // Still not found? Create it
                if (persistentLayer.empty()) {
                    persistentLayer = chartG.insert('g', ':first-child')
                        .attr('class', 'persistent-structure-layer')
                        .attr('clip-path', 'url(#chart-clip)');
                    console.log('[Orchestrator] Created persistent-structure-layer');
                }
            }
        }
        
        if (persistentLayer.empty()) {
            console.warn('[Orchestrator] No persistent-structure-layer found in DOM');
            return null;
        }
        
        let structureGroup = persistentLayer.select('.client-structure-group');
        if (structureGroup.empty()) {
            structureGroup = persistentLayer.append('g').attr('class', 'client-structure-group');
            console.log('[Orchestrator] Created client-structure-group');
        }
        console.log('[Orchestrator] Returning structureGroup:', !structureGroup.empty());
        return structureGroup;
    },
    
    
    /**
     * Render phases with animation
     */
    _renderPhases() {
        console.log('[Orchestrator] _renderPhases() called');
        if (!this._context) {
            console.log('[Orchestrator] No context in _renderPhases');
            return;
        }
        const { pipelineData, chartData, xScale, yScale, options } = this._context;
        const phases = pipelineData.phases_by_timeframe?.[options.selectedTimeframe] || [];
        
        console.log('[Orchestrator] Phases to render:', phases.length);
        if (phases.length === 0) {
            console.log('[Orchestrator] No phases to render');
            return;
        }
        
        const structureGroup = this._getStructureGroup();
        console.log('[Orchestrator] Structure group:', structureGroup);
        if (!structureGroup) {
            console.log('[Orchestrator] Failed to get structure group');
            return;
        }
        
        if (typeof renderPhasesClient === 'function') {
            console.log('[Orchestrator] Calling renderPhasesClient');
            renderPhasesClient(structureGroup, phases, options.selectedTimeframe, xScale, yScale, chartData);
        } else {
            console.log('[Orchestrator] renderPhasesClient not available');
        }
        console.log('[Orchestrator] Rendered phases:', phases.length);
    },
    
    /**
     * Render swing points with animation
     */
    _renderSwings() {
        if (!this._context) return;
        const { pipelineData, chartData, xScale, yScale, options } = this._context;
        
        const structureGroup = this._getStructureGroup();
        if (!structureGroup) return;
        
        // Render current TF swings
        const swings = pipelineData.swings?.[options.selectedTimeframe] || [];
        if (swings.length > 0) {
            if (typeof renderSwingZigZagClient === 'function') {
                renderSwingZigZagClient(structureGroup, swings, xScale, yScale);
            }
            console.log('[Orchestrator] Rendered swings:', swings.length);
        }
        
        // Also render HTF swings with line-drawing animation
        const htfTimeframe = typeof getHTFForTimeframeClient === 'function' 
            ? getHTFForTimeframeClient(options.selectedTimeframe) 
            : null;
        const htfSwings = htfTimeframe ? (pipelineData.swings?.[htfTimeframe] || []) : [];
        
        if (htfSwings.length > 0) {
            structureGroup.selectAll('.client-htf-zigzag-group').remove();
            
            if (typeof renderHTFZigZagClient === 'function') {
                renderHTFZigZagClient(structureGroup, htfSwings, xScale, yScale, htfTimeframe, chartData);
                
                // Animate the HTF lines drawing from start to end
                this._animateHTFLines(structureGroup);
            }
            console.log('[Orchestrator] Rendered HTF swings:', htfSwings.length);
        }
    },
    
    /**
     * Animate HTF zig-zag lines drawing sequentially
     */
    _animateHTFLines(structureGroup) {
        const htfGroup = structureGroup.select('.client-htf-zigzag-group');
        if (htfGroup.empty()) return;
        
        // Animate each line drawing from start point to end point
        htfGroup.selectAll('.client-htf-line').each(function(d, i) {
            const line = d3.select(this);
            const x1 = parseFloat(line.attr('x1'));
            const y1 = parseFloat(line.attr('y1'));
            const x2 = parseFloat(line.attr('x2'));
            const y2 = parseFloat(line.attr('y2'));
            
            // Start with zero length (line ends at start point)
            line.attr('x2', x1).attr('y2', y1);
            
            // Animate to full length with staggered delay
            line.transition()
                .duration(400)
                .delay(i * 300) // 300ms between each line
                .ease(d3.easeQuadOut)
                .attr('x2', x2)
                .attr('y2', y2);
        });
        
        // Animate circles and labels appearing after lines
        htfGroup.selectAll('.client-htf-swing-group').each(function(d, i) {
            const group = d3.select(this);
            const circle = group.select('.client-htf-circle');
            const label = group.select('.client-htf-label');
            const swingType = group.attr('data-type');
            
            // Start invisible
            circle.attr('opacity', 0).attr('r', 2);
            label.attr('opacity', 0);
            
            // Animate circle with pulse effect
            circle.transition()
                .duration(400)
                .delay(i * 300 + 200) // Appear slightly after line reaches this point
                .ease(d3.easeBackOut)
                .attr('opacity', 1)
                .attr('r', 8)
                .attr('fill', swingType === 'high' ? '#22c55e' : '#ef4444')
                .attr('stroke', swingType === 'high' ? '#16a34a' : '#dc2626')
                .attr('stroke-width', 2)
                .transition()
                .duration(300)
                .attr('r', 4)
                .attr('fill', '#a855f7')
                .attr('stroke', '#8b5cf6')
                .attr('stroke-width', 1)
                .attr('opacity', 0.8);
            
            // Show label
            label.transition()
                .duration(400)
                .delay(i * 300 + 200)
                .attr('opacity', 1);
        });
    },
    
    /**
     * Render events (BOS/CHoCH) with animation
     */
    _renderEvents() {
        if (!this._context) return;
        const { pipelineData, xScale, yScale, options } = this._context;
        const events = pipelineData.events?.filter(e => e.timeframe === options.selectedTimeframe) || [];
        
        if (events.length === 0) {
            console.log('[Orchestrator] No events to render');
            return;
        }
        
        const structureGroup = this._getStructureGroup();
        if (!structureGroup) return;
        
        if (typeof renderStructureEventLabelsClient === 'function') {
            renderStructureEventLabelsClient(structureGroup, events, xScale, yScale);
        }
        console.log('[Orchestrator] Rendered events:', events.length);
    },
    
    /**
     * Render key levels (support/resistance) with animation
     */
    _renderKeyLevels() {
        if (!this._context) return;
        const { pipelineData, xScale, yScale, options } = this._context;
        const keyLevels = pipelineData.key_levels_by_timeframe?.[options.selectedTimeframe] || [];
        
        if (keyLevels.length === 0) {
            console.log('[Orchestrator] No key levels to render');
            return;
        }
        
        const structureGroup = this._getStructureGroup();
        if (!structureGroup) return;
        
        if (typeof renderKeyLevelsClient === 'function') {
            renderKeyLevelsClient(structureGroup, keyLevels, xScale, yScale);
        }
        console.log('[Orchestrator] Rendered key levels:', keyLevels.length);
    },
    
    /**
     * Update all rendered element positions (for pan/zoom)
     * Uses update functions to reposition without clearing (no flicker)
     */
    _updateAllPositions() {
        if (!this._context || !this.isRendered) return;
        
        const { pipelineData, chartData, xScale, yScale, options } = this._context;
        const structureGroup = this._getStructureGroup();
        if (!structureGroup) return;
        
        const selectedTimeframe = options.selectedTimeframe;
        const phases = pipelineData.phases_by_timeframe?.[selectedTimeframe] || [];
        const swings = pipelineData.swings?.[selectedTimeframe] || [];
        const events = pipelineData.events?.filter(e => e.timeframe === selectedTimeframe) || [];
        const keyLevels = pipelineData.key_levels_by_timeframe?.[selectedTimeframe] || [];
        const htfTimeframe = typeof getHTFForTimeframeClient === 'function' 
            ? getHTFForTimeframeClient(selectedTimeframe) 
            : null;
        const htfSwings = htfTimeframe ? (pipelineData.swings?.[htfTimeframe] || []) : [];
        
        // Use update functions for smooth repositioning (no flicker)
        if (phases.length > 0 && typeof updatePhaseRectanglesClient === 'function') {
            updatePhaseRectanglesClient(structureGroup, phases, xScale, yScale, chartData);
        }
        
        if (swings.length > 0 && typeof updateSwingZigZagClient === 'function') {
            updateSwingZigZagClient(structureGroup, swings, xScale, yScale);
        }
        
        if (htfSwings.length > 0 && typeof updateHTFZigZagClient === 'function') {
            updateHTFZigZagClient(structureGroup, htfSwings, xScale, yScale, htfTimeframe, chartData);
        }
        
        if (events.length > 0 && typeof updateStructureEventLabelsClient === 'function') {
            updateStructureEventLabelsClient(structureGroup, events, xScale, yScale);
        }
        
        if (keyLevels.length > 0 && typeof updateKeyLevelsClient === 'function') {
            updateKeyLevelsClient(structureGroup, keyLevels, xScale, yScale);
        }
    },
    
    /**
     * Play the full animation sequence
     * Phases → Swings → Events → Key Levels
     */
    async play() {
        console.log('[Orchestrator] play() called');
        console.log('[Orchestrator] hasContext:', this.hasContext());
        console.log('[Orchestrator] _context:', this._context);
        
        if (!this.hasContext()) {
            console.log('[Orchestrator] Waiting for chart data to load...');
            this._showLoadingAndRetry();
            return;
        }
        
        if (this.isPlaying) {
            console.log('[Orchestrator] Already playing');
            return;
        }
        
        this.isPlaying = true;
        this._updateButtonState(true);
        
        console.log('[Orchestrator] About to clear all renders');
        // Clear existing renders
        this.clearAll();
        
        console.log('[Orchestrator] Starting animation sequence...');
        
        // Step 1: Phases (wait a bit for clear to complete)
        await this._delay(300);
        console.log('[Orchestrator] Calling _renderPhases()');
        this._renderPhases();
        console.log('[Orchestrator] Step 1: Phases rendered');
        
        // Step 2: Swings (HTF zig-zag with line animation)
        await this._delay(this.animationSpeed);
        this._renderSwings();
        console.log('[Orchestrator] Step 2: Swings rendered');
        
        // Step 3: Events (BOS/CHoCH labels)
        await this._delay(this.animationSpeed + 800); // Extra time for HTF line animation
        this._renderEvents();
        console.log('[Orchestrator] Step 3: Events rendered');
        
        // Step 4: Key Levels (support/resistance)
        await this._delay(this.animationSpeed);
        this._renderKeyLevels();
        console.log('[Orchestrator] Step 4: Key Levels rendered');
        
        // Done
        this.isPlaying = false;
        this.isRendered = true;
        this._updateButtonState(false);
        console.log('[Orchestrator] Animation sequence complete');
    },
    
    /**
     * Helper: delay function
     */
    _delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    },
    
    /**
     * Update button visual state
     */
    _updateButtonState(isActive) {
        const playBtn = document.getElementById('orchestratorPlayBtn');
        if (playBtn) {
            if (isActive) {
                playBtn.classList.add('active');
                playBtn.style.background = 'rgba(34, 197, 94, 0.3)';
            } else {
                playBtn.classList.remove('active');
                playBtn.style.background = '';
            }
        }
    },
    
    /**
     * Show loading and retry when context becomes available
     */
    _showLoadingAndRetry() {
        const playBtn = document.getElementById('orchestratorPlayBtn');
        if (playBtn) {
            playBtn.classList.add('loading');
            playBtn.style.opacity = '0.5';
        }
        
        let attempts = 0;
        const maxAttempts = 20;
        const pollInterval = setInterval(() => {
            attempts++;
            if (this.hasContext()) {
                clearInterval(pollInterval);
                if (playBtn) {
                    playBtn.classList.remove('loading');
                    playBtn.style.opacity = '';
                }
                console.log('[Orchestrator] Context available, starting playback');
                this.play();
            } else if (attempts >= maxAttempts) {
                clearInterval(pollInterval);
                if (playBtn) {
                    playBtn.classList.remove('loading');
                    playBtn.style.opacity = '';
                }
                console.warn('[Orchestrator] Timeout waiting for context');
            }
        }, 500);
    },
    
    /**
     * Initialize - attach button event listeners
     */
    init() {
        console.log('[Orchestrator] init() called');
        const playBtn = document.getElementById('orchestratorPlayBtn');
        console.log('[Orchestrator] Play button element:', playBtn);
        
        if (playBtn) {
            // Remove any existing listeners first
            const newBtn = playBtn.cloneNode(true);
            playBtn.parentNode.replaceChild(newBtn, playBtn);
            
            newBtn.addEventListener('click', (e) => {
                console.log('[Orchestrator] ⭐ Play button clicked!', e);
                e.preventDefault();
                e.stopPropagation();
                this.play();
            });
            console.log('[Orchestrator] ✅ Play button handler attached to:', newBtn.id);
        } else {
            console.warn('[Orchestrator] ❌ Play button not found in DOM');
        }
        
        console.log('[Orchestrator] Initialized');
    }
};

// Export for use in other modules
if (typeof window !== 'undefined') {
    window.StructureOrchestrator = StructureOrchestrator;
}
