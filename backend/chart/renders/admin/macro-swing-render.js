/**
 * Admin Macro Swing Render
 *
 * Admin-specific rendering for macro swings.
 * Uses core logic with admin-specific styling (clean, technical look).
 */

import { MacroSwingRenderCore } from '../core/macro-swing-render-core.js';

export class AdminMacroSwingRender extends MacroSwingRenderCore {
    constructor(chart, config = {}) {
        super(chart, {
            // Admin defaults - clean, technical, all info visible
            showLabels: true,
            showBOS: true,
            showCHOCH: true,
            showLines: true,
            showBreakLines: true,
            clearExisting: true,
            ...config
        });
    }

    /**
     * Admin-specific break line styling (clean, high contrast)
     */
    getBreakLineStyling(isCHOCH, isBOS, swingType) {
        if (isCHOCH) {
            return {
                color: swingType === 'high' ? '#22c55e' : '#ef4444',
                strokeWidth: 2,
                dashArray: '5,3',
                opacity: 0.9
            };
        } else {
            return {
                color: swingType === 'high' ? '#3b82f6' : '#f59e0b',
                strokeWidth: 1.5,
                dashArray: '2,2',
                opacity: 0.7
            };
        }
    }

    /**
     * Admin-specific swing line styling
     */
    getSwingLineStyling(swing) {
        return {
            color: swing.type === 'high' ? '#8b5cf6' : '#ec4899',
            strokeWidth: 2,
            opacity: 0.8
        };
    }

    /**
     * Admin-specific label styling
     */
    getSwingLabelStyling(swing) {
        return {
            fillColor: swing.type === 'high' ? '#8b5cf6' : '#ec4899',
            strokeColor: '#ffffff',
            textColor: swing.type === 'high' ? '#8b5cf6' : '#ec4899',
            opacity: 1.0
        };
    }
}

/**
 * Legacy function wrapper for backward compatibility
 * Keep this for existing admin code that uses the function directly
 */
export function renderSwingsD3Enhanced(swings, chartData, overlay, xScale, yScale, options = {}) {
    const renderer = new AdminMacroSwingRender(null, options);
    return renderer.render(swings, chartData, overlay, xScale, yScale);
}
