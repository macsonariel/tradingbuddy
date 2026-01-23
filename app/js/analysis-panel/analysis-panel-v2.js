/**
 * Analysis Panel V2 Controller
 * 
 * Handles tab switching, data binding, and UI updates for the new panel design.
 * Uses ap-* element IDs to avoid conflicts with legacy code.
 */

const AnalysisPanelV2 = {
    // State
    _currentTab: 'context',
    _lastData: null,
    _sessionUpdateInterval: null,

    // Trading sessions (UTC times)
    _sessions: {
        asia: { name: 'Asia', alias: 'Tokyo', start: 0, end: 9 },
        london: { name: 'London', alias: 'Europe', start: 7, end: 16 },
        new_york: { name: 'New York', alias: 'US', start: 12, end: 21 }
    },

    // Killzones (high activity periods)
    _killzones: {
        asia: { start: 0, end: 3 },
        london: { start: 7, end: 10 },
        new_york: { start: 12, end: 15 }
    },

    /**
     * Initialize the panel
     */
    init() {
        this._bindTabEvents();
        this._initSessionContext();
        console.log('📊 AnalysisPanelV2 initialized');
    },

    /**
     * Initialize session context updates
     */
    _initSessionContext() {
        // Update immediately
        this._updateSessionContext();
        // Update every minute
        this._sessionUpdateInterval = setInterval(() => this._updateSessionContext(), 60000);
    },

    /**
     * Bind tab click events
     */
    _bindTabEvents() {
        const tabNav = document.querySelector('.ap-tab-nav');
        if (!tabNav) return;

        tabNav.addEventListener('click', (e) => {
            const tabBtn = e.target.closest('.ap-tab-btn');
            if (!tabBtn) return;

            const tabName = tabBtn.dataset.tab;
            this.switchTab(tabName);
        });
    },

    /**
     * Switch to a tab
     */
    switchTab(tabName) {
        this._currentTab = tabName;

        // Update button states
        document.querySelectorAll('.ap-tab-btn').forEach(btn => {
            btn.classList.toggle('active', btn.dataset.tab === tabName);
        });

        // Update pane visibility
        document.querySelectorAll('.ap-tab-pane').forEach(pane => {
            pane.classList.toggle('active', pane.dataset.pane === tabName);
        });
    },

    /**
     * Update panel with new data
     */
    update(data) {
        if (!data) return;
        this._lastData = data;

        this._updateGauge(data);
        this._updateThesis(data);
        this._updateEvents(data);
        this._updateContext(data);
        this._updateLevels(data);
        this._updateSignals(data);
        this._updateFooter(data);
        this._updateQuickStrip(data);

        console.log('📊 AnalysisPanelV2 updated');
    },

    /**
     * Update session context in header
     */
    _updateSessionContext() {
        const now = new Date();
        const utcHour = now.getUTCHours();
        const utcMinutes = now.getUTCMinutes();
        const currentTime = utcHour + (utcMinutes / 60);

        // Get active sessions and killzones
        const activeSessions = this._getActiveSessions(currentTime);
        const activeKillzones = this._getActiveKillzones(currentTime);

        // Update current session display
        this._updateCurrentSessionDisplay(activeSessions, activeKillzones);

        // Update timeline
        this._updateSessionTimeline(currentTime, activeSessions);

        // Update countdowns
        this._updateSessionCountdowns(currentTime);

        // Update note
        this._updateSessionNote(activeSessions, activeKillzones);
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
    _updateCurrentSessionDisplay(activeSessions, activeKillzones) {
        const nameEl = document.getElementById('apCurrentSessionName');
        const statusEl = document.getElementById('apCurrentSessionStatus');

        if (!nameEl || !statusEl) return;

        if (activeSessions.length === 0) {
            nameEl.textContent = 'Off-Hours';
            nameEl.className = 'ap-session-name inactive';
            statusEl.textContent = 'Markets less active';
            statusEl.className = 'ap-session-status';
        } else if (activeSessions.length === 1) {
            nameEl.textContent = `${activeSessions[0].name} Session`;
            nameEl.className = `ap-session-name ${activeSessions[0].key}`;

            if (activeKillzones.length > 0) {
                statusEl.textContent = '🔥 Killzone Active';
                statusEl.className = 'ap-session-status killzone';
            } else {
                statusEl.textContent = 'Active';
                statusEl.className = 'ap-session-status active';
            }
        } else {
            // Session overlap
            const names = activeSessions.map(s => s.name).join(' / ');
            nameEl.textContent = `${names} Overlap`;
            nameEl.className = 'ap-session-name overlap';
            statusEl.textContent = '⚡ High Activity Period';
            statusEl.className = 'ap-session-status overlap';
        }
    },

    /**
     * Update session timeline
     */
    _updateSessionTimeline(currentTime, activeSessions) {
        const timeline = document.querySelector('.ap-session-timeline');
        const marker = document.getElementById('apTimelineMarker');

        if (!timeline || !marker) return;

        // Position marker based on current UTC time (0-24 hours)
        const percentage = (currentTime / 24) * 100;
        marker.style.left = `${percentage}%`;

        // Highlight active sessions
        const activeKeys = activeSessions.map(s => s.key);
        timeline.querySelectorAll('.ap-timeline-session').forEach(el => {
            const session = el.dataset.session;
            el.classList.toggle('active', activeKeys.includes(session));
        });
    },

    /**
     * Update session countdowns
     */
    _updateSessionCountdowns(currentTime) {
        const nextSessionEl = document.getElementById('apNextSessionValue');
        const nextKillzoneEl = document.getElementById('apNextKillzoneValue');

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
            nextSessionEl.textContent = `${nextSession.name} in ${this._formatHoursToTime(minSessionWait)}`;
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
            nextKillzoneEl.textContent = `${sessionName} in ${this._formatHoursToTime(minKzWait)}`;
        }
    },

    /**
     * Update session note
     */
    _updateSessionNote(activeSessions, activeKillzones) {
        const noteEl = document.getElementById('apSessionNote');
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
    _formatHoursToTime(hours) {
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
     * Update the Quick Strip (bottom horizontal bar)
     */
    _updateQuickStrip(data) {
        // === Bias Badge ===
        const biasBadge = document.getElementById('qsBiasBadge');
        if (biasBadge) {
            const dir = data.structure?.direction || 'neutral';
            const arrow = dir === 'bullish' ? '↑' : dir === 'bearish' ? '↓' : '→';
            biasBadge.className = `qs-badge ${dir}`;
            biasBadge.textContent = `${dir.toUpperCase()} ${arrow}`;
        }

        // === Structure State ===
        const stateEl = document.getElementById('qsState');
        if (stateEl) {
            const state = data.structure?.state || 'trending';
            stateEl.className = `qs-state ${state}`;
            stateEl.textContent = state.charAt(0).toUpperCase() + state.slice(1);
        }

        // === Price Zone ===
        const zoneLabel = document.getElementById('qsZoneLabel');
        if (zoneLabel && data.range_position?.zone) {
            const zone = data.range_position.zone;
            zoneLabel.textContent = zone.charAt(0).toUpperCase() + zone.slice(1);
            // Add color class based on zone
            zoneLabel.className = 'qs-value';
            if (zone === 'premium') zoneLabel.classList.add('bearish');
            else if (zone === 'discount') zoneLabel.classList.add('bullish');
        } else if (zoneLabel) {
            zoneLabel.textContent = 'Equilibrium';
            zoneLabel.className = 'qs-value';
        }

        // === Protected Levels ===
        const protectedHigh = document.getElementById('qsProtectedHigh');
        const protectedLow = document.getElementById('qsProtectedLow');
        if (protectedHigh && data.levels?.high) {
            protectedHigh.textContent = this._formatPrice(data.levels.high);
        } else if (protectedHigh) {
            protectedHigh.textContent = '--';
        }
        if (protectedLow && data.levels?.low) {
            protectedLow.textContent = this._formatPrice(data.levels.low);
        } else if (protectedLow) {
            protectedLow.textContent = '--';
        }

        // === Liquidity Targets ===
        const liqAbove = document.getElementById('qsLiqAbove');
        const liqBelow = document.getElementById('qsLiqBelow');
        if (liqAbove && data.liquidity?.above?.length > 0) {
            liqAbove.textContent = this._formatPrice(data.liquidity.above[0]);
        } else if (liqAbove) {
            liqAbove.textContent = '--';
        }
        if (liqBelow && data.liquidity?.below?.length > 0) {
            liqBelow.textContent = this._formatPrice(data.liquidity.below[0]);
        } else if (liqBelow) {
            liqBelow.textContent = '--';
        }

        // === Invalidation Level ===
        const invalidation = document.getElementById('qsInvalidation');
        if (invalidation && data.invalidation?.price) {
            invalidation.textContent = this._formatPrice(data.invalidation.price);
        } else if (invalidation) {
            invalidation.textContent = '--';
        }

        // === Alert Ticker ===
        this._updateAlertTicker(data);

        // === Current Price ===
        const priceEl = document.getElementById('qsCurrentPrice');
        if (priceEl && data.current_price) {
            priceEl.textContent = this._formatPrice(data.current_price);
        } else if (priceEl) {
            priceEl.textContent = '--';
        }
    },

    /**
     * Update alert ticker with scrolling alerts from /api/insights
     */
    _updateAlertTicker(data) {
        // Initialize ticker if not already done
        if (!this._tickerInitialized) {
            this._initTicker();
        }
    },

    /**
     * Initialize the JS-based ticker system
     */
    _initTicker() {
        const track = document.getElementById('qsAlertTrack');
        const ticker = document.getElementById('qsAlertTicker');

        // If DOM elements not ready, retry on next frame
        if (!track || !ticker) {
            requestAnimationFrame(() => this._initTicker());
            return;
        }

        // Now we can mark as initialized
        this._tickerInitialized = true;
        this._tickerAlerts = [];
        this._tickerElements = [];
        this._tickerSpeed = 0.3; // pixels per frame (slower, smoother)
        this._tickerGap = 40; // gap between items
        this._tickerPaused = false;
        this._lastAlertIds = new Set();

        // Remove CSS animation - we'll handle it with JS
        track.style.animation = 'none';
        track.style.transform = 'none';
        track.style.display = 'flex';
        track.style.alignItems = 'center';
        track.style.gap = `${this._tickerGap}px`;

        // Pause on hover
        ticker.addEventListener('mouseenter', () => this._tickerPaused = true);
        ticker.addEventListener('mouseleave', () => this._tickerPaused = false);

        // Start fetching and animating
        this._fetchTickerAlerts();
        setInterval(() => this._fetchTickerAlerts(), 15000);
        this._animateTicker();

        console.log('📢 Alert ticker initialized');
    },

    /**
     * Fetch alerts from /api/insights
     */
    async _fetchTickerAlerts() {
        try {
            const symbol = window.currentSymbol || 'BTCUSDT';
            const timeframe = window.currentTimeframe || '1h';

            const response = await fetch(
                `/api/insights?symbol=${symbol}&timeframe=${timeframe}&periods=200`
            );

            if (!response.ok) return;

            const result = await response.json();
            if (result.success && result.data) {
                this._processTickerAlerts(result.data);
            }
        } catch (error) {
            console.warn('Alert ticker: Could not fetch insights:', error);
        }
    },

    /**
     * Process and add alerts to ticker
     */
    _processTickerAlerts(data) {
        const allInsights = data.all || [];

        const icons = {
            entry: '🎯',
            exit: '🚪',
            stop: '🛑',
            structure: '⚡',
            level: '📍',
            warning: '⚠️',
            info: '📊'
        };

        // Build alerts with unique IDs
        const newAlerts = allInsights.slice(0, 10).map(insight => ({
            id: insight.id || `${insight.type}-${insight.text}`,
            type: insight.type === 'entry' ? 'bullish' :
                insight.type === 'exit' ? 'bearish' :
                    insight.type === 'stop' ? 'bearish' :
                        insight.type === 'warning' ? 'warning' : 'info',
            icon: icons[insight.type] || '💡',
            text: insight.text || insight.message || 'Market observation'
        }));

        // Find genuinely new alerts to add
        const currentIds = new Set(this._tickerAlerts.map(a => a.id));
        const newToAdd = newAlerts.filter(a => !currentIds.has(a.id));

        // Add new alerts seamlessly
        if (newToAdd.length > 0) {
            newToAdd.forEach(alert => {
                this._addTickerAlert(alert);
            });
        }

        // If no alerts at all, add a default
        if (this._tickerAlerts.length === 0) {
            this._addTickerAlert({
                id: 'default',
                type: 'info',
                icon: '📊',
                text: 'Monitoring market conditions...'
            });
        }

        // Update tracked IDs
        this._lastAlertIds = new Set(newAlerts.map(a => a.id));
    },

    /**
     * Add a single alert to the ticker
     */
    _addTickerAlert(alert) {
        const track = document.getElementById('qsAlertTrack');
        if (!track) return;

        // Check if already exists
        if (this._tickerAlerts.some(a => a.id === alert.id)) return;

        // Add to our tracking array
        this._tickerAlerts.push(alert);

        // Create DOM element
        const el = document.createElement('div');
        el.className = `qs-alert-item ${alert.type}`;
        el.dataset.alertId = alert.id;
        el.innerHTML = `
            <span class="qs-alert-icon">${alert.icon}</span>
            <span class="qs-alert-text">${alert.text}</span>
        `;

        // Add to track
        track.appendChild(el);
        this._tickerElements.push(el);
    },

    /**
     * Animate the ticker using JS (recycle elements)
     */
    _animateTicker() {
        const track = document.getElementById('qsAlertTrack');
        const ticker = document.getElementById('qsAlertTicker');

        if (!track || !ticker) return;

        // Initialize position tracking
        this._tickerPosition = 0;

        const animate = () => {
            if (!this._tickerPaused && this._tickerElements.length > 0) {
                // Update position
                this._tickerPosition -= this._tickerSpeed;

                // Get first element to check for recycling
                const firstEl = this._tickerElements[0];
                if (firstEl) {
                    const firstWidth = firstEl.offsetWidth + this._tickerGap;

                    // When first element is fully off-screen, recycle it
                    if (Math.abs(this._tickerPosition) >= firstWidth) {
                        // Move element to end of DOM
                        track.appendChild(firstEl);
                        // Update our array order
                        this._tickerElements.push(this._tickerElements.shift());
                        // Adjust position to maintain seamless scroll
                        this._tickerPosition += firstWidth;
                    }
                }

                // Apply transform
                track.style.transform = `translateX(${this._tickerPosition}px)`;
            }

            requestAnimationFrame(animate);
        };

        requestAnimationFrame(animate);
    },

    /**
     * Update speedometer gauge and bias display
     * 
     * Needle rotation: -90° = 100% bearish, 0° = neutral, +90° = 100% bullish
     * So the full range is 180 degrees across the semicircle
     */
    _updateGauge(data) {
        const direction = data.structure?.direction || 'neutral';
        const bias = data.structure?.bias || 'neutral';

        // Calculate confidence/bias strength (0-100)
        let confidence = 50;
        if (bias.includes('strongly')) confidence = 85;
        else if (bias === 'bullish' || bias === 'bearish') confidence = 70;
        else if (direction === 'bullish' || direction === 'bearish') confidence = 60;

        // Calculate needle angle
        // -90° = 100% bearish (left side)
        // 0° = neutral (center/up)
        // +90° = 100% bullish (right side)
        let needleAngle = 0;

        if (direction === 'bearish') {
            // Map confidence 50-100 to angle -45 to -90 (more bearish = more left)
            needleAngle = -((confidence / 100) * 90);
        } else if (direction === 'bullish') {
            // Map confidence 50-100 to angle +45 to +90 (more bullish = more right)
            needleAngle = (confidence / 100) * 90;
        } else {
            // Neutral - point straight up
            needleAngle = 0;
        }

        // Update needle rotation
        const needleGroup = document.getElementById('apNeedleGroup');
        if (needleGroup) {
            needleGroup.style.transform = `rotate(${needleAngle}deg)`;
        }

        // Update bias display
        const biasValue = document.getElementById('apBiasValue');
        const biasLabel = document.getElementById('apBiasLabel');

        if (biasValue) {
            biasValue.textContent = `${confidence}%`;
            biasValue.className = `ap-bias-value ${direction}`;
        }

        if (biasLabel) {
            const labelText = direction === 'bullish' ? 'Bullish' :
                direction === 'bearish' ? 'Bearish' : 'Neutral';
            biasLabel.textContent = labelText;
            biasLabel.className = `ap-bias-label ${direction}`;
        }
    },

    /**
     * Update thesis box
     */
    _updateThesis(data) {
        const thesisText = document.getElementById('apThesisText');
        const thesisLevel = document.getElementById('apThesisLevel');

        if (!thesisText) return;

        // Build thesis from available data
        const direction = data.structure?.direction || 'neutral';
        const invPrice = data.invalidation?.price;
        const lastEvent = data.last_event;

        let thesis = '';
        if (direction === 'bullish') {
            thesis = 'Bullish trend in progress.';
        } else if (direction === 'bearish') {
            thesis = 'Bearish trend continuing.';
        } else {
            thesis = 'Market consolidating, no clear direction.';
        }

        if (invPrice) {
            thesis += ` Watch <strong>${this._formatPrice(invPrice)}</strong> as key invalidation.`;
        }

        if (lastEvent?.type) {
            thesis += ` ${lastEvent.type} detected.`;
        }

        thesisText.innerHTML = thesis;
    },

    /**
     * Update recent events strip
     */
    _updateEvents(data) {
        const eventsContainer = document.getElementById('apEvents');
        if (!eventsContainer) return;

        const events = data.recent_events || [];
        const label = '<span class="ap-events-label">Recent:</span>';

        if (events.length === 0) {
            eventsContainer.innerHTML = label + '<span class="ap-event-chip neutral">No events</span>';
            return;
        }

        const chips = events.slice(0, 3).map(event => {
            const dir = event.direction || 'neutral';
            const arrow = dir === 'bullish' ? '↑' : dir === 'bearish' ? '↓' : '';
            const time = this._formatTimeAgo(event.timestamp);
            return `<span class="ap-event-chip ${dir}">${event.event_type || event.type} ${arrow} <span class="ap-event-time">${time}</span></span>`;
        }).join('');

        eventsContainer.innerHTML = label + chips;
    },

    /**
     * Update Context tab
     */
    _updateContext(data) {
        // Direction badge
        const directionBadge = document.getElementById('apDirection');
        if (directionBadge) {
            const dir = data.structure?.direction || 'neutral';
            directionBadge.className = `ap-badge ${dir}`;
            directionBadge.textContent = dir.toUpperCase();
        }

        // State
        const stateEl = document.getElementById('apState');
        if (stateEl) stateEl.textContent = data.structure?.state || '--';

        // Range position
        const zoneEl = document.getElementById('apZone');
        const indicator = document.getElementById('apRangeIndicator');
        if (data.range_position) {
            // Use ?? instead of || to handle 0 as a valid value
            const pct = data.range_position.percentage ?? 50;
            if (zoneEl) zoneEl.textContent = data.range_position.zone || 'Equilibrium';
            // pct=0 means at low (left), pct=100 means at high (right)
            if (indicator) indicator.style.left = `${pct}%`;
        }

        // MTF dots
        if (data.mtf?.timeframes) {
            Object.entries(data.mtf.timeframes).forEach(([tf, info]) => {
                const dot = document.querySelector(`.ap-mtf-dot[data-tf="${tf}"]`);
                if (dot) {
                    dot.className = `ap-mtf-dot ${info.direction || 'neutral'}`;
                }
            });
        }

        const mtfPercent = document.getElementById('apMtfPercent');
        if (mtfPercent && data.mtf?.alignment_percentage !== undefined) {
            mtfPercent.textContent = data.mtf.alignment_percentage + '%';
        }
    },

    /**
     * Update Levels tab
     */
    _updateLevels(data) {
        // Protected levels
        const highEl = document.getElementById('apProtectedHigh');
        const lowEl = document.getElementById('apProtectedLow');

        if (highEl && data.levels?.high) {
            highEl.textContent = this._formatPrice(data.levels.high);
        }
        if (lowEl && data.levels?.low) {
            lowEl.textContent = this._formatPrice(data.levels.low);
        }

        // Liquidity
        const liqAbove = document.getElementById('apLiqAbove');
        const liqBelow = document.getElementById('apLiqBelow');

        if (liqAbove && data.liquidity?.above) {
            liqAbove.textContent = data.liquidity.above.slice(0, 2).map(p => this._formatPrice(p)).join(' • ') || 'None';
        }
        if (liqBelow && data.liquidity?.below) {
            liqBelow.textContent = data.liquidity.below.slice(0, 2).map(p => this._formatPrice(p)).join(' • ') || 'None';
        }

        // Invalidation
        const invPrice = document.getElementById('apInvPrice');
        if (invPrice && data.invalidation?.price) {
            invPrice.textContent = this._formatPrice(data.invalidation.price);
        }

        // Fair Value Gaps - Compact chip layout
        const fvgsEl = document.getElementById('apFVGs');
        if (fvgsEl && data.fvgs) {
            if (data.fvgs.length > 0) {
                fvgsEl.innerHTML = `
                    <div class="ap-chips">
                        ${data.fvgs.slice(0, 5).map(fvg => {
                    const dir = fvg.direction || 'neutral';
                    const arrow = dir === 'bullish' ? '↑' : dir === 'bearish' ? '↓' : '';
                    const mid = (fvg.high + fvg.low) / 2;
                    return `<span class="ap-chip ${dir}" title="${this._formatPrice(fvg.low)} - ${this._formatPrice(fvg.high)}">${arrow} ${this._formatPrice(mid)}</span>`;
                }).join('')}
                    </div>
                `;
            } else {
                fvgsEl.innerHTML = '<span class="ap-muted">None</span>';
            }
        }

        // Support & Resistance - Combined compact layout
        const supportEl = document.getElementById('apSupportZones');
        const resistanceEl = document.getElementById('apResistanceZones');

        if (supportEl && data.sr_zones?.support) {
            if (data.sr_zones.support.length > 0) {
                supportEl.innerHTML = `
                    <div class="ap-chips">
                        ${data.sr_zones.support.slice(0, 3).map(zone => {
                    const mid = (zone.high + zone.low) / 2;
                    const touches = zone.touches || 0;
                    return `<span class="ap-chip bullish" title="${touches} touches">${this._formatPrice(mid)}</span>`;
                }).join('')}
                    </div>
                `;
            } else {
                supportEl.innerHTML = '<span class="ap-muted">None</span>';
            }
        }

        if (resistanceEl && data.sr_zones?.resistance) {
            if (data.sr_zones.resistance.length > 0) {
                resistanceEl.innerHTML = `
                    <div class="ap-chips">
                        ${data.sr_zones.resistance.slice(0, 3).map(zone => {
                    const mid = (zone.high + zone.low) / 2;
                    const touches = zone.touches || 0;
                    return `<span class="ap-chip bearish" title="${touches} touches">${this._formatPrice(mid)}</span>`;
                }).join('')}
                    </div>
                `;
            } else {
                resistanceEl.innerHTML = '<span class="ap-muted">None</span>';
            }
        }
    },

    /**
     * Update Signals tab
     */
    _updateSignals(data) {
        // Bias
        const biasBadge = document.getElementById('apBias');
        if (biasBadge) {
            const dir = data.structure?.direction || 'neutral';
            biasBadge.className = `ap-badge ${dir}`;
            biasBadge.textContent = dir.toUpperCase();
        }

        // Reasoning
        const reasonEl = document.getElementById('apBiasReason');
        if (reasonEl) {
            reasonEl.textContent = data.analysis?.section_6_direction?.bias_reasoning || 'Structure-based analysis';
        }

        // Scenarios
        const bullScenario = document.getElementById('apBullScenario');
        const bearScenario = document.getElementById('apBearScenario');

        if (bullScenario) {
            bullScenario.textContent = data.analysis?.section_8_projection?.bullish_scenario ||
                (data.levels?.high ? `Reclaim ${this._formatPrice(data.levels.high)}` : '--');
        }
        if (bearScenario) {
            bearScenario.textContent = data.analysis?.section_8_projection?.bearish_scenario ||
                (data.invalidation?.price ? `Break ${this._formatPrice(data.invalidation.price)}` : '--');
        }

        // Patterns
        const patternsEl = document.getElementById('apPatterns');
        if (patternsEl) {
            const patterns = data.candlestick_patterns || [];
            if (patterns.length > 0) {
                patternsEl.innerHTML = patterns.slice(0, 3).map(p =>
                    `<div class="ap-row"><span class="ap-value">${p.type || p.pattern_type}</span></div>`
                ).join('');
            } else {
                patternsEl.innerHTML = '<div class="ap-row"><span class="ap-value" style="opacity: 0.5;">No recent patterns</span></div>';
            }
        }
    },

    /**
     * Update footer
     */
    _updateFooter(data) {
        const priceEl = document.getElementById('apCurrentPrice');
        const invEl = document.getElementById('apFooterInv');

        if (priceEl && data.current_price) {
            priceEl.textContent = this._formatPrice(data.current_price);
        }
        if (invEl && data.invalidation?.price) {
            invEl.textContent = this._formatPrice(data.invalidation.price);
        }
    },

    /**
     * Format price for display
     */
    _formatPrice(price) {
        if (typeof price !== 'number') return '--';
        return price.toLocaleString(undefined, {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
    },

    /**
     * Format timestamp to "Xm ago" style
     */
    _formatTimeAgo(timestamp) {
        if (!timestamp) return '';
        const now = Date.now();
        const diff = now - timestamp;
        const mins = Math.floor(diff / 60000);
        if (mins < 1) return 'now';
        if (mins < 60) return `${mins}m`;
        const hours = Math.floor(mins / 60);
        if (hours < 24) return `${hours}h`;
        return `${Math.floor(hours / 24)}d`;
    }
};

// Auto-initialize
if (typeof window !== 'undefined') {
    window.AnalysisPanelV2 = AnalysisPanelV2;

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => AnalysisPanelV2.init());
    } else {
        AnalysisPanelV2.init();
    }
}
