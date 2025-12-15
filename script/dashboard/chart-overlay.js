/**
 * Chart Overlay for TradingView Widget
 * Creates a transparent Chart.js overlay on top of TradingView widget
 * Used for rendering zones and swings that align with TradingView timestamps
 */

let chartOverlay = null;
let chartOverlayCanvas = null;
let chartOverlayInstance = null;

/**
 * Initialize Chart.js overlay on top of TradingView widget
 * Creates a transparent canvas that matches TradingView's visible range
 */
function initChartOverlay() {
    try {
        const chartContainer = document.getElementById('chart-container');
        if (!chartContainer) {
            console.error('Chart container not found');
            setTimeout(initChartOverlay, 100);
            return;
        }

        // Remove existing overlay if present
        if (chartOverlay) {
            chartOverlay.remove();
        }

        // Ensure chart container has position: relative for absolute positioning
        const containerStyle = window.getComputedStyle(chartContainer);
        if (containerStyle.position === 'static') {
            chartContainer.style.position = 'relative';
        }

        // Remove existing overlay if present
        const existingOverlay = document.getElementById('chart-overlay');
        if (existingOverlay) {
            existingOverlay.remove();
        }

        // Create overlay container div
        chartOverlay = document.createElement('div');
        chartOverlay.id = 'chart-overlay';
        // Styles are handled by CSS, but set inline as backup
        chartOverlay.style.cssText = `
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            pointer-events: none;
            z-index: 10;
            background: transparent;
        `;

        // Create canvas element for Chart.js
        chartOverlayCanvas = document.createElement('canvas');
        chartOverlayCanvas.id = 'chart-overlay-canvas';
        // Canvas should cover same width and height as chart
        chartOverlayCanvas.style.cssText = `
            width: 100%;
            height: 100%;
            pointer-events: none;
            display: block;
        `;

        // Append canvas to overlay container
        chartOverlay.appendChild(chartOverlayCanvas);
        
        // Append overlay to chart container (above TradingView iframe)
        chartContainer.appendChild(chartOverlay);

        console.log('✅ Canvas overlay created:', {
            container: chartContainer.id,
            overlay: chartOverlay.id,
            canvas: chartOverlayCanvas.id,
            width: chartContainer.offsetWidth,
            height: chartContainer.offsetHeight
        });

        // Wait for TradingView widget to be ready and get visible range
        waitForTradingViewAndInitChart();

    } catch (error) {
        console.error('Error initializing chart overlay:', error);
    }
}

/**
 * Wait for TradingView widget to be ready, then initialize Chart.js
 */
function waitForTradingViewAndInitChart() {
    // Check if TradingView widget is available
    if (!window.tradingViewWidget) {
        // Retry after a short delay
        setTimeout(waitForTradingViewAndInitChart, 500);
        return;
    }

    // Get visible range from TradingView
    const visibleRange = getTradingViewVisibleRange();
    
    if (!visibleRange || !visibleRange.from || !visibleRange.to) {
        // If range not available yet, wait and retry
        setTimeout(waitForTradingViewAndInitChart, 500);
        return;
    }

    // Initialize Chart.js
    initializeChartJS(visibleRange);
}

/**
 * Initialize Chart.js with TradingView visible range
 * 
 * @param {Object} visibleRange - Object with from, to, and interval timestamps
 */
function initializeChartJS(visibleRange) {
    try {
        // Load Chart.js library if not already loaded
        if (typeof Chart === 'undefined') {
            const script = document.createElement('script');
            script.src = 'https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js';
            script.onload = () => createChartJSInstance(visibleRange);
            script.onerror = () => {
                console.error('Failed to load Chart.js library');
            };
            document.head.appendChild(script);
        } else {
            createChartJSInstance(visibleRange);
        }
    } catch (error) {
        console.error('Error initializing Chart.js:', error);
    }
}

/**
 * Create Chart.js instance with transparent background
 * 
 * @param {Object} visibleRange - Object with from, to, and interval timestamps
 */
