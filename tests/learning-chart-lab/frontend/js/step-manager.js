/**
 * Step Manager - Manages lesson steps for the Lesson Builder
 */

class StepManager {
    constructor(chartRenderer) {
        this.chart = chartRenderer;
        this.steps = [];
        this.currentStepIndex = 0;
        this.onStepChange = null;  // Callback when step changes

        // Default step template
        this.defaultStep = {
            id: null,
            title: 'New Step',
            layers: {
                candles: true,
                'swing-points': false,
                'swing-lines': false,
                fvgs: false,
                'key-levels': false,
                structure: false
            },
            content: [],
            annotations: [],
            elementLinks: [],
            animation: null
        };

        this.initUI();
    }

    initUI() {
        // Bind step timeline controls
        const addStepBtn = document.getElementById('add-step-btn');
        if (addStepBtn) {
            addStepBtn.addEventListener('click', () => this.addStep());
        }

        const prevStepBtn = document.getElementById('prev-step-btn');
        if (prevStepBtn) {
            prevStepBtn.addEventListener('click', () => this.prevStep());
        }

        const nextStepBtn = document.getElementById('next-step-btn');
        if (nextStepBtn) {
            nextStepBtn.addEventListener('click', () => this.nextStep());
        }

        // Step title input
        const titleInput = document.getElementById('step-title-input');
        if (titleInput) {
            titleInput.addEventListener('input', (e) => {
                if (this.getCurrentStep()) {
                    this.getCurrentStep().title = e.target.value;
                    this.renderTimeline();
                }
            });
        }

        // Layer checkboxes in step editor
        document.querySelectorAll('.step-layer-toggle').forEach(checkbox => {
            checkbox.addEventListener('change', (e) => {
                const layer = e.target.dataset.layer;
                if (this.getCurrentStep()) {
                    this.getCurrentStep().layers[layer] = e.target.checked;
                    this.applyCurrentStep();
                }
            });
        });
    }

    generateId() {
        return `step_${Date.now()}_${Math.random().toString(36).substr(2, 6)}`;
    }

    addStep() {
        const newStep = {
            ...JSON.parse(JSON.stringify(this.defaultStep)),
            id: this.generateId()
        };

        // Copy layers from current step if exists
        if (this.steps.length > 0) {
            newStep.layers = { ...this.getCurrentStep().layers };
        }

        this.steps.push(newStep);
        this.currentStepIndex = this.steps.length - 1;

        this.renderTimeline();
        this.applyCurrentStep();
        this.updateStepEditor();

        return newStep;
    }

    removeStep(index) {
        if (this.steps.length <= 1) {
            console.warn('Cannot remove the only step');
            return;
        }

        this.steps.splice(index, 1);

        if (this.currentStepIndex >= this.steps.length) {
            this.currentStepIndex = this.steps.length - 1;
        }

        this.renderTimeline();
        this.applyCurrentStep();
        this.updateStepEditor();
    }

    moveStep(fromIndex, toIndex) {
        if (toIndex < 0 || toIndex >= this.steps.length) return;

        const [step] = this.steps.splice(fromIndex, 1);
        this.steps.splice(toIndex, 0, step);

        if (this.currentStepIndex === fromIndex) {
            this.currentStepIndex = toIndex;
        }

        this.renderTimeline();
    }

    setCurrentStep(index) {
        if (index < 0 || index >= this.steps.length) return;

        this.currentStepIndex = index;
        this.applyCurrentStep();
        this.updateStepEditor();
        this.renderTimeline();

        if (this.onStepChange) {
            this.onStepChange(this.getCurrentStep(), index);
        }
    }

    getCurrentStep() {
        return this.steps[this.currentStepIndex] || null;
    }

    nextStep() {
        if (this.currentStepIndex < this.steps.length - 1) {
            this.setCurrentStep(this.currentStepIndex + 1);
        }
    }

    prevStep() {
        if (this.currentStepIndex > 0) {
            this.setCurrentStep(this.currentStepIndex - 1);
        }
    }

    applyCurrentStep() {
        const step = this.getCurrentStep();
        if (!step) return;

        // Apply layer visibility
        Object.entries(step.layers).forEach(([layer, visible]) => {
            this.chart.setLayerVisibility(layer, visible);
        });

        // Apply annotations (handled by annotation tool)
        if (window.app?.annotationTool) {
            window.app.annotationTool.setAnnotations(step.annotations);
        }
    }

