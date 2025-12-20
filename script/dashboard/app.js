// Routing Configuration
const routes = {
    'home': {
        title: 'Market Chart',
        fragment: '../../html/fragments/market-chart.html',
        onLoad: () => {
            // Chart will be initialized by the fragment's script
            console.log('Market chart fragment loaded');
        }
    },
    'new-analysis': {
        title: 'New Analysis',
        content: `
            <div class="view-container">
                <h1 class="view-title">New Analysis</h1>
                <p class="view-subtitle">Select your trading style and concept to begin.</p>
                <button class="view-button" onclick="window.location.href='strategy-builder.html'">Go to Style & Concept Selector</button>
            </div>
        `
    },
    'my-analyses': {
        title: 'My Analyses',
        content: `
            <div class="view-container">
                <h1 class="view-title">My Analyses</h1>
                <p class="view-subtitle">Your saved chart analyses</p>
                
                <ul class="analysis-list">
                    <li class="analysis-item">
                        <div class="analysis-title">EURUSD — ICT Intraday Analysis</div>
                        <div class="analysis-meta">Saved Jan 10, 2024</div>
                    </li>
                    <li class="analysis-item">
                        <div class="analysis-title">XAUUSD — SMC Scalping</div>
                        <div class="analysis-meta">Saved Jan 8, 2024</div>
                    </li>
                    <li class="analysis-item">
                        <div class="analysis-title">GBPUSD — Order Block Strategy</div>
                        <div class="analysis-meta">Saved Jan 5, 2024</div>
                    </li>
                </ul>
            </div>
        `
    },
    'live-chart': {
        title: 'Live Chart',
        content: `
            <div class="view-container">
                <h1 class="view-title">Live Chart</h1>
                <p class="view-subtitle">Real-time market analysis</p>
                
                <div class="chart-placeholder">
                    <img src="https://via.placeholder.com/900x500?text=Live+Chart" alt="Live Chart">
                </div>
            </div>
        `
    },
    'concepts': {
        title: 'Concepts',
        content: `
            <div class="view-container">
                <h1 class="view-title">Trading Concepts</h1>
                <p class="view-subtitle">Choose your preferred trading concept.</p>
                <button class="view-button" onclick="window.location.href='strategy-builder.html'">Open Strategy Builder</button>
            </div>
        `
    },
    'journal': {
        title: 'Journal',
        content: `
            <div class="view-container">
                <h1 class="view-title">Trading Journal</h1>
                <p class="view-subtitle">Your journaling dashboard.</p>
                <p style="color: var(--text-secondary); margin-top: 1rem;">Track your trades, analyze performance, and improve your strategy.</p>
            </div>
        `
    },
    'watchlist': {
        title: 'Watchlist',
        content: `
            <div class="view-container">
                <h1 class="view-title">Watchlist</h1>
                <p class="view-subtitle">Your watched markets.</p>
                <p style="color: var(--text-secondary); margin-top: 1rem;">Monitor your favorite trading pairs and instruments.</p>
            </div>
        `
    },
    'learning-hub': {
        title: 'Learning Hub',
        content: `
            <div class="view-container">
                <h1 class="view-title">Learning Hub</h1>
                <p class="view-subtitle">Educational content hub.</p>
                <p style="color: var(--text-secondary); margin-top: 1rem;">Access tutorials, guides, and educational resources to improve your trading skills.</p>
            </div>
        `
    },
    'settings': {
        title: 'Settings',
        content: `
            <div class="view-container">
                <h1 class="view-title">Settings</h1>
                <p class="view-subtitle">App preferences.</p>
                <p style="color: var(--text-secondary); margin-top: 1rem;">Configure your account, notifications, and app preferences.</p>
            </div>
        `
    }
};