function createChartJSInstance(visibleRange) {
    if (!chartOverlayCanvas) {
        console.error('Chart overlay canvas not found');
        return;
    }

    const ctx = chartOverlayCanvas.getContext('2d');

    // Destroy existing chart if present
    if (chartOverlayInstance) {
        chartOverlayInstance.destroy();
    }

    // Generate time labels from visible range
    const labels = generateTimeLabels(visibleRange.from, visibleRange.to, visibleRange.interval);

    // Get price range from TradingView for Y-axis scaling
    // For now, use a default range - will be updated when zones/swings are rendered
    const defaultPriceMin = 60000; // Default min price (BTCUSD)
    const defaultPriceMax = 66000; // Default max price (BTCUSD)
    
    // Create Chart.js instance with transparent background
    // Using 'line' mode for zones and swings
    chartOverlayInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels, // X-axis: time labels matching TradingView
            datasets: [] // Empty initially - zones and swings will be added later
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            
            // Disable animations (static chart)
            animation: {
                duration: 0 // No animation
            },
            transitions: {
                active: {
                    animation: {
                        duration: 0
                    }
                }
            },
            
            // Disable all interactions
            interaction: {
                intersect: false,
                mode: 'index'
            },
            onHover: () => {}, // Disable hover
            onClick: () => {}, // Disable click
            
            // Disable plugins
            plugins: {
                legend: {
                    display: false // No legend
                },
                tooltip: {
                    enabled: false // No tooltips
                },
                zoom: {
                    enabled: false // No zoom
                },
                pan: {
                    enabled: false // No pan
                }
            },
            
            // Configure scales
            scales: {
                x: {
                    type: 'category', // Use category for time labels
                    display: false, // Hide X-axis (TradingView handles this)
                    grid: {
                        display: false // No grid lines
                    },
                    ticks: {
                        display: false // No tick labels
                    },
                    border: {
                        display: false // No axis line
                    }
                },
                y: {
                    type: 'linear',
                    display: false, // Hide Y-axis (TradingView handles this)
                    grid: {
                        display: false // No grid lines
                    },
                    ticks: {
                        display: false // No tick labels
                    },
                    border: {
                        display: false // No axis line
                    },
                    // Match TradingView price scale
                    min: defaultPriceMin,
                    max: defaultPriceMax,
                    // Reverse: false (price goes up, chart goes up - normal)
                    reverse: false
                }
            },
            
            // Configure elements
            elements: {
                point: {
                    radius: 0, // Default point radius (will be overridden for swings)
                    hoverRadius: 0
                },
                line: {
                    borderWidth: 0, // Default line width (will be overridden for zones)
                    tension: 0 // No curve
                }
            },
            
            // Make chart background transparent
            backgroundColor: 'transparent',
            
            // Disable all chart interactions
            events: [] // No events
        }
    });

    console.log('Chart.js overlay initialized');
    console.log('Visible range:', {
        from: new Date(visibleRange.from * 1000).toLocaleString(),
        to: new Date(visibleRange.to * 1000).toLocaleString(),
        interval: visibleRange.interval
    });

    // Store chart instance globally for later use
    window.chartOverlayInstance = chartOverlayInstance;
    
    // Test with mock zones (for BTCUSD price range)
    setTimeout(() => {
        testDrawZones();
    }, 500); // Wait a bit for chart to be fully ready
    
    // Start syncing overlay after chart is ready
    setTimeout(() => {
        if (typeof startSyncOverlay === 'function') {
            startSyncOverlay();
        }
        
        // Ensure overlay stays aligned with TradingView
        if (typeof ensureOverlayAlignment === 'function') {
            ensureOverlayAlignment();
        }
    }, 1000); // Wait 1 second for chart to fully initialize
}

/**
 * Generate time labels matching TradingView visible range
 * 
 * @param {number} fromTime - Start timestamp (Unix seconds)
 * @param {number} toTime - End timestamp (Unix seconds)
 * @param {string} interval - Chart interval (e.g., "60" for 1h)
 * @returns {Array} Array of time label strings
 */
function generateTimeLabels(fromTime, toTime, interval) {
    const labels = [];
    const intervalSeconds = parseIntervalToSeconds(interval);
    
    // Start from the beginning of the range
    let currentTime = fromTime;
    
    // Generate labels for each interval
    while (currentTime <= toTime) {
        const date = new Date(currentTime * 1000);
        // Format as date string (Chart.js will use this for positioning)
        labels.push(date.toISOString());
        currentTime += intervalSeconds;
    }
    
    return labels;
}

/**
 * Parse TradingView interval string to seconds
 * 
 * @param {string} interval - Interval string (e.g., "60", "240", "D")
 * @returns {number} Interval in seconds
 */
function parseIntervalToSeconds(interval) {
    const intervalMap = {
        "1": 60,        // 1 minute
        "3": 180,       // 3 minutes
        "5": 300,       // 5 minutes
        "15": 900,      // 15 minutes
        "30": 1800,     // 30 minutes
        "60": 3600,     // 1 hour
        "240": 14400,   // 4 hours
        "D": 86400,     // 1 day
        "W": 604800,    // 1 week
        "M": 2592000    // 1 month (approx)
    };
    
    return intervalMap[interval] || 3600; // Default to 1 hour
}

/**
 * Update chart overlay when TradingView visible range changes
 */
function updateChartOverlay() {
    const visibleRange = getTradingViewVisibleRange();
    
    if (!visibleRange || !visibleRange.from || !visibleRange.to) {
        return;
    }

    if (!chartOverlayInstance) {
        // Chart not initialized yet, initialize it
        initializeChartJS(visibleRange);
        return;
    }

    // Update labels
    const labels = generateTimeLabels(visibleRange.from, visibleRange.to, visibleRange.interval);
    chartOverlayInstance.data.labels = labels;
    
    // Update chart
    chartOverlayInstance.update('none');
}

/**
 * Destroy chart overlay
 */
function destroyChartOverlay() {
    if (chartOverlayInstance) {
        chartOverlayInstance.destroy();
        chartOverlayInstance = null;
    }
    
    if (chartOverlay) {
        chartOverlay.remove();
        chartOverlay = null;
    }
    
    chartOverlayCanvas = null;
    window.chartOverlayInstance = null;
}