    updateStepEditor() {
        const step = this.getCurrentStep();
        if (!step) return;

        // Update title input
        const titleInput = document.getElementById('step-title-input');
        if (titleInput) {
            titleInput.value = step.title;
        }

        // Update layer checkboxes
        document.querySelectorAll('.step-layer-toggle').forEach(checkbox => {
            const layer = checkbox.dataset.layer;
            checkbox.checked = step.layers[layer] || false;
        });

        // Update step number display
        const stepNumber = document.getElementById('step-number');
        if (stepNumber) {
            stepNumber.textContent = `Step ${this.currentStepIndex + 1} of ${this.steps.length}`;
        }

        // Update content list
        this.renderContentList();
    }

    renderTimeline() {
        const timeline = document.getElementById('steps-timeline');
        if (!timeline) return;

        timeline.innerHTML = this.steps.map((step, i) => `
            <button class="step-btn ${i === this.currentStepIndex ? 'active' : ''}" 
                    data-index="${i}" title="${step.title}">
                ${i + 1}
            </button>
        `).join('');

        // Bind click events
        timeline.querySelectorAll('.step-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                this.setCurrentStep(parseInt(btn.dataset.index));
            });
        });
    }

    // Content management
    addContent(type = 'text', value = '') {
        const step = this.getCurrentStep();
        if (!step) return;

        step.content.push({
            id: `content_${Date.now()}`,
            type,
            value,
            linkedElementId: null,
            highlightColor: '#58a6ff'
        });

        this.renderContentList();
    }

    updateContent(contentId, updates) {
        const step = this.getCurrentStep();
        if (!step) return;

        const content = step.content.find(c => c.id === contentId);
        if (content) {
            Object.assign(content, updates);
            this.renderContentList();
        }
    }

    removeContent(contentId) {
        const step = this.getCurrentStep();
        if (!step) return;

        step.content = step.content.filter(c => c.id !== contentId);
        this.renderContentList();
    }

    renderContentList() {
        const contentList = document.getElementById('step-content-list');
        if (!contentList) return;

        const step = this.getCurrentStep();
        if (!step || step.content.length === 0) {
            contentList.innerHTML = '<p class="placeholder">No content yet. Add text blocks.</p>';
            return;
        }

        contentList.innerHTML = step.content.map(c => `
            <div class="content-item ${c.linkedElementId ? 'linked' : ''}" data-id="${c.id}">
                <textarea class="content-text" placeholder="Enter explanation text...">${c.value}</textarea>
                <div class="content-actions">
                    <button class="link-content-btn" title="Link to chart element">
                        🔗 ${c.linkedElementId ? 'Linked' : 'Link'}
                    </button>
                    <button class="delete-content-btn" title="Remove">×</button>
                </div>
            </div>
        `).join('');

        // Bind events
        contentList.querySelectorAll('.content-item').forEach(item => {
            const contentId = item.dataset.id;

            item.querySelector('.content-text').addEventListener('input', (e) => {
                this.updateContent(contentId, { value: e.target.value });
            });

            item.querySelector('.link-content-btn').addEventListener('click', () => {
                this.startLinking(contentId);
            });

            item.querySelector('.delete-content-btn').addEventListener('click', () => {
                this.removeContent(contentId);
            });
        });
    }

    startLinking(contentId) {
        // Activate linking mode
        if (window.app?.elementLinker) {
            window.app.elementLinker.startLinking(contentId);
        }
    }

    linkContentToElement(contentId, elementId) {
        const step = this.getCurrentStep();
        if (!step) return;

        const content = step.content.find(c => c.id === contentId);
        if (content) {
            content.linkedElementId = elementId;
            content.type = 'linked-text';

            // Also add to elementLinks array
            step.elementLinks.push({
                contentId,
                elementId
            });

            this.renderContentList();
        }
    }

    // Serialization
    getSteps() {
        return this.steps;
    }

    setSteps(steps) {
        this.steps = steps || [];
        if (this.steps.length === 0) {
            this.addStep();
        }
        this.currentStepIndex = 0;
        this.renderTimeline();
        this.applyCurrentStep();
        this.updateStepEditor();
    }

    toJSON() {
        return {
            steps: this.steps,
            currentStepIndex: this.currentStepIndex
        };
    }
}

// Export
window.StepManager = StepManager;
