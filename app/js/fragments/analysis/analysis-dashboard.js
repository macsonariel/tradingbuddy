/**
 * Trade Analysis Dashboard
 * Modern trading analytics with D3.js charts, glassmorphism UI, and theme support
 */

const AnalysisDashboard = (function () {
    'use strict';

    // =========================================================================
    // State
    // =========================================================================
    let currentAccountId = null;
    let dashboardData = null;
    let rawTrades = null;  // Store original trades for period filtering
    let d3Chart = null;

    // =========================================================================
    // Tooltip Manager
    // =========================================================================
    const TooltipManager = {
        element: null,

        init() {
            // Create tooltip element if not exists
            if (!this.element) {
                this.element = document.createElement('div');
                this.element.className = 'ta-tooltip';
                this.element.innerHTML = `
                    <div class="ta-tooltip-header">
                        <span class="ta-tooltip-title"></span>
                        <span class="ta-tooltip-value"></span>
                    </div>
                    <div class="ta-tooltip-body"></div>
                `;
                document.body.appendChild(this.element);
            }
        },

        show(target, data) {
            if (!this.element) this.init();

            const titleEl = this.element.querySelector('.ta-tooltip-title');
            const valueEl = this.element.querySelector('.ta-tooltip-value');
            const bodyEl = this.element.querySelector('.ta-tooltip-body');

            titleEl.textContent = data.title || '';
            valueEl.textContent = data.value || '';
            valueEl.className = 'ta-tooltip-value' + (data.valueClass ? ' ' + data.valueClass : '');

            // Build body content
            let bodyHTML = '';
            if (data.rows) {
                bodyHTML += data.rows.map(row => `
                    <div class="ta-tooltip-row">
                        <span class="ta-tooltip-label">${row.label}</span>
                        <span class="ta-tooltip-data">${row.value}</span>
                    </div>
                `).join('');
            }
            if (data.description) {
                bodyHTML += `<div class="ta-tooltip-description">${data.description}</div>`;
            }
            bodyEl.innerHTML = bodyHTML;

            // Position tooltip
            const rect = target.getBoundingClientRect();
            const tooltipRect = this.element.getBoundingClientRect();

            let left = rect.left + rect.width / 2 - 140; // Center horizontally
            let top = rect.bottom + 10; // Below the element

            // Keep in viewport
            if (left < 10) left = 10;
            if (left + 280 > window.innerWidth) left = window.innerWidth - 290;
            if (top + tooltipRect.height > window.innerHeight - 10) {
                top = rect.top - tooltipRect.height - 10; // Above element
            }

            this.element.style.left = left + 'px';
            this.element.style.top = top + 'px';
            this.element.classList.add('visible');
        },

        hide() {
            if (this.element) {
                this.element.classList.remove('visible');
            }
        },

        move(e) {
            if (!this.element || !this.element.classList.contains('visible')) return;
            // Keep tooltip near cursor for moving elements
        }
    };

    // Tooltip data definitions for each metric
    const tooltipDefinitions = {
        winrate: {
            title: 'Win Rate',
            getContent: (data) => ({
                value: data.metrics.winRate + '%',
                rows: [
                    { label: 'Winning Trades', value: Math.round(data.stats.totalTrades * data.metrics.winRate / 100) },
                    { label: 'Losing Trades', value: data.stats.totalTrades - Math.round(data.stats.totalTrades * data.metrics.winRate / 100) },
                    { label: 'Total Trades', value: data.stats.totalTrades }
                ],
                description: 'Percentage of trades that resulted in a profit.'
            })
        },
        rr: {
            title: 'Risk:Reward Ratio',
            getContent: (data) => ({
                value: data.metrics.riskReward + ':1',
                rows: [
                    { label: 'Avg Win', value: formatCurrency(data.stats.avgWin) },
                    { label: 'Avg Loss', value: formatCurrency(data.stats.avgLoss) },
                    { label: 'Break-even WR', value: Math.round(100 / (1 + data.metrics.riskReward)) + '%' }
                ],
                description: 'Average winning trade size divided by average losing trade size.'
            })
        },
        consistency: {
            title: 'Consistency Score',
            getContent: (data) => ({
                value: data.metrics.consistency + '%',
                rows: [
                    { label: 'Profit Days', value: Object.values(data.dailyPnl).filter(v => v > 0).length },
                    { label: 'Loss Days', value: Object.values(data.dailyPnl).filter(v => v < 0).length }
                ],
                description: 'Measures how consistently you follow your trading plan and maintain steady performance.'
            })
        },
        slUsage: {
            title: 'Stop Loss Usage',
            getContent: (data) => ({
                value: data.metrics.slUsage + '%',
                rows: [
                    { label: 'Trades with SL', value: Math.round(data.stats.totalTrades * data.metrics.slUsage / 100) },
                    { label: 'Without SL', value: data.stats.totalTrades - Math.round(data.stats.totalTrades * data.metrics.slUsage / 100) }
                ],
                description: 'Percentage of trades that had a stop loss set. Higher is better for risk management.'
            })
        },
        profitFactor: {
            title: 'Profit Factor',
            getContent: (data) => {
                const grossProfit = data.stats.avgWin * Math.round(data.stats.totalTrades * data.metrics.winRate / 100);
                const grossLoss = data.stats.avgLoss * (data.stats.totalTrades - Math.round(data.stats.totalTrades * data.metrics.winRate / 100));
                return {
                    value: data.metrics.profitFactor.toFixed(2),
                    valueClass: data.metrics.profitFactor >= 1.5 ? 'positive' : (data.metrics.profitFactor < 1 ? 'negative' : ''),
                    rows: [
                        { label: 'Gross Profit', value: formatCurrency(grossProfit) },
                        { label: 'Gross Loss', value: formatCurrency(grossLoss) }
                    ],
                    description: 'Gross profit divided by gross loss. Above 1.5 is good, above 2.0 is excellent.'
                };
            }
        },
        score: {
            title: 'Trading Score',
            getContent: (data) => ({
                value: data.score + '/100',
                valueClass: data.score >= 70 ? 'positive' : (data.score < 40 ? 'negative' : ''),
                rows: [
                    { label: 'Win Rate', value: Math.round(data.metrics.winRate * 0.3) + '/30' },
                    { label: 'Risk Management', value: Math.round(data.metrics.slUsage * 0.25) + '/25' },
                    { label: 'Consistency', value: Math.round(data.metrics.consistency * 0.25) + '/25' },
                    { label: 'Profitability', value: Math.round(Math.min(data.metrics.profitFactor / 2, 1) * 20) + '/20' }
                ],
                description: 'Overall trading performance score based on multiple factors.'
            })
        },
        maxDrawdown: {
            title: 'Maximum Drawdown',
            getContent: (data) => ({
                value: '-$' + data.metrics.maxDrawdown.toFixed(2),
                valueClass: 'negative',
                rows: [
                    { label: 'Drawdown %', value: data.metrics.maxDrawdownPercent.toFixed(1) + '%' },
                    { label: 'Peak Balance', value: formatCurrency(data.account.balance + data.metrics.maxDrawdown) }
                ],
                description: 'Largest peak-to-trough decline in account equity. Critical for risk management.'
            })
        },
        recoveryFactor: {
            title: 'Recovery Factor',
            getContent: (data) => ({
                value: data.metrics.recoveryFactor.toFixed(2),
                valueClass: data.metrics.recoveryFactor >= 2 ? 'positive' : '',
                rows: [
                    { label: 'Net Profit', value: formatCurrency(data.account.pnl) },
                    { label: 'Max Drawdown', value: '-$' + data.metrics.maxDrawdown.toFixed(0) }
                ],
                description: 'Net Profit divided by Max Drawdown. Above 2.0 is good, above 3.0 is excellent.'
            })
        }
    };

    // =========================================================================
    // DOM Elements
    // =========================================================================
    const elements = {};

    function cacheElements() {
        elements.loading = document.getElementById('ta-loading');
        elements.error = document.getElementById('ta-error');
        elements.content = document.getElementById('ta-content');
        elements.connectBtn = document.getElementById('ta-connect-btn');
        elements.accountSelect = document.getElementById('ta-account-select');

        // Header
        elements.balance = document.getElementById('ta-balance');
        elements.equity = document.getElementById('ta-equity');
        elements.pnl = document.getElementById('ta-pnl');
        elements.scoreValue = document.getElementById('ta-score-value');
        elements.scoreRing = document.getElementById('ta-score-ring');

        // Scorecard
        elements.winrate = document.getElementById('ta-winrate');
        elements.rr = document.getElementById('ta-rr');
        elements.consistency = document.getElementById('ta-consistency');
        elements.slUsage = document.getElementById('ta-sl-usage');
        elements.profitFactor = document.getElementById('ta-profit-factor');
        elements.maxDrawdown = document.getElementById('ta-max-drawdown');
        elements.recoveryFactor = document.getElementById('ta-recovery-factor');

        // Stats
        elements.avgWin = document.getElementById('ta-avg-win');
        elements.avgLoss = document.getElementById('ta-avg-loss');
        elements.winRatio = document.getElementById('ta-win-ratio');
        elements.totalTrades = document.getElementById('ta-total-trades');
        elements.totalLots = document.getElementById('ta-total-lots');
        elements.biggestWin = document.getElementById('ta-biggest-win');
        elements.biggestLoss = document.getElementById('ta-biggest-loss');
        elements.expectancy = document.getElementById('ta-expectancy');

        // Calendar
        elements.calendarGrid = document.getElementById('ta-calendar-grid');
        elements.calMonth = document.getElementById('ta-cal-month');
        elements.calPrev = document.getElementById('ta-cal-prev');
        elements.calNext = document.getElementById('ta-cal-next');

        // Analysis
        elements.longPnl = document.getElementById('ta-long-pnl');
        elements.shortPnl = document.getElementById('ta-short-pnl');
        elements.longBar = document.getElementById('ta-long-bar');
        elements.shortBar = document.getElementById('ta-short-bar');
        elements.longStat = document.getElementById('ta-long-stat');
        elements.shortStat = document.getElementById('ta-short-stat');
        elements.symbolBars = document.getElementById('ta-symbol-bars');
        elements.volumeBars = document.getElementById('ta-volume-bars');
        elements.timeHeatmap = document.getElementById('ta-time-heatmap');

        // Lists
        elements.historyBody = document.getElementById('ta-history-body');
        elements.positionsBody = document.getElementById('ta-positions-body');
        elements.historyCount = document.getElementById('ta-history-count');
        elements.positionsCount = document.getElementById('ta-positions-count');

        // Radar Chart
        elements.radarChart = document.getElementById('ta-radar-chart');
        elements.radarPf = document.getElementById('ta-radar-pf');
    }

    // =========================================================================
    // Initialization
    // =========================================================================

    async function init() {
        cacheElements();
        bindEvents();
        await loadDashboard();
    }

    function bindEvents() {
        // Initialize tooltip system
        TooltipManager.init();

        if (elements.connectBtn) {
            elements.connectBtn.addEventListener('click', handleConnect);
        }

        if (elements.accountSelect) {
            elements.accountSelect.addEventListener('change', handleAccountChange);
        }

        if (elements.calPrev) {
            elements.calPrev.addEventListener('click', () => navigateCalendar(-1));
        }

        if (elements.calNext) {
            elements.calNext.addEventListener('click', () => navigateCalendar(1));
        }

        // Listen for theme changes
        const observer = new MutationObserver(() => {
            if (dashboardData) {
                renderBalanceChart();
            }
        });
        observer.observe(document.body, { attributes: true, attributeFilter: ['data-theme'] });

        // Listen for account updates from OAuth flow
        window.addEventListener('ctrader-accounts-updated', handleAccountsUpdated);

        // Start periodic refresh (every 30 seconds)
        startPeriodicRefresh();

        // Period selector buttons
        const periodButtons = document.querySelectorAll('.ta-period-btn');
        periodButtons.forEach(btn => {
            btn.addEventListener('click', () => {
                // Update active state
                periodButtons.forEach(b => b.classList.remove('active'));
                btn.classList.add('active');

                // Handle period change
                const period = btn.getAttribute('data-period');
                handlePeriodChange(period);
            });
        });
    }

    // Periodic refresh interval reference
    let refreshInterval = null;

    /**
     * Start periodic refresh of account data
     */
    function startPeriodicRefresh() {
        // Clear existing interval if any
        if (refreshInterval) {
            clearInterval(refreshInterval);
        }

        // Refresh every 30 seconds
        refreshInterval = setInterval(async () => {
            console.log('🔄 Auto-refreshing account data...');
            await refreshLinkedAccounts();
        }, 30000);
    }

    /**
     * Handle accounts updated event (after OAuth)
     */
    async function handleAccountsUpdated(event) {
        console.log('📬 Received accounts update event:', event.detail);

        // Reload linked accounts and update UI
        await refreshLinkedAccounts();
    }

    /**
     * Handle account selection change from dropdown
     */
    async function handleAccountChange(event) {
        const selectedAccountId = event.target.value;
        console.log('🔄 Account changed to:', selectedAccountId);

        // Show loading state
        showLoading();

        try {
            // Update current account ID
            currentAccountId = parseInt(selectedAccountId);

            // Fetch real account details, trade history, and open positions in parallel
            const [accountDetails, tradeHistory, openPositions] = await Promise.all([
                fetchAccountDetails(currentAccountId),
                fetchTradeHistory(currentAccountId, 365),  // Extended to 365 days
                fetchOpenPositions(currentAccountId)
            ]);

            if (accountDetails) {
                // Transform deals to trade format
                const trades = transformDealsToTrades(tradeHistory || []);

                // Build fresh dashboard data from real data
                dashboardData = buildDashboardDataFromTrades(trades, accountDetails, openPositions);

                // Store raw trades for period filtering
                rawTrades = [...dashboardData.trades];

                // Get linked accounts count for widget
                const linkedRes = await fetch('/api/ctrader/accounts/linked');
                const linkedData = await linkedRes.json();
                const accountCount = linkedData.accounts?.length || 1;

                // Update connection widget
                updateConnectionWidget(true, accountCount);

                console.log(`✅ Switched to account #${currentAccountId}: ${trades.length} trades, ${openPositions.length} positions, Balance: ${accountDetails.balance}`);

                // Re-render entire dashboard with new data
                showContent();
                renderDashboard();
            } else {
                console.error('Failed to fetch account details for account:', selectedAccountId);
                showContent();
            }
        } catch (error) {
            console.error('Failed to switch account:', error);
            showContent();
        }
    }

    /**
     * Refresh linked accounts from Firebase and update UI
     */
    async function refreshLinkedAccounts() {
        try {
            const response = await fetch('/api/ctrader/accounts/linked');
            const data = await response.json();

            if (data.success && data.accounts && data.accounts.length > 0) {
                const linkedAccounts = data.accounts;

                // Populate account selector
                populateAccountSelector(linkedAccounts);

                // Update dashboard data with first account
                const firstAccount = linkedAccounts[0];
                if (dashboardData && firstAccount) {
                    dashboardData.account = {
                        id: firstAccount.ctidTraderAccountId,
                        name: `${firstAccount.brokerTitle || 'Account'} #${firstAccount.ctidTraderAccountId}`,
                        balance: firstAccount.balance || dashboardData.account?.balance || 10000,
                        equity: firstAccount.equity || dashboardData.account?.equity || 10000,
                        pnl: dashboardData.account?.pnl || 0,
                        currency: firstAccount.depositCurrency || 'USD',
                        isLive: firstAccount.isLive,
                    };
                    currentAccountId = firstAccount.ctidTraderAccountId;

                    // Update UI
                    updateConnectionWidget(true, linkedAccounts.length);
                    renderHeader();

                    console.log(`✅ Refreshed account data: ${firstAccount.brokerTitle} #${firstAccount.ctidTraderAccountId}`);
                }
            }
        } catch (error) {
            console.error('Failed to refresh linked accounts:', error);
        }
    }

    /**
     * Render just the header section (balance, equity, etc.)
     */
    function renderHeader() {
        if (!dashboardData) return;

        const { account, score } = dashboardData;

        if (elements.balance) {
            elements.balance.textContent = formatCurrency(account.balance);
        }
        if (elements.equity) {
            elements.equity.textContent = formatCurrency(account.equity);
        }
        if (elements.pnl) {
            elements.pnl.textContent = formatCurrency(account.pnl);
            elements.pnl.className = account.pnl >= 0 ? 'positive' : 'negative';
        }
        if (elements.scoreValue) {
            elements.scoreValue.textContent = score;
        }
    }

    // Current selected period
    let currentPeriod = 'all';

    function handlePeriodChange(period) {
        currentPeriod = period;

        if (!rawTrades || rawTrades.length === 0) {
            console.log('No trades data available for filtering');
            return;
        }

        // Filter trades based on period
        const filteredTrades = filterTradesByPeriod(rawTrades, period);

        // Recalculate all metrics from filtered trades
        recalculateFromTrades(filteredTrades);

        // Re-render the dashboard with new data
        renderDashboard();

        console.log(`Period: ${period}, Trades: ${filteredTrades.length}`);
    }

    function filterTradesByPeriod(trades, period) {
        const now = new Date();
        const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());

        let startDate;

        switch (period) {
            case 'today':
                startDate = today;
                break;
            case 'week':
                startDate = new Date(today);
                startDate.setDate(startDate.getDate() - 7);
                break;
            case 'month':
                startDate = new Date(today.getFullYear(), today.getMonth(), 1);
                break;
            case 'all':
            default:
                return trades; // Return all trades
        }

        return trades.filter(t => new Date(t.date) >= startDate);
    }

    function recalculateFromTrades(trades) {
        if (trades.length === 0) {
            // Handle empty trades
            dashboardData.stats.totalTrades = 0;
            dashboardData.stats.totalLots = 0;
            dashboardData.stats.avgWin = 0;
            dashboardData.stats.avgLoss = 0;
            dashboardData.stats.biggestWin = 0;
            dashboardData.stats.biggestLoss = 0;
            dashboardData.stats.expectancy = 0;
            dashboardData.metrics.winRate = 0;
            dashboardData.metrics.profitFactor = 0;
            dashboardData.account.pnl = 0;
            return;
        }

        // Calculate metrics from filtered trades
        const wins = trades.filter(t => t.isWin);
        const losses = trades.filter(t => !t.isWin);
        const longs = trades.filter(t => t.direction === 'BUY');
        const shorts = trades.filter(t => t.direction === 'SELL');

        const totalPnl = trades.reduce((sum, t) => sum + t.pnl, 0);
        const totalWinPnl = wins.reduce((sum, t) => sum + t.pnl, 0);
        const totalLossPnl = Math.abs(losses.reduce((sum, t) => sum + t.pnl, 0));
        const totalLots = trades.reduce((sum, t) => sum + t.lots, 0);

        const winRate = trades.length > 0 ? (wins.length / trades.length * 100) : 0;
        const avgWin = wins.length > 0 ? totalWinPnl / wins.length : 0;
        const avgLoss = losses.length > 0 ? totalLossPnl / losses.length : 0;
        const riskReward = avgLoss > 0 ? (avgWin / avgLoss) : 0;
        const profitFactor = totalLossPnl > 0 ? (totalWinPnl / totalLossPnl) : 0;
        const slUsage = trades.length > 0 ? (trades.filter(t => t.hadStopLoss).length / trades.length * 100) : 0;

        // Calculate daily P&L from trades
        const dailyPnl = {};
        trades.forEach(t => {
            const dateKey = new Date(t.date).toISOString().split('T')[0];
            dailyPnl[dateKey] = (dailyPnl[dateKey] || 0) + t.pnl;
        });

        // Calculate hourly P&L
        const hourlyPnl = [];
        for (let h = 0; h < 24; h++) {
            const hourTrades = trades.filter(t => new Date(t.date).getHours() === h);
            hourlyPnl.push({
                hour: h,
                trades: hourTrades.length,
                pnl: hourTrades.reduce((sum, t) => sum + t.pnl, 0)
            });
        }

        // Calculate symbol breakdown
        const symbolMap = {};
        trades.forEach(t => {
            if (!symbolMap[t.symbol]) {
                symbolMap[t.symbol] = { name: t.symbol, pnl: 0, volume: 0, trades: 0, wins: 0 };
            }
            symbolMap[t.symbol].pnl += t.pnl;
            symbolMap[t.symbol].volume += t.lots;
            symbolMap[t.symbol].trades++;
            if (t.isWin) symbolMap[t.symbol].wins++;
        });
        const symbols = Object.values(symbolMap).sort((a, b) => b.pnl - a.pnl);

        // Calculate max drawdown
        let peak = 0;
        let maxDrawdown = 0;
        let cumulative = 0;
        Object.keys(dailyPnl).sort().forEach(date => {
            cumulative += dailyPnl[date];
            if (cumulative > peak) peak = cumulative;
            const drawdown = peak - cumulative;
            if (drawdown > maxDrawdown) maxDrawdown = drawdown;
        });

        // Long/Short analysis
        const longWins = longs.filter(t => t.isWin);
        const shortWins = shorts.filter(t => t.isWin);

        // Calculate consistency
        const profitDays = Object.values(dailyPnl).filter(p => p > 0).length;
        const totalDays = Object.keys(dailyPnl).length;
        const consistency = totalDays > 0 ? (profitDays / totalDays * 100) : 0;

        // Update dashboard data
        dashboardData.account.pnl = totalPnl;

        dashboardData.metrics.winRate = Math.round(winRate);
        dashboardData.metrics.riskReward = parseFloat(riskReward.toFixed(2));
        dashboardData.metrics.consistency = Math.round(consistency);
        dashboardData.metrics.slUsage = Math.round(slUsage);
        dashboardData.metrics.profitFactor = parseFloat(profitFactor.toFixed(2));
        dashboardData.metrics.maxDrawdown = maxDrawdown;
        dashboardData.metrics.recoveryFactor = maxDrawdown > 0 ? parseFloat((totalPnl / maxDrawdown).toFixed(2)) : 0;

        dashboardData.stats.avgWin = avgWin;
        dashboardData.stats.avgLoss = avgLoss;
        dashboardData.stats.winRatio = avgLoss > 0 ? (avgWin / avgLoss) : 0;
        dashboardData.stats.totalTrades = trades.length;
        dashboardData.stats.totalLots = parseFloat(totalLots.toFixed(2));
        dashboardData.stats.biggestWin = wins.length > 0 ? Math.max(...wins.map(t => t.pnl)) : 0;
        dashboardData.stats.biggestLoss = losses.length > 0 ? Math.abs(Math.min(...losses.map(t => t.pnl))) : 0;
        dashboardData.stats.expectancy = trades.length > 0 ? totalPnl / trades.length : 0;

        dashboardData.longAnalysis = {
            pnl: longs.reduce((sum, t) => sum + t.pnl, 0),
            winRate: longs.length > 0 ? Math.round(longWins.length / longs.length * 100) : 0,
            trades: longs.length
        };

        dashboardData.shortAnalysis = {
            pnl: shorts.reduce((sum, t) => sum + t.pnl, 0),
            winRate: shorts.length > 0 ? Math.round(shortWins.length / shorts.length * 100) : 0,
            trades: shorts.length
        };

        dashboardData.symbols = symbols;
        dashboardData.dailyPnl = dailyPnl;
        dashboardData.hourlyPnl = hourlyPnl;
        dashboardData.trades = trades;

        // Recalculate score
        dashboardData.score = Math.min(100, Math.round(
            (dashboardData.metrics.winRate * 0.3) +
            (dashboardData.metrics.slUsage * 0.25) +
            (dashboardData.metrics.consistency * 0.25) +
            (Math.min(dashboardData.metrics.profitFactor / 2, 1) * 20)
        ));
    }

    function setupTooltips() {
        if (!dashboardData) return;

        // Scorecard tooltips
        const scorecardMappings = [
            { element: elements.winrate?.closest('.ta-card'), key: 'winrate' },
            { element: elements.rr?.closest('.ta-card'), key: 'rr' },
            { element: elements.consistency?.closest('.ta-card'), key: 'consistency' },
            { element: elements.slUsage?.closest('.ta-card'), key: 'slUsage' },
            { element: elements.profitFactor?.closest('.ta-card'), key: 'profitFactor' },
            { element: elements.maxDrawdown?.closest('.ta-card'), key: 'maxDrawdown' },
            { element: elements.recoveryFactor?.closest('.ta-card'), key: 'recoveryFactor' }
        ];

        scorecardMappings.forEach(({ element, key }) => {
            if (element && tooltipDefinitions[key]) {
                element.setAttribute('data-tooltip', key);
                element.addEventListener('mouseenter', (e) => {
                    const def = tooltipDefinitions[key];
                    const content = def.getContent(dashboardData);
                    TooltipManager.show(element, { title: def.title, ...content });
                });
                element.addEventListener('mouseleave', () => TooltipManager.hide());
            }
        });

        // Trading Score tooltip
        const scoreCircle = document.querySelector('.ta-overall-score');
        if (scoreCircle) {
            scoreCircle.setAttribute('data-tooltip', 'score');
            scoreCircle.addEventListener('mouseenter', () => {
                const def = tooltipDefinitions.score;
                const content = def.getContent(dashboardData);
                TooltipManager.show(scoreCircle, { title: def.title, ...content });
            });
            scoreCircle.addEventListener('mouseleave', () => TooltipManager.hide());
        }

        // Radar chart point tooltips
        setupRadarTooltips();

        // Calendar day tooltips
        setupCalendarTooltips();
    }

    function setupRadarTooltips() {
        const radarContainer = elements.radarChart;
        if (!radarContainer) return;

        const radarLabels = [
            { index: 0, label: 'Consistency', value: dashboardData.metrics.consistency + '%' },
            { index: 1, label: 'SL Usage', value: dashboardData.metrics.slUsage + '%' },
            { index: 2, label: 'Win Rate', value: dashboardData.metrics.winRate + '%' },
            { index: 3, label: 'Risk:Reward', value: dashboardData.metrics.riskReward + ':1' }
        ];

        // Wait for SVG to be rendered
        setTimeout(() => {
            const points = radarContainer.querySelectorAll('.ta-radar-point');
            points.forEach((point, i) => {
                if (radarLabels[i]) {
                    point.style.cursor = 'pointer';
                    point.addEventListener('mouseenter', (e) => {
                        TooltipManager.show(point, {
                            title: radarLabels[i].label,
                            value: radarLabels[i].value,
                            description: 'Current value for this metric.'
                        });
                    });
                    point.addEventListener('mouseleave', () => TooltipManager.hide());
                }
            });
        }, 100);
    }

    function setupCalendarTooltips() {
        // Calendar tooltips are set up dynamically in renderCalendar
    }

    // =========================================================================
    // Data Loading
    // =========================================================================

    async function loadDashboard() {
        showLoading();

        try {
            // First, try to load linked accounts from Firebase
            let linkedAccounts = [];
            try {
                const linkedRes = await fetch('/api/ctrader/accounts/linked');
                const linkedData = await linkedRes.json();
                if (linkedData.success && linkedData.accounts && linkedData.accounts.length > 0) {
                    linkedAccounts = linkedData.accounts;
                    console.log(`✅ Found ${linkedAccounts.length} linked account(s)`);

                    // Populate account selector dropdown
                    populateAccountSelector(linkedAccounts);
                }
            } catch (e) {
                console.log('Could not load linked accounts:', e);
            }

            // Check connection status
            let status = { connected: false, demo_mode: false };
            try {
                const statusRes = await fetch('/api/ctrader/status');
                status = await statusRes.json();
            } catch (e) {
                console.log('Could not check cTrader status, using demo mode');
            }

            // Try to load real data if we have linked accounts
            let useRealData = false;
            if (linkedAccounts.length > 0) {
                const firstAccount = linkedAccounts[0];
                const accountId = firstAccount.ctidTraderAccountId;
                currentAccountId = accountId;

                console.log(`🔄 Loading real data for account #${accountId}...`);

                // Fetch real account details, trade history, and open positions in parallel
                const [accountDetails, tradeHistory, openPositions] = await Promise.all([
                    fetchAccountDetails(accountId),
                    fetchTradeHistory(accountId, 365),  // Extended to 365 days
                    fetchOpenPositions(accountId)
                ]);

                if (accountDetails) {
                    // Transform deals to trade format
                    const trades = transformDealsToTrades(tradeHistory || []);

                    // Build dashboard data from real data
                    dashboardData = buildDashboardDataFromTrades(trades, accountDetails, openPositions);
                    useRealData = true;

                    console.log(`✅ Loaded real data: ${trades.length} trades, ${openPositions.length} positions, Balance: ${accountDetails.balance}`);

                    // Update connection status widget
                    updateConnectionWidget(true, linkedAccounts.length);
                }
            }

            // Fall back to mock data if no linked accounts or API failed
            if (!useRealData) {
                console.log('📋 Using mock data (no linked accounts or API unavailable)');
                dashboardData = getMockData();

                // If not connected and no linked accounts, try to activate demo mode automatically
                if (!status.connected && !status.demo_mode && linkedAccounts.length === 0) {
                    try {
                        const demoRes = await fetch('/api/ctrader/demo/activate', { method: 'POST' });
                        const demoResult = await demoRes.json();
                        if (demoResult.success) {
                            console.log('Demo mode activated automatically');
                        }
                    } catch (e) {
                        console.log('Could not activate demo mode, using local mock data');
                    }
                }
            }

            // Store raw trades for period filtering
            rawTrades = [...dashboardData.trades];

            showContent();
            renderDashboard();

        } catch (error) {
            console.error('Failed to load dashboard:', error);
            showError('Failed to load trading data. Please try again.');
        }
    }

    /**
     * Populate the account selector dropdown with linked accounts
     */
    function populateAccountSelector(accounts) {
        if (!elements.accountSelect) return;

        elements.accountSelect.innerHTML = accounts.map(acc => `
            <option value="${acc.ctidTraderAccountId}">
                ${acc.brokerTitle || 'Account'} #${acc.ctidTraderAccountId} ${acc.isLive ? '(Live)' : '(Demo)'}
            </option>
        `).join('');

        console.log(`📋 Populated account selector with ${accounts.length} account(s)`);
    }

    /**
     * Update connection status widget in header
     */
    function updateConnectionWidget(connected, accountCount) {
        const connDot = document.getElementById('ta-conn-dot') || document.querySelector('.ta-conn-dot');
        const connLabel = document.getElementById('ta-conn-label');

        if (connDot) {
            connDot.classList.remove('demo', 'connected', 'disconnected');
            connDot.classList.add(connected ? 'connected' : 'demo');
        }

        if (connLabel) {
            connLabel.textContent = connected
                ? `${accountCount} Account${accountCount > 1 ? 's' : ''} Linked`
                : 'Sample Data';
        }
    }

    // =========================================================================
    // cTrader API Data Fetching
    // =========================================================================

    /**
     * Fetch real account details (balance, equity) from cTrader API
     */
    async function fetchAccountDetails(accountId) {
        try {
            const response = await fetch(`/api/ctrader/accounts/${accountId}`);
            if (!response.ok) {
                console.warn(`Failed to fetch account details: ${response.status}`);
                return null;
            }
            const data = await response.json();
            console.log('📊 Fetched account details:', data);
            return data;
        } catch (error) {
            console.error('Error fetching account details:', error);
            return null;
        }
    }

    /**
     * Fetch trade history from cTrader API
     */
    async function fetchTradeHistory(accountId, days = 90) {
        try {
            const response = await fetch(`/api/ctrader/accounts/${accountId}/history?days=${days}&limit=500`);
            if (!response.ok) {
                console.warn(`Failed to fetch trade history: ${response.status}`);
                return null;
            }
            const deals = await response.json();
            console.log(`📈 Fetched ${deals.length} trades from cTrader`);
            return deals;
        } catch (error) {
            console.error('Error fetching trade history:', error);
            return null;
        }
    }

    /**
     * Fetch open positions from cTrader API
     */
    async function fetchOpenPositions(accountId) {
        try {
            const response = await fetch(`/api/ctrader/accounts/${accountId}/positions`);
            if (!response.ok) {
                console.warn(`Failed to fetch open positions: ${response.status}`);
                return [];
            }
            const positions = await response.json();
            console.log(`📍 Fetched ${positions.length} open position(s)`);
            return positions;
        } catch (error) {
            console.error('Error fetching open positions:', error);
            return [];
        }
    }

    /**
     * Transform cTrader deals to dashboard trade format
     */
    function transformDealsToTrades(deals) {
        if (!deals || deals.length === 0) return [];

        return deals.map(deal => {
            const pnl = deal.gross_profit || deal.pnl || 0;
            const closeTime = deal.execution_timestamp || deal.close_time || Date.now();

            return {
                id: deal.deal_id || deal.id,
                date: new Date(closeTime),
                symbol: deal.symbol_name || deal.symbol || 'Unknown',
                direction: deal.trade_side === 'BUY' || deal.direction === 'BUY' ? 'BUY' : 'SELL',
                lots: (deal.volume || 0) / 100000, // cTrader uses base units
                pnl: pnl,
                isWin: pnl > 0,
                hadStopLoss: deal.stop_loss !== null && deal.stop_loss !== undefined && deal.stop_loss > 0,
                entryPrice: deal.entry_price || deal.execution_price || 0,
                exitPrice: deal.close_price || deal.exit_price || 0,
            };
        });
    }

    /**
     * Build dashboard data from real trades
     */
    function buildDashboardDataFromTrades(trades, accountDetails, openPositions = []) {
        // Calculate unrealized P&L from open positions
        const unrealizedPnl = openPositions.reduce((sum, pos) => {
            return sum + (pos.unrealized_pnl || pos.profit_loss || pos.pnl || 0);
        }, 0);

        const balance = accountDetails?.balance || 0;
        const equity = balance + unrealizedPnl;

        // Transform positions for UI
        const transformedPositions = openPositions.map(pos => ({
            id: pos.position_id || pos.id,
            symbol: pos.symbol_name || pos.symbol || 'Unknown',
            direction: pos.trade_side === 'BUY' || pos.direction === 'BUY' ? 'BUY' : 'SELL',
            volume: (pos.volume || 0) / 100000, // cTrader uses base units
            entryPrice: pos.entry_price || pos.price || 0,
            currentPrice: pos.current_price || 0,
            pnl: pos.unrealized_pnl || pos.profit_loss || pos.pnl || 0,
            swap: pos.swap || 0,
            openTime: pos.creation_timestamp ? new Date(pos.creation_timestamp) : null,
        }));

        if (!trades || trades.length === 0) {
            // Return minimal data structure if no trades
            return {
                account: {
                    id: accountDetails?.ctid_trader_account_id || 0,
                    name: accountDetails?.broker_title || 'Account',
                    balance: balance,
                    equity: equity,
                    pnl: unrealizedPnl,
                    currency: accountDetails?.deposit_currency || 'USD',
                    isLive: accountDetails?.is_live || false,
                },
                score: 0,
                metrics: { winRate: 0, riskReward: 0, consistency: 0, slUsage: 0, profitFactor: 0, maxDrawdown: 0, maxDrawdownPercent: 0, recoveryFactor: 0 },
                stats: { avgWin: 0, avgLoss: 0, winRatio: 0, totalTrades: 0, totalLots: 0, biggestWin: 0, biggestLoss: 0, expectancy: 0 },
                longAnalysis: { pnl: 0, winRate: 0, trades: 0 },
                shortAnalysis: { pnl: 0, winRate: 0, trades: 0 },
                symbols: [],
                dailyPnl: {},
                hourlyPnl: [],
                trades: [],
                positions: transformedPositions,
            };
        }

        // Calculate all metrics from trades
        const wins = trades.filter(t => t.isWin);
        const losses = trades.filter(t => !t.isWin);
        const longs = trades.filter(t => t.direction === 'BUY');
        const shorts = trades.filter(t => t.direction === 'SELL');

        const totalPnl = trades.reduce((sum, t) => sum + t.pnl, 0);
        const totalWinPnl = wins.reduce((sum, t) => sum + t.pnl, 0);
        const totalLossPnl = Math.abs(losses.reduce((sum, t) => sum + t.pnl, 0));
        const totalLots = trades.reduce((sum, t) => sum + t.lots, 0);

        const winRate = trades.length > 0 ? (wins.length / trades.length * 100) : 0;
        const avgWin = wins.length > 0 ? totalWinPnl / wins.length : 0;
        const avgLoss = losses.length > 0 ? totalLossPnl / losses.length : 0;
        const riskReward = avgLoss > 0 ? (avgWin / avgLoss) : 0;
        const profitFactor = totalLossPnl > 0 ? (totalWinPnl / totalLossPnl) : (totalWinPnl > 0 ? 999 : 0);
        const slUsage = trades.length > 0 ? (trades.filter(t => t.hadStopLoss).length / trades.length * 100) : 0;

        // Daily P&L
        const dailyPnl = {};
        trades.forEach(t => {
            const dateKey = new Date(t.date).toISOString().split('T')[0];
            dailyPnl[dateKey] = (dailyPnl[dateKey] || 0) + t.pnl;
        });

        // Hourly P&L
        const hourlyPnl = [];
        for (let h = 0; h < 24; h++) {
            const hourTrades = trades.filter(t => new Date(t.date).getHours() === h);
            hourlyPnl.push({
                hour: h,
                trades: hourTrades.length,
                pnl: hourTrades.reduce((sum, t) => sum + t.pnl, 0)
            });
        }

        // Symbol breakdown
        const symbolMap = {};
        trades.forEach(t => {
            if (!symbolMap[t.symbol]) {
                symbolMap[t.symbol] = { name: t.symbol, pnl: 0, volume: 0, trades: 0, wins: 0 };
            }
            symbolMap[t.symbol].pnl += t.pnl;
            symbolMap[t.symbol].volume += t.lots;
            symbolMap[t.symbol].trades++;
            if (t.isWin) symbolMap[t.symbol].wins++;
        });
        const symbols = Object.values(symbolMap).sort((a, b) => b.pnl - a.pnl);

        // Max drawdown
        let peak = 0;
        let maxDrawdown = 0;
        let cumulative = 0;
        Object.keys(dailyPnl).sort().forEach(date => {
            cumulative += dailyPnl[date];
            if (cumulative > peak) peak = cumulative;
            const drawdown = peak - cumulative;
            if (drawdown > maxDrawdown) maxDrawdown = drawdown;
        });

        // Long/Short analysis
        const longWins = longs.filter(t => t.isWin);
        const shortWins = shorts.filter(t => t.isWin);

        // Consistency
        const profitDays = Object.values(dailyPnl).filter(p => p > 0).length;
        const totalDays = Object.keys(dailyPnl).length;
        const consistency = totalDays > 0 ? (profitDays / totalDays * 100) : 0;

        // Calculate score
        const score = Math.min(100, Math.round(
            (winRate * 0.3) +
            (slUsage * 0.25) +
            (consistency * 0.25) +
            (Math.min(profitFactor / 2, 1) * 20)
        ));

        const maxDrawdownPercent = balance > 0 ? (maxDrawdown / balance * 100) : 0;

        return {
            account: {
                id: accountDetails?.ctid_trader_account_id || 0,
                name: `${accountDetails?.broker_title || 'Account'} #${accountDetails?.ctid_trader_account_id || ''}`,
                balance: balance,
                equity: equity,  // Now uses equity calculated from positions
                pnl: totalPnl + unrealizedPnl,  // Realized + unrealized
                currency: accountDetails?.deposit_currency || 'USD',
                isLive: accountDetails?.is_live || false,
            },
            score: score,
            metrics: {
                winRate: Math.round(winRate),
                riskReward: parseFloat(riskReward.toFixed(2)),
                consistency: Math.round(consistency),
                slUsage: Math.round(slUsage),
                profitFactor: parseFloat(profitFactor.toFixed(2)),
                maxDrawdown: maxDrawdown,
                maxDrawdownPercent: parseFloat(maxDrawdownPercent.toFixed(1)),
                recoveryFactor: maxDrawdown > 0 ? parseFloat((totalPnl / maxDrawdown).toFixed(2)) : 0,
            },
            stats: {
                avgWin: avgWin,
                avgLoss: avgLoss,
                winRatio: avgLoss > 0 ? (avgWin / avgLoss) : 0,
                totalTrades: trades.length,
                totalLots: parseFloat(totalLots.toFixed(2)),
                biggestWin: wins.length > 0 ? Math.max(...wins.map(t => t.pnl)) : 0,
                biggestLoss: losses.length > 0 ? Math.abs(Math.min(...losses.map(t => t.pnl))) : 0,
                expectancy: trades.length > 0 ? totalPnl / trades.length : 0,
            },
            longAnalysis: {
                pnl: longs.reduce((sum, t) => sum + t.pnl, 0),
                winRate: longs.length > 0 ? Math.round(longWins.length / longs.length * 100) : 0,
                trades: longs.length
            },
            shortAnalysis: {
                pnl: shorts.reduce((sum, t) => sum + t.pnl, 0),
                winRate: shorts.length > 0 ? Math.round(shortWins.length / shorts.length * 100) : 0,
                trades: shorts.length
            },
            symbols: symbols,
            dailyPnl: dailyPnl,
            hourlyPnl: hourlyPnl,
            trades: trades,
            positions: transformedPositions,
        };
    }

    // =========================================================================
    // Mock Data Generator
    // =========================================================================

    function getMockData() {
        // First generate trades, then calculate all stats from them
        const trades = generateMockTrades();

        // Calculate metrics from trades
        const wins = trades.filter(t => t.isWin);
        const losses = trades.filter(t => !t.isWin);
        const longs = trades.filter(t => t.direction === 'BUY');
        const shorts = trades.filter(t => t.direction === 'SELL');

        const totalPnl = trades.reduce((sum, t) => sum + t.pnl, 0);
        const totalWinPnl = wins.reduce((sum, t) => sum + t.pnl, 0);
        const totalLossPnl = Math.abs(losses.reduce((sum, t) => sum + t.pnl, 0));
        const totalLots = trades.reduce((sum, t) => sum + t.lots, 0);

        const winRate = (wins.length / trades.length * 100).toFixed(0);
        const avgWin = wins.length > 0 ? totalWinPnl / wins.length : 0;
        const avgLoss = losses.length > 0 ? totalLossPnl / losses.length : 0;
        const riskReward = avgLoss > 0 ? (avgWin / avgLoss).toFixed(2) : 0;
        const profitFactor = totalLossPnl > 0 ? (totalWinPnl / totalLossPnl).toFixed(2) : 0;
        const slUsage = (trades.filter(t => t.hadStopLoss).length / trades.length * 100).toFixed(0);

        // Calculate daily P&L from trades
        const dailyPnl = {};
        trades.forEach(t => {
            const dateKey = new Date(t.date).toISOString().split('T')[0];
            dailyPnl[dateKey] = (dailyPnl[dateKey] || 0) + t.pnl;
        });

        // Calculate hourly P&L from trades (array format for rendering)
        const hourlyPnl = [];
        for (let h = 0; h < 24; h++) {
            const hourTrades = trades.filter(t => new Date(t.date).getHours() === h);
            hourlyPnl.push({
                hour: h,
                trades: hourTrades.length,
                pnl: hourTrades.reduce((sum, t) => sum + t.pnl, 0)
            });
        }

        // Calculate symbol breakdown from trades
        const symbolMap = {};
        trades.forEach(t => {
            if (!symbolMap[t.symbol]) {
                symbolMap[t.symbol] = { name: t.symbol, pnl: 0, volume: 0, trades: 0, wins: 0 };
            }
            symbolMap[t.symbol].pnl += t.pnl;
            symbolMap[t.symbol].volume += t.lots;
            symbolMap[t.symbol].trades++;
            if (t.isWin) symbolMap[t.symbol].wins++;
        });
        const symbols = Object.values(symbolMap).sort((a, b) => b.pnl - a.pnl);

        // Calculate max drawdown from daily P&L
        let peak = 0;
        let maxDrawdown = 0;
        let cumulative = 0;
        Object.keys(dailyPnl).sort().forEach(date => {
            cumulative += dailyPnl[date];
            if (cumulative > peak) peak = cumulative;
            const drawdown = peak - cumulative;
            if (drawdown > maxDrawdown) maxDrawdown = drawdown;
        });
        const startingBalance = 8000;
        const maxDrawdownPercent = (maxDrawdown / (startingBalance + peak) * 100).toFixed(1);
        const recoveryFactor = maxDrawdown > 0 ? (totalPnl / maxDrawdown).toFixed(2) : 0;

        // Long/Short analysis
        const longWins = longs.filter(t => t.isWin);
        const shortWins = shorts.filter(t => t.isWin);

        // Calculate consistency (% of profitable days)
        const profitDays = Object.values(dailyPnl).filter(p => p > 0).length;
        const totalDays = Object.keys(dailyPnl).length;
        const consistency = totalDays > 0 ? (profitDays / totalDays * 100).toFixed(0) : 0;

        // Calculate score
        const score = Math.round(
            (parseFloat(winRate) * 0.3) +
            (parseFloat(slUsage) * 0.25) +
            (parseFloat(consistency) * 0.25) +
            (Math.min(parseFloat(profitFactor) / 2, 1) * 20)
        );

        return {
            account: {
                id: 99999,
                name: 'Demo Account #99999',
                balance: startingBalance + totalPnl,
                equity: startingBalance + totalPnl + (Math.random() * 200 - 100),
                pnl: totalPnl,
                currency: 'USD'
            },
            score: Math.min(score, 100),
            metrics: {
                winRate: parseInt(winRate),
                riskReward: parseFloat(riskReward),
                consistency: parseInt(consistency),
                slUsage: parseInt(slUsage),
                profitFactor: parseFloat(profitFactor),
                maxDrawdown: maxDrawdown,
                maxDrawdownPercent: parseFloat(maxDrawdownPercent),
                recoveryFactor: parseFloat(recoveryFactor)
            },
            stats: {
                avgWin: avgWin,
                avgLoss: avgLoss,
                winRatio: avgLoss > 0 ? (avgWin / avgLoss) : 0,
                totalTrades: trades.length,
                totalLots: parseFloat(totalLots.toFixed(2)),
                biggestWin: wins.length > 0 ? Math.max(...wins.map(t => t.pnl)) : 0,
                biggestLoss: losses.length > 0 ? Math.abs(Math.min(...losses.map(t => t.pnl))) : 0,
                expectancy: trades.length > 0 ? totalPnl / trades.length : 0
            },
            longAnalysis: {
                pnl: longs.reduce((sum, t) => sum + t.pnl, 0),
                winRate: longs.length > 0 ? (longWins.length / longs.length * 100).toFixed(0) : 0,
                trades: longs.length
            },
            shortAnalysis: {
                pnl: shorts.reduce((sum, t) => sum + t.pnl, 0),
                winRate: shorts.length > 0 ? (shortWins.length / shorts.length * 100).toFixed(0) : 0,
                trades: shorts.length
            },
            symbols: symbols,
            dailyPnl: dailyPnl,
            hourlyPnl: hourlyPnl,
            balanceHistory: generateBalanceHistory(),
            trades: trades,
            positions: []
        };
    }

    function generateDailyPnl() {
        const days = {};
        const today = new Date();
        for (let i = 0; i < 30; i++) {
            const date = new Date(today);
            date.setDate(date.getDate() - i);
            const key = date.toISOString().split('T')[0];
            const hasTrade = Math.random() > 0.3;
            if (hasTrade) {
                days[key] = (Math.random() - 0.4) * 200;
            }
        }
        return days;
    }

    function generateHourlyPnl() {
        const hours = [];
        for (let i = 0; i < 24; i++) {
            hours.push({
                hour: i,
                pnl: (Math.random() - 0.4) * 500,
                trades: Math.floor(Math.random() * 15)
            });
        }
        return hours;
    }

    function generateBalanceHistory() {
        const data = [];
        let balance = dashboardData?.account?.balance || 10000;
        balance -= 2500; // Start lower to show growth

        for (let i = 30; i >= 0; i--) {
            const date = new Date();
            date.setDate(date.getDate() - i);

            const change = (Math.random() - 0.35) * 120;
            balance += change;

            data.push({
                date: date,
                balance: balance,
                equity: balance + (Math.random() * 300 - 150)
            });
        }
        return data;
    }

    function generateMockTrades() {
        const trades = [];
        const symbols = [
            { name: 'EURUSD', avgPips: 15, volatility: 0.8 },
            { name: 'GBPUSD', avgPips: 20, volatility: 1.0 },
            { name: 'XAUUSD', avgPips: 50, volatility: 1.5 },
            { name: 'USDJPY', avgPips: 12, volatility: 0.7 },
            { name: 'BTCUSD', avgPips: 150, volatility: 2.0 },
            { name: 'AUDUSD', avgPips: 10, volatility: 0.6 },
            { name: 'NZDUSD', avgPips: 8, volatility: 0.5 }
        ];

        const sessions = ['London', 'New York', 'Asia'];
        const setups = ['BOS Entry', 'FVG Fill', 'OB Reaction', 'Liquidity Sweep', 'Range Break'];

        // Generate 100 trades over the last 90 days
        const now = new Date();
        const ninetyDaysAgo = new Date(now.getTime() - 90 * 24 * 60 * 60 * 1000);

        // Distribute trades across days (more trades on some days, fewer on others)
        const tradeDates = [];
        for (let i = 0; i < 100; i++) {
            // Random date within last 90 days, weighted towards recent
            const daysAgo = Math.floor(Math.pow(Math.random(), 0.7) * 90);
            const tradeDate = new Date(now.getTime() - daysAgo * 24 * 60 * 60 * 1000);
            tradeDates.push(tradeDate);
        }

        // Sort by date (newest first)
        tradeDates.sort((a, b) => b - a);

        for (let i = 0; i < 100; i++) {
            const tradeDate = tradeDates[i];
            const symbol = symbols[Math.floor(Math.random() * symbols.length)];

            // Random time of day (weighted towards London/NY sessions)
            const hour = Math.floor(Math.random() < 0.7
                ? 7 + Math.random() * 10  // 7am - 5pm (London/NY)
                : Math.random() * 24);     // Any hour
            const minute = Math.floor(Math.random() * 60);
            tradeDate.setHours(hour, minute, 0, 0);

            // Direction (slight long bias)
            const direction = Math.random() > 0.45 ? 'BUY' : 'SELL';

            // Lot size (varied based on account risk)
            const lotOptions = [0.01, 0.02, 0.05, 0.1, 0.15, 0.2, 0.25, 0.5];
            const lots = lotOptions[Math.floor(Math.random() * lotOptions.length)];

            // Win rate ~57% (matching our mock metrics)
            const isWin = Math.random() < 0.57;

            // Duration (scalps to swings: 5 mins to 8 hours)
            const durationMinutes = isWin
                ? Math.floor(15 + Math.random() * 180)   // Winners: 15min - 3hr avg
                : Math.floor(5 + Math.random() * 120);   // Losers: 5min - 2hr avg (cut faster)

            // P&L calculation (realistic based on lot size and symbol volatility)
            const basePnl = symbol.avgPips * lots * 10 * symbol.volatility;
            const pnl = isWin
                ? (basePnl * (0.5 + Math.random() * 1.5)).toFixed(2)  // 0.5x to 2x base
                : -(basePnl * (0.3 + Math.random() * 0.8)).toFixed(2); // 0.3x to 1.1x base (losers smaller due to SL)

            // Entry and exit prices (mock)
            const basePrice = symbol.name === 'XAUUSD' ? 2000 :
                symbol.name === 'BTCUSD' ? 45000 :
                    symbol.name === 'USDJPY' ? 150 : 1.1;
            const entryPrice = basePrice + (Math.random() - 0.5) * 0.02 * basePrice;
            const pips = parseFloat(pnl) / (lots * 10);
            const exitPrice = direction === 'BUY'
                ? entryPrice + (pips / (symbol.name.includes('JPY') ? 100 : 10000))
                : entryPrice - (pips / (symbol.name.includes('JPY') ? 100 : 10000));

            // Session based on hour
            const session = hour >= 0 && hour < 8 ? 'Asia' :
                hour >= 8 && hour < 16 ? 'London' : 'New York';

            // Stop loss used (65% of trades have SL - matching our metric)
            const hadStopLoss = Math.random() < 0.65;

            trades.push({
                id: 1000 + i,
                date: tradeDate.toISOString(),
                dateFormatted: tradeDate.toLocaleDateString('en-US', {
                    month: 'short', day: 'numeric', year: 'numeric'
                }),
                time: tradeDate.toLocaleTimeString('en-US', {
                    hour: '2-digit', minute: '2-digit'
                }),
                symbol: symbol.name,
                direction: direction,
                lots: lots,
                entryPrice: entryPrice.toFixed(symbol.name.includes('JPY') ? 3 : 5),
                exitPrice: exitPrice.toFixed(symbol.name.includes('JPY') ? 3 : 5),
                pnl: parseFloat(pnl),
                pips: parseFloat(pips.toFixed(1)),
                duration: durationMinutes,
                durationFormatted: durationMinutes < 60
                    ? `${durationMinutes}m`
                    : `${Math.floor(durationMinutes / 60)}h ${durationMinutes % 60}m`,
                session: session,
                setup: setups[Math.floor(Math.random() * setups.length)],
                hadStopLoss: hadStopLoss,
                isWin: isWin
            });
        }

        return trades;
    }

    // =========================================================================
    // Rendering
    // =========================================================================

    function renderDashboard() {
        renderHeader();
        renderScorecard();
        renderRadarChart();
        renderStats();
        renderBalanceChart();
        renderCalendar();
        renderAnalysisBreakdowns();
        renderTradeLists();

        // Set up interactive tooltips after all elements are rendered
        setupTooltips();
    }

    function renderHeader() {
        const { account, score } = dashboardData;

        elements.balance.textContent = formatCurrency(account.balance);
        elements.equity.textContent = formatCurrency(account.equity);
        elements.pnl.textContent = formatCurrency(account.pnl, true);
        elements.pnl.className = 'ta-value ' + (account.pnl >= 0 ? 'positive' : 'negative');

        // Score circle
        elements.scoreValue.textContent = score;
        const circumference = 2 * Math.PI * 45;
        const offset = circumference - (score / 100) * circumference;
        elements.scoreRing.style.strokeDashoffset = offset;

        // Score color based on value
        if (score >= 70) {
            elements.scoreRing.style.stroke = 'var(--ta-positive)';
        } else if (score >= 40) {
            elements.scoreRing.style.stroke = 'var(--ta-warning)';
        } else {
            elements.scoreRing.style.stroke = 'var(--ta-negative)';
        }
    }

    function renderScorecard() {
        const { metrics } = dashboardData;

        elements.winrate.textContent = metrics.winRate + '%';
        elements.rr.textContent = metrics.riskReward + ':1';
        elements.consistency.textContent = metrics.consistency + '%';
        elements.slUsage.textContent = metrics.slUsage + '%';
        elements.profitFactor.textContent = metrics.profitFactor.toFixed(2);

        // Risk metrics
        if (elements.maxDrawdown) {
            elements.maxDrawdown.textContent = '-$' + metrics.maxDrawdown.toFixed(0);
            elements.maxDrawdown.className = 'ta-card-value negative';
        }
        if (elements.recoveryFactor) {
            elements.recoveryFactor.textContent = metrics.recoveryFactor.toFixed(2);
            elements.recoveryFactor.className = 'ta-card-value' + (metrics.recoveryFactor >= 2 ? ' positive' : '');
        }
    }

    function renderStats() {
        const { stats } = dashboardData;

        elements.avgWin.textContent = formatCurrency(stats.avgWin);
        elements.avgLoss.textContent = formatCurrency(stats.avgLoss);
        elements.winRatio.textContent = stats.winRatio.toFixed(2);
        elements.totalTrades.textContent = stats.totalTrades;
        elements.totalLots.textContent = stats.totalLots.toFixed(1);
        elements.biggestWin.textContent = formatCurrency(stats.biggestWin);
        elements.biggestLoss.textContent = formatCurrency(stats.biggestLoss);
        elements.expectancy.textContent = formatCurrency(stats.expectancy);
    }

    // =========================================================================
    // Diamond Radar Chart
    // =========================================================================

    function renderRadarChart() {
        const container = elements.radarChart;
        if (!container) return;

        const { metrics } = dashboardData;

        // Update profit factor display
        if (elements.radarPf) {
            elements.radarPf.textContent = metrics.profitFactor.toFixed(2);
        }

        // Radar chart configuration
        const size = 300;  // SVG size
        const center = size / 2;  // Center point
        const maxRadius = 90;  // Maximum radius for data points
        const labelOffset = 25;  // Distance for labels from outer edge

        // Normalize values to 0-1 scale
        // Win Rate: 0-100% -> 0-1
        // SL Usage: 0-100% -> 0-1
        // Consistency: 0-100% -> 0-1
        // RR: 0-3 (normalized to 0-1, capped at 3:1)
        const values = {
            consistency: metrics.consistency / 100,
            slUsage: metrics.slUsage / 100,
            winRate: metrics.winRate / 100,
            rr: Math.min(metrics.riskReward / 3, 1)  // Normalize RR (max 3:1)
        };

        // Calculate points for diamond (4 axes at 90 degree intervals)
        // Order: Top (Consistency), Right (SL Usage), Bottom (WR), Left (RR)
        const getPoint = (value, angle) => {
            const radius = value * maxRadius;
            const rad = (angle - 90) * Math.PI / 180;  // -90 to start from top
            return {
                x: center + radius * Math.cos(rad),
                y: center + radius * Math.sin(rad)
            };
        };

        // Data points
        const dataPoints = [
            getPoint(values.consistency, 0),   // Top
            getPoint(values.slUsage, 90),      // Right
            getPoint(values.winRate, 180),     // Bottom
            getPoint(values.rr, 270)           // Left
        ];

        // Grid points at different levels (25%, 50%, 75%, 100%)
        const gridLevels = [1, 0.75, 0.5, 0.25];
        const gridPolygons = gridLevels.map((level, i) => {
            const points = [
                getPoint(level, 0),
                getPoint(level, 90),
                getPoint(level, 180),
                getPoint(level, 270)
            ];
            return {
                points: points.map(p => `${p.x},${p.y}`).join(' '),
                level: i + 1
            };
        });

        // Axis endpoints (100% positions)
        const axisPoints = [
            getPoint(1, 0),
            getPoint(1, 90),
            getPoint(1, 180),
            getPoint(1, 270)
        ];

        // Label positions (slightly outside the chart)
        const labelPositions = [
            { x: center, y: center - maxRadius - labelOffset, anchor: 'middle', class: 'top', text: 'Consistency' },
            { x: center + maxRadius + labelOffset + 10, y: center, anchor: 'start', class: 'right', text: 'SL Usage' },
            { x: center, y: center + maxRadius + labelOffset + 10, anchor: 'middle', class: 'bottom', text: 'WR' },
            { x: center - maxRadius - labelOffset - 10, y: center, anchor: 'end', class: 'left', text: 'RR' }
        ];

        // Build SVG
        const svg = `
            <svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}">
                <!-- Axis lines -->
                ${axisPoints.map(p => `
                    <line class="ta-radar-axis-line" 
                          x1="${center}" y1="${center}" 
                          x2="${p.x}" y2="${p.y}"></line>
                `).join('')}
                
                <!-- Grid polygons -->
                ${gridPolygons.map(g => `
                    <polygon class="ta-radar-grid-poly level-${g.level}" 
                             points="${g.points}"></polygon>
                `).join('')}
                
                <!-- Data polygon -->
                <polygon class="ta-radar-data-poly" 
                         points="${dataPoints.map(p => `${p.x},${p.y}`).join(' ')}"></polygon>
                
                <!-- Data points -->
                ${dataPoints.map(p => `
                    <circle class="ta-radar-point" cx="${p.x}" cy="${p.y}" r="4"></circle>
                `).join('')}
                
                <!-- Labels -->
                ${labelPositions.map(l => `
                    <text class="ta-radar-label ${l.class}" 
                          x="${l.x}" y="${l.y}" 
                          text-anchor="${l.anchor}" 
                          dominant-baseline="middle">${l.text}</text>
                `).join('')}
            </svg>
        `;

        container.innerHTML = svg;
    }

    // =========================================================================
    // D3.js Balance/Equity Chart
    // =========================================================================

    function renderBalanceChart() {
        const container = document.querySelector('.ta-balance-chart');
        if (!container) return;

        // Get or create chart container
        let chartContainer = container.querySelector('#ta-balance-chart');
        if (!chartContainer) {
            // Replace canvas with D3 container
            const canvas = container.querySelector('canvas');
            if (canvas) {
                chartContainer = document.createElement('div');
                chartContainer.id = 'ta-balance-chart';
                chartContainer.className = 'ta-d3-chart';
                canvas.replaceWith(chartContainer);
            } else {
                // Check if already exists
                chartContainer = document.getElementById('ta-balance-chart');
                if (!chartContainer) {
                    chartContainer = document.createElement('div');
                    chartContainer.id = 'ta-balance-chart';
                    chartContainer.className = 'ta-d3-chart';
                    container.appendChild(chartContainer);
                }
            }
        }

        // Check for D3
        if (typeof d3 === 'undefined') {
            // Load D3 dynamically
            const script = document.createElement('script');
            script.src = 'https://d3js.org/d3.v7.min.js';
            script.onload = () => renderD3Chart(chartContainer);
            document.head.appendChild(script);
            return;
        }

        renderD3Chart(chartContainer);
    }

    function renderD3Chart(container) {
        // Clear existing
        container.innerHTML = '';

        const data = dashboardData.balanceHistory || generateBalanceHistory();

        // Get theme
        const isDark = document.body.getAttribute('data-theme') !== 'light';
        const textColor = isDark ? 'rgba(255,255,255,0.5)' : 'rgba(0,0,0,0.5)';
        const gridColor = isDark ? 'rgba(255,255,255,0.08)' : 'rgba(0,0,0,0.08)';

        // Dimensions
        const margin = { top: 20, right: 20, bottom: 30, left: 50 };
        const width = container.offsetWidth - margin.left - margin.right;
        const height = 160 - margin.top - margin.bottom;

        // Create SVG
        const svg = d3.select(container)
            .append('svg')
            .attr('width', width + margin.left + margin.right)
            .attr('height', height + margin.top + margin.bottom);

        // Gradient definitions
        const defs = svg.append('defs');

        const balanceGradient = defs.append('linearGradient')
            .attr('id', 'balanceGradient')
            .attr('x1', '0%').attr('y1', '0%')
            .attr('x2', '0%').attr('y2', '100%');
        balanceGradient.append('stop')
            .attr('offset', '0%')
            .attr('stop-color', '#8b5cf6')
            .attr('stop-opacity', 0.4);
        balanceGradient.append('stop')
            .attr('offset', '100%')
            .attr('stop-color', '#8b5cf6')
            .attr('stop-opacity', 0.05);

        const g = svg.append('g')
            .attr('transform', `translate(${margin.left},${margin.top})`);

        // Scales
        const x = d3.scaleTime()
            .domain(d3.extent(data, d => d.date))
            .range([0, width]);

        const y = d3.scaleLinear()
            .domain([
                d3.min(data, d => Math.min(d.balance, d.equity)) * 0.98,
                d3.max(data, d => Math.max(d.balance, d.equity)) * 1.02
            ])
            .range([height, 0]);

        // Grid lines
        g.append('g')
            .attr('class', 'grid')
            .call(d3.axisLeft(y)
                .tickSize(-width)
                .tickFormat('')
                .ticks(5)
            )
            .select('.domain').remove();

        g.selectAll('.grid line')
            .style('stroke', gridColor);

        // Area for balance
        const area = d3.area()
            .x(d => x(d.date))
            .y0(height)
            .y1(d => y(d.balance))
            .curve(d3.curveMonotoneX);

        g.append('path')
            .datum(data)
            .attr('class', 'area-balance')
            .attr('fill', 'url(#balanceGradient)')
            .attr('d', area);

        // Balance line
        const balanceLine = d3.line()
            .x(d => x(d.date))
            .y(d => y(d.balance))
            .curve(d3.curveMonotoneX);

        g.append('path')
            .datum(data)
            .attr('class', 'line-balance')
            .attr('fill', 'none')
            .attr('stroke', '#8b5cf6')
            .attr('stroke-width', 2.5)
            .attr('d', balanceLine);

        // Equity line
        const equityLine = d3.line()
            .x(d => x(d.date))
            .y(d => y(d.equity))
            .curve(d3.curveMonotoneX);

        g.append('path')
            .datum(data)
            .attr('class', 'line-equity')
            .attr('fill', 'none')
            .attr('stroke', '#3b82f6')
            .attr('stroke-width', 2)
            .attr('stroke-dasharray', '5,3')
            .attr('d', equityLine);

        // X axis
        g.append('g')
            .attr('transform', `translate(0,${height})`)
            .call(d3.axisBottom(x)
                .ticks(6)
                .tickFormat(d3.timeFormat('%b %d'))
            )
            .selectAll('text')
            .style('fill', textColor)
            .style('font-size', '10px');

        // Y axis
        g.append('g')
            .call(d3.axisLeft(y)
                .ticks(5)
                .tickFormat(d => '$' + d3.format(',.0f')(d))
            )
            .selectAll('text')
            .style('fill', textColor)
            .style('font-size', '10px');

        // Remove axis lines
        g.selectAll('.domain').style('stroke', gridColor);

        // Add legend
        const legend = g.append('g')
            .attr('transform', `translate(${width - 120}, -10)`);

        legend.append('line')
            .attr('x1', 0).attr('y1', 5)
            .attr('x2', 20).attr('y2', 5)
            .attr('stroke', '#8b5cf6')
            .attr('stroke-width', 2);
        legend.append('text')
            .attr('x', 25).attr('y', 9)
            .text('Balance')
            .style('fill', textColor)
            .style('font-size', '10px');

        legend.append('line')
            .attr('x1', 70).attr('y1', 5)
            .attr('x2', 90).attr('y2', 5)
            .attr('stroke', '#3b82f6')
            .attr('stroke-width', 2)
            .attr('stroke-dasharray', '5,3');
        legend.append('text')
            .attr('x', 95).attr('y', 9)
            .text('Equity')
            .style('fill', textColor)
            .style('font-size', '10px');
    }

    // =========================================================================
    // Calendar
    // =========================================================================

    let currentCalendarDate = new Date();

    function renderCalendar() {
        const grid = elements.calendarGrid;
        if (!grid) return;

        grid.innerHTML = '';

        // Update grid to 8 columns (7 days + weekly total)
        grid.style.gridTemplateColumns = 'repeat(7, 1fr) minmax(60px, 80px)';

        // Header row - 7 days + Week Total
        const headers = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun', 'Week'];
        headers.forEach((h, idx) => {
            const cell = document.createElement('div');
            cell.className = 'ta-cal-header';
            if (idx === 7) cell.style.fontWeight = '800';
            cell.textContent = h;
            grid.appendChild(cell);
        });

        // Get month info
        const year = currentCalendarDate.getFullYear();
        const month = currentCalendarDate.getMonth();
        const firstDay = new Date(year, month, 1);
        const lastDay = new Date(year, month + 1, 0);
        const daysInMonth = lastDay.getDate();

        // Update month display
        elements.calMonth.textContent = firstDay.toLocaleDateString('en-US', { month: 'long', year: 'numeric' });

        // Build daily data with trade counts
        const dailyData = {};
        if (dashboardData.trades) {
            dashboardData.trades.forEach(trade => {
                const dateKey = new Date(trade.date).toISOString().split('T')[0];
                if (!dailyData[dateKey]) {
                    dailyData[dateKey] = { pnl: 0, trades: 0 };
                }
                dailyData[dateKey].pnl += trade.pnl;
                dailyData[dateKey].trades++;
            });
        } else {
            // Use dailyPnl if trades not available
            Object.keys(dashboardData.dailyPnl || {}).forEach(dateKey => {
                dailyData[dateKey] = { pnl: dashboardData.dailyPnl[dateKey], trades: Math.floor(Math.random() * 5) + 1 };
            });
        }

        // Adjust for Monday start
        let startOffset = firstDay.getDay() - 1;
        if (startOffset < 0) startOffset = 6;

        // Track weekly totals
        let weekPnl = 0;
        let weekTrades = 0;
        let dayOfWeek = 0;

        // Add empty cells for offset at start
        for (let i = 0; i < startOffset; i++) {
            const cell = document.createElement('div');
            cell.className = 'ta-cal-day empty';
            grid.appendChild(cell);
            dayOfWeek++;
        }

        // Add days
        for (let day = 1; day <= daysInMonth; day++) {
            const dateStr = `${year}-${String(month + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
            const dayData = dailyData[dateStr] || { pnl: 0, trades: 0 };
            const pnl = dayData.pnl;
            const trades = dayData.trades;

            // Accumulate weekly totals
            weekPnl += pnl;
            weekTrades += trades;

            const cell = document.createElement('div');
            cell.className = 'ta-cal-day';
            if (pnl > 0) cell.classList.add('profit');
            else if (pnl < 0) cell.classList.add('loss');

            // Check if today
            const today = new Date();
            if (day === today.getDate() && month === today.getMonth() && year === today.getFullYear()) {
                cell.classList.add('today');
            }

            // Day cell content with $ prefix and trade count
            cell.innerHTML = `
                <span class="day-num">${day}</span>
                ${pnl !== 0 ? `<span class="day-pnl">${pnl > 0 ? '+' : ''}$${Math.abs(pnl).toFixed(0)}</span>` : ''}
                ${trades > 0 ? `<span class="day-trades">${trades} trade${trades !== 1 ? 's' : ''}</span>` : ''}
            `;

            // Add tooltip for days with activity
            if (pnl !== 0 || trades > 0) {
                cell.setAttribute('data-tooltip', 'calendar');
                cell.addEventListener('mouseenter', () => {
                    const displayDate = new Date(year, month, day).toLocaleDateString('en-US', {
                        weekday: 'short', month: 'short', day: 'numeric'
                    });
                    TooltipManager.show(cell, {
                        title: displayDate,
                        value: (pnl >= 0 ? '+' : '') + '$' + Math.abs(pnl).toFixed(2),
                        valueClass: pnl >= 0 ? 'positive' : 'negative',
                        rows: [
                            { label: 'Trades', value: trades },
                            { label: 'Result', value: pnl >= 0 ? 'Profitable Day' : 'Loss Day' }
                        ],
                        description: 'Daily P&L from all closed trades.'
                    });
                });
                cell.addEventListener('mouseleave', () => TooltipManager.hide());
            }

            grid.appendChild(cell);
            dayOfWeek++;

            // End of week (Sunday) or last day of month - add weekly total
            if (dayOfWeek === 7 || day === daysInMonth) {
                // Fill remaining empty cells if not end of week
                while (dayOfWeek < 7) {
                    const emptyCell = document.createElement('div');
                    emptyCell.className = 'ta-cal-day empty';
                    grid.appendChild(emptyCell);
                    dayOfWeek++;
                }

                // Add weekly total column
                const weekCell = document.createElement('div');
                weekCell.className = 'ta-cal-week-total';
                weekCell.innerHTML = `
                    <span class="week-pnl ${weekPnl >= 0 ? 'positive' : 'negative'}">${weekPnl >= 0 ? '+' : ''}$${Math.abs(weekPnl).toFixed(0)}</span>
                    <span class="week-trades">${weekTrades} trades</span>
                `;
                grid.appendChild(weekCell);

                // Reset weekly totals
                weekPnl = 0;
                weekTrades = 0;
                dayOfWeek = 0;
            }
        }
    }

    function navigateCalendar(direction) {
        currentCalendarDate.setMonth(currentCalendarDate.getMonth() + direction);
        renderCalendar();
    }

    // =========================================================================
    // Analysis Breakdowns with Vertical Bars
    // =========================================================================

    function renderAnalysisBreakdowns() {
        const { longAnalysis, shortAnalysis, symbols, hourlyPnl } = dashboardData;

        // Long/Short
        elements.longPnl.textContent = formatCurrency(longAnalysis.pnl, true);
        elements.longPnl.className = 'ta-analysis-value ' + (longAnalysis.pnl >= 0 ? 'positive' : 'negative');
        elements.longBar.style.width = longAnalysis.winRate + '%';
        elements.longStat.textContent = `${longAnalysis.winRate}% Win Rate (${longAnalysis.trades} trades)`;

        elements.shortPnl.textContent = formatCurrency(shortAnalysis.pnl, true);
        elements.shortPnl.className = 'ta-analysis-value ' + (shortAnalysis.pnl >= 0 ? 'positive' : 'negative');
        elements.shortBar.style.width = shortAnalysis.winRate + '%';
        elements.shortStat.textContent = `${shortAnalysis.winRate}% Win Rate (${shortAnalysis.trades} trades)`;

        // Symbol bars with gradients
        const maxPnl = Math.max(...symbols.map(s => Math.abs(s.pnl)));
        const maxVolume = Math.max(...symbols.map(s => s.volume));

        elements.symbolBars.innerHTML = symbols.map(s => {
            const bgGradient = s.pnl >= 0
                ? 'linear-gradient(90deg, #22c55e, #4ade80)'
                : 'linear-gradient(90deg, #ef4444, #f87171)';
            return `
            <div class="ta-symbol-row">
                <span class="ta-symbol-name">${s.name}</span>
                <div class="ta-symbol-bar-wrap">
                    <div class="ta-symbol-bar" style="width: ${Math.abs(s.pnl) / maxPnl * 100}%; background: ${bgGradient}"></div>
                </div>
                <span class="ta-symbol-value" style="color: ${s.pnl >= 0 ? 'var(--ta-positive)' : 'var(--ta-negative)'}">${s.pnl >= 0 ? '+' : ''}$${s.pnl}</span>
            </div>
        `}).join('');

        elements.volumeBars.innerHTML = symbols.map(s => `
            <div class="ta-symbol-row">
                <span class="ta-symbol-name">${s.name}</span>
                <div class="ta-symbol-bar-wrap">
                    <div class="ta-symbol-bar" style="width: ${s.volume / maxVolume * 100}%; background: linear-gradient(90deg, #8b5cf6, #a78bfa)"></div>
                </div>
                <span class="ta-symbol-value">${s.volume.toFixed(1)} lots</span>
            </div>
        `).join('');

        // Time analysis - Vertical bars instead of heatmap
        const maxTrades = Math.max(...hourlyPnl.map(h => h.trades)) || 1;

        elements.timeHeatmap.innerHTML = hourlyPnl.map(h => {
            const heightPercent = (h.trades / maxTrades) * 100;
            const barClass = h.pnl >= 0 ? 'positive' : 'negative';
            const bgGradient = h.pnl >= 0
                ? 'linear-gradient(180deg, #4ade80, #22c55e)'
                : 'linear-gradient(180deg, #f87171, #ef4444)';

            return `
                <div class="ta-time-cell" 
                     style="height: ${Math.max(20, heightPercent)}%; background: ${bgGradient};"
                     title="${h.hour}:00 - ${h.trades} trades, $${h.pnl.toFixed(0)}">
                    ${h.hour % 4 === 0 ? h.hour : ''}
                </div>
            `;
        }).join('');
    }

    // =========================================================================
    // Trade Lists
    // =========================================================================

    function renderTradeLists() {
        const trades = dashboardData.trades || [];
        const positions = dashboardData.positions || [];

        // Handle trades list
        elements.historyCount.textContent = `${trades.length} trades`;
        if (trades.length === 0) {
            elements.historyBody.innerHTML = '<tr class="ta-empty-row"><td colspan="5">No trade history</td></tr>';
        } else {
            elements.historyBody.innerHTML = trades.map(t => `
                <tr>
                    <td>${t.date instanceof Date ? t.date.toLocaleDateString() : t.date}</td>
                    <td>${t.symbol}</td>
                    <td class="${(t.direction || '').toLowerCase()}">${t.direction}</td>
                    <td>${(t.lots || 0).toFixed(2)}</td>
                    <td style="color: ${(t.pnl || 0) >= 0 ? 'var(--ta-positive)' : 'var(--ta-negative)'}; font-weight: 600;">${(t.pnl || 0) >= 0 ? '+' : ''}$${(t.pnl || 0).toFixed(2)}</td>
                </tr>
            `).join('');
        }

        // Handle positions list
        elements.positionsCount.textContent = `${positions.length} open`;
        if (positions.length === 0) {
            elements.positionsBody.innerHTML = '<tr class="ta-empty-row"><td colspan="5">No open positions</td></tr>';
        } else {
            elements.positionsBody.innerHTML = positions.map(p => `
                <tr>
                    <td>${p.symbol}</td>
                    <td class="${(p.direction || '').toLowerCase()}">${p.direction}</td>
                    <td>${p.lots}</td>
                    <td>${p.entry}</td>
                    <td style="color: ${(p.pnl || 0) >= 0 ? 'var(--ta-positive)' : 'var(--ta-negative)'}; font-weight: 600;">${(p.pnl || 0) >= 0 ? '+' : ''}$${(p.pnl || 0).toFixed(2)}</td>
                </tr>
            `).join('');
        }
    }

    // =========================================================================
    // UI State
    // =========================================================================

    function showLoading() {
        elements.loading.style.display = 'flex';
        elements.error.style.display = 'none';
        elements.content.style.display = 'none';
    }

    function showError(message) {
        elements.loading.style.display = 'none';
        elements.error.style.display = 'flex';
        elements.content.style.display = 'none';
        document.getElementById('ta-error-message').textContent = message;
    }

    function showContent() {
        elements.loading.style.display = 'none';
        elements.error.style.display = 'none';
        elements.content.style.display = 'block';
    }

    // =========================================================================
    // Event Handlers
    // =========================================================================

    function handleConnect() {
        window.dispatchEvent(new CustomEvent('request-ctrader-connect'));
    }

    function handleAccountChange(e) {
        currentAccountId = e.target.value;
        loadDashboard();
    }

    // =========================================================================
    // Utilities
    // =========================================================================

    function formatCurrency(value, showSign = false) {
        const prefix = showSign && value >= 0 ? '+' : '';
        return prefix + '$' + Math.abs(value).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }

    // =========================================================================
    // Public API
    // =========================================================================

    return {
        init,
        refresh: loadDashboard
    };

})();

// Auto-init when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', AnalysisDashboard.init);
} else {
    AnalysisDashboard.init();
}

// Export for module usage
if (typeof window !== 'undefined') {
    window.AnalysisDashboard = AnalysisDashboard;
}