/**
 * Draw a single zone on the chart overlay
 * Draws a filled area from topPrice to bottomPrice across the entire chart width
 * 
 * @param {Chart} chartInstance - Chart.js chart instance
 * @param {number} topPrice - Top price of the zone
 * @param {number} bottomPrice - Bottom price of the zone
 * @param {string} color - Optional color (default: 'rgba(255, 0, 0, 0.2)')
 * @returns {Object} - The dataset objects that were added to the chart
 */
function drawZone(chartInstance, topPrice, bottomPrice, color = 'rgba(255, 0, 0, 0.2)') {
    if (!chartInstance) {
        console.error('Invalid chart instance');
        return null;
    }

    if (topPrice === undefined || bottomPrice === undefined) {
        console.error('topPrice and bottomPrice are required');
        return null;
    }

    // Ensure topPrice is greater than bottomPrice
    const high = Math.max(topPrice, bottomPrice);
    const low = Math.min(topPrice, bottomPrice);

    // Get chart labels (time labels)
    const labels = chartInstance.data.labels;
    if (!labels || labels.length === 0) {
        console.error('Chart has no labels');
        return null;
    }

    // Create data arrays - fill entire chart width
    // High data: array of high price values for all labels
    const highData = labels.map(() => high);
    // Low data: array of low price values for all labels
    const lowData = labels.map(() => low);

    // Create low dataset (baseline) - add first
    const zoneLowDataset = {
        label: `Zone Low ${low}`,
        data: lowData,
        borderColor: 'transparent',
        backgroundColor: 'transparent',
        fill: false,
        pointRadius: 0,
        pointHoverRadius: 0,
        borderWidth: 0,
        tension: 0,
        stepped: false,
    };

    // Create high dataset (top) - fills to previous dataset (low)
    const zoneHighDataset = {
        label: `Zone High ${high}`,
        data: highData,
        borderColor: 'transparent',
        backgroundColor: color,
        fill: '-1', // Fill to previous dataset (low dataset)
        pointRadius: 0,
        pointHoverRadius: 0,
        borderWidth: 0,
        tension: 0,
        stepped: false,
    };

    // Add both datasets to chart (low first, then high - so high fills to low)
    chartInstance.data.datasets.push(zoneLowDataset);
    chartInstance.data.datasets.push(zoneHighDataset);
    
    // Update chart to render the zone (no animation)
    chartInstance.update('none');

    console.log(`✅ Zone drawn: ${low.toFixed(2)} - ${high.toFixed(2)}`);

    return { high: zoneHighDataset, low: zoneLowDataset };
}

/**
 * Render zones on Chart.js overlay
 * Uses area fills to draw zones between low and high prices
 * 
 * @param {Chart} chartInstance - Chart.js instance
 * @param {Array} zones - Array of zone objects with fromTime, toTime, high, low, color
 */
function renderZones(chartInstance, zones) {
    if (!chartInstance || !zones || !Array.isArray(zones)) {
        console.error('Invalid chart instance or zones array');
        return;
    }

    if (zones.length === 0) {
        console.log('No zones to render');
        return;
    }

    // Get chart labels (time strings)
    const labels = chartInstance.data.labels;
    if (!labels || labels.length === 0) {
        console.error('Chart has no labels');
        return;
    }

    // Clear existing zone datasets (if any)
    // Remove datasets that start with "Zone"
    chartInstance.data.datasets = chartInstance.data.datasets.filter(
        dataset => !dataset.label || !dataset.label.startsWith('Zone')
    );

    // Render each zone
    zones.forEach((zone, index) => {
        if (!zone.fromTime || !zone.toTime || zone.high === undefined || zone.low === undefined) {
            console.warn(`Zone ${index} missing required properties, skipping`);
            return;
        }

        // Create zone data arrays using existing logic
        const highData = createZoneDataArray(labels, zone.fromTime, zone.toTime, zone.high);
        const lowData = createZoneDataArray(labels, zone.fromTime, zone.toTime, zone.low);

        // Debug: Check if zone data has valid values
        const highDataCount = highData.filter(v => v !== null).length;
        const lowDataCount = lowData.filter(v => v !== null).length;
        console.log(`🔍 Zone ${index + 1} Debug:`, {
            fromTime: new Date(zone.fromTime * 1000).toLocaleString(),
            toTime: new Date(zone.toTime * 1000).toLocaleString(),
            high: zone.high,
            low: zone.low,
            color: zone.color,
            highDataPoints: highDataCount,
            lowDataPoints: lowDataCount,
            totalLabels: labels.length
        });

        // Store current dataset count for fill reference
        const currentDatasetCount = chartInstance.data.datasets.length;

        // Create low dataset (baseline) - add first
        const zoneLowDataset = {
            label: `Zone Low ${zone.fromTime}`,
            data: lowData,
            borderColor: 'transparent',
            backgroundColor: 'transparent',
            fill: false,
            pointRadius: 0,
            pointHoverRadius: 0,
            borderWidth: 0,
            tension: 0,
            stepped: false,
        };

        // Create high dataset (top) - fills to previous dataset (low)
        const zoneHighDataset = {
            label: `Zone High ${zone.fromTime}`,
            data: highData,
            borderColor: 'transparent',
            backgroundColor: zone.color || 'rgba(255, 0, 0, 0.2)',
            fill: '-1', // Fill to previous dataset (low dataset)
            pointRadius: 0,
            pointHoverRadius: 0,
            borderWidth: 0,
            tension: 0,
            stepped: false,
        };

        // Add both datasets (low first, then high)
        chartInstance.data.datasets.push(zoneLowDataset);
        chartInstance.data.datasets.push(zoneHighDataset);
        
        console.log(`  ✅ Zone ${index + 1} datasets added (Low + High with fill: '-1')`);
    });

    // Update chart to render zones
    chartInstance.update('none');

    // Debug: Verify datasets were added
    const zoneDatasets = chartInstance.data.datasets.filter(
        ds => ds.label && (ds.label.startsWith('Zone Low') || ds.label.startsWith('Zone High'))
    );
    console.log(`✅ Rendered ${zones.length} zones on chart overlay`);
    console.log(`📊 Total zone datasets: ${zoneDatasets.length} (expected: ${zones.length * 2})`);
    console.log(`📊 Total chart datasets: ${chartInstance.data.datasets.length}`);
    
    // Debug: Check if fill property is set correctly
    zoneDatasets.forEach((ds, idx) => {
        if (ds.label.startsWith('Zone High')) {
            console.log(`  🔍 Dataset "${ds.label}": fill=${ds.fill}, backgroundColor=${ds.backgroundColor}`);
        }
    });
}

