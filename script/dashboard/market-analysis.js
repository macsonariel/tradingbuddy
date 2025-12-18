/**
 * Market Analysis Module
 * Integrates with Universal Market Analyzer API
 * Automatically loads analysis on page load and timeframe changes
 */

class MarketAnalysisManager {
    constructor() {
        this.apiBaseUrl = 'http://localhost:8000/api/indicators';
        this.currentSymbol = 'BTCUSDT';
        this.currentTimeframe = '1h';
        this.isLoading = false;
        this.autoRefreshInterval = null;

        this.init();
    }

    init() {
        console.log('Initializing Market Analysis Manager...');

        // Show the panel by default
        this.showPanel();

        // Initial load
        this.loadAnalysis();

        // Listen for symbol/timeframe changes
        this.setupEventListeners();

        // Auto-refresh every 5 minutes
        this.startAutoRefresh(5 * 60 * 1000);
    }

    setupEventListeners() {
        // Symbol change
        const symbolSelect = document.getElementById('symbolSelect');
        if (symbolSelect) {
            symbolSelect.addEventListener('change', (e) => {
                this.currentSymbol = e.target.value;
                this.loadAnalysis();
            });
        }

        // Timeframe change
        const timeframeSelect = document.getElementById('timeframeSelect');
        if (timeframeSelect) {
            timeframeSelect.addEventListener('change', (e) => {
                this.currentTimeframe = e.target.value;
                this.loadAnalysis();
            });
        }

        // Market analysis toggle button
        const toggleBtn = document.getElementById('toggleMarketAnalysis');
        if (toggleBtn) {
            toggleBtn.addEventListener('click', () => {
                this.togglePanel();
            });
        }
    }

    showPanel() {
        const panel = document.getElementById('marketAnalysisPanel');
        if (panel) {
            panel.style.display = 'block';
        }
    }

    hidePanel() {
        const panel = document.getElementById('marketAnalysisPanel');
        if (panel) {
            panel.style.display = 'none';
        }
    }

    togglePanel() {
        const panel = document.getElementById('marketAnalysisPanel');
        if (panel) {
            if (panel.style.display === 'none') {
                this.showPanel();
            } else {
                this.hidePanel();
            }
        }
    }

    showLoading() {
        this.isLoading = true;
        const loadingEl = document.querySelector('.analysis-loading');
        const resultsEl = document.querySelector('.analysis-results');

        if (loadingEl) loadingEl.style.display = 'flex';
        if (resultsEl) resultsEl.style.display = 'none';
    }

    hideLoading() {
        this.isLoading = false;
        const loadingEl = document.querySelector('.analysis-loading');
        const resultsEl = document.querySelector('.analysis-results');

        if (loadingEl) loadingEl.style.display = 'none';
        if (resultsEl) resultsEl.style.display = 'block';
    }