// Load View Function
async function loadView(viewName) {
    const mainContent = document.getElementById('main-content');

    if (!mainContent) {
        console.error('Main content container not found');
        return;
    }

    const route = routes[viewName];

    if (!route) {
        console.error(`Route "${viewName}" not found`);
        mainContent.innerHTML = `
            <div class="view-container">
                <h1 class="view-title">404 - Page Not Found</h1>
                <p class="view-subtitle">The requested page does not exist.</p>
                <button class="view-button" onclick="loadView('home')">Go Home</button>
            </div>
        `;
        return;
    }

    // Fade out
    mainContent.style.opacity = '0';
    mainContent.style.transform = 'translateY(10px)';

    setTimeout(async () => {
        // Load fragment or inline content
        if (route.fragment) {
            try {
                const response = await fetch(route.fragment);
                if (!response.ok) throw new Error(`Failed to load fragment: ${response.statusText}`);
                const html = await response.text();

                // Extract body content from fragment (remove DOCTYPE, html, head, body tags)
                const parser = new DOMParser();
                const doc = parser.parseFromString(html, 'text/html');
                const bodyContent = doc.body.innerHTML;

                mainContent.innerHTML = bodyContent;

                // Load any CSS stylesheets from the fragment's <head>
                // IMPORTANT: Resolve relative hrefs against the fragment URL,
                // not against the dashboard page, so paths like "enhanced-chart.css"
                // work regardless of where the dashboard HTML lives.
                const fragmentUrl = new URL(route.fragment, window.location.href);
                const links = doc.querySelectorAll('link[rel="stylesheet"]');
                links.forEach(link => {
                    const hrefAttr = link.getAttribute('href');
                    if (!hrefAttr) return;

                    // Compute absolute URL relative to the fragment's location
                    const absoluteHref = new URL(hrefAttr, fragmentUrl).href;

                    // Avoid duplicating the same stylesheet
                    const existingLink = document.querySelector(`link[href="${absoluteHref}"]`);
                    if (!existingLink) {
                        const newLink = document.createElement('link');
                        newLink.rel = 'stylesheet';
                        newLink.href = absoluteHref;
                        document.head.appendChild(newLink);
                    }
                });

                // Execute any scripts in the fragment
                const scripts = doc.querySelectorAll('script');
                scripts.forEach(script => {
                    const srcAttr = script.getAttribute('src');
                    const typeAttr = script.getAttribute('type');
                    const newScript = document.createElement('script');

                    // Preserve the type attribute (important for ES6 modules)
                    if (typeAttr) {
                        newScript.type = typeAttr;
                    }

                    if (srcAttr) {
                        // Resolve relative script src against the fragment URL
                        const absoluteSrc = new URL(srcAttr, fragmentUrl).href;

                        // Avoid re-injecting the same script (prevents duplicate let/const errors)
                        const existingScript = document.querySelector(`script[src="${absoluteSrc}"]`);
                        if (existingScript) {
                            return;
                        }

                        newScript.src = absoluteSrc;
                    } else {
                        newScript.textContent = script.textContent;
                    }

                    document.body.appendChild(newScript);
                });

                // Call onLoad callback if exists
                if (route.onLoad) {
                    route.onLoad();
                }
            } catch (error) {
                console.error('Error loading fragment:', error);
                mainContent.innerHTML = `
                    <div class="view-container">
                        <h1 class="view-title">Error Loading Page</h1>
                        <p class="view-subtitle">${error.message}</p>
                        <button class="view-button" onclick="loadView('home')">Go Home</button>
                    </div>
                `;
            }
        } else {
            // Use inline content
            mainContent.innerHTML = route.content;
        }

        document.title = `${route.title} - Trading Buddy`;

        // Initialize dashboard for home view (legacy support)
        if (viewName === 'home' && !route.fragment) {
            setTimeout(() => {
                loadDashboardScripts();
            }, 100);
        }

        // Update active menu items
        updateActiveMenu(viewName);

        // Show/hide top-navbar based on route
        const topNavbar = document.querySelector('.top-navbar');
        if (topNavbar) {
            if (viewName === 'home') {
                topNavbar.style.display = 'none';
            } else {
                topNavbar.style.display = 'block';
            }
        }

        // Remove top margin on main-container when route is 'home'
        const mainContainer = document.querySelector('.main-container');
        if (mainContainer) {
            if (viewName === 'home') {
                mainContainer.style.marginTop = '0';
            } else {
                mainContainer.style.marginTop = '';
            }
        }

        // Show/hide nav-right based on route
        const navRight = document.querySelector('.nav-right');
        if (navRight) {
            if (viewName === 'home') {
                navRight.style.display = 'none';
            } else {
                navRight.style.display = 'flex';
            }
        }

        // Save to localStorage
        localStorage.setItem('lastRoute', viewName);

        // Fade in
        setTimeout(() => {
            mainContent.style.opacity = '1';
            mainContent.style.transform = 'translateY(0)';
        }, 50);
    }, 150);
}