/**
 * Create zone data array aligned with chart labels
 * Uses the same logic as zones.js but adapted for time-based labels
 * 
 * @param {Array} labels - Chart labels (ISO date strings)
 * @param {number} fromTime - Unix timestamp (seconds) - zone start
 * @param {number} toTime - Unix timestamp (seconds) - zone end
 * @param {number} price - Price value to use for this dataset
 * @returns {Array} - Data array with price values where zone exists, null elsewhere
 */
function createZoneDataArray(labels, fromTime, toTime, price) {
    const fromDate = new Date(fromTime * 1000);
    const toDate = new Date(toTime * 1000);
    
    return labels.map((label) => {
        // Parse label (ISO date string) to get timestamp
        const labelDate = new Date(label);
        
        // Check if this label falls within the zone time range
        if (labelDate >= fromDate && labelDate <= toDate) {
            return price;
        }
        return null;
    });
}

/**
 * Render swing points on Chart.js overlay
 * Renders swing highs and lows as colored points aligned with chart timestamps
 * 
 * @param {Chart} chartInstance - Chart.js instance
 * @param {Array} swings - Array of swing objects with timestamp, price, type
 */
function renderSwings(chartInstance, swings) {
    if (!chartInstance || !swings || !Array.isArray(swings)) {
        console.error('Invalid chart instance or swings array');
        return;
    }

    if (swings.length === 0) {
        console.log('No swings to render');
        return;
    }

    // Get chart labels (ISO date strings)
    const labels = chartInstance.data.labels;
    if (!labels || labels.length === 0) {
        console.error('Chart has no labels');
        return;
    }

    // Clear existing swing datasets (if any)
    // Remove datasets that start with "Swing"
    chartInstance.data.datasets = chartInstance.data.datasets.filter(
        dataset => !dataset.label || !dataset.label.startsWith('Swing')
    );

    // Separate swings by type
    const swingHighs = swings.filter(swing => swing.type === 'high');
    const swingLows = swings.filter(swing => swing.type === 'low');

    // Create data arrays aligned with chart labels
    const highsData = createSwingDataArray(labels, swingHighs);
    const lowsData = createSwingDataArray(labels, swingLows);

    // Add swing highs dataset (red points)
    if (swingHighs.length > 0) {
        chartInstance.data.datasets.push({
            label: 'Swing Highs',
            data: highsData,
            borderColor: 'rgb(255, 0, 0)', // Red
            backgroundColor: 'rgba(255, 0, 0, 0.6)', // Semi-transparent red
            pointRadius: 5,
            pointHoverRadius: 7,
            pointBorderWidth: 2,
            pointBorderColor: 'rgb(255, 0, 0)',
            showLine: false, // Only show points, no line
            pointStyle: 'circle',
            tension: 0,
        });
    }

    // Add swing lows dataset (green points)
    if (swingLows.length > 0) {
        chartInstance.data.datasets.push({
            label: 'Swing Lows',
            data: lowsData,
            borderColor: 'rgb(0, 255, 0)', // Green
            backgroundColor: 'rgba(0, 255, 0, 0.6)', // Semi-transparent green
            pointRadius: 5,
            pointHoverRadius: 7,
            pointBorderWidth: 2,
            pointBorderColor: 'rgb(0, 255, 0)',
            showLine: false, // Only show points, no line
            pointStyle: 'circle',
            tension: 0,
        });
    }

    // Update chart to render swings
    chartInstance.update('none');

    console.log(`✅ Rendered ${swingHighs.length} swing highs and ${swingLows.length} swing lows on chart overlay`);
}

/**
 * Create swing data array aligned with chart labels
 * Matches swing timestamps to chart label timestamps
 * 
 * @param {Array} labels - Chart labels (ISO date strings)
 * @param {Array} swings - Array of swing objects with timestamp and price
 * @returns {Array} - Data array with price values where swings exist, null elsewhere
 */
