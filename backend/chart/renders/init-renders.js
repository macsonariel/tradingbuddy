/**
 * Initialize Render Architecture
 *
 * This module initializes both admin and user render orchestrators
 * and exports them for use in the chart.
 */

import { AdminMacroSwingRender } from './admin/macro-swing-render.js';
import { UserMacroSwingRender } from './user/macro-swing-render.js';
import { AdminRenderOrchestrator } from './admin/render-orchestrator.js';
import { UserRenderOrchestrator } from './user/render-orchestrator.js';

/**
 * Initialize and return configured orchestrators
 */
export function initializeRenderSystem() {
    // Create Admin Orchestrator (instant, no animations)
    const adminOrchestrator = new AdminRenderOrchestrator(null);

    // Create User Orchestrator (animated, timed)
    const userOrchestrator = new UserRenderOrchestrator(null, {
        enableAnimations: true,
        globalAnimationDelay: 200
    });

    // Register macro swing renderers
    const adminMacroRenderer = new AdminMacroSwingRender(null, {
        showLabels: true,
        showBOS: true,
        showCHOCH: true,
        showLines: true,
        showBreakLines: true
    });

    const userMacroRenderer = new UserMacroSwingRender(null, {
        showLabels: true,
        showBOS: true,
        showCHOCH: true,
        showLines: true,
        showBreakLines: true,
        animationDuration: 800,
        enableAnimations: true
    });

    adminOrchestrator.register('macro-swings', adminMacroRenderer, {
        priority: 10,
        enabled: true
    });

    userOrchestrator.register('macro-swings', userMacroRenderer, {
        priority: 10,
        delay: 0,
        enabled: true
    });

    console.log('✅ Render system initialized');

    return {
        adminOrchestrator,
        userOrchestrator
    };
}

// Export classes for direct use if needed
export {
    AdminMacroSwingRender,
    UserMacroSwingRender,
    AdminRenderOrchestrator,
    UserRenderOrchestrator
};
