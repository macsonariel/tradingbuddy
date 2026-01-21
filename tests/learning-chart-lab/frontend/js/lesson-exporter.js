/**
 * Lesson Exporter - Compiles and exports lesson data to Firebase
 */

class LessonExporter {
    constructor() {
        this.initUI();
    }

    initUI() {
        const exportBtn = document.getElementById('export-lesson-btn');
        if (exportBtn) {
            exportBtn.addEventListener('click', () => this.exportLesson());
        }

        const previewBtn = document.getElementById('preview-lesson-btn');
        if (previewBtn) {
            previewBtn.addEventListener('click', () => this.previewLesson());
        }
    }

    compileLesson() {
        const app = window.app;
        if (!app) return null;

        const name = document.getElementById('lesson-name')?.value;
        const description = document.getElementById('lesson-description')?.value || '';

        if (!name) {
            alert('Please enter a lesson name');
            return null;
        }

        const lesson = {
            id: app.currentLessonId || null,
            name,
            description,
            difficulty: document.getElementById('lesson-difficulty')?.value || 'beginner',
            estimatedMinutes: parseInt(document.getElementById('lesson-duration')?.value || '10'),

            // Chart data snapshot
            chartData: {
                symbol: document.getElementById('symbol-input')?.value || 'BTCUSDT',
                timeframe: document.getElementById('timeframe-select')?.value || '15m',
                candles: app.currentData?.candles || [],
                swingPoints: app.chart?.swingPoints || [],
                fvgs: app.chart?.fvgs || [],
                keyLevels: app.chart?.keyLevels || [],
                structureBreaks: app.chart?.structureBreaks || []
            },

            // Steps
            steps: app.stepManager?.getSteps() || [],

            // Metadata
            createdAt: app.currentLessonId ? undefined : new Date().toISOString(),
            updatedAt: new Date().toISOString(),
            createdBy: 'admin',

            // Version for schema migrations
            version: '1.0'
        };

        return lesson;
    }

    validateLesson(lesson) {
        const errors = [];

        if (!lesson.name) errors.push('Lesson name is required');
        if (!lesson.steps || lesson.steps.length === 0) errors.push('At least one step is required');
        if (!lesson.chartData?.candles?.length) errors.push('No chart data loaded');

        // Validate each step
        lesson.steps?.forEach((step, i) => {
            if (!step.title) errors.push(`Step ${i + 1} needs a title`);
            if (!step.content || step.content.length === 0) {
                errors.push(`Step ${i + 1} has no content`);
            }
        });

        return errors;
    }

    async exportLesson() {
        const lesson = this.compileLesson();
        if (!lesson) return;

        // Validate
        const errors = this.validateLesson(lesson);
        if (errors.length > 0) {
            alert('Validation errors:\n' + errors.join('\n'));
            return;
        }

        // Save to Firebase
        if (window.LessonStore) {
            const result = await window.LessonStore.save(lesson);
            if (result.success) {
                window.app.currentLessonId = result.id;
                alert(`✅ Lesson "${lesson.name}" exported successfully!\nID: ${result.id}`);

                // Update saved charts list
                window.app.loadSavedCharts?.();
            } else {
                alert(`❌ Export failed: ${result.error}`);
            }
        } else {
            // Fallback: download as JSON
            this.downloadJSON(lesson);
        }
    }

    downloadJSON(lesson) {
        const blob = new Blob([JSON.stringify(lesson, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);

        const a = document.createElement('a');
        a.href = url;
        a.download = `lesson_${lesson.name.replace(/\s+/g, '_').toLowerCase()}.json`;
        a.click();

        URL.revokeObjectURL(url);
    }

    previewLesson() {
        const lesson = this.compileLesson();
        if (!lesson) return;

        // Open preview in modal or new window
        this.showPreviewModal(lesson);
    }

    showPreviewModal(lesson) {
        let modal = document.getElementById('preview-modal');
        if (!modal) {
            modal = document.createElement('div');
            modal.id = 'preview-modal';
            modal.className = 'modal-overlay';
            document.body.appendChild(modal);
        }

        modal.innerHTML = `
            <div class="modal-content">
                <div class="modal-header">
                    <h3>📖 Lesson Preview</h3>
                    <button class="close-modal-btn">×</button>
                </div>
                <div class="modal-body">
                    <div class="preview-info">
                        <h4>${lesson.name}</h4>
                        <p>${lesson.description || 'No description'}</p>
                        <div class="preview-meta">
                            <span>📊 ${lesson.chartData.symbol}</span>
                            <span>⏱️ ${lesson.chartData.timeframe}</span>
                            <span>📝 ${lesson.steps.length} steps</span>
                            <span>🎯 ${lesson.difficulty}</span>
                        </div>
                    </div>
                    <div class="preview-steps">
                        ${lesson.steps.map((step, i) => `
                            <div class="preview-step">
                                <div class="step-header">
                                    <span class="step-num">${i + 1}</span>
                                    <strong>${step.title}</strong>
                                </div>
                                <div class="step-layers">
                                    ${Object.entries(step.layers)
                .filter(([_, v]) => v)
                .map(([k]) => `<span class="layer-tag">${k}</span>`)
                .join('')}
                                </div>
                                <div class="step-content-preview">
                                    ${step.content.map(c => `<p>${c.value || '(empty)'}</p>`).join('')}
                                </div>
                                ${step.annotations.length > 0 ?
                `<div class="step-annotations">${step.annotations.length} annotations</div>`
                : ''}
                            </div>
                        `).join('')}
                    </div>
                </div>
                <div class="modal-footer">
                    <button class="btn secondary close-modal-btn">Close</button>
                    <button class="btn primary" id="confirm-export-btn">Export to Firebase</button>
                </div>
            </div>
        `;

        modal.classList.add('visible');

        // Bind close buttons
        modal.querySelectorAll('.close-modal-btn').forEach(btn => {
            btn.addEventListener('click', () => modal.classList.remove('visible'));
        });

        // Bind export button
        modal.querySelector('#confirm-export-btn')?.addEventListener('click', () => {
            modal.classList.remove('visible');
            this.exportLesson();
        });
    }
}

// Export
window.LessonExporter = LessonExporter;
