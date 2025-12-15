/**
 * TradingView Widget Initialization
 * Creates a TradingView chart widget with BTCUSD (Binance) symbol
 * - Timeframe: 1h by default
 * - Candlestick chart style
 * - Light theme
 * - Toolbar and indicators enabled
 * - Real-time data from TradingView (no backend API required)
 */

let tradingViewWidget = null;

/**
 * Initialize TradingView Widget
 * Places the widget in a div with id "chart-container"
 */
function initTradingView() {
    const container = document.getElementById('chart-container');
    
    if (!container) {
        console.error('Chart container not found. Make sure a div with id="chart-container" exists.');
        // Retry after a short delay in case DOM isn't ready
        setTimeout(initTradingView, 100);
        return;
    }

    // Load TradingView Widget library if not already loaded
    if (typeof TradingView === 'undefined') {
        const script = document.createElement('script');
        script.src = 'https://s3.tradingview.com/tv.js';
        script.onload = () => createTradingViewWidget();
        script.onerror = () => {
            console.error('Failed to load TradingView library');
            container.innerHTML = '<p style="padding: 20px; color: #ef5350;">Failed to load TradingView chart. Please check your internet connection.</p>';
        };
        document.head.appendChild(script);
    } else {
        createTradingViewWidget();
    }
}

/**
 * Create and configure the TradingView Widget
 */
function createTradingViewWidget() {
    const container = document.getElementById('chart-container');
    if (!container || typeof TradingView === 'undefined') {
        return;
    }

    // Clear container
    container.innerHTML = '';

                // Create TradingView Widget
                tradingViewWidget = new TradingView.widget({
                    "autosize": true,
                    "symbol": "BINANCE:BTCUSDT", // Binance BTC/USDT pair
                    "interval": "60", // 1 hour (60 minutes)
                    "timezone": "Etc/UTC",
                    "theme": "light",
                    "style": "1", // Candlestick chart style (1 = candlestick)
                    "locale": "en",
                    "toolbar_bg": "#f1f3f6",
                    "enable_publishing": false,
                    "allow_symbol_change": true,
                    "container_id": "chart-container",
                    "height": "100%",
                    "width": "100%",
                    "hide_side_toolbar": false, // Show toolbar
                    "studies": [], // Empty array - user can add indicators via toolbar
                    "show_popup_button": true,
                    "popup_width": "1000",
                    "popup_height": "650",
                    "no_referral_id": true,
                    "referral_id": "",
                    "support_host": "https://www.tradingview.com",
                    "withdateranges": false, // Disable date ranges
                    "range": "1D", // Default range
                    "save_image": false,
                    "calendar": false,
                    "hide_volume": false, // Show volume
                    "charts_autoresize": false, // Disable auto-resize
                    "handle_scroll": false, // Disable mouse scroll on chart
                    "handle_zoom": false, // Disable zooming
                    "studies_overrides": {},
                    "overrides": {
                        "mainSeriesProperties.candleStyle.upColor": "#26a69a",
                        "mainSeriesProperties.candleStyle.downColor": "#ef5350",
                        "mainSeriesProperties.candleStyle.borderUpColor": "#26a69a",
                        "mainSeriesProperties.candleStyle.borderDownColor": "#ef5350",
                        "mainSeriesProperties.candleStyle.wickUpColor": "#26a69a",
                        "mainSeriesProperties.candleStyle.wickDownColor": "#ef5350"
                    }
                });

    // Store widget reference globally for potential future use
    window.tradingViewWidget = tradingViewWidget;

    // Set up chart ready callback to access chart API (if supported)
    // Note: The TradingView widget may not support onChartReady in all versions
    if (typeof tradingViewWidget.onChartReady === 'function') {
        tradingViewWidget.onChartReady(() => {
            console.log('TradingView Chart is ready');
            
            // Try to get chart API
            try {
                const chart = tradingViewWidget.chart();
                if (chart) {
                    window.tradingViewChart = chart;
                    console.log('Chart API accessible');
                }
            } catch (e) {
                console.log('Chart API not directly accessible:', e.message);
            }
        });
    } else {
        // Widget doesn't support onChartReady - try to access chart API after a delay
        console.log('TradingView widget does not support onChartReady callback');
        setTimeout(() => {
            try {
                if (typeof tradingViewWidget.chart === 'function') {
                    const chart = tradingViewWidget.chart();
                    if (chart) {
                        window.tradingViewChart = chart;
                        console.log('Chart API accessible (delayed)');
                    }
                }
            } catch (e) {
                console.log('Chart API not accessible:', e.message);
            }
        }, 2000); // Wait 2 seconds for widget to initialize
    }

    console.log('TradingView Widget initialized successfully');
    console.log('Symbol: BINANCE:BTCUSDT');
    console.log('Timeframe: 1h');
    console.log('Theme: Light');
    console.log('Chart Style: Candlestick');
}

/**
 * Get TradingView Chart Visible Range and Timeframe
 * Retrieves the current visible range timestamps and interval
 * 
 * @returns {Object|null} Object with { from: <timestamp>, to: <timestamp>, interval: "<interval>" } or null if not available
 */
