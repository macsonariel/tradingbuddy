/**
 * Chart Narrator Integration
 * 
 * Connects the narrator to the chart system and fetches analysis data.
 * Provides an easy-to-use API for enabling/disabling the narrator.
 */

import ChartNarratorRender from '../narrator-render.js';

class ChartNarratorIntegration {
    constructor(chart, config = {}) {
        this.chart = chart;
        this.config = {
            apiBaseUrl: 'http://localhost:8000',
            autoload: true,
            showToggleButton: true,
            initiallyVisible: false,
            ...config
        };

        this.narrator = null;
        this.isInitialized = false;
        this.currentSymbol = null;
        this.currentTimeframe = null;
    }

    /**
     * Initialize the narrator system
     */
    async init(overlay, xScale, yScale, chartData) {
        if (this.isInitialized) return this;

        this.overlay = overlay;
        this.xScale = xScale;
        this.yScale = yScale;
        this.chartData = chartData;

        // Create narrator render instance
        this.narrator = new ChartNarratorRender(this.chart, {
            showToggleButton: this.config.showToggleButton,
            initiallyVisible: this.config.initiallyVisible
        });

        // Attach chart reference for narrator
        this.narrator.chart = { chartData };

        await this.narrator.init(overlay, xScale, yScale);

        this.isInitialized = true;
        console.log('✅ Chart Narrator Integration initialized');

        return this;
    }

    /**
     * Load analysis from API
     */
    async loadAnalysis(symbol, timeframe, options = {}) {
        if (!this.narrator) {
            console.warn('Narrator not initialized');
            return;
        }

        this.currentSymbol = symbol;
        this.currentTimeframe = timeframe;

        // Get visible range from chart scales
        const visibleRange = this.getVisibleRange();

        const params = new URLSearchParams({
            symbol,
            timeframe,
            periods: options.periods || 200,
            max_steps: options.maxSteps || 10,
            swing_only: options.swingOnly !== false,  // Default to true
            include_momentum: options.includeMomentum === true,
            include_volume: options.includeVolume === true,
            include_range: options.includeRange === true,
            include_phases: options.includePhases === true
        });

        // Add visible range as timestamps if available and valid
        if (visibleRange && visibleRange.startIndex >= 0 && visibleRange.endIndex >= visibleRange.startIndex) {
            // Convert indices to timestamps
            const xData = this.chartData.x || [];
            if (xData[visibleRange.startIndex] && xData[visibleRange.endIndex]) {
                const startTimestamp = xData[visibleRange.startIndex].getTime ? 
                    Math.floor(xData[visibleRange.startIndex].getTime() / 1000) : 
                    xData[visibleRange.startIndex];
                const endTimestamp = xData[visibleRange.endIndex].getTime ? 
                    Math.floor(xData[visibleRange.endIndex].getTime() / 1000) : 
                    xData[visibleRange.endIndex];
                
                params.append('visible_start_ts', startTimestamp);
                params.append('visible_end_ts', endTimestamp);
                console.log(`📍 Using visible timestamp range: ${startTimestamp} to ${endTimestamp}`);
                console.log(`   (${new Date(startTimestamp * 1000).toISOString()} to ${new Date(endTimestamp * 1000).toISOString()})`);
            } else {
                console.log('📍 No timestamp data available for visible range');
            }
        } else {
            console.log('📍 No visible range filter - analyzing all data');
        }

        try {
            const apiUrl = `${this.config.apiBaseUrl}/api/narrator/analysis?${params}`;
            console.log('🌐 Fetching narrator analysis from:', apiUrl);
            
            const response = await fetch(apiUrl);

            if (!response.ok) {
                throw new Error(`API error: ${response.status} ${response.statusText}`);
            }

            const data = await response.json();
            console.log(`📖 Loaded ${data.total_steps} narration steps`);
            console.log('📝 Narration data:', data);
            
            // Log each step's content
            if (data.steps && Array.isArray(data.steps)) {
                console.log('📋 Narration steps:');
                data.steps.forEach((step, index) => {
                    console.log(`  ${index + 1}. [${step.category}] ${step.title}`);
                    console.log(`     ${step.description}`);
                });
            }

            await this.narrator.loadSteps(data);
            console.log('✅ Narrator steps loaded into UI');

            return data;

        } catch (error) {
            console.error('❌ Failed to load narrator analysis:', error);
            console.error('Error details:', error.message);
            
            // Show error in narrator
            if (this.narrator.card) {
                this.narrator.card.innerHTML = `
                    <div class="narrator-card-body">
                        <h3 class="narrator-title">Analysis Unavailable</h3>
                        <p class="narrator-description">
                            Could not load chart analysis. Please check your connection and try again.
                        </p>
                    </div>
                `;
            }
            
            throw error;
        }
    }

