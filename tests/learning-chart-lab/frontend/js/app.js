/**
 * Learning Chart Lab - Main Application
 */

class LearningChartApp {
    constructor() {
        this.chart = new ChartRenderer('lesson-chart');
        this.layerManager = new LayerManager(this.chart);
        this.dataLoader = new DataLoader();
        this.manualPlotter = new ManualPlotter(this.chart);

        // Initialize zoom/highlight tools
        this.zoomController = new ZoomController(this.chart);
        this.highlightTool = new HighlightTool(this.chart);

        // Initialize step builder tools
        this.stepManager = new StepManager(this.chart);
        this.annotationTool = new AnnotationTool(this.chart);
        this.elementLinker = new ElementLinker(this.chart);
        this.elementNavigator = new ElementNavigator(this.chart);
        this.lessonExporter = new LessonExporter();

        // Link tools to chart renderer
        this.chart.setHighlightTool(this.highlightTool);
        this.chart.setAnnotationTool(this.annotationTool);

        this.currentMode = 'historic';
        this.currentData = null;
        this.currentLessonId = null;

        this.init();
    }

    init() {
        this.bindModeToggle();
        this.bindDataControls();
        this.bindSaveControls();
        this.bindInspector();
        this.bindStepControls();
        this.initSavedCharts();

        // Initialize first step
        this.stepManager.addStep();

        // Load initial mock data
        this.loadData();
    }

    bindModeToggle() {
        const modeButtons = document.querySelectorAll('.mode-btn');
        modeButtons.forEach(btn => {
            btn.addEventListener('click', () => {
                modeButtons.forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                this.setMode(btn.dataset.mode);
            });
        });
    }

    setMode(mode) {
        this.currentMode = mode;

        const historicControls = document.getElementById('historic-controls');
        const manualControls = document.getElementById('manual-controls');

        if (mode === 'historic') {
            historicControls?.classList.remove('hidden');
            manualControls?.classList.add('hidden');
        } else {
            historicControls?.classList.add('hidden');
            manualControls?.classList.remove('hidden');
        }
    }

    bindDataControls() {
        const loadBtn = document.getElementById('load-data-btn');
        if (loadBtn) {
            loadBtn.addEventListener('click', () => this.loadData());
        }
    }

    async loadData() {
        const symbol = document.getElementById('symbol-input')?.value || 'BTCUSDT';
        const timeframe = document.getElementById('timeframe-select')?.value || '15m';
        const limit = parseInt(document.getElementById('candle-count')?.value || '100');

        // Show loading state
        const overlay = document.getElementById('chart-overlay');
        if (overlay) {
            overlay.textContent = 'Loading data...';
            overlay.classList.remove('hidden');
        }

        try {
            const data = await this.dataLoader.loadHistoricData(symbol, timeframe, limit);
            this.currentData = data;

            // Update chart
            this.chart.setCandles(data.candles);
            this.chart.setSwingPoints(data.swingPoints || []);
            this.chart.setFVGs(data.fvgs || []);
            this.chart.setKeyLevels(data.keyLevels || []);

            // Update info bar
            this.updateInfoBar(symbol, timeframe, data.candles.length);

            // Update elements list
            this.updateElementsList(data);

            // Refresh element navigator
            this.elementNavigator.refresh();

            // Hide overlay
            overlay?.classList.add('hidden');

        } catch (error) {
            console.error('Failed to load data:', error);
            if (overlay) {
                overlay.textContent = 'Failed to load data. Click Load Data to retry.';
            }
        }
    }

    updateInfoBar(symbol, timeframe, count) {
        document.getElementById('chart-symbol').textContent = symbol;
        document.getElementById('chart-timeframe').textContent = timeframe;
        document.getElementById('chart-range').textContent = `${count} candles`;
    }

    updateElementsList(data) {
        // Swing points list
        const swingList = document.getElementById('swing-list');
        if (swingList && data.swingPoints) {
            swingList.innerHTML = data.swingPoints.map((s, i) =>
                `<li class="swing-${s.type}">${s.label || s.type} @ ${s.price.toFixed(2)} (bar ${s.index})</li>`
            ).join('');
        }

        // FVG list
        const fvgList = document.getElementById('fvg-list');
        if (fvgList && data.fvgs) {
            fvgList.innerHTML = data.fvgs.map(f =>
                `<li>${f.type} FVG: ${f.low.toFixed(2)} - ${f.high.toFixed(2)}</li>`
            ).join('');
        }
    }

