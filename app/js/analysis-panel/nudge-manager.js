/**
 * Nudge Manager
 * 
 * Shows contextual toast notifications for high-priority market events.
 * Tracks shown and dismissed nudges to avoid duplicates within a session.
 */

const NudgeManager = {
    _shownNudges: new Set(),      // Currently visible nudge IDs
    _dismissedNudges: new Set(),  // Dismissed nudge IDs (persist for session)
    _nudgeQueue: [],
    _isShowing: false,
    _maxNudges: 2,                // Max visible nudges (most recent only)

    /**
     * Initialize
     */
    init() {
        if (!document.getElementById('nudgeContainer')) {
            this._createContainer();
        }
        console.log('🔔 NudgeManager initialized (persistent mode)');
    },

    /**
     * Create nudge container
     */
    _createContainer() {
        const container = document.createElement('div');
        container.id = 'nudgeContainer';
        container.className = 'nudge-container';
        document.body.appendChild(container);
    },

    /**
     * Show a nudge notification
     */
    showNudge(insight) {
        const id = insight.id || `${insight.type}-${insight.level}-${Date.now()}`;

        // Skip if already shown or previously dismissed
        if (this._shownNudges.has(id) || this._dismissedNudges.has(id)) {
            return;
        }

        // Add to queue
        this._nudgeQueue.push({
            id,
            message: insight.text || insight.message,
            type: insight.type,
            priority: insight.priority || 'high'
        });

        this._processQueue();
    },

    /**
     * Process nudge queue
     */
    _processQueue() {
        if (this._isShowing || this._nudgeQueue.length === 0) return;

        const container = document.getElementById('nudgeContainer');
        if (!container) return;

        // Check visible nudge count
        const visibleNudges = container.querySelectorAll('.nudge');
        if (visibleNudges.length >= this._maxNudges) {
            // Don't show more until user dismisses some
            return;
        }

        this._isShowing = true;
        const nudge = this._nudgeQueue.shift();

        // Track as shown
        this._shownNudges.add(nudge.id);

        this._displayNudge(nudge, container);

        // Update clear-all button visibility
        this._updateClearAllButton(container);
    },

    /**
     * Display a nudge
     */
    _displayNudge(nudge, container) {
        const icons = {
            entry: '🎯',
            exit: '🚪',
            stop: '🛑',
            structure: '⚡',
            level: '📍',
            warning: '⚠️',
            info: '📊'
        };

        const icon = icons[nudge.type] || '💡';

        const el = document.createElement('div');
        el.className = `nudge nudge-${nudge.priority}`;
        el.dataset.nudgeId = nudge.id;
        el.innerHTML = `
            <div class="nudge-icon">${icon}</div>
            <div class="nudge-content">
                <div class="nudge-message">${nudge.message}</div>
            </div>
            <button class="nudge-close" title="Dismiss">×</button>
        `;

        // Close button - dismiss this nudge permanently (for session)
        el.querySelector('.nudge-close').addEventListener('click', () => {
            this._dismissNudge(nudge.id, el, container);
        });

        container.appendChild(el);

        // Animate in
        requestAnimationFrame(() => {
            el.classList.add('nudge-enter');
        });

        this._isShowing = false;

        // Process next in queue after a short delay
        setTimeout(() => this._processQueue(), 300);
    },

    /**
     * Dismiss a nudge
     */
    _dismissNudge(id, element, container) {
        // Track as dismissed for entire session
        this._dismissedNudges.add(id);
        this._shownNudges.delete(id);

        // Animate out
        element.classList.add('nudge-exit');
        setTimeout(() => {
            element.remove();
            this._updateClearAllButton(container);
            // Process any queued nudges now that space is available
            this._processQueue();
        }, 300);
    },

    /**
     * Update clear-all button visibility
     */
    _updateClearAllButton(container) {
        const visibleNudges = container.querySelectorAll('.nudge');
        let clearAllBtn = container.querySelector('.nudge-clear-all');

        if (visibleNudges.length >= 2) {
            // Show clear-all button
            if (!clearAllBtn) {
                clearAllBtn = document.createElement('button');
                clearAllBtn.className = 'nudge-clear-all';
                clearAllBtn.textContent = 'Clear All';
                clearAllBtn.addEventListener('click', () => this.clearAll());
                container.insertBefore(clearAllBtn, container.firstChild);
            }
        } else {
            // Hide clear-all button
            if (clearAllBtn) {
                clearAllBtn.remove();
            }
        }
    },

    /**
     * Show a custom nudge
     */
    show(message, type = 'info', priority = 'medium') {
        this.showNudge({
            id: `custom-${Date.now()}`,
            message,
            type,
            priority
        });
    },

    /**
     * Clear all visible nudges
     */
    clearAll() {
        const container = document.getElementById('nudgeContainer');
        if (!container) return;

        // Mark all visible as dismissed
        container.querySelectorAll('.nudge').forEach(el => {
            const id = el.dataset.nudgeId;
            if (id) {
                this._dismissedNudges.add(id);
                this._shownNudges.delete(id);
            }
            el.classList.add('nudge-exit');
            setTimeout(() => el.remove(), 300);
        });

        // Clear queue too
        this._nudgeQueue.forEach(n => this._dismissedNudges.add(n.id));
        this._nudgeQueue = [];

        // Remove clear-all button
        const clearAllBtn = container.querySelector('.nudge-clear-all');
        if (clearAllBtn) clearAllBtn.remove();
    },

    /**
     * Check if a nudge ID has been dismissed
     */
    isDismissed(id) {
        return this._dismissedNudges.has(id);
    }
};

// Export
if (typeof window !== 'undefined') {
    window.NudgeManager = NudgeManager;
}