    /**
     * Get visible range from chart scales
     */
    getVisibleRange() {
        if (!this.xScale || !this.chartData) {
            console.log('⚠️ getVisibleRange: Missing xScale or chartData');
            return null;
        }

        try {
            const domain = this.xScale.domain();
            if (!domain || domain.length < 2) {
                console.log('⚠️ getVisibleRange: Invalid domain');
                return null;
            }

            const [visibleStart, visibleEnd] = domain;
            const xData = this.chartData.x || [];
            
            if (xData.length === 0) {
                console.log('⚠️ getVisibleRange: No x data available');
                return null;
            }

            console.log(`🔍 Visible domain: ${visibleStart} to ${visibleEnd}`);
            console.log(`📊 Total data points: ${xData.length}`);

            // Find indices for visible timestamps
            let startIndex = -1;
            let endIndex = -1;

            // Convert domain dates to timestamps for comparison
            const visibleStartTime = visibleStart.getTime ? visibleStart.getTime() : visibleStart;
            const visibleEndTime = visibleEnd.getTime ? visibleEnd.getTime() : visibleEnd;

            for (let i = 0; i < xData.length; i++) {
                const dataTime = xData[i].getTime ? xData[i].getTime() : xData[i];
                if (dataTime >= visibleStartTime && startIndex === -1) {
                    startIndex = i;
                }
                if (dataTime <= visibleEndTime) {
                    endIndex = i;
                }
            }

            // If we found valid indices
            if (startIndex >= 0 && endIndex >= startIndex) {
                console.log(`✅ Visible range: indices ${startIndex} to ${endIndex} (${endIndex - startIndex + 1} candles)`);
                return { startIndex, endIndex };
            } else {
                console.log(`⚠️ Could not determine valid visible range: start=${startIndex}, end=${endIndex}`);
                return null;
            }

        } catch (error) {
            console.warn('Could not determine visible range:', error);
            return null;
        }
    }

    /**
     * Load analysis from provided chart data (no API call)
     */
    async loadFromChartData(chartData, timeframe = '1h', options = {}) {
        if (!this.narrator) {
            console.warn('Narrator not initialized');
            return;
        }

        try {
            const response = await fetch(
                `${this.config.apiBaseUrl}/api/narrator/analyze-chart`,
                {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        ...chartData,
                        timeframe,
                        max_steps: options.maxSteps || 15
                    })
                }
            );

            if (!response.ok) {
                throw new Error(`API error: ${response.statusText}`);
            }

            const data = await response.json();
            console.log(`📖 Analyzed chart: ${data.total_steps} narration steps`);

            await this.narrator.loadSteps(data);

            return data;

        } catch (error) {
            console.error('Failed to analyze chart data:', error);
            throw error;
        }
    }

    /**
     * Refresh analysis (reload with current settings)
     */
    async refresh() {
        if (this.currentSymbol && this.currentTimeframe) {
            return this.loadAnalysis(this.currentSymbol, this.currentTimeframe);
        }
    }

    /**
     * Update chart scales (call when chart resizes or zooms)
     */
    updateScales(xScale, yScale) {
        this.xScale = xScale;
        this.yScale = yScale;
        this.narrator?.updateScales(xScale, yScale);
    }

    /**
     * Show the narrator
     */
    show() {
        this.narrator?.show();
    }

    /**
     * Hide the narrator
     */
    hide() {
        this.narrator?.hide();
    }

    /**
     * Toggle narrator visibility
     */
    toggle() {
        this.narrator?.toggle();
    }

    /**
     * Check if narrator is visible
     */
    isVisible() {
        return this.narrator?.isVisible || false;
    }

    /**
     * Go to specific step
     */
    goToStep(index) {
        this.narrator?.goToStep(index);
    }

    /**
     * Start autoplay
     */
    startAutoplay() {
        this.narrator?.startAutoplay();
    }

    /**
     * Stop autoplay
     */
    stopAutoplay() {
        this.narrator?.stopAutoplay();
    }

    /**
     * Cleanup
     */
    destroy() {
        this.narrator?.destroy();
        this.narrator = null;
        this.isInitialized = false;
    }
}

/**
 * Factory function for easy integration
 */
export function createChartNarrator(chart, config = {}) {
    return new ChartNarratorIntegration(chart, config);
}

export { ChartNarratorIntegration };
export default ChartNarratorIntegration;
