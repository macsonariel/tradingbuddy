/**
 * Engine Panel
 * 
 * Displays engine-specific interpretation.
 * Shows different content based on selected engine (PA, SMC, ICT).
 */

const EnginePanel = {

    /**
     * Switch visible engine content
     */
    switchTo(engine) {
        // Hide all engine content
        document.querySelectorAll('.engine-content').forEach(el => {
            el.style.display = 'none';
        });

        // Show selected engine content
        const selectedContent = document.querySelector(`.engine-content[data-engine="${engine}"]`);
        if (selectedContent) {
            selectedContent.style.display = 'block';
        }

        // Update tab active state
        document.querySelectorAll('.engine-tab').forEach(tab => {
            tab.classList.remove('active');
        });

        const selectedTab = document.querySelector(`.engine-tab[data-engine="${engine}"]`);
        if (selectedTab) {
            selectedTab.classList.add('active');
        }
    },

    /**
     * Update engine content based on type
     */
    update(engine, data) {
        if (!data) return;

        switch (engine) {
            case 'pa':
                this._updatePriceAction(data);
                break;
            case 'smc':
                this._updateSMC(data);
                break;
            case 'ict':
                this._updateICT(data);
                break;
        }
    },

    /**
     * Price Action engine content
     */
    _updatePriceAction(data) {
        // Initialize and update alert system with levels
        if (typeof AlertSystem !== 'undefined') {
            AlertSystem.init();
            AlertSystem.updateLevels({
                sr_zones: data.sr_zones?.zones || [],
                fvgs: data.fvgs || [],
                protected_levels: data.protected_levels || [],
                liquidity_pools: data.liquidity_pools || []
            });
        }

        // Swing Structure (HH/HL/LH/LL chain)
        const swingChainEl = document.getElementById('swingChain');
        if (swingChainEl && data.swing_structure) {
            if (data.swing_structure.length > 0) {
                // Build swing chain display
                const chain = data.swing_structure.map(s => {
                    const isExternal = s.degree === 'external';
                    const baseClass = s.type === 'H' ? 'swing-high' : 'swing-low';
                    const degreeClass = isExternal ? 'external' : 'internal';
                    return `<span class="swing-point ${baseClass} ${degreeClass}" title="${s.price.toLocaleString()}">${s.type}</span>`;
                }).join('<span class="swing-arrow">→</span>');
                swingChainEl.innerHTML = chain;
            } else {
                swingChainEl.innerHTML = '<span class="no-data">No swing data</span>';
            }
        }

        // S/R Zones
        const resistanceEl = document.getElementById('nearestResistance');
        const supportEl = document.getElementById('nearestSupport');

        if (resistanceEl && data.sr_zones?.nearest_resistance) {
            resistanceEl.textContent = this._formatPrice(data.sr_zones.nearest_resistance);
        } else if (resistanceEl) {
            resistanceEl.textContent = '--';
        }

        if (supportEl && data.sr_zones?.nearest_support) {
            supportEl.textContent = this._formatPrice(data.sr_zones.nearest_support);
        } else if (supportEl) {
            supportEl.textContent = '--';
        }

        // Range Position
        const rangeZoneEl = document.getElementById('rangeZone');
        const rangeIndicator = document.getElementById('rangeIndicator');

        if (rangeZoneEl && data.range_position) {
            rangeZoneEl.textContent = data.range_position.description || data.range_position.zone || '--';
            rangeZoneEl.className = 'value badge ' + this._getRangeClass(data.range_position.zone);

            // Update indicator position
            if (rangeIndicator && data.range_position.percentage !== undefined) {
                // Percentage is 0-100, where 0 = bottom (discount), 100 = top (premium)
                const pos = Math.max(0, Math.min(100, data.range_position.percentage));
                rangeIndicator.style.bottom = pos + '%';
                rangeIndicator.classList.add('active');
            }
        } else if (rangeZoneEl) {
            rangeZoneEl.textContent = '--';
        }

        // Fair Value Gaps - Simple labels with strength and pip distance
        const fvgsEl = document.getElementById('paFVGs');
        if (fvgsEl && data.fvgs) {
            if (data.fvgs.length > 0) {
                // Store FVG data for real-time updates
                this._cachedFVGs = data.fvgs.slice(0, 4);
                this._renderFVGs(data.current_price || 0);
            } else {
                this._cachedFVGs = null;
                fvgsEl.innerHTML = '<div class="no-data">No unfilled gaps</div>';
            }
        }

        // Recent Event
        const eventEl = document.getElementById('paRecentEvent');
        if (eventEl && data.events && data.events.length > 0) {
            eventEl.textContent = data.events[0].description || 'No recent events';
        } else if (eventEl) {
            eventEl.textContent = 'No recent events';
        }

        // PA Invalidation - based on swing structure
        const paInvalidPriceEl = document.getElementById('paInvalidationPrice');
        const paInvalidSignalEl = document.getElementById('paInvalidationSignal');

        if (paInvalidPriceEl) {
            // Use the protected level from swing structure as invalidation
            if (data.structure?.protected_low && data.structure?.direction === 'bullish') {
                // In bullish trend, break of protected low invalidates
                paInvalidPriceEl.textContent = this._formatPrice(data.structure.protected_low);
                if (paInvalidSignalEl) {
                    paInvalidSignalEl.textContent = 'Break below protected low';
                }
            } else if (data.structure?.protected_high && data.structure?.direction === 'bearish') {
                // In bearish trend, break of protected high invalidates
                paInvalidPriceEl.textContent = this._formatPrice(data.structure.protected_high);
                if (paInvalidSignalEl) {
                    paInvalidSignalEl.textContent = 'Break above protected high';
                }
            } else if (data.invalidation?.price) {
                paInvalidPriceEl.textContent = this._formatPrice(data.invalidation.price);
                if (paInvalidSignalEl) {
                    paInvalidSignalEl.textContent = data.invalidation.signal || 'Break of structure';
                }
            } else {
                paInvalidPriceEl.textContent = '--';
            }
        }

        // Fetch and display setup invalidation data
        this._fetchSetupData();
    },

    /**
     * Fetch setup data from API and update UI
     */
    async _fetchSetupData() {
        try {
            // Get current symbol and timeframe from page
            const symbol = window.currentSymbol || 'BTCUSDT';
            const timeframe = window.currentTimeframe || '1h';

            const response = await fetch(`/api/price-action/setup?symbol=${symbol}&timeframe=${timeframe}&periods=100`);

            if (!response.ok) {
                console.warn('Setup API not available');
                return;
            }

            const result = await response.json();

            if (result.success && result.data) {
                this._updateSetupUI(result.data);
            }
        } catch (error) {
            console.warn('Error fetching setup data:', error);
        }
    },

    /**
     * Update UI with setup data
     */
    _updateSetupUI(data) {
        // Setup badge
        const typeEl = document.getElementById('paSetupType');
        if (typeEl) {
            typeEl.classList.remove('active', 'bullish', 'bearish');

            if (data.has_setup) {
                const setupName = data.setup_type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
                typeEl.textContent = setupName;
                typeEl.classList.add('active');

                // Add trend-based coloring
                if (data.trend === 'bullish') {
                    typeEl.classList.add('bullish');
                } else if (data.trend === 'bearish') {
                    typeEl.classList.add('bearish');
                }
            } else {
                typeEl.textContent = 'No Setup';
            }
        }

        // Confidence indicator
        const confidenceEl = document.getElementById('paSetupConfidence');
        if (confidenceEl) {
            confidenceEl.classList.remove('high', 'medium', 'low');

            if (data.has_setup && data.invalidation) {
                const confidence = Math.round((data.invalidation.confidence || 0.5) * 100);
                confidenceEl.textContent = `${confidence}%`;

                if (confidence >= 70) {
                    confidenceEl.classList.add('high');
                } else if (confidence >= 40) {
                    confidenceEl.classList.add('medium');
                } else {
                    confidenceEl.classList.add('low');
                }
            } else {
                confidenceEl.textContent = '';
            }
        }

        // Analysis text
        const actionEl = document.getElementById('paSetupAction');
        if (actionEl) {
            if (!data.has_setup) {
                actionEl.textContent = 'Waiting for market conditions to form a recognizable setup pattern...';
            } else {
                // Build analysis description
                const parts = [];
                const setupName = data.setup_type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());

                // Add trend and setup context
                if (data.trend) {
                    parts.push(`Market is ${data.trend} with a "${setupName}" pattern forming.`);
                } else {
                    parts.push(`"${setupName}" pattern identified.`);
                }

                // Add validity details
                if (data.invalidation) {
                    if (data.is_valid) {
                        if (data.invalidation.warning_count > 0) {
                            parts.push(`${data.invalidation.warning_count} caution signal(s) detected.`);
                        } else {
                            parts.push('All setup conditions are currently aligned.');
                        }
                    } else {
                        parts.push('Setup conditions no longer aligned — structure has shifted.');
                    }
                }

                actionEl.textContent = parts.join(' ') || 'Analyzing setup conditions...';
            }
        }
    },

    /**
     * Get CSS class for range zone
     */
    _getRangeClass(zone) {
        switch (zone?.toLowerCase()) {
            case 'premium': return 'bearish';
            case 'discount': return 'bullish';
            default: return 'neutral';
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
     * SMC engine content
     */
    _updateSMC(data) {
        // Order Blocks
        const obEl = document.getElementById('smcOrderBlocks');
        if (obEl) {
            if (data.orderBlocks && data.orderBlocks.length > 0) {
                obEl.innerHTML = data.orderBlocks.slice(0, 3).map(ob => {
                    const icon = ob.type === 'bullish' ? '🟢' : '🔴';
                    return `<div class="ob-item">${icon} ${ob.type} OB at ${ob.price?.toLocaleString() || '--'}</div>`;
                }).join('');
            } else {
                obEl.textContent = 'No active order blocks';
            }
        }

        // FVGs
        const fvgEl = document.getElementById('smcFVGs');
        if (fvgEl && data.fvgs) {
            fvgEl.textContent = `${data.fvgs.length} unfilled gaps`;
        }

        // Narrative
        const narrativeEl = document.getElementById('smcNarrative');
        if (narrativeEl) {
            narrativeEl.textContent = data.narrative || 'Analyzing...';
        }
    },

    /**
     * ICT engine content (future)
     */
    _updateICT(data) {
        // Killzones
        const kzEl = document.getElementById('ictKillzone');
        if (kzEl) {
            kzEl.textContent = data.currentKillzone || 'Outside killzone';
        }

        // Judas Swing
        const jsEl = document.getElementById('ictJudasSwing');
        if (jsEl) {
            jsEl.textContent = data.judasSwing ? 'Detected' : 'Not detected';
        }
    },

    /**
     * Get CSS class for phase badge
     */
    _getPhaseClass(phase) {
        const normalized = phase?.toLowerCase() || '';
        if (normalized.includes('markup') || normalized.includes('accumulation')) return 'bullish';
        if (normalized.includes('markdown') || normalized.includes('distribution')) return 'bearish';
        return 'neutral';
    },

    /**
     * Format pip distance for display
     */
    _formatPips(distance) {
        if (distance >= 1000) {
            return (distance / 1000).toFixed(1) + 'K pips away';
        } else if (distance >= 1) {
            return Math.round(distance) + ' pips away';
        } else {
            return '<1 pip away';
        }
    },

    /**
     * Render FVGs with current price for real-time distance updates
     */
    _renderFVGs(currentPrice) {
        const fvgsEl = document.getElementById('paFVGs');
        if (!fvgsEl || !this._cachedFVGs) return;

        fvgsEl.innerHTML = this._cachedFVGs.map((fvg, index) => {
            const isBullish = fvg.direction === 'bullish';
            const dirClass = isBullish ? 'bullish' : 'bearish';
            const arrow = isBullish ? '▲' : '▼';
            const letter = String.fromCharCode(65 + index);
            const fvgMid = (fvg.high + fvg.low) / 2;
            const pipDistance = Math.abs(currentPrice - fvgMid);
            const pipLabel = this._formatPips(pipDistance);

            return `
            <div class="fvg-compact ${dirClass}">
                <span class="fvg-label">${arrow} FVG ${letter}</span>
                <span class="fvg-distance">${pipLabel}</span>
            </div>`;
        }).join('');
    },

    /**
     * Update FVG distances with new price (called on every price change)
     */
    updateFVGDistances(currentPrice) {
        if (this._cachedFVGs && this._cachedFVGs.length > 0) {
            this._renderFVGs(currentPrice);
        }
    },

    /**
     * Start real-time FVG distance updates (on price change)
     */
    startRealTimeUpdates() {
        if (this._priceObserver) return; // Already running

        const priceEl = document.getElementById('currentPrice');
        if (!priceEl) {
            console.warn('⚠️ EnginePanel: currentPrice element not found');
            return;
        }

        // Use MutationObserver to watch for price changes
        this._priceObserver = new MutationObserver(() => {
            if (this._cachedFVGs) {
                const priceText = priceEl.textContent.replace(/[^0-9.-]/g, '');
                const currentPrice = parseFloat(priceText);
                if (!isNaN(currentPrice) && currentPrice > 0) {
                    this._renderFVGs(currentPrice);
                }
            }
        });

        this._priceObserver.observe(priceEl, {
            childList: true,
            characterData: true,
            subtree: true
        });

        console.log('📊 EnginePanel: Started real-time FVG updates (on price change)');
    },

    /**
     * Stop real-time updates
     */
    stopRealTimeUpdates() {
        if (this._priceObserver) {
            this._priceObserver.disconnect();
            this._priceObserver = null;
            console.log('📊 EnginePanel: Stopped real-time FVG updates');
        }
    }
};

// Export for global access
if (typeof window !== 'undefined') {
    window.EnginePanel = EnginePanel;

    // Auto-start real-time updates when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            EnginePanel.startRealTimeUpdates();
        });
    } else {
        EnginePanel.startRealTimeUpdates();
    }
}
