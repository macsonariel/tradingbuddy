/**
 * Element Navigator - Filter and navigate to chart elements quickly
 */

class ElementNavigator {
    constructor(chartRenderer) {
        this.chart = chartRenderer;
        this.currentFilter = 'all';
        this.filteredElements = [];
        this.currentIndex = 0;

        // Element categories with their labels and colors
        this.categories = {
            'all': { label: 'All Elements', color: '#8b949e' },
            'swing-highs': { label: 'Swing Highs', color: '#ff9800' },
            'swing-lows': { label: 'Swing Lows', color: '#2196f3' },
            'bos': { label: 'BOS (Break of Structure)', color: '#58a6ff' },
            'choch': { label: 'CHoCH (Change of Character)', color: '#f0883e' },
            'fvg-bullish': { label: 'Bullish FVGs', color: '#26a69a' },
            'fvg-bearish': { label: 'Bearish FVGs', color: '#ef5350' },
            'key-levels': { label: 'Key Levels', color: '#9c27b0' },
            'hh': { label: 'Higher Highs (HH)', color: '#4caf50' },
            'hl': { label: 'Higher Lows (HL)', color: '#81c784' },
            'lh': { label: 'Lower Highs (LH)', color: '#e57373' },
            'll': { label: 'Lower Lows (LL)', color: '#f44336' }
        };

        this.initUI();
    }

    initUI() {
        // Filter dropdown
        const filterSelect = document.getElementById('element-filter');
        if (filterSelect) {
            // Populate options
            filterSelect.innerHTML = Object.entries(this.categories).map(([key, cat]) =>
                `<option value="${key}">${cat.label}</option>`
            ).join('');

            filterSelect.addEventListener('change', (e) => {
                this.setFilter(e.target.value);
            });
        }

        // Navigation buttons
        document.getElementById('nav-prev-element')?.addEventListener('click', () => this.prevElement());
        document.getElementById('nav-next-element')?.addEventListener('click', () => this.nextElement());

        // Element list click
        const elementList = document.getElementById('filtered-elements-list');
        if (elementList) {
            elementList.addEventListener('click', (e) => {
                const item = e.target.closest('.nav-element-item');
                if (item) {
                    const index = parseInt(item.dataset.index);
                    this.goToElement(index);
                }
            });
        }
    }

    setFilter(filter) {
        this.currentFilter = filter;
        this.currentIndex = 0;
        this.updateFilteredElements();
        this.renderElementList();
        this.updateCounter();
    }

    updateFilteredElements() {
        this.filteredElements = [];

        // Get all elements from chart
        const swings = this.chart.swingPoints || [];
        const fvgs = this.chart.fvgs || [];
        const levels = this.chart.keyLevels || [];
        const breaks = this.chart.structureBreaks || [];

        switch (this.currentFilter) {
            case 'all':
                // Combine all elements
                this.filteredElements = [
                    ...swings.map(s => ({ ...s, category: 'swing', sortIndex: s.index })),
                    ...fvgs.map((f, i) => ({ ...f, id: `fvg_${i}`, category: 'fvg', sortIndex: f.startIndex })),
                    ...levels.map((l, i) => ({ ...l, id: `level_${i}`, category: 'level', sortIndex: 0 })),
                    ...breaks.map((b, i) => ({ ...b, id: `break_${i}`, category: 'break', sortIndex: b.index }))
                ].sort((a, b) => a.sortIndex - b.sortIndex);
                break;

            case 'swing-highs':
                this.filteredElements = swings.filter(s => s.type === 'high');
                break;

            case 'swing-lows':
                this.filteredElements = swings.filter(s => s.type === 'low');
                break;

            case 'hh':
                this.filteredElements = swings.filter(s => s.label === 'HH');
                break;

            case 'hl':
                this.filteredElements = swings.filter(s => s.label === 'HL');
                break;

            case 'lh':
                this.filteredElements = swings.filter(s => s.label === 'LH');
                break;

            case 'll':
                this.filteredElements = swings.filter(s => s.label === 'LL');
                break;

            case 'bos':
                this.filteredElements = breaks.filter(b => b.type === 'BOS');
                break;

            case 'choch':
                this.filteredElements = breaks.filter(b => b.type === 'CHoCH');
                break;

            case 'fvg-bullish':
                this.filteredElements = fvgs.filter(f => f.type === 'bullish');
                break;

            case 'fvg-bearish':
                this.filteredElements = fvgs.filter(f => f.type === 'bearish');
                break;

            case 'key-levels':
                this.filteredElements = levels;
                break;
        }
    }

