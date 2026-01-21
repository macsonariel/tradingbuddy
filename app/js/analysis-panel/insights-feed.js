/**
 * Live Insights Feed
 * 
 * A scrolling ticker showing real-time market observations.
 * Polls /api/insights and displays prioritized insights.
 */

const InsightsFeed = {
    _insights: [],
    _pollInterval: null,
    _scrollIndex: 0,
    _lastInsightIds: new Set(),

    /**
     * Initialize the insights feed
     */
    init() {
        if (!document.getElementById('insightsFeed')) {
            this._createDOMStructure();
        }
        this._startPolling();
        this._startScrolling();
        console.log('📊 InsightsFeed initialized');
    },

    /**
     * Create DOM structure
     */
    _createDOMStructure() {
        // Try multiple selectors for the container
        const quickOverview = document.getElementById('marketAnalysisPanel');
        const chartWrapper = document.querySelector('.chart-wrapper');
        const mainContent = document.getElementById('mainContent');

        // Create the feed element
        const feed = document.createElement('div');
        feed.id = 'insightsFeed';
        feed.className = 'insights-feed';
        feed.innerHTML = `
            <div class="feed-icon">🤖</div>
            <div class="feed-content">
                <div class="feed-ticker" id="feedTicker">
                    <span class="feed-message">Analyzing market structure...</span>
                </div>
            </div>
            <div class="feed-indicator">
                <span class="pulse-dot"></span>
            </div>
        `;

        // Insert before Quick Overview panel
        if (quickOverview && quickOverview.parentNode) {
            quickOverview.parentNode.insertBefore(feed, quickOverview);
            console.log('📊 InsightsFeed: Inserted before Quick Overview');
        } else if (chartWrapper) {
            chartWrapper.appendChild(feed);
            console.log('📊 InsightsFeed: Appended to chart wrapper');
        } else if (mainContent) {
            mainContent.appendChild(feed);
            console.log('📊 InsightsFeed: Appended to main content');
        } else {
            // Fallback: append to body
            document.body.appendChild(feed);
            console.log('📊 InsightsFeed: Appended to body (fallback)');
        }
    },

    /**
     * Start polling for insights
     */
    _startPolling() {
        this._fetchInsights();
        this._pollInterval = setInterval(() => this._fetchInsights(), 10000);
    },

    /**
     * Fetch insights from API
     */
    async _fetchInsights() {
        try {
            const symbol = window.currentSymbol || 'BTCUSDT';
            const timeframe = window.currentTimeframe || '1h';

            const response = await fetch(
                `/api/insights?symbol=${symbol}&timeframe=${timeframe}&periods=200`
            );

            if (!response.ok) return;

            const data = await response.json();
            if (data.success && data.data) {
                this._processInsights(data.data);
            }
        } catch (error) {
            console.warn('InsightsFeed: Could not fetch insights:', error);
        }
    },

    /**
     * Process insights data
     */
    _processInsights(data) {
        const allInsights = data.all || [];

        // Convert to feed messages
        this._insights = allInsights.map(insight => ({
            id: insight.id || `${insight.type}-${insight.level}`,
            message: this._formatInsight(insight),
            priority: insight.priority,
            type: insight.type,
            isNew: !this._lastInsightIds.has(insight.id)
        }));

        // Track seen insights
        this._lastInsightIds = new Set(allInsights.map(i => i.id || `${i.type}-${i.level}`));

        // Notify nudge manager of high priority insights (only genuinely new ones)
        const highPriority = data.high_priority || [];
        if (typeof NudgeManager !== 'undefined' && highPriority.length > 0) {
            highPriority.forEach(insight => {
                const id = insight.id || `${insight.type}-${insight.level}`;
                // Only show if not already dismissed by user
                if (!NudgeManager.isDismissed(id)) {
                    NudgeManager.showNudge(insight);
                }
            });
        }
    },

    /**
     * Format insight for display
     */
    _formatInsight(insight) {
        const icons = {
            entry: '🎯',
            exit: '🚪',
            stop: '🛑',
            structure: '⚡',
            level: '📍',
            warning: '⚠️',
            info: '📊'
        };

        const icon = icons[insight.type] || '💡';
        return `${icon} ${insight.text || insight.message || 'Market observation'}`;
    },

    /**
     * Start scrolling through insights
     */
    _startScrolling() {
        setInterval(() => this._scrollToNext(), 4000);
    },

    /**
     * Scroll to next insight
     */
    _scrollToNext() {
        if (this._insights.length === 0) return;

        this._scrollIndex = (this._scrollIndex + 1) % this._insights.length;
        const insight = this._insights[this._scrollIndex];

        const ticker = document.getElementById('feedTicker');
        if (ticker) {
            ticker.classList.add('fade-out');

            setTimeout(() => {
                ticker.innerHTML = `
                    <span class="feed-message ${insight.priority}">${insight.message}</span>
                `;
                ticker.classList.remove('fade-out');
                ticker.classList.add('fade-in');

                setTimeout(() => ticker.classList.remove('fade-in'), 300);
            }, 300);
        }
    },

    /**
     * Add a manual insight
     */
    addInsight(message, priority = 'medium') {
        this._insights.unshift({
            id: `manual-${Date.now()}`,
            message,
            priority,
            isNew: true
        });
    },

    /**
     * Stop polling
     */
    destroy() {
        if (this._pollInterval) {
            clearInterval(this._pollInterval);
        }
    }
};

// Export
if (typeof window !== 'undefined') {
    window.InsightsFeed = InsightsFeed;
}
