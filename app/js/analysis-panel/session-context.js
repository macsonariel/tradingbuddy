/**
 * Session Context Widget
 * 
 * Displays trading session information and economic event awareness.
 * Helps traders understand time-based market context.
 */

const SessionContext = {

    // Trading sessions (UTC times)
    _sessions: {
        asia: { name: 'Asia', alias: 'Tokyo', start: 0, end: 9 },      // 00:00-09:00 UTC
        london: { name: 'London', alias: 'Europe', start: 7, end: 16 }, // 07:00-16:00 UTC
        new_york: { name: 'New York', alias: 'US', start: 12, end: 21 } // 12:00-21:00 UTC
    },

    // Killzones (high activity periods)
    _killzones: {
        asia: { start: 0, end: 3 },      // 00:00-03:00 UTC
        london: { start: 7, end: 10 },   // 07:00-10:00 UTC  
        new_york: { start: 12, end: 15 } // 12:00-15:00 UTC
    },

    _updateInterval: null,

    /**
     * Initialize the Session Context widget
     */
    init() {
        if (!document.getElementById('sessionContextCard')) {
            this._createDOMStructure();
        }

        // Update immediately and then every minute
        this._update();
        this._updateInterval = setInterval(() => this._update(), 60000);
    },

    /**
     * Create the DOM structure
     */
    _createDOMStructure() {
        const corePanel = document.getElementById('corePanel');
        if (!corePanel) return;

        const card = document.createElement('section');
        card.id = 'sessionContextCard';
        card.className = 'panel-section session-context-card';
        card.innerHTML = `
            <div class="section-header">
                <span>🕐 SESSION CONTEXT</span>
                <span class="section-question">What session are we in?</span>
            </div>
            <div class="section-content">
                <!-- Current Session -->
                <div class="session-current" id="sessionCurrent">
                    <div class="session-name" id="currentSessionName">--</div>
                    <div class="session-status" id="currentSessionStatus">Analyzing...</div>
                </div>

                <!-- Session Timeline -->
                <div class="session-timeline" id="sessionTimeline">
                    <div class="timeline-bar">
                        <div class="timeline-session asia" data-session="asia">
                            <span class="session-label">Asia</span>
                        </div>
                        <div class="timeline-session london" data-session="london">
                            <span class="session-label">London</span>
                        </div>
                        <div class="timeline-session new-york" data-session="new_york">
                            <span class="session-label">NY</span>
                        </div>
                    </div>
                    <div class="timeline-marker" id="timelineMarker"></div>
                </div>

                <!-- Next Session / Killzone Countdown -->
                <div class="session-countdown" id="sessionCountdown">
                    <div class="countdown-item">
                        <span class="countdown-label">Next Session:</span>
                        <span class="countdown-value" id="nextSessionValue">--</span>
                    </div>
                    <div class="countdown-item">
                        <span class="countdown-label">Next Killzone:</span>
                        <span class="countdown-value" id="nextKillzoneValue">--</span>
                    </div>
                </div>

                <!-- Session Note -->
                <div class="session-note" id="sessionNote">
                    💡 Session overlaps often have higher volatility
                </div>
            </div>
        `;

        // Insert after Risk Calculator if it exists
        const riskCalc = document.getElementById('riskCalculatorCard');
        if (riskCalc && riskCalc.nextSibling) {
            riskCalc.parentNode.insertBefore(card, riskCalc.nextSibling);
        } else {
            corePanel.appendChild(card);
        }
    },

    /**
     * Update the session context display
     */
    _update() {
        const now = new Date();
        const utcHour = now.getUTCHours();
        const utcMinutes = now.getUTCMinutes();
        const currentTime = utcHour + (utcMinutes / 60);

        // Determine active sessions
        const activeSessions = this._getActiveSessions(currentTime);
        const activeKillzones = this._getActiveKillzones(currentTime);

        // Update current session display
        this._updateCurrentSession(activeSessions, activeKillzones);

        // Update timeline
        this._updateTimeline(currentTime, activeSessions);

        // Update countdowns
        this._updateCountdowns(currentTime);

        // Update note
        this._updateNote(activeSessions, activeKillzones);
    },

    /**
     * Get currently active sessions
     */
    _getActiveSessions(currentTime) {
        const active = [];
        for (const [key, session] of Object.entries(this._sessions)) {
            if (currentTime >= session.start && currentTime < session.end) {
                active.push({ key, ...session });
            }
        }
        return active;
    },

    /**
     * Get currently active killzones
     */
    _getActiveKillzones(currentTime) {
        const active = [];
        for (const [key, kz] of Object.entries(this._killzones)) {
            if (currentTime >= kz.start && currentTime < kz.end) {
                active.push({ key, ...kz });
            }
        }
        return active;
    },

    /**
     * Update current session display
     */
    _updateCurrentSession(activeSessions, activeKillzones) {
        const nameEl = document.getElementById('currentSessionName');
        const statusEl = document.getElementById('currentSessionStatus');

        if (!nameEl || !statusEl) return;

        if (activeSessions.length === 0) {
            nameEl.textContent = 'Off-Hours';
            nameEl.className = 'session-name inactive';
            statusEl.textContent = 'Markets less active';
        } else if (activeSessions.length === 1) {
            nameEl.textContent = `${activeSessions[0].name} Session`;
            nameEl.className = `session-name active ${activeSessions[0].key}`;

            if (activeKillzones.length > 0) {
                statusEl.textContent = '🔥 Killzone Active';
                statusEl.className = 'session-status killzone';
            } else {
                statusEl.textContent = 'Active';
                statusEl.className = 'session-status active';
            }
        } else {
            // Session overlap
            const names = activeSessions.map(s => s.name).join(' / ');
            nameEl.textContent = `${names} Overlap`;
            nameEl.className = 'session-name overlap';
            statusEl.textContent = '⚡ High Activity Period';
            statusEl.className = 'session-status overlap';
        }
    },

    /**
     * Update timeline visualization
     */
    _updateTimeline(currentTime, activeSessions) {
        const timeline = document.getElementById('sessionTimeline');
        const marker = document.getElementById('timelineMarker');

        if (!timeline || !marker) return;

        // Position marker based on current UTC time (0-24 hours)
        const percentage = (currentTime / 24) * 100;
        marker.style.left = `${percentage}%`;

        // Highlight active sessions
        const activeKeys = activeSessions.map(s => s.key);
        timeline.querySelectorAll('.timeline-session').forEach(el => {
            const session = el.dataset.session;
            el.classList.toggle('active', activeKeys.includes(session));
        });
    },

    /**
     * Update countdown displays
     */
    _updateCountdowns(currentTime) {
        const nextSessionEl = document.getElementById('nextSessionValue');
        const nextKillzoneEl = document.getElementById('nextKillzoneValue');

        // Find next session
        let nextSession = null;
        let minSessionWait = 24;

        for (const [key, session] of Object.entries(this._sessions)) {
            let hoursUntil = session.start - currentTime;
            if (hoursUntil <= 0) hoursUntil += 24;

            if (hoursUntil < minSessionWait) {
                minSessionWait = hoursUntil;
                nextSession = { key, ...session };
            }
        }

        if (nextSessionEl && nextSession) {
            nextSessionEl.textContent = `${nextSession.name} in ${this._formatTime(minSessionWait)}`;
        }

        // Find next killzone
        let nextKillzone = null;
        let minKzWait = 24;

        for (const [key, kz] of Object.entries(this._killzones)) {
            let hoursUntil = kz.start - currentTime;
            if (hoursUntil <= 0) hoursUntil += 24;

            if (hoursUntil < minKzWait) {
                minKzWait = hoursUntil;
                nextKillzone = { key, ...kz };
            }
        }

        if (nextKillzoneEl && nextKillzone) {
            const sessionName = this._sessions[nextKillzone.key]?.name || nextKillzone.key;
            nextKillzoneEl.textContent = `${sessionName} in ${this._formatTime(minKzWait)}`;
        }
    },

    /**
     * Update contextual note
     */
    _updateNote(activeSessions, activeKillzones) {
        const noteEl = document.getElementById('sessionNote');
        if (!noteEl) return;

        if (activeKillzones.length > 0) {
            noteEl.textContent = '🔥 Killzone active - typically higher volume & volatility';
        } else if (activeSessions.length >= 2) {
            noteEl.textContent = '⚡ Session overlap - often increased market activity';
        } else if (activeSessions.length === 0) {
            noteEl.textContent = '😴 Off-hours - lower liquidity, wider spreads possible';
        } else {
            noteEl.textContent = '💡 Session overlaps often have higher volatility';
        }
    },

    /**
     * Format hours into human-readable time
     */
    _formatTime(hours) {
        if (hours < 1) {
            return `${Math.round(hours * 60)}m`;
        } else if (hours < 24) {
            const h = Math.floor(hours);
            const m = Math.round((hours - h) * 60);
            return m > 0 ? `${h}h ${m}m` : `${h}h`;
        }
        return '--';
    },

    /**
     * Cleanup
     */
    destroy() {
        if (this._updateInterval) {
            clearInterval(this._updateInterval);
        }
    }
};

// Export for global access
if (typeof window !== 'undefined') {
    window.SessionContext = SessionContext;
}