// Update Active Menu Item
function updateActiveMenu(routeName) {
    // Remove active class from all menu items
    document.querySelectorAll('.menu-link, .submenu-link').forEach(link => {
        link.classList.remove('active');
    });

    // Add active class to current route
    const activeLink = document.querySelector(`[data-route="${routeName}"]`);
    if (activeLink) {
        activeLink.classList.add('active');
        
        // If it's a submenu item, open the parent submenu
        const submenuItem = activeLink.closest('.menu-item.has-submenu');
        if (submenuItem) {
            submenuItem.classList.add('open');
        }
    }
}

// Initialize App
document.addEventListener('DOMContentLoaded', function() {
    // Load last visited route or default to home
    const lastRoute = localStorage.getItem('lastRoute') || 'home';
    
    // Set initial top-navbar visibility
    const topNavbar = document.querySelector('.top-navbar');
    if (topNavbar) {
        if (lastRoute === 'home') {
            topNavbar.style.display = 'none';
        } else {
            topNavbar.style.display = 'block';
        }
    }
    
    // Set initial main-container margin
    const mainContainer = document.querySelector('.main-container');
    if (mainContainer) {
        if (lastRoute === 'home') {
            mainContainer.style.marginTop = '0';
        } else {
            mainContainer.style.marginTop = '';
        }
    }
    
    // Set initial nav-right visibility
    const navRight = document.querySelector('.nav-right');
    if (navRight) {
        if (lastRoute === 'home') {
            navRight.style.display = 'none';
        } else {
            navRight.style.display = 'flex';
        }
    }
    
    loadView(lastRoute);

    // Set up route click handlers
    document.querySelectorAll('[data-route]').forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const route = this.getAttribute('data-route');
            
            // Don't load if it's a parent menu with submenu
            if (this.closest('.has-submenu') && !this.closest('.submenu')) {
                return;
            }
            
            loadView(route);
        });
    });
});


// Real-Time Price Card Functions
let priceCardInterval = null;
let priceCardSymbol = "XAUUSD";
let priceCardTimeframe = "15";

function initPriceCard() {
    // Check if price card element exists
    const priceCard = document.getElementById('priceCard');
    if (!priceCard) {
        console.error('Price card element not found in DOM');
        addHomeLogMessage('Price card element not found', 'error');
        return;
    }
    
    console.log('Price card found, initializing...');
    addHomeLogMessage('Initializing price card...');
    
    // Initialize price card with default values
    updatePriceCard(priceCardSymbol, priceCardTimeframe);
    
    // Start periodic updates
    startPriceCardUpdates();
}