function createSwingDataArray(labels, swings) {
    return labels.map((label) => {
        // Parse label (ISO date string) to get timestamp
        const labelDate = new Date(label);
        const labelTimestamp = Math.floor(labelDate.getTime() / 1000); // Convert to Unix seconds
        
        // Find swing that matches this timestamp (within 30 seconds tolerance)
        const swing = swings.find(s => {
            const swingTimestamp = typeof s.timestamp === 'number' ? s.timestamp : 
                                  new Date(s.timestamp).getTime() / 1000;
            return Math.abs(swingTimestamp - labelTimestamp) < 30; // 30 second tolerance
        });
        
        return swing ? swing.price : null;
    });
}

let syncOverlayInterval = null;
let lastVisibleRange = null;

/**
 * Update Chart.js Y-axis to match TradingView price scale
 * Calculates min/max from zones and swings data
 * 
 * @param {Array} zones - Array of zones (for price range calculation)
 * @param {Array} swings - Array of swings (for price range calculation)
 */
function updateChartPriceScale(zones, swings) {
    if (!window.chartOverlayInstance) {
        return;
    }

    // Collect all price values from zones and swings
    const prices = [];
    
    if (zones && zones.length > 0) {
        zones.forEach(zone => {
            if (zone.high !== undefined && zone.high !== null) prices.push(zone.high);
            if (zone.low !== undefined && zone.low !== null) prices.push(zone.low);
        });
    }
    
    if (swings && swings.length > 0) {
        swings.forEach(swing => {
            if (swing.price !== undefined && swing.price !== null) prices.push(swing.price);
        });
    }
    
    if (prices.length === 0) {
        // No data, keep default range
        return;
    }
    
    // Calculate price range with padding
    const minPrice = Math.min(...prices);
    const maxPrice = Math.max(...prices);
    const priceRange = maxPrice - minPrice;
    const padding = priceRange * 0.1; // 10% padding on each side
    
    // Update Y-axis scale
    const yScale = window.chartOverlayInstance.scales.y;
    if (yScale) {
        yScale.options.min = minPrice - padding;
        yScale.options.max = maxPrice + padding;
        // Update chart without animation
        window.chartOverlayInstance.update('none');
        
        console.log(`📊 Updated Y-axis scale: ${(minPrice - padding).toFixed(2)} - ${(maxPrice + padding).toFixed(2)}`);
    }
}

/**
 * Sync overlay with TradingView visible range and backend data
 * Fetches zones and swings from backend and renders them on the overlay
 * Automatically repeats every 2 seconds or when visible range changes
 */
function syncOverlay() {
    // Check if chart overlay is initialized
    if (!window.chartOverlayInstance) {
        console.warn('Chart overlay not initialized yet');
        return;
    }

    // Get current visible range from TradingView
    const visibleRange = getTradingViewVisibleRange();
    
    if (!visibleRange || !visibleRange.from || !visibleRange.to) {
        console.warn('Could not get TradingView visible range');
        return;
    }

    // Check if visible range has changed
    const rangeChanged = !lastVisibleRange || 
        lastVisibleRange.from !== visibleRange.from ||
        lastVisibleRange.to !== visibleRange.to ||
        lastVisibleRange.interval !== visibleRange.interval;

    // Update last known range
    lastVisibleRange = {
        from: visibleRange.from,
        to: visibleRange.to,
        interval: visibleRange.interval
    };

    // Get symbol from TradingView widget (default to BTCUSD if not available)
    let symbol = 'BTCUSD';
    if (window.tradingViewWidget) {
        try {
            // Try to get symbol from widget
            if (typeof window.tradingViewWidget.getSymbol === 'function') {
                const widgetSymbol = window.tradingViewWidget.getSymbol();
                if (widgetSymbol) {
                    // Clean symbol (remove exchange prefix)
                    symbol = widgetSymbol.replace(/^[A-Z]+:/, '').toUpperCase();
                }
            } else if (window.tradingViewWidget._options && window.tradingViewWidget._options.symbol) {
                const widgetSymbol = window.tradingViewWidget._options.symbol;
                symbol = widgetSymbol.replace(/^[A-Z]+:/, '').toUpperCase();
            }
        } catch (e) {
            console.log('Could not get symbol from widget, using default:', symbol);
        }
    }

    // Fetch zones and swings from backend
    fetchZonesAndSwings(symbol, visibleRange.from, visibleRange.to, visibleRange.interval);
}

/**
 * Fetch zones and swings from backend API
 * 
 * @param {string} symbol - Trading symbol
 * @param {number} fromTime - Start timestamp (Unix seconds)
 * @param {number} toTime - End timestamp (Unix seconds)
 * @param {string} interval - Chart interval
 */
