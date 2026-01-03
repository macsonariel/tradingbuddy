/**
 * Zone Renderer for Chart.js
 * Renders Supply & Demand zones as area series on Chart.js charts
 * 
 * Chart.js doesn't support baseline like TradingView Lightweight Charts,
 * so we create zones using a custom fill approach with two datasets.
 */

/**
 * Create zone data array aligned with chart labels
 * 
 * @param {Array} labels - Chart labels (date strings)
 * @param {number} fromTime - Unix timestamp (seconds) - zone start
 * @param {number} toTime - Unix timestamp (seconds) - zone end
 * @param {number} price - Price value to use for this dataset
 * @returns {Array} - Data array with price values where zone exists, null elsewhere
 */
function createZoneDataArray(labels, fromTime, toTime, price) {
    const fromDate = new Date(fromTime * 1000);
    const toDate = new Date(toTime * 1000);
    
    return labels.map((label) => {
        // Parse label to get timestamp
        const labelDate = new Date(label);
        
        // Check if this label falls within the zone time range
        if (labelDate >= fromDate && labelDate <= toDate) {
            return price;
        }
        return null;
    });
}

/**
 * Render a zone on a Chart.js chart instance
 * 
 * @param {Chart} chartInstance - Chart.js chart instance
 * @param {Object} zone - Zone object containing:
 *   - fromTime: Unix timestamp (seconds)
 *   - toTime: Unix timestamp (seconds)
 *   - high: Price value (top of zone)
 *   - low: Price value (bottom of zone)
 *   - color: RGBA color string (e.g., 'rgba(255, 0, 0, 0.2)')
 * @returns {Object} - The dataset configuration objects that were added to the chart
 */
function renderZone(chartInstance, zone) {
    if (!chartInstance || !zone) {
        console.error('Invalid chart instance or zone object');
        return null;
    }

    // Validate zone properties
    if (!zone.fromTime || !zone.toTime || zone.high === undefined || zone.low === undefined) {
        console.error('Zone missing required properties:', zone);
        return null;
    }

    // Get chart labels (timestamps)
    const labels = chartInstance.data.labels;
    if (!labels || labels.length === 0) {
        console.error('Chart has no labels');
        return null;
    }

    // Create data arrays for high and low prices
    const highData = createZoneDataArray(labels, zone.fromTime, zone.toTime, zone.high);
    const lowData = createZoneDataArray(labels, zone.fromTime, zone.toTime, zone.low);

    // Store current dataset count to use for fill reference
    const currentDatasetCount = chartInstance.data.datasets.length;

    // Create zone dataset for the low line (bottom of zone) - acts as baseline
    // Add this first so it's below the high dataset
    const zoneLowDataset = {
        label: `Zone Low ${zone.fromTime}`,
        data: lowData,
        borderColor: 'transparent',
        backgroundColor: 'transparent', // Transparent so it doesn't show, just used for fill boundary
        fill: false, // Don't fill from this dataset
        pointRadius: 0,
        pointHoverRadius: 0,
        borderWidth: 0,
        tension: 0,
        stepped: false,
    };

    // Create zone dataset for the high line (top of zone)
    // This will fill down to the previous dataset (low dataset)
    const zoneHighDataset = {
        label: `Zone High ${zone.fromTime}`,
        data: highData,
        borderColor: 'transparent',
        backgroundColor: zone.color,
        fill: '-1', // Fill to the previous dataset (low dataset)
        pointRadius: 0,
        pointHoverRadius: 0,
        borderWidth: 0,
        tension: 0,
        stepped: false,
    };

    // Add both datasets to chart (low first, then high - so high fills to low)
    chartInstance.data.datasets.push(zoneLowDataset);
    chartInstance.data.datasets.push(zoneHighDataset);
    
    // Update chart to render the new datasets
    chartInstance.update('none'); // 'none' mode for better performance

    const fromDate = new Date(zone.fromTime * 1000);
    const toDate = new Date(zone.toTime * 1000);
    console.log(`✅ Zone rendered: ${fromDate.toLocaleString()} to ${toDate.toLocaleString()}, Price: ${zone.low.toFixed(2)} - ${zone.high.toFixed(2)}`);

    return { high: zoneHighDataset, low: zoneLowDataset };
}

/**
 * Render multiple zones on a chart
 * 
 * @param {Chart} chartInstance - Chart.js chart instance
 * @param {Array} zones - Array of zone objects
 */
function renderZones(chartInstance, zones) {
    if (!zones || !Array.isArray(zones)) {
        console.error('Invalid zones array');
        return;
    }

    zones.forEach((zone, index) => {
        renderZone(chartInstance, zone);
    });

    console.log(`✅ Rendered ${zones.length} zones on chart`);
}

// Export functions for use in other modules
if (typeof window !== 'undefined') {
    window.renderZone = renderZone;
    window.renderZones = renderZones;
    window.createZoneDataArray = createZoneDataArray;
}















