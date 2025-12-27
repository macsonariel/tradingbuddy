// Market Structure Analysis Panel - handles display and updates from market_structure_model
(function(){
    let currentData = null;

    function ensureCss(){
        const href = '../../css/dashboard/fragments/market-analysis-panel.css';
        if(!document.querySelector('link[data-market-analysis]')){
            const link = document.createElement('link');
            link.rel = 'stylesheet';
            link.href = href;
            link.setAttribute('data-market-analysis','1');
            document.head.appendChild(link);
        }
    }

    async function loadFragment(){
        const container = document.getElementById('marketAnalysisContainer');
        if(!container) {
            console.error('marketAnalysisContainer not found');
            return;
        }

        // Check if already loaded
        if(container.dataset.loaded === '1') {
            console.log('Market analysis already initialized');
            return;
        }

        try {
            // HTML is now inline in market-chart.html, just initialize it
            container.dataset.loaded = '1';

            // Hook up close button
            const closeBtn = container.querySelector('.close-analysis-btn');
            if(closeBtn){
                closeBtn.addEventListener('click', ()=> hidePanel());
                console.log('Close button event listener attached');
            }

            // Panel should remain hidden until showPanel is called
            const panel = container.querySelector('.market-analysis-panel');
            if(panel) {
                panel.style.display = 'none';
                console.log('Market analysis panel initialized and hidden');
            } else {
                console.error('marketAnalysisPanel not found in container');
            }
        } catch(error) {
            console.error('Error initializing market analysis panel:', error);
        }
    }

    function showPanel(){
        const panel = document.getElementById('marketAnalysisPanel');
        if(panel){ panel.style.display = 'block'; }
    }

    function hidePanel(){
        const panel = document.getElementById('marketAnalysisPanel');
        if(panel){ panel.style.display = 'none'; }
    }

    function togglePanel(){
        const panel = document.getElementById('marketAnalysisPanel');
        if(!panel) return;
        panel.style.display = (panel.style.display==='none' || panel.style.display==='') ? 'block' : 'none';
    }

    function showLoading(){
        const panel = document.getElementById('marketAnalysisPanel');
        if(!panel) return;

        const loading = panel.querySelector('.analysis-loading');
        const results = panel.querySelector('.analysis-results');

        if(loading) loading.style.display = 'block';
        if(results) results.style.display = 'none';
    }

    function hideLoading(){
        const panel = document.getElementById('marketAnalysisPanel');
        if(!panel) return;

        const loading = panel.querySelector('.analysis-loading');
        const results = panel.querySelector('.analysis-results');

        if(loading) loading.style.display = 'none';
        if(results) results.style.display = 'block';
    }

    /**
     * Update the analysis panel with market structure data
     * Expected data format matches UniversalMarketStructure.to_dict() output
     */
    function updateAnalysis(data){
        console.log('updateAnalysis called with data:', data);

        if(!data || !data.context){
            console.error('Invalid market structure data:', data);
            return;
        }

        currentData = data;
        const ctx = data.context;

        console.log('Updating market analysis UI...');

        // Update summary
        updateSummary(data.summary || generateLocalSummary(ctx));

        // Update phase card
        updatePhase(ctx);

        // Update direction card
        updateDirection(ctx, data);

        // Update HTF context
        updateHTFContext(ctx);

        // Update last event
        updateLastEvent(ctx);

        // Update key levels
        updateKeyLevels(ctx);

        // Update recent swings
        updateRecentSwings(ctx);

        console.log('Hiding loading indicator...');
        hideLoading();
        console.log('Market analysis update complete');
    }

    function updateSummary(summary){
        const el = document.getElementById('structureSummary');
        if(el) el.textContent = summary || '--';
    }

    function updatePhase(ctx){
        const phaseEl = document.getElementById('currentPhase');
        const confidenceEl = document.getElementById('phaseConfidence');
        const timeframeEl = document.getElementById('phaseTimeframe');

        if(phaseEl){
            const phase = formatPhase(ctx.current_phase);
            phaseEl.textContent = phase;
            phaseEl.className = 'card-value phase-value ' + getPhaseClass(ctx.current_phase);
        }

        if(confidenceEl){
            const confidence = Math.round(ctx.phase_confidence * 100);
            confidenceEl.textContent = confidence + '% confidence';
        }

        if(timeframeEl){
            timeframeEl.textContent = ctx.timeframe || '--';
        }
    }

    function updateDirection(ctx, data){
        const directionEl = document.getElementById('currentDirection');
        const patternEl = document.getElementById('structurePattern');

        if(directionEl){
            const direction = formatDirection(ctx.current_direction);
            directionEl.textContent = direction;
            directionEl.className = 'card-value direction-value ' + getDirectionClass(ctx.current_direction);
        }

        if(patternEl && data.structure && data.structure.recent_pattern){
            patternEl.textContent = data.structure.recent_pattern;
        } else {
            if(patternEl) patternEl.textContent = '--';
        }
    }

    function updateHTFContext(ctx){
        const phaseEl = document.getElementById('htfPhase');
        const directionEl = document.getElementById('htfDirection');
        const timeframeEl = document.getElementById('htfTimeframe');

        if(phaseEl){
            if(ctx.htf_phase){
                const phase = formatPhase(ctx.htf_phase);
                phaseEl.textContent = phase;
                phaseEl.className = 'card-value htf-value ' + getPhaseClass(ctx.htf_phase);
            } else {
                phaseEl.textContent = '--';
            }
        }

        if(directionEl){
            if(ctx.htf_direction){
                const direction = formatDirection(ctx.htf_direction);
                directionEl.textContent = direction;
                directionEl.className = getDirectionClass(ctx.htf_direction);
            } else {
                directionEl.textContent = '--';
            }
        }

        if(timeframeEl){
            timeframeEl.textContent = ctx.htf_timeframe || '--';
        }
    }

    function updateLastEvent(ctx){
        const typeEl = document.getElementById('lastEventType');
        const directionEl = document.getElementById('lastEventDirection');
        const priceEl = document.getElementById('lastEventPrice');

        if(!ctx.last_event){
            if(typeEl) typeEl.textContent = 'None';
            if(directionEl) directionEl.textContent = '';
            if(priceEl) priceEl.textContent = '';
            return;
        }

        const event = ctx.last_event;

        if(typeEl){
            typeEl.textContent = event.type || '--';
            typeEl.className = 'card-value event-value event-' + (event.type || '').toLowerCase();
        }

        if(directionEl){
            const direction = formatDirection(event.direction);
            directionEl.textContent = direction;
            directionEl.className = getDirectionClass(event.direction);
        }

        if(priceEl && event.trigger_price){
            priceEl.textContent = '$' + formatPrice(event.trigger_price);
        } else if(priceEl){
            priceEl.textContent = '';
        }
    }

    function updateKeyLevels(ctx){
        const currentPriceEl = document.getElementById('currentPrice');
        const resistancePriceEl = document.getElementById('resistancePrice');
        const resistanceDistEl = document.getElementById('resistanceDistance');
        const supportPriceEl = document.getElementById('supportPrice');
        const supportDistEl = document.getElementById('supportDistance');

        if(currentPriceEl){
            currentPriceEl.textContent = '$' + formatPrice(ctx.current_price);
        }

        // Resistance
        if(ctx.nearest_resistance){
            const res = ctx.nearest_resistance;
            if(resistancePriceEl) resistancePriceEl.textContent = '$' + formatPrice(res.price);
            if(resistanceDistEl){
                const distance = ((res.price - ctx.current_price) / ctx.current_price) * 100;
                resistanceDistEl.textContent = '+' + distance.toFixed(2) + '%';
            }
        } else {
            if(resistancePriceEl) resistancePriceEl.textContent = '--';
            if(resistanceDistEl) resistanceDistEl.textContent = '';
        }

        // Support
        if(ctx.nearest_support){
            const sup = ctx.nearest_support;
            if(supportPriceEl) supportPriceEl.textContent = '$' + formatPrice(sup.price);
            if(supportDistEl){
                const distance = ((ctx.current_price - sup.price) / ctx.current_price) * 100;
                supportDistEl.textContent = '-' + distance.toFixed(2) + '%';
            }
        } else {
            if(supportPriceEl) supportPriceEl.textContent = '--';
            if(supportDistEl) supportDistEl.textContent = '';
        }
    }

    function updateRecentSwings(ctx){
        const highsEl = document.getElementById('recentHighs');
        const lowsEl = document.getElementById('recentLows');

        if(highsEl){
            if(ctx.recent_highs && ctx.recent_highs.length > 0){
                highsEl.innerHTML = ctx.recent_highs.slice(-5).map(swing =>
                    `<div class="swing-item ${getStructureClass(swing.structure)}">
                        <span class="swing-structure">${swing.structure}</span>
                        <span class="swing-price">$${formatPrice(swing.price)}</span>
                    </div>`
                ).join('');
            } else {
                highsEl.textContent = '--';
            }
        }

        if(lowsEl){
            if(ctx.recent_lows && ctx.recent_lows.length > 0){
                lowsEl.innerHTML = ctx.recent_lows.slice(-5).map(swing =>
                    `<div class="swing-item ${getStructureClass(swing.structure)}">
                        <span class="swing-structure">${swing.structure}</span>
                        <span class="swing-price">$${formatPrice(swing.price)}</span>
                    </div>`
                ).join('');
            } else {
                lowsEl.textContent = '--';
            }
        }
    }

    // Formatting helpers
    function formatPhase(phase){
        if(!phase) return '--';
        const phaseMap = {
            'uptrend': 'Uptrend',
            'downtrend': 'Downtrend',
            'pre_uptrend': 'Pre-Uptrend',
            'pre_downtrend': 'Pre-Downtrend',
            'ranging': 'Ranging',
            'transition': 'Transition',
            'unknown': 'Unknown'
        };
        return phaseMap[phase] || phase;
    }

    function formatDirection(direction){
        if(!direction) return '--';
        const dirMap = {
            'bullish': 'Bullish',
            'bearish': 'Bearish',
            'neutral': 'Neutral'
        };
        return dirMap[direction] || direction;
    }

    function formatPrice(price){
        if(price >= 1000){
            return price.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
        } else if(price >= 1){
            return price.toFixed(2);
        } else if(price >= 0.01){
            return price.toFixed(4);
        } else {
            return price.toFixed(8);
        }
    }

    function getPhaseClass(phase){
        if(!phase) return '';
        const classMap = {
            'uptrend': 'bullish',
            'downtrend': 'bearish',
            'pre_uptrend': 'bullish-weak',
            'pre_downtrend': 'bearish-weak',
            'ranging': 'neutral',
            'transition': 'neutral',
            'unknown': 'neutral'
        };
        return classMap[phase] || '';
    }

    function getDirectionClass(direction){
        if(!direction) return '';
        const classMap = {
            'bullish': 'bullish',
            'bearish': 'bearish',
            'neutral': 'neutral'
        };
        return classMap[direction] || '';
    }

    function getStructureClass(structure){
        if(!structure) return '';
        const classMap = {
            'HH': 'bullish',
            'HL': 'bullish',
            'LH': 'bearish',
            'LL': 'bearish',
            'EH': 'neutral',
            'EL': 'neutral',
            'H': 'neutral',
            'L': 'neutral'
        };
        return classMap[structure] || '';
    }

    function generateLocalSummary(ctx){
        const parts = [];

        if(ctx.current_phase){
            parts.push(`Market is in ${formatPhase(ctx.current_phase).toLowerCase()}`);
        }

        if(ctx.current_direction && ctx.current_direction !== 'neutral'){
            parts.push(`showing ${formatDirection(ctx.current_direction).toLowerCase()} bias`);
        }

        if(ctx.last_event){
            parts.push(`with recent ${ctx.last_event.type}`);
        }

        if(ctx.current_price){
            parts.push(`at $${formatPrice(ctx.current_price)}`);
        }

        return parts.length > 0 ? parts.join(', ') : 'Analyzing market structure...';
    }

    // Expose API
    window.marketAnalysis = {
        load: loadFragment,
        showPanel,
        hidePanel,
        togglePanel,
        updateAnalysis,
        showLoading,
        hideLoading
    };

    // Initialize when DOM is ready or immediately if already loaded
    // Note: When loaded via dashboard fragment system, the container might not exist yet
    function init() {
        ensureCss();
        // Don't auto-load, wait for explicit call from market-chart.js
        // loadFragment() will be called by initializeMarketAnalysis() in market-chart.js
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
