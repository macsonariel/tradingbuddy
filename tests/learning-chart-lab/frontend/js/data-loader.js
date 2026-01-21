/**
 * Data Loader - Fetches historic data and analysis from backend
 */

class DataLoader {
    constructor() {
        this.baseUrl = window.location.origin;
    }

    async loadHistoricData(symbol, timeframe, limit = 100) {
        try {
            const url = `${this.baseUrl}/api/learning-chart/historic?symbol=${symbol}&timeframe=${timeframe}&limit=${limit}`;
            const response = await fetch(url);

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }

            return await response.json();
        } catch (error) {
            console.error('Failed to load historic data:', error);
            // Return mock data for testing
            return this.generateMockData(limit);
        }
    }

    generateMockData(count) {
        const candles = [];
        const swingPoints = [];
        const fvgs = [];

        let price = 40000 + Math.random() * 5000;
        let trend = 1;

        for (let i = 0; i < count; i++) {
            // Random walk with trend
            const change = (Math.random() - 0.45) * 100 * trend;
            price += change;

            // Occasionally flip trend
            if (Math.random() < 0.05) trend *= -1;

            const volatility = 50 + Math.random() * 100;
            const open = price;
            const close = price + (Math.random() - 0.5) * volatility;
            const high = Math.max(open, close) + Math.random() * volatility * 0.5;
            const low = Math.min(open, close) - Math.random() * volatility * 0.5;

            candles.push({
                timestamp: Date.now() - (count - i) * 60000,
                open, high, low, close,
                volume: Math.random() * 1000
            });

            price = close;
        }

        // Detect simple swing points
        for (let i = 2; i < candles.length - 2; i++) {
            const prev2 = candles[i - 2];
            const prev = candles[i - 1];
            const curr = candles[i];
            const next = candles[i + 1];
            const next2 = candles[i + 2];

            // Swing high
            if (curr.high > prev.high && curr.high > prev2.high &&
                curr.high > next.high && curr.high > next2.high) {
                swingPoints.push({
                    index: i,
                    price: curr.high,
                    type: 'high',
                    label: 'SH'
                });
            }

            // Swing low
            if (curr.low < prev.low && curr.low < prev2.low &&
                curr.low < next.low && curr.low < next2.low) {
                swingPoints.push({
                    index: i,
                    price: curr.low,
                    type: 'low',
                    label: 'SL'
                });
            }
        }

        // Generate some FVGs
        for (let i = 2; i < candles.length; i++) {
            const c1 = candles[i - 2];
            const c3 = candles[i];

            // Bullish FVG
            if (c3.low > c1.high) {
                fvgs.push({
                    startIndex: i - 1,
                    endIndex: null,
                    high: c3.low,
                    low: c1.high,
                    type: 'bullish',
                    filled: Math.random() > 0.5
                });
            }

            // Bearish FVG
            if (c3.high < c1.low) {
                fvgs.push({
                    startIndex: i - 1,
                    endIndex: null,
                    high: c1.low,
                    low: c3.high,
                    type: 'bearish',
                    filled: Math.random() > 0.5
                });
            }
        }

        return { candles, swingPoints, fvgs: fvgs.slice(0, 10), keyLevels: [] };
    }
}

window.DataLoader = DataLoader;