    renderElementList() {
        const listEl = document.getElementById('filtered-elements-list');
        if (!listEl) return;

        if (this.filteredElements.length === 0) {
            listEl.innerHTML = '<p class="placeholder">No elements found</p>';
            return;
        }

        const categoryColor = this.categories[this.currentFilter]?.color || '#8b949e';

        listEl.innerHTML = this.filteredElements.map((el, i) => {
            const label = this.getElementLabel(el);
            const isActive = i === this.currentIndex;

            return `
                <div class="nav-element-item ${isActive ? 'active' : ''}" 
                     data-index="${i}"
                     style="border-left-color: ${categoryColor}">
                    <span class="element-label">${label}</span>
                    <span class="element-index">Bar ${el.index || el.startIndex || '?'}</span>
                </div>
            `;
        }).join('');
    }

    getElementLabel(el) {
        if (el.label) return el.label;
        if (el.type === 'high') return 'Swing High';
        if (el.type === 'low') return 'Swing Low';
        if (el.type === 'bullish') return 'Bullish FVG';
        if (el.type === 'bearish') return 'Bearish FVG';
        if (el.type === 'BOS') return `BOS ${el.direction || ''}`;
        if (el.type === 'CHoCH') return `CHoCH ${el.direction || ''}`;
        if (el.price) return `Level @ ${el.price.toFixed(2)}`;
        return 'Element';
    }

    updateCounter() {
        const counter = document.getElementById('element-counter');
        if (counter) {
            if (this.filteredElements.length === 0) {
                counter.textContent = '0 / 0';
            } else {
                counter.textContent = `${this.currentIndex + 1} / ${this.filteredElements.length}`;
            }
        }
    }

    goToElement(index) {
        if (index < 0 || index >= this.filteredElements.length) return;

        this.currentIndex = index;
        const element = this.filteredElements[index];

        // Pan chart to center on element
        this.centerOnElement(element);

        // Highlight element
        this.highlightElement(element);

        // Update UI
        this.renderElementList();
        this.updateCounter();
    }

    nextElement() {
        if (this.filteredElements.length === 0) return;
        const nextIndex = (this.currentIndex + 1) % this.filteredElements.length;
        this.goToElement(nextIndex);
    }

    prevElement() {
        if (this.filteredElements.length === 0) return;
        const prevIndex = (this.currentIndex - 1 + this.filteredElements.length) % this.filteredElements.length;
        this.goToElement(prevIndex);
    }

    centerOnElement(element) {
        const index = element.index || element.startIndex || 0;
        const x = this.chart.indexToX(index);

        // Calculate pan to center this element
        const centerX = this.chart.width / 2;
        const panX = centerX - x;

        // Apply pan through zoom controller if available
        if (window.app?.zoomController) {
            window.app.zoomController.panX = panX;
            window.app.zoomController.applyZoom();
        } else {
            this.chart.setPan(panX, 0);
            this.chart.render();
        }
    }

    highlightElement(element) {
        // Set chart highlight mode to this specific element
        this.chart.spotlightElement = element;
        this.chart.render();

        // Clear spotlight after a moment
        setTimeout(() => {
            this.chart.spotlightElement = null;
            this.chart.render();
        }, 2000);
    }

    refresh() {
        this.updateFilteredElements();
        this.renderElementList();
        this.updateCounter();
    }
}

// Export
window.ElementNavigator = ElementNavigator;
