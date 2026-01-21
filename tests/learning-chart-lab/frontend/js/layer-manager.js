/**
 * Layer Manager - Controls visibility of chart layers
 */

class LayerManager {
    constructor(chartRenderer) {
        this.chart = chartRenderer;
        this.layers = new Map();
        this.initializeLayers();
        this.bindEvents();
    }

    initializeLayers() {
        const defs = [
            { id: 'candles', visible: true },
            { id: 'swing-points', visible: true },
            { id: 'swing-lines', visible: false },
            { id: 'fvgs', visible: false },
            { id: 'key-levels', visible: false },
            { id: 'structure', visible: false }
        ];
        defs.forEach(l => this.layers.set(l.id, { visible: l.visible }));
    }

    bindEvents() {
        document.querySelectorAll('.layer-toggle input').forEach(cb => {
            const id = cb.dataset.layer;
            const layer = this.layers.get(id);
            if (layer) cb.checked = layer.visible;
            cb.addEventListener('change', e => this.toggleLayer(id, e.target.checked));
        });

        const hs = document.getElementById('highlight-select');
        if (hs) hs.addEventListener('change', e => this.chart.setHighlightMode(e.target.value || null));
    }

    toggleLayer(id, visible) {
        const layer = this.layers.get(id);
        if (layer) {
            layer.visible = visible;
            this.chart.setLayerVisibility(id, visible);
        }
    }

    getLayerStates() {
        const s = {};
        this.layers.forEach((v, k) => s[k] = v.visible);
        return s;
    }

    setLayerStates(states) {
        Object.entries(states).forEach(([id, vis]) => {
            if (this.layers.has(id)) {
                this.toggleLayer(id, vis);
                const cb = document.querySelector(`input[data-layer="${id}"]`);
                if (cb) cb.checked = vis;
            }
        });
    }
}

window.LayerManager = LayerManager;
