/**
 * Dashboard Initialization
 * Orchestrates TradingView widget, Chart.js overlay, and data syncing
 */

let dashboardInitialized = false;

/**
 * Initialize the complete dashboard
 * Sets up TradingView widget, Chart.js overlay, and continuous syncing
 */
function initDashboard() {
    if (dashboardInitialized) {
        console.log('Dashboard already initialized');
        return;
    }

    console.log('🚀 Initializing dashboard...');

    // Step 1: Initialize TradingView widget
    initTradingViewWidget();

    // Step 2: Wait for TradingView to be ready, then initialize overlay
    waitForTradingViewAndInitOverlay();

    // Step 3: Start syncing (will be called after overlay is ready)
    // This is handled in initChartOverlay -> createChartJSInstance -> startSyncOverlay
}

/**
 * Initialize TradingView widget
 */
function initTradingViewWidget() {
    if (typeof initTradingView === 'function') {
        console.log('📊 Initializing TradingView widget...');
        initTradingView();
    } else {
        console.error('initTradingView function not found. Make sure tradingview-chart.js is loaded.');
        // Retry after loading the script
        setTimeout(() => {
            if (typeof initTradingView === 'function') {
                initTradingView();
            } else {
                console.error('Failed to load TradingView initialization function');
            }
        }, 1000);
    }
}

/**
 * Wait for TradingView widget to be ready, then initialize overlay
 */
function waitForTradingViewAndInitOverlay() {
    // Check if TradingView widget is available
    if (!window.tradingViewWidget) {
        // Retry after a short delay
        setTimeout(waitForTradingViewAndInitOverlay, 500);
        return;
    }

    // Check if we can get visible range (indicates widget is ready)
    const visibleRange = getTradingViewVisibleRange();
    
    if (!visibleRange || !visibleRange.from || !visibleRange.to) {
        // Widget not fully ready yet, retry
        setTimeout(waitForTradingViewAndInitOverlay, 500);
        return;
    }

    console.log('✅ TradingView widget ready');
    console.log('📈 Initializing Chart.js overlay...');

    // Initialize Chart.js overlay
    if (typeof initChartOverlay === 'function') {
        initChartOverlay();
    } else {
        console.error('initChartOverlay function not found. Make sure chart-overlay.js is loaded.');
        // Retry after loading the script
        setTimeout(() => {
            if (typeof initChartOverlay === 'function') {
                initChartOverlay();
            } else {
                console.error('Failed to load Chart overlay initialization function');
            }
        }, 1000);
    }
}

/**
 * Ensure Chart.js overlay stays aligned with TradingView visible range
 * Updates overlay when TradingView range changes
 */
function ensureOverlayAlignment() {
    // Monitor TradingView visible range changes
    if (typeof monitorTradingViewVisibleRange === 'function') {
        monitorTradingViewVisibleRange((range) => {
            console.log('🔄 TradingView range changed, updating overlay...');
            
            // Update overlay labels
            if (window.chartOverlayInstance && range.from && range.to) {
                const labels = generateTimeLabels(range.from, range.to, range.interval);
                window.chartOverlayInstance.data.labels = labels;
                window.chartOverlayInstance.update('none');
            }
            
            // Sync overlay to fetch new zones and swings
            if (typeof syncOverlay === 'function') {
                syncOverlay();
            }
        }, 1000); // Check every second
    } else {
        // Fallback: Poll for range changes
        let lastRange = null;
        setInterval(() => {
            const currentRange = getTradingViewVisibleRange();
            if (currentRange && currentRange.from && currentRange.to) {
                const rangeChanged = !lastRange || 
                    lastRange.from !== currentRange.from ||
                    lastRange.to !== currentRange.to ||
                    lastRange.interval !== currentRange.interval;
                
                if (rangeChanged) {
                    lastRange = currentRange;
                    console.log('🔄 TradingView range changed, updating overlay...');
                    
                    // Update overlay labels
                    if (window.chartOverlayInstance) {
                        const labels = generateTimeLabels(currentRange.from, currentRange.to, currentRange.interval);
                        window.chartOverlayInstance.data.labels = labels;
                        window.chartOverlayInstance.update('none');
                    }
                    
                    // Sync overlay
                    if (typeof syncOverlay === 'function') {
                        syncOverlay();
                    }
                }
            }
        }, 2000); // Poll every 2 seconds
    }
}

/**
 * Cleanup dashboard resources
 */
function destroyDashboard() {
    console.log('🧹 Cleaning up dashboard...');
    
    // Stop overlay syncing
    if (typeof stopSyncOverlay === 'function') {
        stopSyncOverlay();
    }
    
    // Destroy chart overlay
    if (typeof destroyChartOverlay === 'function') {
        destroyChartOverlay();
    }
    
    // Stop TradingView range monitoring
    if (typeof stopMonitoringTradingViewVisibleRange === 'function') {
        stopMonitoringTradingViewVisibleRange();
    }
    
    dashboardInitialized = false;
    console.log('✅ Dashboard cleanup complete');
}

// Make functions available globally
if (typeof window !== 'undefined') {
    window.initDashboard = initDashboard;
    window.destroyDashboard = destroyDashboard;
    window.ensureOverlayAlignment = ensureOverlayAlignment;
}