    bindSaveControls() {
        // Save lesson to Firebase
        document.getElementById('save-lesson-btn')?.addEventListener('click', () => {
            this.saveLesson();
        });

        // Export JSON
        document.getElementById('export-json-btn')?.addEventListener('click', () => {
            this.exportJSON();
        });

        // Refresh saved charts list
        document.getElementById('refresh-charts-btn')?.addEventListener('click', () => {
            this.loadSavedCharts();
        });
    }

    async saveLesson() {
        const name = document.getElementById('lesson-name')?.value;
        if (!name) {
            alert('Please enter a lesson name');
            return;
        }

        const lesson = {
            id: this.currentLessonId,
            name,
            symbol: document.getElementById('symbol-input')?.value || 'BTCUSDT',
            timeframe: document.getElementById('timeframe-select')?.value || '15m',
            candles: this.currentData?.candles || [],
            swingPoints: this.chart.swingPoints,
            fvgs: this.chart.fvgs,
            keyLevels: this.chart.keyLevels,
            manualElements: this.manualPlotter.getManualElements(),
            layers: this.layerManager.getLayerStates(),
            viewport: this.zoomController.getViewportState(),
            highlights: this.highlightTool.getHighlights()
        };

        // Check if LessonStore is available (Firebase)
        if (window.LessonStore) {
            const result = await window.LessonStore.save(lesson);
            if (result.success) {
                this.currentLessonId = result.id;
                alert(`Lesson "${name}" saved to Firebase!`);
                this.loadSavedCharts();
            } else {
                alert(`Failed to save: ${result.error}`);
            }
        } else {
            console.log('Saving lesson (Firebase not available):', lesson);
            alert(`Lesson "${name}" ready to save! (Firebase not connected)`);
        }
    }

    async loadLesson(lessonId) {
        if (!window.LessonStore) {
            console.warn('LessonStore not available');
            return;
        }

        const lesson = await window.LessonStore.load(lessonId);
        if (!lesson) {
            alert('Failed to load lesson');
            return;
        }

        // Restore chart state
        this.currentLessonId = lesson.id;
        this.currentData = { candles: lesson.candles, swingPoints: lesson.swingPoints, fvgs: lesson.fvgs };

        // Update input fields
        if (lesson.symbol) document.getElementById('symbol-input').value = lesson.symbol;
        if (lesson.timeframe) document.getElementById('timeframe-select').value = lesson.timeframe;
        if (lesson.name) document.getElementById('lesson-name').value = lesson.name;

        // Load data into chart
        this.chart.setCandles(lesson.candles || []);
        this.chart.setSwingPoints(lesson.swingPoints || []);
        this.chart.setFVGs(lesson.fvgs || []);
        this.chart.setKeyLevels(lesson.keyLevels || []);

        // Restore viewport
        if (lesson.viewport) {
            this.zoomController.setViewportState(lesson.viewport);
        }

        // Restore highlights
        if (lesson.highlights) {
            this.highlightTool.setHighlights(lesson.highlights);
        }

        // Update UI
        this.updateInfoBar(lesson.symbol, lesson.timeframe, lesson.candles?.length || 0);
        this.updateElementsList(lesson);

        // Hide overlay
        document.getElementById('chart-overlay')?.classList.add('hidden');

        console.log(`Loaded lesson: ${lesson.name}`);
    }

    async deleteLesson(lessonId) {
        if (!window.LessonStore) return;

        if (!confirm('Delete this lesson?')) return;

        const result = await window.LessonStore.delete(lessonId);
        if (result.success) {
            this.loadSavedCharts();
        } else {
            alert(`Failed to delete: ${result.error}`);
        }
    }

    exportJSON() {
        const data = {
            candles: this.currentData?.candles || [],
            swingPoints: this.chart.swingPoints,
            fvgs: this.chart.fvgs,
            keyLevels: this.chart.keyLevels,
            manualElements: this.manualPlotter.getManualElements(),
            viewport: this.zoomController.getViewportState(),
            highlights: this.highlightTool.getHighlights()
        };

        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);