    async loadAnalysis() {
        if (this.isLoading) {
            console.log('Analysis already loading, skipping...');
            return;
        }

        console.log(`Loading market analysis for ${this.currentSymbol} on ${this.currentTimeframe}...`);
        this.showLoading();

        try {
            const response = await fetch(`${this.apiBaseUrl}/universal-market-analysis`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    symbol: this.currentSymbol,
                    current_timeframe: this.currentTimeframe,
                    periods: 150, // Optimized default
                    source: 'binance'
                })
            });

            if (!response.ok) {
                throw new Error(`API error: ${response.statusText}`);
            }

            const data = await response.json();
            console.log('Analysis received:', data);

            this.displayAnalysis(data);
            this.hideLoading();
        } catch (error) {
            console.error('Error loading market analysis:', error);
            this.showError(error.message);
            this.hideLoading();
        }
    }

    displayAnalysis(data) {
        // Update current timeframe label
        const currentTfLabel = document.getElementById('currentTfLabel');
        if (currentTfLabel) {
            currentTfLabel.textContent = data.current_timeframe || this.currentTimeframe;
        }

        // Display HTF Bias
        this.displayHTFBias(data.htf_bias);

        // Display Current TF
        this.displayCurrentTF(data);

        // Display LTF Confirmation
        this.displayLTFConfirmation(data.ltf_confirmation);

        // Display Timeframe Alignment
        this.displayTimeframeAlignment(data.timeframe_alignment);

        // Display All Timeframes
        this.displayAllTimeframes(data.timeframes);
    }

    displayHTFBias(htfBias) {
        if (!htfBias) return;

        const directionEl = document.getElementById('htfDirection');
        const confidenceEl = document.getElementById('htfConfidence');
        const fillEl = document.getElementById('htfBiasFill');
        const messageEl = document.getElementById('htfMessage');

        if (directionEl) {
            directionEl.textContent = htfBias.direction || 'Unknown';
            directionEl.className = `bias-direction ${(htfBias.direction || '').toLowerCase()}`;
        }

        if (confidenceEl && fillEl) {
            const confidence = (htfBias.confidence || 0) * 100;
            confidenceEl.textContent = `${confidence.toFixed(1)}%`;
            fillEl.style.width = `${confidence}%`;

            // Color based on confidence
            if (confidence >= 70) {
                fillEl.style.background = 'var(--success)';
            } else if (confidence >= 40) {
                fillEl.style.background = 'var(--warning)';
            } else {
                fillEl.style.background = 'var(--error)';
            }
        }

        if (messageEl) {
            messageEl.textContent = htfBias.message || 'No HTF bias data available';
        }
    }

    displayCurrentTF(data) {
        const currentTf = data.timeframes?.[data.current_timeframe];
        if (!currentTf) return;

        // Trend
        const trendEl = document.getElementById('currentTrend');
        if (trendEl) {
            trendEl.textContent = currentTf.trend_direction || 'Unknown';
            trendEl.className = `metric-value ${(currentTf.trend_direction || '').toLowerCase()}`;
        }

        // Strength
        const strengthEl = document.getElementById('currentStrength');
        if (strengthEl) {
            strengthEl.textContent = `${Math.round(currentTf.trend_strength || 0)}/100`;
        }

        // Structure
        const structureEl = document.getElementById('currentStructure');
        if (structureEl) {
            structureEl.textContent = `${Math.round(currentTf.structure_quality || 0)}/100`;
        }

        // Counts
        const swingsEl = document.getElementById('currentSwings');
        const levelsEl = document.getElementById('currentLevels');
        const eventsEl = document.getElementById('currentEvents');

        if (swingsEl) swingsEl.textContent = currentTf.swings_count || 0;
        if (levelsEl) levelsEl.textContent = currentTf.levels_count || 0;
        if (eventsEl) eventsEl.textContent = currentTf.events_count || 0;
    }

    displayLTFConfirmation(ltfConfirmation) {
        if (!ltfConfirmation) return;

        const statusEl = document.getElementById('ltfStatus');
        const messageEl = document.getElementById('ltfMessage');

        if (statusEl) {
            const confirmed = ltfConfirmation.confirmed;
            const iconEl = statusEl.querySelector('.status-icon');
            const textEl = statusEl.querySelector('.status-text');

            if (iconEl) {
                iconEl.textContent = confirmed ? '✅' : '⚠️';
            }

            if (textEl) {
                textEl.textContent = confirmed ? 'Confirmed' : 'Conflicting';
                textEl.className = `status-text ${confirmed ? 'confirmed' : 'conflicting'}`;
            }
        }

        if (messageEl) {
            messageEl.textContent = ltfConfirmation.message || 'No LTF data available';
        }
    }

    displayTimeframeAlignment(alignment) {
        if (!alignment) return;

        const statusEl = document.getElementById('alignmentStatus');
        const scoreEl = document.getElementById('alignmentScore');
        const fillEl = document.getElementById('alignmentFill');
        const weightsEl = document.getElementById('directionWeights');

        if (statusEl) {
            statusEl.textContent = alignment.status || 'Unknown';
            statusEl.className = `alignment-label ${(alignment.status || '').toLowerCase().replace(/\s+/g, '-')}`;
        }

        if (scoreEl && fillEl) {
            const score = (alignment.score || 0) * 100;
            scoreEl.textContent = `${score.toFixed(1)}%`;
            fillEl.style.width = `${score}%`;

            // Color based on status
            if (score >= 70) {
                fillEl.style.background = 'var(--success)';
            } else if (score >= 50) {
                fillEl.style.background = 'var(--warning)';
            } else if (score >= 35) {
                fillEl.style.background = 'var(--info)';
            } else {
                fillEl.style.background = 'var(--error)';
            }
        }

        // Direction weights breakdown
        if (weightsEl && alignment.direction_weights) {
            weightsEl.innerHTML = Object.entries(alignment.direction_weights)
                .map(([direction, weight]) => {
                    const percentage = (weight * 100).toFixed(1);
                    return `
                        <div class="weight-item">
                            <span class="weight-direction ${direction.toLowerCase()}">${direction}</span>
                            <div class="weight-bar">
                                <div class="weight-fill" style="width: ${percentage}%; background: var(--${direction.toLowerCase()}-color, var(--text-secondary))"></div>
                            </div>
                            <span class="weight-value">${percentage}%</span>
                        </div>
                    `;
                })
                .join('');
        }
    }

    displayAllTimeframes(timeframes) {
        if (!timeframes) return;

        const tableEl = document.getElementById('timeframesTable');
        if (!tableEl) return;

        const tfEntries = Object.entries(timeframes);
        if (tfEntries.length === 0) {
            tableEl.innerHTML = '<p class="empty-state">No timeframe data available</p>';
            return;
        }

        tableEl.innerHTML = `
            <table class="tf-table compact">
                <thead>
                    <tr>
                        <th>TF</th>
                        <th>Trend</th>
                        <th>Strength</th>
                    </tr>
                </thead>
                <tbody>
                    ${tfEntries.map(([tf, data]) => `
                        <tr class="${tf === this.currentTimeframe ? 'current-tf-row' : ''}">
                            <td class="tf-name">${tf}</td>
                            <td class="trend-cell ${(data.trend_direction || '').toLowerCase()}">${data.trend_direction || '-'}</td>
                            <td>${Math.round(data.trend_strength || 0)}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        `;
    }

    showError(message) {
        const resultsEl = document.querySelector('.analysis-results');
        if (resultsEl) {
            resultsEl.innerHTML = `
                <div class="error-message">
                    <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <circle cx="12" cy="12" r="10"/>
                        <line x1="12" y1="8" x2="12" y2="12"/>
                        <line x1="12" y1="16" x2="12.01" y2="16"/>
                    </svg>
                    <h3>Unable to Load Analysis</h3>
                    <p>${message}</p>
                    <button class="btn-primary" onclick="marketAnalysis.loadAnalysis()">Retry</button>
                </div>
            `;
            resultsEl.style.display = 'block';
        }
    }

    startAutoRefresh(intervalMs) {
        if (this.autoRefreshInterval) {
            clearInterval(this.autoRefreshInterval);
        }

        this.autoRefreshInterval = setInterval(() => {
            console.log('Auto-refreshing market analysis...');
            this.loadAnalysis();
        }, intervalMs);
    }

    stopAutoRefresh() {
        if (this.autoRefreshInterval) {
            clearInterval(this.autoRefreshInterval);
            this.autoRefreshInterval = null;
        }
    }

    destroy() {
        this.stopAutoRefresh();
    }
}

// Global instance
let marketAnalysis = null;

// Initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        marketAnalysis = new MarketAnalysisManager();
    });
} else {
    marketAnalysis = new MarketAnalysisManager();
}

// Export for external use
window.MarketAnalysisManager = MarketAnalysisManager;
window.marketAnalysis = marketAnalysis;