async function fetchZonesAndSwings(symbol, fromTime, toTime, interval) {
    // Check if chart overlay is initialized
    if (!window.chartOverlayInstance) {
        console.warn('⚠️ Chart overlay not initialized, skipping zone fetch');
        return;
    }

    // Validate timestamps
    if (!fromTime || !toTime || fromTime >= toTime) {
        console.warn('⚠️ Invalid time range for zones fetch:', { fromTime, toTime });
        return;
    }

    try {
        const url = `http://localhost:8000/api/zones?symbol=${encodeURIComponent(symbol)}&from=${fromTime}&to=${toTime}&interval=${encodeURIComponent(interval)}`;
        
        console.log('🔄 Fetching zones and swings:', { 
            symbol, 
            fromTime: new Date(fromTime * 1000).toLocaleString(), 
            toTime: new Date(toTime * 1000).toLocaleString(), 
            interval 
        });
        
        // Add timeout to fetch request (10 seconds)
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 10000);
        
        let response;
        try {
            response = await fetch(url, {
                signal: controller.signal,
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                }
            });
        } catch (fetchError) {
            clearTimeout(timeoutId);
            if (fetchError.name === 'AbortError') {
                throw new Error('Request timeout: Backend server did not respond within 10 seconds');
            }
            throw fetchError;
        }
        clearTimeout(timeoutId);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status} - ${response.statusText}`);
        }
        
        const data = await response.json();
        
        // Validate response data
        if (!data || typeof data !== 'object') {
            throw new Error('Invalid response format from backend');
        }
        
        console.log('✅ Received zones and swings:', {
            zones: data.zones?.length || 0,
            swings: data.swings?.length || 0
        });
        
        // Update chart overlay labels if range changed
        if (window.chartOverlayInstance && lastVisibleRange) {
            const labels = generateTimeLabels(lastVisibleRange.from, lastVisibleRange.to, lastVisibleRange.interval);
            window.chartOverlayInstance.data.labels = labels;
        }
        
        // Update Y-axis price scale to match TradingView (based on zones and swings)
        updateChartPriceScale(data.zones, data.swings);
        
        // Render zones
        if (data.zones && Array.isArray(data.zones) && data.zones.length > 0) {
            renderZones(window.chartOverlayInstance, data.zones);
            console.log(`✅ Rendered ${data.zones.length} zones`);
        } else {
            console.log('ℹ️ No zones to render');
        }
        
        // Render swings
        if (data.swings && Array.isArray(data.swings) && data.swings.length > 0) {
            renderSwings(window.chartOverlayInstance, data.swings);
            console.log(`✅ Rendered ${data.swings.length} swings`);
        } else {
            console.log('ℹ️ No swings to render');
        }
        
    } catch (error) {
        // More detailed error handling
        let errorMessage = 'Unknown error';
        let errorDetails = '';
        
        if (error instanceof TypeError && error.message.includes('Failed to fetch')) {
            errorMessage = 'Failed to connect to backend server';
            errorDetails = `
💡 Troubleshooting:
1. Make sure the backend server is running
   - Open terminal and run: python backend/main.py
   - Or: uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
2. Check if the server is accessible:
   - Open http://localhost:8000/api/health in your browser