        const a = document.createElement('a');
        a.href = url;
        a.download = 'lesson-chart-data.json';
        a.click();

        URL.revokeObjectURL(url);
    }

    bindInspector() {
        // Update inspector on hover
        this.chart.canvas.addEventListener('mousemove', () => {
            const elem = this.chart.getHoveredElement();
            this.updateInspector(elem);

            // Update mouse position display
            const price = this.chart.yToPrice(this.chart.mouseY);
            const index = this.chart.xToIndex(this.chart.mouseX);
            document.getElementById('mouse-position').textContent =
                `Bar: ${index} | Price: ${price.toFixed(2)}`;
        });
    }

    updateInspector(elem) {
        const content = document.getElementById('inspector-content');
        if (!content) return;

        if (!elem) {
            content.innerHTML = '<p class="placeholder">Hover over chart elements to inspect</p>';
            return;
        }

        if (elem.type === 'candle') {
            const c = elem.data;
            content.innerHTML = `
                <div class="inspector-item">
                    <strong>Candle #${elem.index}</strong>
                    <div>Open: ${c.open.toFixed(2)}</div>
                    <div>High: ${c.high.toFixed(2)}</div>
                    <div>Low: ${c.low.toFixed(2)}</div>
                    <div>Close: ${c.close.toFixed(2)}</div>
                </div>
            `;
        } else if (elem.type === 'swing') {
            const s = elem.data;
            content.innerHTML = `
                <div class="inspector-item">
                    <strong>${s.label || 'Swing'}</strong>
                    <div>Type: ${s.type}</div>
                    <div>Price: ${s.price.toFixed(2)}</div>
                    <div>Bar: ${s.index}</div>
                </div>
            `;
        }
    }

    // ==================== Step Controls ====================

    bindStepControls() {
        // Add content button
        document.getElementById('add-content-btn')?.addEventListener('click', () => {
            this.stepManager.addContent('text', '');
        });

        // Step change callback - sync layers with main layer panel
        this.stepManager.onStepChange = (step) => {
            if (step) {
                // Update main layer checkboxes to match step
                document.querySelectorAll('[data-layer]').forEach(checkbox => {
                    if (!checkbox.classList.contains('step-layer-toggle')) {
                        const layer = checkbox.dataset.layer;
                        checkbox.checked = step.layers[layer] || false;
                    }
                });
            }
        };
    }

    // ==================== Saved Charts ====================

    initSavedCharts() {
        // Wait a moment for LessonStore to initialize, then load
        setTimeout(() => {
            this.loadSavedCharts();
        }, 1000);
    }

    async loadSavedCharts() {
        const listEl = document.getElementById('saved-charts-list');
        if (!listEl) return;

        if (!window.LessonStore) {
            listEl.innerHTML = '<p class="placeholder">Firebase not connected</p>';
            return;
        }

        const charts = await window.LessonStore.list();

        if (charts.length === 0) {
            listEl.innerHTML = '<p class="placeholder">No saved charts yet</p>';
            return;
        }

        listEl.innerHTML = charts.map(chart => {
            const date = chart.updatedAt?.toDate?.() || new Date(chart.updatedAt);
            const dateStr = date.toLocaleDateString();

            return `
                <div class="saved-chart-item" data-id="${chart.id}">
                    <div class="chart-name">${chart.name || 'Untitled'}</div>
                    <div class="chart-meta">
                        <span>${chart.symbol || 'N/A'}</span>
                        <span>${chart.timeframe || 'N/A'}</span>
                        <span>${dateStr}</span>
                    </div>
                    <div class="chart-actions">
                        <button class="load-chart" data-id="${chart.id}">Load</button>
                        <button class="delete delete-chart" data-id="${chart.id}">Delete</button>
                    </div>
                </div>
            `;
        }).join('');

        // Bind load buttons
        listEl.querySelectorAll('.load-chart').forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.stopPropagation();
                this.loadLesson(btn.dataset.id);
            });
        });

        // Bind delete buttons
        listEl.querySelectorAll('.delete-chart').forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.stopPropagation();
                this.deleteLesson(btn.dataset.id);
            });
        });
    }
}

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    window.app = new LearningChartApp();
});
