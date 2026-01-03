// State Management
const state = {
    selectedConcepts: new Set(),
    sections: {}
};

// Initialize sections state
document.querySelectorAll('.section-content').forEach(section => {
    const sectionId = section.id;
    state.sections[sectionId] = {
        element: section,
        expanded: true
    };
    section.setAttribute('aria-hidden', 'false');
});

// Initialize section headers
document.querySelectorAll('.section-header').forEach(header => {
    header.setAttribute('aria-expanded', 'true');
});

// Toggle Section Expand/Collapse
document.querySelectorAll('.section-header').forEach(header => {
    header.addEventListener('click', function() {
        const sectionId = this.getAttribute('data-section');
        const section = state.sections[sectionId];
        
        if (section) {
            const isExpanded = section.expanded;
            section.expanded = !isExpanded;
            
            section.element.setAttribute('aria-hidden', isExpanded.toString());
            this.setAttribute('aria-expanded', (!isExpanded).toString());
        }
    });
});

// Concept Checkbox Toggle
document.querySelectorAll('.concept-checkbox input[type="checkbox"]').forEach(checkbox => {
    checkbox.addEventListener('change', function() {
        const concept = this.getAttribute('data-concept');
        const category = this.getAttribute('data-category');
        
        if (this.checked) {
            state.selectedConcepts.add(concept);
            this.closest('.concept-checkbox').classList.add('active');
        } else {
            state.selectedConcepts.delete(concept);
            this.closest('.concept-checkbox').classList.remove('active');
        }
        
        updateSummaryPills();
    });
});

// Update Summary Pills
function updateSummaryPills() {
    const pillsContainer = document.getElementById('summaryPills');
    const applyButton = document.getElementById('applyButton');
    
    pillsContainer.innerHTML = '';
    
    if (state.selectedConcepts.size === 0) {
        pillsContainer.innerHTML = '<span class="summary-pill empty-state">No concepts selected</span>';
        applyButton.disabled = true;
    } else {
        state.selectedConcepts.forEach(concept => {
            const pill = document.createElement('span');
            pill.className = 'summary-pill';
            pill.textContent = concept;
            
            const removeBtn = document.createElement('button');
            removeBtn.className = 'remove-pill';
            removeBtn.textContent = '×';
            removeBtn.setAttribute('aria-label', `Remove ${concept}`);
            
            removeBtn.addEventListener('click', function(e) {
                e.stopPropagation();
                removeConcept(concept);
            });
            
            pill.appendChild(removeBtn);
            pillsContainer.appendChild(pill);
        });
        
        applyButton.disabled = false;
    }
}

// Remove Concept
function removeConcept(concept) {
    state.selectedConcepts.delete(concept);
    
    // Uncheck the corresponding checkbox
    document.querySelectorAll('.concept-checkbox input[type="checkbox"]').forEach(checkbox => {
        if (checkbox.getAttribute('data-concept') === concept) {
            checkbox.checked = false;
            checkbox.closest('.concept-checkbox').classList.remove('active');
        }
    });
    
    updateSummaryPills();
    addLogMessage(`Removed: ${concept}`);
}

// Apply Strategy to Chart
const applyButton = document.getElementById('applyButton');
applyButton.addEventListener('click', function() {
    if (state.selectedConcepts.size === 0) {
        addLogMessage('Please select at least one concept to apply.', 'error');
        return;
    }
    
    applyButton.disabled = true;
    applyButton.textContent = 'Applying...';
    
    // Show applying message
    const conceptsList = Array.from(state.selectedConcepts).join(', ');
    addLogMessage(`Applying: ${conceptsList}...`);
    
    // Clear existing overlays
    clearOverlays();
    
    // After 1 second delay, show completion
    setTimeout(() => {
        addLogMessage('Analysis complete — overlay elements rendered.');
        renderMockOverlays();
        applyButton.disabled = false;
        applyButton.textContent = 'Apply Strategy to Chart';
    }, 1000);
});

