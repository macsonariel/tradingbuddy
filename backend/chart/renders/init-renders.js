/**
 * Initialize Render Architecture
 *
 * This module initializes both admin and user render orchestrators
 * and exports them for use in the chart.
 */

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

    console.log('✅ Render system initialized');

    return {
        adminOrchestrator,
        userOrchestrator
    };
}

// Export classes for direct use if needed
export {
    AdminRenderOrchestrator,
    UserRenderOrchestrator
};