function updatePriceCard(symbol, timeframe) {
    // Normalize symbol (remove exchange prefix if present)
    const cleanSymbol = symbol.replace(/^[A-Z]+:/, '').toUpperCase();
    priceCardSymbol = cleanSymbol;
    priceCardTimeframe = timeframe.toString();
    
    console.log('Updating price card:', cleanSymbol, timeframe);
    addHomeLogMessage(`Price card: ${cleanSymbol} ${timeframe}`);
    
    // Update display
    const symbolEl = document.getElementById('priceSymbol');
    const timeframeEl = document.getElementById('priceTimeframe');
    
    if (symbolEl) {
        symbolEl.textContent = cleanSymbol;
    }
    
    if (timeframeEl) {
        // Convert interval to readable format
        const timeframeMap = {
            "1": "1m", "5": "5m", "15": "15m", "30": "30m",
            "60": "1h", "240": "4h", "D": "1d", "1d": "1d"
        };
        timeframeEl.textContent = timeframeMap[timeframe] || timeframe;
    }
    
    // Restart updates with new interval
    startPriceCardUpdates();
    
    // Fetch current candle data immediately
    fetchCurrentCandle(cleanSymbol, timeframe);
}

async function fetchCurrentCandle(symbol, timeframe) {
    try {
        // Convert timeframe to API format
        const timeframeMap = {
            "1": "1m", "5": "5m", "15": "15m", "30": "30m",
            "60": "1h", "240": "4h", "D": "1d", "1d": "1d"
        };
        const apiTimeframe = timeframeMap[timeframe.toString()] || "1h";
        
        // Clean symbol (remove any exchange prefixes)
        const cleanSymbol = symbol.replace(/^[A-Z]+:/, '').toUpperCase();
        
        const url = `http://localhost:8000/api/chart/current-candle?symbol=${encodeURIComponent(cleanSymbol)}&timeframe=${encodeURIComponent(apiTimeframe)}`;
        
        const response = await fetch(url);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        updatePriceCardDisplay(data);
        
        // Update status to live
        const statusIndicator = document.getElementById('statusIndicator');
        const statusText = document.getElementById('statusText');
        if (statusIndicator) {
            statusIndicator.classList.remove('offline');
        }
        if (statusText) {
            statusText.textContent = 'Live';
        }
        
    } catch (error) {
        console.error('Error fetching current candle:', error);
        addHomeLogMessage(`Price update error: ${error.message}`, 'error');
        
        // Update status to offline
        const statusIndicator = document.getElementById('statusIndicator');
        const statusText = document.getElementById('statusText');
        if (statusIndicator) {
            statusIndicator.classList.add('offline');
        }
        if (statusText) {
            statusText.textContent = 'Offline';
        }
    }
}

function updatePriceCardDisplay(data) {
    // Update status
    const statusIndicator = document.getElementById('statusIndicator');
    const statusText = document.getElementById('statusText');
    if (statusIndicator) {
        statusIndicator.classList.remove('offline');
    }
    if (statusText) {
        statusText.textContent = 'Live';
    }
    
    // Update price
    const priceClose = document.getElementById('priceClose');
    if (priceClose) {
        priceClose.textContent = data.close.toFixed(5);
    }
    
    // Update change
    const changeValue = document.getElementById('changeValue');
    const changePercent = document.getElementById('changePercent');
    
    if (changeValue) {
        changeValue.textContent = data.change >= 0 ? `+${data.change.toFixed(5)}` : data.change.toFixed(5);
        changeValue.className = `change-value ${data.isBullish ? 'positive' : 'negative'}`;
    }
    
    if (changePercent) {
        changePercent.textContent = data.changePercent >= 0 ? `+${data.changePercent.toFixed(2)}%` : `${data.changePercent.toFixed(2)}%`;
        changePercent.className = `change-percent ${data.isBullish ? 'positive' : 'negative'}`;
    }
    
    // Update OHLC
    const priceOpen = document.getElementById('priceOpen');
    const priceHigh = document.getElementById('priceHigh');
    const priceLow = document.getElementById('priceLow');
    const priceVolume = document.getElementById('priceVolume');
    
    if (priceOpen) priceOpen.textContent = data.open.toFixed(5);
    if (priceHigh) priceHigh.textContent = data.high.toFixed(5);
    if (priceLow) priceLow.textContent = data.low.toFixed(5);
    if (priceVolume) priceVolume.textContent = data.volume.toLocaleString();
}