// Clear Overlays
function clearOverlays() {
    document.getElementById('overlayZones').innerHTML = '';
    document.getElementById('overlayStructure').innerHTML = '';
    document.getElementById('overlayTrendlines').innerHTML = '';
    document.getElementById('overlayLiquidity').innerHTML = '';
}

// Render Mock Overlays
function renderMockOverlays() {
    // Mock overlay positions (relative to chart frame)
    const mockOverlays = [];
    
    if (state.selectedConcepts.has('BOS')) {
        mockOverlays.push({
            container: 'overlayStructure',
            label: 'BOS Detected',
            top: '20%',
            left: '30%'
        });
    }
    
    if (state.selectedConcepts.has('CHOCH')) {
        mockOverlays.push({
            container: 'overlayStructure',
            label: 'CHOCH Detected',
            top: '40%',
            left: '50%'
        });
    }
    
    if (state.selectedConcepts.has('Supply Zones')) {
        mockOverlays.push({
            container: 'overlayZones',
            label: 'Supply Zone',
            top: '15%',
            left: '60%'
        });
    }
    
    if (state.selectedConcepts.has('Demand Zones')) {
        mockOverlays.push({
            container: 'overlayZones',
            label: 'Demand Zone',
            top: '70%',
            left: '25%'
        });
    }
    
    if (state.selectedConcepts.has('Order Blocks')) {
        mockOverlays.push({
            container: 'overlayZones',
            label: 'Order Block',
            top: '35%',
            left: '45%'
        });
    }
    
    if (state.selectedConcepts.has('FVG/Imbalance Detection')) {
        mockOverlays.push({
            container: 'overlayZones',
            label: 'FVG Detected',
            top: '55%',
            left: '70%'
        });
    }
    
    if (state.selectedConcepts.has('Liquidity Sweeps')) {
        mockOverlays.push({
            container: 'overlayLiquidity',
            label: 'Sweep Detected',
            top: '10%',
            left: '20%'
        });
    }
    
    if (state.selectedConcepts.has('Trendlines')) {
        mockOverlays.push({
            container: 'overlayTrendlines',
            label: 'Trendline',
            top: '60%',
            left: '15%'
        });
    }
    
    // Create overlay elements
    mockOverlays.forEach(overlay => {
        const container = document.getElementById(overlay.container);
        const element = document.createElement('div');
        element.className = 'overlay-element';
        element.textContent = overlay.label;
        element.style.top = overlay.top;
        element.style.left = overlay.left;
        container.appendChild(element);
    });
    
    // Add log messages for detected concepts
    state.selectedConcepts.forEach(concept => {
        if (concept === 'BOS') {
            addLogMessage('BOS detected at key level');
        } else if (concept === 'CHOCH') {
            addLogMessage('CHOCH detected — trend shift identified');
        } else if (concept === 'Liquidity Sweeps') {
            addLogMessage('Sweep detected — liquidity zone breached');
        } else if (concept === 'Supply Zones' || concept === 'Demand Zones') {
            addLogMessage(`${concept} identified and marked`);
        } else if (concept === 'Order Blocks') {
            addLogMessage('Order block detected — potential reversal zone');
        } else if (concept === 'FVG/Imbalance Detection') {
            addLogMessage('Fair value gap identified');
        }
    });
}

// Add Log Message
function addLogMessage(message, type = 'info') {
    const logContent = document.getElementById('logContent');
    const logMessage = document.createElement('div');
    logMessage.className = 'log-message new';
    logMessage.textContent = `[${new Date().toLocaleTimeString()}] ${message}`;
    
    if (type === 'error') {
        logMessage.style.color = '#ef4444';
    }
    
    logContent.insertBefore(logMessage, logContent.firstChild);
    
    // Remove 'new' class after animation
    setTimeout(() => {
        logMessage.classList.remove('new');
    }, 300);
    
    // Limit log messages to 50
    const messages = logContent.querySelectorAll('.log-message');
    if (messages.length > 50) {
        messages[messages.length - 1].remove();
    }
}