function getTradingViewVisibleRange() {
    try {
        // Try to access chart API through widget
        let chart = null;
        
        // Method 1: Try widget.chart() if available
        if (window.tradingViewWidget) {
            try {
                chart = window.tradingViewWidget.chart();
            } catch (e) {
                // Chart API might not be available
            }
        }
        
        // Method 2: Try global chart reference
        if (!chart && window.tradingViewChart) {
            chart = window.tradingViewChart;
        }
        
        // Method 3: Try accessing through widget's activeChart
        if (!chart && window.tradingViewWidget && typeof window.tradingViewWidget.activeChart === 'function') {
            try {
                chart = window.tradingViewWidget.activeChart();
            } catch (e) {
                // Not available
            }
        }
        
        if (!chart) {
            // Chart API not accessible - this is normal for TradingView widget
            // Return a mock range based on current time (for overlay initialization)
            const now = Math.floor(Date.now() / 1000);
            const defaultRange = {
                from: now - (24 * 3600), // 24 hours ago
                to: now,
                interval: "60" // Default to 1h
            };
            console.log('Using default visible range (chart API not accessible):', defaultRange);
            return defaultRange;
        }
        
        // Get visible range from time scale
        let visibleRange = null;
        let interval = null;
        
        // Try to get time scale
        if (typeof chart.timeScale === 'function') {
            const timeScale = chart.timeScale();
            
            // Get visible range
            if (typeof timeScale.getVisibleRange === 'function') {
                visibleRange = timeScale.getVisibleRange();
            } else if (typeof timeScale.getVisibleLogicalRange === 'function') {
                // Fallback to logical range if available
                const logicalRange = timeScale.getVisibleLogicalRange();
                if (logicalRange) {
                    // Convert logical range to timestamps if possible
                    // This is a fallback and may not be as accurate
                    visibleRange = {
                        from: logicalRange.from,
                        to: logicalRange.to
                    };
                }
            }
            
            // Get resolution/interval
            if (typeof timeScale.getResolution === 'function') {
                interval = timeScale.getResolution();
            } else if (typeof chart.resolution === 'function') {
                interval = chart.resolution();
            } else if (typeof chart.getResolution === 'function') {
                interval = chart.getResolution();
            }
        }
        
        // Alternative: Try widget methods directly
        if (!interval && window.tradingViewWidget) {
            if (typeof window.tradingViewWidget.getInterval === 'function') {
                interval = window.tradingViewWidget.getInterval();
            } else if (typeof window.tradingViewWidget.interval === 'function') {
                interval = window.tradingViewWidget.interval();
            } else if (window.tradingViewWidget._options && window.tradingViewWidget._options.interval) {
                interval = window.tradingViewWidget._options.interval;
            }
        }
        
        // If we have visible range, return it
        if (visibleRange && visibleRange.from !== undefined && visibleRange.to !== undefined) {
            return {
                from: visibleRange.from,
                to: visibleRange.to,
                interval: interval ? interval.toString() : "60" // Default to 60 (1h) if not found
            };
        }
        
        // If we only have interval, return that with null timestamps
        if (interval) {
            return {
                from: null,
                to: null,
                interval: interval.toString()
            };
        }
        
        return null;
        
    } catch (error) {
        console.error('Error getting TradingView visible range:', error);
        return null;
    }
}

/**
 * Set up dynamic monitoring for visible range changes
 * Polls the chart periodically to detect scroll/zoom changes
 * 
 * @param {Function} callback - Function to call when range changes: callback({ from, to, interval })
 * @param {number} pollInterval - Polling interval in milliseconds (default: 1000)
 * @returns {number} Interval ID that can be used with clearInterval
 */
function monitorTradingViewVisibleRange(callback, pollInterval = 1000) {
    if (typeof callback !== 'function') {
        console.error('monitorTradingViewVisibleRange requires a callback function');
        return null;
    }
    
    let lastRange = null;
    
    const checkRange = () => {
        const currentRange = getTradingViewVisibleRange();
        
        if (currentRange) {
            // Check if range has changed
            const hasChanged = !lastRange || 
                lastRange.from !== currentRange.from ||
                lastRange.to !== currentRange.to ||
                lastRange.interval !== currentRange.interval;
            
            if (hasChanged) {
                lastRange = currentRange;
                callback(currentRange);
            }
        }
    };
    
    // Check immediately
    checkRange();
    
    // Then poll periodically
    const intervalId = setInterval(checkRange, pollInterval);
    
    // Store interval ID for cleanup
    window._tradingViewRangeMonitor = intervalId;
    
    return intervalId;
}

/**
 * Stop monitoring visible range changes
 */
function stopMonitoringTradingViewVisibleRange() {
    if (window._tradingViewRangeMonitor) {
        clearInterval(window._tradingViewRangeMonitor);
        window._tradingViewRangeMonitor = null;
    }
}

// Make functions available globally
if (typeof window !== 'undefined') {
    window.initTradingView = initTradingView;
    window.getTradingViewVisibleRange = getTradingViewVisibleRange;
    window.monitorTradingViewVisibleRange = monitorTradingViewVisibleRange;
    window.stopMonitoringTradingViewVisibleRange = stopMonitoringTradingViewVisibleRange;
}