function startPriceCardUpdates() {
    // Clear existing interval
    if (priceCardInterval) {
        clearInterval(priceCardInterval);
    }
    
    // Determine update interval based on timeframe
    // Use shorter intervals for more real-time updates
    const updateIntervals = {
        "1": 5000,    // 5 seconds for 1m
        "5": 10000,   // 10 seconds for 5m
        "15": 15000,  // 15 seconds for 15m
        "30": 30000,  // 30 seconds for 30m
        "60": 30000,  // 30 seconds for 1h
        "240": 60000, // 1 minute for 4h
        "D": 300000   // 5 minutes for 1d
    };
    
    const updateMs = updateIntervals[priceCardTimeframe] || 30000;
    
    // Update immediately
    fetchCurrentCandle(priceCardSymbol, priceCardTimeframe);
    
    // Then update periodically
    priceCardInterval = setInterval(() => {
        fetchCurrentCandle(priceCardSymbol, priceCardTimeframe);
    }, updateMs);
}

function stopPriceCardUpdates() {
    if (priceCardInterval) {
        clearInterval(priceCardInterval);
        priceCardInterval = null;
    }
}

/**
 * Load all dashboard scripts and initialize
 */
function loadDashboardScripts() {
    // Load TradingView chart script
    if (!document.querySelector('script[src*="tradingview-chart.js"]')) {
        const tradingViewScript = document.createElement('script');
        tradingViewScript.src = '../../script/dashboard/tradingview-chart.js';
        tradingViewScript.onload = () => {
            loadChartOverlayScript();
        };
        document.head.appendChild(tradingViewScript);
    } else {
        loadChartOverlayScript();
                    }
                }

/**
 * Load chart overlay script
 */
function loadChartOverlayScript() {
    if (!document.querySelector('script[src*="chart-overlay.js"]')) {
        const overlayScript = document.createElement('script');
        overlayScript.src = '../../script/dashboard/chart-overlay.js';
        overlayScript.onload = () => {
            loadDashboardInitScript();
        };
        document.head.appendChild(overlayScript);
    } else {
        loadDashboardInitScript();
        }
    }
    
/**
 * Load dashboard initialization script
 */
function loadDashboardInitScript() {
    if (!document.querySelector('script[src*="dashboard-init.js"]')) {
        const initScript = document.createElement('script');
        initScript.src = '../../script/dashboard/dashboard-init.js';
        initScript.onload = () => {
            // Initialize dashboard
            if (typeof initDashboard === 'function') {
                initDashboard();
            }
        };
        document.head.appendChild(initScript);
    } else {
        // Script already loaded, just initialize
        if (typeof initDashboard === 'function') {
            initDashboard();
                }
    }
}

/**
 * Add log message to home view (if log element exists)
 * @param {string} message - Message to log
 * @param {string} type - Message type: 'info', 'error', 'success', 'warning'
 */
function addHomeLogMessage(message, type = 'info') {
    // Try to find log element (may not exist in current view)
    const logElement = document.getElementById('homeLog');
    if (logElement) {
        const logEntry = document.createElement('div');
        logEntry.className = `log-entry log-${type}`;
        logEntry.textContent = `[${new Date().toLocaleTimeString()}] ${message}`;
        logElement.appendChild(logEntry);
        logElement.scrollTop = logElement.scrollHeight;
    }
    // Always log to console as well
    const consoleMethod = type === 'error' ? 'error' : type === 'warning' ? 'warn' : 'log';
    console[consoleMethod](`[Home] ${message}`);
}

// Make loadView available globally
window.loadView = loadView;
window.addHomeLogMessage = addHomeLogMessage;
window.updatePriceCard = updatePriceCard;