// Clear Log
const clearLogButton = document.getElementById('clearLog');
clearLogButton.addEventListener('click', function() {
    const logContent = document.getElementById('logContent');
    logContent.innerHTML = '<div class="log-message">Log cleared</div>';
});

// Sidebar Toggle (Mobile)
const sidebarToggle = document.getElementById('sidebarToggle');
const conceptsSidebar = document.getElementById('conceptsSidebar');

if (sidebarToggle) {
    sidebarToggle.addEventListener('click', function() {
        conceptsSidebar.classList.toggle('open');
        
        // Create overlay if it doesn't exist
        let overlay = document.querySelector('.sidebar-overlay');
        if (!overlay) {
            overlay = document.createElement('div');
            overlay.className = 'sidebar-overlay';
            document.body.appendChild(overlay);
        }
        
        overlay.classList.toggle('active');
        
        // Close sidebar when clicking overlay
        overlay.addEventListener('click', function() {
            conceptsSidebar.classList.remove('open');
            overlay.classList.remove('active');
        });
    });
}

// Close sidebar on window resize (if > 1024px)
window.addEventListener('resize', function() {
    if (window.innerWidth > 1024) {
        conceptsSidebar.classList.remove('open');
        const overlay = document.querySelector('.sidebar-overlay');
        if (overlay) {
            overlay.classList.remove('active');
        }
    }
});

// Initialize TradingView Chart
function initTradingViewChart() {
    if (typeof TradingView !== 'undefined') {
        new TradingView.widget({
            "autosize": true,
            "symbol": "BINANCE:BTCUSDT",
            "interval": "15",
            "timezone": "Etc/UTC",
            "theme": "light",
            "style": "1",
            "locale": "en",
            "toolbar_bg": "#f1f3f6",
            "enable_publishing": false,
            "allow_symbol_change": true,
            "container_id": "tradingview-widget",
            "hide_side_toolbar": false,
            "studies": [],
            "support_host": "https://www.tradingview.com"
        });
    } else {
        // Fallback if TradingView script hasn't loaded yet
        setTimeout(initTradingViewChart, 100);
    }
}

// Initialize Lightweight Charts
let agChart = null;

function generateDummyOHLCVData(symbol = 'XAUUSD', periods = 500) {
    const basePrices = {
        'XAUUSD': 2000.0,
        'EURUSD': 1.1000,
        'GBPUSD': 1.2700,
        'BTCUSDT': 45000.0
    };
    
    const basePrice = basePrices[symbol] || 100.0;
    const data = [];
    let currentPrice = basePrice;
    
    const now = Math.floor(Date.now() / 1000); // Unix timestamp in seconds
    
    for (let i = periods - 1; i >= 0; i--) {
        const change = (Math.random() - 0.5) * 0.02 * basePrice;
        const open = currentPrice;
        const high = open + Math.abs(Math.random() * 0.01 * basePrice);
        const low = open - Math.abs(Math.random() * 0.01 * basePrice);
        const close = open + change;
        const volume = Math.random() * 9000 + 1000;
        
        const timestamp = now - (i * 15 * 60); // 15-minute intervals in seconds
        
        data.push({
            time: timestamp,
            open: Math.round(open * 100) / 100,
            high: Math.max(high, open, close),
            low: Math.min(low, open, close),
            close: Math.round(close * 100) / 100,
            volume: Math.round(volume * 100) / 100
        });
        
        currentPrice = close;
    }
    
    return data;
}

