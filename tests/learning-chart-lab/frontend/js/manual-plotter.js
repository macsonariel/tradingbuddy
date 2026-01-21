/**
 * Manual Plotter - Tools for manually adding elements to the chart
 */

class ManualPlotter {
    constructor(chartRenderer) {
        this.chart = chartRenderer;
        this.activeTool = null;
        this.manualElements = {
            swingPoints: [],
            fvgs: [],
            keyLevels: []
        };

        this.bindEvents();
    }

    bindEvents() {
        // Tool buttons
        document.querySelectorAll('.tool-btn').forEach(btn => {
            btn.addEventListener('click', () => this.selectTool(btn.dataset.tool));
        });

        // Clear button
        const clearBtn = document.getElementById('clear-manual-btn');
        if (clearBtn) {
            clearBtn.addEventListener('click', () => this.clearAll());
        }

        // Canvas click for placing elements
        this.chart.canvas.addEventListener('click', (e) => this.handleCanvasClick(e));
    }

    selectTool(tool) {
        // Deselect previous
        document.querySelectorAll('.tool-btn').forEach(btn => btn.classList.remove('active'));

        if (this.activeTool === tool) {
            this.activeTool = null;
            this.chart.canvas.style.cursor = 'default';
        } else {
            this.activeTool = tool;
            document.querySelector(`[data-tool="${tool}"]`)?.classList.add('active');
            this.chart.canvas.style.cursor = 'crosshair';
        }
    }

    handleCanvasClick(e) {
        if (!this.activeTool) return;

        const rect = this.chart.canvas.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const y = e.clientY - rect.top;

        const index = this.chart.xToIndex(x);
        const price = this.chart.yToPrice(y);

        if (index < 0 || index >= this.chart.candles.length) return;

        switch (this.activeTool) {
            case 'swing-high':
                this.addSwingPoint(index, price, 'high');
                break;
            case 'swing-low':
                this.addSwingPoint(index, price, 'low');
                break;
            case 'fvg-bullish':
            case 'fvg-bearish':
                this.startFVG(index, price, this.activeTool.replace('fvg-', ''));
                break;
            case 'level':
                this.addKeyLevel(price);
                break;
        }
    }

    addSwingPoint(index, price, type) {
        // Snap to candle high/low
        const candle = this.chart.candles[index];
        const snappedPrice = type === 'high' ? candle.high : candle.low;

        const swing = {
            index,
            price: snappedPrice,
            type,
            label: type === 'high' ? 'SH' : 'SL',
            manual: true
        };

        this.manualElements.swingPoints.push(swing);
        this.updateChart();
        this.dispatchUpdate();
    }

    startFVG(index, price, type) {
        const fvg = {
            startIndex: index,
            endIndex: null,
            high: price + 50,
            low: price - 50,
            type,
            filled: false,
            manual: true
        };

        this.manualElements.fvgs.push(fvg);
        this.updateChart();
        this.dispatchUpdate();
    }

    addKeyLevel(price) {
        const level = {
            price,
            label: `Level ${this.manualElements.keyLevels.length + 1}`,
            manual: true
        };

        this.manualElements.keyLevels.push(level);
        this.updateChart();
        this.dispatchUpdate();
    }

    updateChart() {
        // Merge manual elements with existing data
        const allSwings = [...this.chart.swingPoints.filter(s => !s.manual), ...this.manualElements.swingPoints];
        const allFvgs = [...this.chart.fvgs.filter(f => !f.manual), ...this.manualElements.fvgs];
        const allLevels = [...this.chart.keyLevels.filter(l => !l.manual), ...this.manualElements.keyLevels];

        this.chart.setSwingPoints(allSwings);
        this.chart.setFVGs(allFvgs);
        this.chart.setKeyLevels(allLevels);
    }

    clearAll() {
        this.manualElements = { swingPoints: [], fvgs: [], keyLevels: [] };
        this.updateChart();
        this.dispatchUpdate();
    }

    dispatchUpdate() {
        document.dispatchEvent(new CustomEvent('manualElementsChanged', {
            detail: this.manualElements
        }));
    }

    getManualElements() {
        return this.manualElements;
    }

    setManualElements(elements) {
        this.manualElements = elements;
        this.updateChart();
    }
}

window.ManualPlotter = ManualPlotter;
