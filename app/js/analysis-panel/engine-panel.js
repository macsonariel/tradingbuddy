/**
 * Engine Panel
 * 
 * Displays engine-specific interpretation.
 * Shows different content based on selected engine (PA, SMC, ICT).
 */

const EnginePanel = {

    /**
     * Switch visible engine content
     */
    switchTo(engine) {
        // Hide all engine content
        document.querySelectorAll('.engine-content').forEach(el => {
            el.style.display = 'none';
        });

        // Show selected engine content
        const selectedContent = document.querySelector(`.engine-content[data-engine="${engine}"]`);
        if (selectedContent) {
            selectedContent.style.display = 'block';
        }

        // Update tab active state
        document.querySelectorAll('.engine-tab').forEach(tab => {
            tab.classList.remove('active');
        });

        const selectedTab = document.querySelector(`.engine-tab[data-engine="${engine}"]`);
        if (selectedTab) {
            selectedTab.classList.add('active');
        }
    },

    /**
     * Update engine content based on type
     */
    update(engine, data) {
        if (!data) return;

        switch (engine) {
            case 'pa':
                this._updatePriceAction(data);
                break;
            case 'smc':
                this._updateSMC(data);
                break;
            case 'ict':
                this._updateICT(data);
                break;
        }
    },

    /**
     * Price Action engine content
     */
    _updatePriceAction(data) {
        // Phase
        const phaseEl = document.getElementById('paPhase');
        if (phaseEl) {
            const phase = data.phase || 'N/A';
            phaseEl.textContent = phase;
            phaseEl.className = 'phase-badge ' + this._getPhaseClass(phase);
        }

        // Patterns
        const patternsEl = document.getElementById('paPatterns');
        if (patternsEl) {
            if (data.patterns && data.patterns.length > 0) {
                patternsEl.innerHTML = data.patterns.slice(0, 5).map(p => {
                    const icon = p.signal === 'bullish' ? '🟢' : p.signal === 'bearish' ? '🔴' : '⚪';
                    return `<div class="pattern-item">${icon} ${p.type} at ${p.price?.toLocaleString() || '--'}</div>`;
                }).join('');
            } else {
                patternsEl.innerHTML = '<div class="no-data">No patterns detected</div>';
            }
        }

        // Legs (if available)
        const legsEl = document.getElementById('paLegs');
        if (legsEl && data.legs) {
            if (data.legs.length > 0) {
                const recent = data.legs.slice(-3);
                legsEl.innerHTML = recent.map(leg => {
                    const icon = leg.direction === 'bullish' ? '↗' : '↘';
                    return `<div class="leg-item ${leg.direction}">${icon} ${leg.type}</div>`;
                }).join('');
            } else {
                legsEl.innerHTML = '<div class="no-data">No legs detected</div>';
            }
        }
    },

    /**
     * SMC engine content
     */
    _updateSMC(data) {
        // Order Blocks
        const obEl = document.getElementById('smcOrderBlocks');
        if (obEl) {
            if (data.orderBlocks && data.orderBlocks.length > 0) {
                obEl.innerHTML = data.orderBlocks.slice(0, 3).map(ob => {
                    const icon = ob.type === 'bullish' ? '🟢' : '🔴';
                    return `<div class="ob-item">${icon} ${ob.type} OB at ${ob.price?.toLocaleString() || '--'}</div>`;
                }).join('');
            } else {
                obEl.textContent = 'No active order blocks';
            }
        }

        // FVGs
        const fvgEl = document.getElementById('smcFVGs');
        if (fvgEl && data.fvgs) {
            fvgEl.textContent = `${data.fvgs.length} unfilled gaps`;
        }

        // Narrative
        const narrativeEl = document.getElementById('smcNarrative');
        if (narrativeEl) {
            narrativeEl.textContent = data.narrative || 'Analyzing...';
        }
    },

    /**
     * ICT engine content (future)
     */
    _updateICT(data) {
        // Killzones
        const kzEl = document.getElementById('ictKillzone');
        if (kzEl) {
            kzEl.textContent = data.currentKillzone || 'Outside killzone';
        }

        // Judas Swing
        const jsEl = document.getElementById('ictJudasSwing');
        if (jsEl) {
            jsEl.textContent = data.judasSwing ? 'Detected' : 'Not detected';
        }
    },

    /**
     * Get CSS class for phase badge
     */
    _getPhaseClass(phase) {
        const normalized = phase?.toLowerCase() || '';
        if (normalized.includes('markup') || normalized.includes('accumulation')) return 'bullish';
        if (normalized.includes('markdown') || normalized.includes('distribution')) return 'bearish';
        return 'neutral';
    }
};

// Export for global access
if (typeof window !== 'undefined') {
    window.EnginePanel = EnginePanel;
}