function initAGChart() {
    try {
        const container = document.getElementById('agChartContainer');
        if (!container) {
            console.warn('Chart container not found');
            return;
        }

        // Clear container
        container.innerHTML = '';

        // Ensure container has dimensions
        const containerRect = container.getBoundingClientRect();
        if (containerRect.width === 0 || containerRect.height === 0) {
            console.warn('Container has no dimensions, waiting...');
            setTimeout(() => {
                initAGChart();
            }, 500);
            return;
        }

        // Check if Lightweight Charts is available
        if (typeof window.LightweightCharts === 'undefined') {
            console.error('Lightweight Charts library not found');
            container.innerHTML = `
                <div style="padding: 20px; text-align: center; color: #ef5350;">
                    <h3>Chart Library Not Loaded</h3>
                    <p>Please refresh the page to load Lightweight Charts.</p>
                </div>
            `;
            addLogMessage('Chart library not loaded. Please refresh the page.', 'error');
            return;
        }

        console.log('Lightweight Charts found, initializing...');
        
        // Generate dummy data
        const symbol = document.getElementById('chartSymbol')?.value || 'XAUUSD';
        const chartData = generateDummyOHLCVData(symbol, 500);

        console.log('Generated data points:', chartData.length);

        // Create chart
        const chart = window.LightweightCharts.createChart(container, {
            width: containerRect.width,
            height: containerRect.height,
            layout: {
                background: { color: '#ffffff' },
                textColor: '#333',
            },
            grid: {
                vertLines: { color: '#e0e0e0' },
                horzLines: { color: '#e0e0e0' },
            },
            timeScale: {
                timeVisible: true,
                secondsVisible: false,
            },
        });

        // Add candlestick series
        const candlestickSeries = chart.addCandlestickSeries({
            upColor: '#26a69a',
            downColor: '#ef5350',
            borderVisible: false,
            wickUpColor: '#26a69a',
            wickDownColor: '#ef5350',
        });

        // Set data
        candlestickSeries.setData(chartData);

        // Store chart instance
        agChart = chart;

        // Handle resize
        const resizeObserver = new ResizeObserver(entries => {
            for (let entry of entries) {
                const { width, height } = entry.contentRect;
                chart.applyOptions({ width, height });
            }
        });
        resizeObserver.observe(container);

        console.log('Chart created successfully');

        // Add event listeners for symbol and timeframe changes
        const symbolSelect = document.getElementById('chartSymbol');
        const timeframeSelect = document.getElementById('chartTimeframe');

        if (symbolSelect) {
            symbolSelect.addEventListener('change', function() {
                const newSymbol = this.value;
                const newData = generateDummyOHLCVData(newSymbol, 500);
                if (agChart) {
                    const candlestickSeries = agChart.series()[0];
                    if (candlestickSeries) {
                        candlestickSeries.setData(newData);
                        addLogMessage(`Chart updated: ${newSymbol}`);
                    }
                }
            });
        }

        if (timeframeSelect) {
            // Set initial value from localStorage
            const savedTimeframe = localStorage.getItem('selectedTimeframe') || '1h';
            timeframeSelect.value = savedTimeframe;
            
            timeframeSelect.addEventListener('change', function() {
                // Save selected timeframe to localStorage
                localStorage.setItem('selectedTimeframe', this.value);
                
                const symbol = document.getElementById('chartSymbol')?.value || 'XAUUSD';
                const newData = generateDummyOHLCVData(symbol, 500);
                if (agChart) {
                    const candlestickSeries = agChart.series()[0];
                    if (candlestickSeries) {
                        candlestickSeries.setData(newData);
                        addLogMessage(`Chart timeframe updated: ${this.value}`);
                    }
                }
            });
        }

        addLogMessage('AG Charts candlestick chart initialized');
    } catch (error) {
        console.error('Error initializing AG Charts:', error);
        addLogMessage('Failed to initialize chart', 'error');
    }
}

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    updateSummaryPills();
    addLogMessage('Strategy builder ready. Select concepts to begin.');
    
    // Initialize AG Charts after a short delay to ensure container is ready
    setTimeout(() => {
        initAGChart();
    }, 500);
});

