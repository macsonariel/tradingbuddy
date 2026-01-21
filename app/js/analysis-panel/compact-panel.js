/**
 * Compact Panel
 * 
 * Handles data updates for the visual compact analysis panel.
 * Receives data from PanelController and updates visual elements.
 */

const CompactPanel = {
    // State
    _lastData: null,

    /**
     * Initialize the compact panel
     */
    init() {
        console.log('📊 CompactPanel initialized');
    },

    /**
     * Update all compact panel zones with data
     */
    update(data) {
        if (!data) return;
        this._lastData = data;

        this.updatePulseGauge(data);
        this.updateLevelsGrid(data);
        this.updateInfoCards(data);
        this.updateMTFDots(data);

        console.log('📊 Compact panel updated');
    },

    /**
     * Zone 1: Update Market Pulse Gauge
     */
    updatePulseGauge(data) {
        const direction = data.structure?.direction || 'neutral';
        const bias = data.structure?.bias || 'neutral';

        // Direction arrow
        const arrow = document.getElementById('directionArrow');
        const label = document.getElementById('directionLabel');
        const badge = document.getElementById('confidenceBadge');
        const confValue = badge?.querySelector('.conf-value');

        if (arrow) {
            arrow.className = 'direction-arrow ' + direction;
            arrow.textContent = direction === 'bullish' ? '↑' : direction === 'bearish' ? '↓' : '→';
        }

        if (label) {
            label.className = 'direction-label ' + direction;
            label.textContent = direction.toUpperCase();
        }

        // Confidence badge
        let confidence = 50;
        if (bias.includes('strongly')) {
            confidence = 85;
        } else if (bias === 'bullish' || bias === 'bearish') {
            confidence = 70;
        }

        if (confValue) {
            confValue.textContent = confidence + '%';
        }

        if (badge) {
            badge.className = 'confidence-badge ' + direction;
        }

        // Update gauge arc (SVG path)
        this._updateGaugeArc(direction, confidence);
    },

    /**
     * Update the SVG gauge arc based on direction and confidence
     */
    _updateGaugeArc(direction, confidence) {
        const gaugeArc = document.getElementById('gaugeArc');
        if (!gaugeArc) return;

        // Calculate arc length based on confidence (0-100 maps to arc sweep)
        // Full arc from bearish (left) through neutral (center) to bullish (right)
        // confidence determines how "filled" the gauge looks

        // Map direction to position: bearish=left, neutral=center, bullish=right
        let endAngle;
        if (direction === 'bullish') {
            endAngle = 180 * (confidence / 100); // Sweep towards right
        } else if (direction === 'bearish') {
            endAngle = -180 * (confidence / 100); // Sweep towards left
        } else {
            endAngle = 0; // Center/neutral
        }

        // For simplicity, just show a partial arc based on confidence
        const dashLength = (confidence / 100) * 157; // 157 is approx arc length
        gaugeArc.style.strokeDasharray = `${dashLength} 157`;

        // Update color based on direction
        if (direction === 'bullish') {
            gaugeArc.style.stroke = '#22c55e';
        } else if (direction === 'bearish') {
            gaugeArc.style.stroke = '#ef4444';
        } else {
            gaugeArc.style.stroke = '#94a3b8';
        }
    },

    /**
     * Zone 2: Update Levels Grid
     */
    updateLevelsGrid(data) {
        // Protected Levels
        const highEl = document.getElementById('compactProtectedHigh');
        const lowEl = document.getElementById('compactProtectedLow');

        if (highEl && data.levels?.high) {
            highEl.textContent = this._formatPrice(data.levels.high);
        }

        if (lowEl && data.levels?.low) {
            lowEl.textContent = this._formatPrice(data.levels.low);
        }

        // Range Position Marker
        const marker = document.getElementById('rangeMarker');
        if (marker && data.range_position) {
            // Percentage from 0 (discount/bottom) to 100 (premium/top)
            const pct = data.range_position.percentage || 50;
            // Invert because visual bar is premium-equilibrium-discount (left to right)
            marker.style.left = `${100 - pct}%`;
        }

        // Liquidity Dots
        this._updateLiquidityDots('liqDotsAbove', data.liquidity?.above || []);
        this._updateLiquidityDots('liqDotsBelow', data.liquidity?.below || []);

        // Invalidation
        const invPrice = document.getElementById('compactInvalidation');
        if (invPrice && data.invalidation?.price) {
            invPrice.textContent = this._formatPrice(data.invalidation.price);
        }
    },

    /**
     * Update liquidity dot indicators
     */
    _updateLiquidityDots(containerId, levels) {
        const container = document.getElementById(containerId);
        if (!container) return;

        const dots = container.querySelectorAll('.liq-dot');
        dots.forEach((dot, i) => {
            if (levels.length > i) {
                dot.classList.add('active');
                dot.title = this._formatPrice(levels[i]);
            } else {
                dot.classList.remove('active');
                dot.title = '';
            }
        });
    },

    /**
     * Zone 3: Update Info Cards
     */
    updateInfoCards(data) {
        const direction = data.structure?.direction || 'neutral';

        // Event Card
        const eventCard = document.getElementById('eventCard');
        const eventLabel = document.getElementById('eventLabel');
        if (eventLabel && data.last_event) {
            const event = data.last_event;
            const eventType = event.type || event.event_type || '--';
            const eventDir = event.direction ? (event.direction === 'bullish' ? '↑' : '↓') : '';
            eventLabel.textContent = `${eventType} ${eventDir}`;

            if (eventCard) {
                eventCard.className = 'info-card event-card ' + (event.direction || 'neutral');
            }
        }

        // Setup Card
        const setupCard = document.getElementById('setupCard');
        const setupLabel = document.getElementById('setupLabel');
        if (setupLabel) {
            // Look for setup info in structure_events or elsewhere
            const hasSetup = data.structure_events?.bos_count > 0 || data.structure_events?.choch_count > 0;
            if (hasSetup) {
                setupLabel.textContent = direction === 'bullish' ? 'LONG' : direction === 'bearish' ? 'SHORT' : 'WAIT';
                if (setupCard) {
                    setupCard.className = 'info-card setup-card ' + direction;
                }
            } else {
                setupLabel.textContent = 'No Setup';
                if (setupCard) {
                    setupCard.className = 'info-card setup-card';
                }
            }
        }

        // FVG Card
        const fvgCard = document.getElementById('fvgCard');
        const fvgLabel = document.getElementById('fvgLabel');
        if (fvgLabel) {
            const fvgCount = data.fvgs?.length || 0;
            fvgLabel.textContent = `${fvgCount} gap${fvgCount !== 1 ? 's' : ''}`;
            if (fvgCard && fvgCount > 0) {
                fvgCard.classList.add('active');
            }
        }

        // Pattern Card
        const patternCard = document.getElementById('patternCard');
        const patternLabel = document.getElementById('patternLabel');
        if (patternLabel) {
            // Check for patterns in data
            const patterns = data.chart_patterns?.length || 0;
            const candles = data.candlestick_patterns?.length || 0;
            const total = patterns + candles;

            if (total > 0) {
                patternLabel.textContent = `${total} pattern${total !== 1 ? 's' : ''}`;
                if (patternCard) patternCard.classList.add('active');
            } else {
                patternLabel.textContent = '--';
            }
        }
    },

    /**
     * Zone 4: Update MTF Confluence Dots
     */
    updateMTFDots(data) {
        // If MTF data is available from the API
        const mtfData = data.mtf || data.mtf_confluence;

        if (mtfData && mtfData.timeframes) {
            Object.entries(mtfData.timeframes).forEach(([tf, info]) => {
                const dot = document.querySelector(`.mtf-dot[data-tf="${tf}"]`);
                if (dot) {
                    dot.className = `mtf-dot ${info.direction || 'neutral'}`;
                }
            });

            // Update alignment
            const alignmentValue = document.querySelector('.alignment-value');
            if (alignmentValue && mtfData.alignment_percentage !== undefined) {
                alignmentValue.textContent = mtfData.alignment_percentage + '%';
            }
        } else {
            // Use current timeframe direction for the active timeframe
            const currentTf = window.PanelController?.timeframe || '1h';
            const direction = data.structure?.direction || 'neutral';

            const dot = document.querySelector(`.mtf-dot[data-tf="${currentTf}"]`);
            if (dot) {
                dot.className = `mtf-dot ${direction}`;
            }
        }
    },

    /**
     * Format price for display
     */
    _formatPrice(price) {
        if (typeof price !== 'number') return '--';
        if (price >= 1000) {
            return price.toLocaleString(undefined, {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            });
        }
        return price.toFixed(price < 1 ? 6 : 2);
    }
};

// Export for global access
if (typeof window !== 'undefined') {
    window.CompactPanel = CompactPanel;

    // Auto-init on DOM ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => CompactPanel.init());
    } else {
        CompactPanel.init();
    }
}