3. Check browser console for CORS errors
4. Verify the backend is listening on port 8000`;
        } else if (error.message) {
            errorMessage = error.message;
        }
        
        console.error('❌ Error fetching zones and swings:', errorMessage);
        if (errorDetails) {
            console.log(errorDetails);
        }
        
        // Don't break the overlay - just log the error
        // The overlay will continue to work, just without zones/swings
        console.log('ℹ️ Chart overlay will continue without zones/swings data');
    }
}

/**
 * Start automatic syncing of overlay
 * Syncs every 2 seconds and when visible range changes
 */
function startSyncOverlay() {
    // Stop existing sync if running
    stopSyncOverlay();
    
    // Sync immediately
    syncOverlay();
    
    // Set up interval to sync every 2 seconds
    syncOverlayInterval = setInterval(() => {
        syncOverlay();
    }, 2000);
    
    // Also monitor for visible range changes
    if (typeof monitorTradingViewVisibleRange === 'function') {
        monitorTradingViewVisibleRange((range) => {
            console.log('📊 Visible range changed, syncing overlay...');
            syncOverlay();
        }, 1000); // Check every second for range changes
    }
    
    console.log('✅ Started overlay sync (every 2 seconds)');
}

/**
 * Stop automatic syncing of overlay
 */
function stopSyncOverlay() {
    if (syncOverlayInterval) {
        clearInterval(syncOverlayInterval);
        syncOverlayInterval = null;
    }
    
    if (typeof stopMonitoringTradingViewVisibleRange === 'function') {
        stopMonitoringTradingViewVisibleRange();
    }
    
    console.log('⏹️ Stopped overlay sync');
}

/**
 * Sync Chart.js Y-axis with TradingView's visible price range
 * Attempts to match the price scale by using TradingView's current price or default range
 */
function syncYAxisWithTradingView() {
    if (!window.chartOverlayInstance) {
        return;
    }

    const yScale = window.chartOverlayInstance.scales.y;
    if (!yScale) {
        return;
    }

    // Try to get current price from TradingView widget or use a reasonable default
    // Since TradingView widget doesn't expose price scale directly, we'll use the zone prices
    // to determine the scale, or use a default BTCUSD range
    const defaultMin = 60000;
    const defaultMax = 70000;
    
    // Check if we have zone data that can help determine the scale
    const zoneDatasets = window.chartOverlayInstance.data.datasets.filter(
        ds => ds.label && (ds.label.startsWith('Zone Low') || ds.label.startsWith('Zone High'))
    );
    
    if (zoneDatasets.length > 0) {
        // Extract prices from zone datasets
        const prices = [];
        zoneDatasets.forEach(ds => {
            if (ds.data && Array.isArray(ds.data)) {
                ds.data.forEach(price => {
                    if (price !== null && price !== undefined) {
                        prices.push(price);
                    }
                });
            }
        });
        
        if (prices.length > 0) {
            const minPrice = Math.min(...prices);
            const maxPrice = Math.max(...prices);
            const range = maxPrice - minPrice;
            const padding = range * 0.1; // 10% padding
            
            yScale.options.min = minPrice - padding;
            yScale.options.max = maxPrice + padding;
            window.chartOverlayInstance.update('none');
            console.log(`📊 Synced Y-axis with zone prices: ${(minPrice - padding).toFixed(2)} - ${(maxPrice + padding).toFixed(2)}`);
            return;
        }
    }
    
    // Fallback: Use default range (will be updated when zones are rendered)
    yScale.options.min = defaultMin;
    yScale.options.max = defaultMax;
    window.chartOverlayInstance.update('none');
    console.log(`📊 Using default Y-axis range: ${defaultMin} - ${defaultMax}`);
}

/**
 * Test function to draw mock zones on the chart
 * Tests the drawZone function with specific price points
 */
function testDrawZones() {
    if (!window.chartOverlayInstance) {
        console.warn('⚠️ Chart overlay not initialized yet, cannot test zones');
        console.log('💡 Wait for the chart to load, then try again');
        return;
    }

    console.log('🧪 Testing drawZone function with specific price points...');
    console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');

    // Define specific price points for the zone
    const zoneHigh = 90500;  // Top of the zone (high fill)
    const zoneLow = 89500;   // Bottom of the zone (baseline)

    // Draw the zone first
    console.log('\n🎯 Test Zone: Supply zone (red)');
    console.log(`   Top (high fill): ${zoneHigh.toFixed(2)}, Bottom (baseline): ${zoneLow.toFixed(2)}`);
    
    // Test Zone: Supply zone (red) at specific price points
    const zone1 = drawZone(
        window.chartOverlayInstance,
        zoneHigh,      // topPrice (90500)
        zoneLow,       // bottomPrice (89500)
        'rgba(255, 0, 0, 0.2)' // red color for supply
    );

    if (zone1) {
        console.log('   ✅ Zone drawn successfully');
        console.log(`   📦 Returned:`, zone1);
    } else {
        console.error('   ❌ Zone failed to draw');
        return;
    }

    // After drawing the zone, sync Y-axis to match the zone prices
    // This ensures the zone is visible and aligned with TradingView's price scale
    syncYAxisWithTradingView();

    // Verify datasets were added
    const totalDatasets = window.chartOverlayInstance.data.datasets.length;
    const zoneDatasets = window.chartOverlayInstance.data.datasets.filter(
        ds => ds.label && (ds.label.startsWith('Zone Low') || ds.label.startsWith('Zone High'))
    );

    console.log('\n📊 Test Results:');
    console.log(`   Total datasets: ${totalDatasets}`);
    console.log(`   Zone datasets: ${zoneDatasets.length} (expected: 2 = 1 zone × 2 datasets)`);
    
    if (zoneDatasets.length === 2) {
        console.log('   ✅ Zone datasets created correctly');
    } else {
        console.warn(`   ⚠️ Expected 2 zone datasets, got ${zoneDatasets.length}`);
    }

    console.log('\n✅ Test completed!');
    console.log('💡 Check the chart overlay to see the filled zones');
    console.log('💡 You can also test manually:');
    console.log('   drawZone(window.chartOverlayInstance, 65000, 64500, "rgba(255, 0, 0, 0.2)")');
    
    return {
        zone1,
        zone2,
        zone3,
        totalDatasets,
        zoneDatasets: zoneDatasets.length
    };
}

/**
 * Debug helper function to inspect zone rendering
 * Call this from browser console: checkZoneRendering()
 */
function checkZoneRendering() {
    if (!window.chartOverlayInstance) {
        console.error('❌ Chart overlay not initialized');
        return;
    }

    const chart = window.chartOverlayInstance;
    const zoneDatasets = chart.data.datasets.filter(
        ds => ds.label && (ds.label.startsWith('Zone Low') || ds.label.startsWith('Zone High'))
    );

    console.log('🔍 Zone Rendering Check:');
    console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
    console.log(`Total datasets: ${chart.data.datasets.length}`);
    console.log(`Zone datasets: ${zoneDatasets.length}`);
    console.log(`Chart labels: ${chart.data.labels.length}`);
    
    if (zoneDatasets.length === 0) {
        console.warn('⚠️ No zone datasets found!');
        return;
    }

    // Group by zone (Low + High pairs)
    const zones = [];
    for (let i = 0; i < zoneDatasets.length; i += 2) {
        const lowDs = zoneDatasets[i];
        const highDs = zoneDatasets[i + 1];
        
        if (lowDs && highDs) {
            const lowDataCount = lowDs.data.filter(v => v !== null).length;
            const highDataCount = highDs.data.filter(v => v !== null).length;
            
            zones.push({
                label: lowDs.label.replace('Zone Low ', ''),
                lowDataset: {
                    label: lowDs.label,
                    dataPoints: lowDataCount,
                    fill: lowDs.fill,
                    backgroundColor: lowDs.backgroundColor
                },
                highDataset: {
                    label: highDs.label,
                    dataPoints: highDataCount,
                    fill: highDs.fill,
                    backgroundColor: highDs.backgroundColor
                }
            });
        }
    }

    console.log('\n📊 Zone Details:');
    zones.forEach((zone, idx) => {
        console.log(`\nZone ${idx + 1}:`);
        console.log(`  Low: ${zone.lowDataset.label}`);
        console.log(`    - Data points: ${zone.lowDataset.dataPoints}`);
        console.log(`    - Fill: ${zone.lowDataset.fill}`);
        console.log(`  High: ${zone.highDataset.label}`);
        console.log(`    - Data points: ${zone.highDataset.dataPoints}`);
        console.log(`    - Fill: ${zone.highDataset.fill} (should be '-1')`);
        console.log(`    - Background color: ${zone.highDataset.backgroundColor}`);
    });

    // Check Y-axis scale
    const yScale = chart.scales.y;
    if (yScale) {
        console.log('\n📏 Y-Axis Scale:');
        console.log(`  Min: ${yScale.min}`);
        console.log(`  Max: ${yScale.max}`);
    }

    // Visual check suggestion
    console.log('\n💡 Visual Check:');
    console.log('  - Open browser DevTools (F12)');
    console.log('  - Go to Elements tab');
    console.log('  - Find #chart-overlay-canvas');
    console.log('  - Check if filled areas are visible');
    console.log('  - Try: document.getElementById("chart-overlay-canvas")');
    
    return {
        totalDatasets: chart.data.datasets.length,
        zoneDatasets: zoneDatasets.length,
        zones: zones,
        yScale: yScale ? { min: yScale.min, max: yScale.max } : null
    };
}

/**
 * Draw zone using TradingView Lightweight Charts API (alternative implementation)
 * This is a cleaner approach using addAreaSeries with baseline support
 * 
 * @param {Object} chart - Lightweight Charts chart instance
 * @param {Object} zone - Zone object with fromTime, toTime, high, low, color
 * @returns {Object} The area series instance
 * 
 * Example usage:
 *   const zoneSeries = drawZoneLightweightCharts(lightweightChart, {
 *     fromTime: 1234567890,
 *     toTime: 1234567900,
 *     high: 65000,
 *     low: 64500,
 *     color: 'rgba(255, 0, 0, 0.2)'
 *   });
 */
function drawZoneLightweightCharts(chart, zone) {
    if (!chart || typeof chart.addAreaSeries !== 'function') {
        console.error('Invalid Lightweight Charts instance');
        return null;
    }

    if (!zone || !zone.fromTime || !zone.toTime || zone.high === undefined || zone.low === undefined) {
        console.error('Invalid zone object. Required: fromTime, toTime, high, low, color');
        return null;
    }

    const zoneSeries = chart.addAreaSeries({
        lineColor: 'transparent',
        topColor: zone.color || 'rgba(255, 0, 0, 0.2)',
        bottomColor: zone.color || 'rgba(255, 0, 0, 0.2)',
        lineWidth: 1,
        priceLineVisible: false,
        lastValueVisible: false,
    });

    // Convert timestamps to Lightweight Charts time format
    // Lightweight Charts expects Unix timestamp in seconds
    const fromTime = zone.fromTime;
    const toTime = zone.toTime;

    zoneSeries.setData([
        {
            time: fromTime,
            value: zone.high,
            baseline: zone.low,
        },
        {
            time: toTime,
            value: zone.high,
            baseline: zone.low,
        },
    ]);

    console.log(`✅ Zone drawn (Lightweight Charts): ${zone.low.toFixed(2)} - ${zone.high.toFixed(2)}`);
    
    return zoneSeries;
}

// Make functions available globally
if (typeof window !== 'undefined') {
    window.initChartOverlay = initChartOverlay;
    window.updateChartOverlay = updateChartOverlay;
    window.destroyChartOverlay = destroyChartOverlay;
    window.generateTimeLabels = generateTimeLabels;
    window.drawZone = drawZone; // Chart.js version
    window.drawZoneLightweightCharts = drawZoneLightweightCharts; // Lightweight Charts version
    window.renderZones = renderZones;
    window.createZoneDataArray = createZoneDataArray;
    window.renderSwings = renderSwings;
    window.createSwingDataArray = createSwingDataArray;
    window.syncOverlay = syncOverlay;
    window.startSyncOverlay = startSyncOverlay;
    window.stopSyncOverlay = stopSyncOverlay;
    window.fetchZonesAndSwings = fetchZonesAndSwings;
    window.updateChartPriceScale = updateChartPriceScale;
    window.testDrawZones = testDrawZones;
    window.checkZoneRendering = checkZoneRendering; // Debug helper
}

