/**
 * Chart Narrator Demo
 * 
 * Simple example showing how to integrate the narrator with your chart
 * This focuses on SWING NARRATION ONLY (BOS/CHoCH)
 */

import { createChartNarrator } from './backend/chart/renders/core/narrator-integration.js';

// Example: Initialize narrator after your chart is ready
async function initializeChartNarrator() {
    
    // Assuming you have these from your chart setup:
    const chart = window.chart;              // Your chart instance
    const overlay = window.chartOverlay;     // D3 SVG overlay
    const xScale = window.xScale;            // D3 x scale
    const yScale = window.yScale;            // D3 y scale
    const chartData = window.chartData;      // OHLCV data
    
    // Create narrator instance (swing-only mode)
    const narrator = createChartNarrator(chart, {
        apiBaseUrl: 'http://localhost:8000',
        showToggleButton: true,      // Shows 💡 button
        initiallyVisible: false       // Start hidden
    });
    
    // Initialize with chart components
    await narrator.init(overlay, xScale, yScale, chartData);
    
    // Load analysis for current symbol/timeframe
    // This will automatically filter to visible viewport
    await narrator.loadAnalysis('BTCUSDT', '1h', {
        swingOnly: true,      // Only swing structure (BOS/CHoCH)
        maxSteps: 10          // Maximum 10 steps
    });
    
    // Make globally accessible
    window.chartNarrator = narrator;
    
    console.log('✅ Chart Narrator initialized (swing-only mode)');
    
    // Optional: Auto-reload on timeframe change
    document.addEventListener('timeframeChanged', async (e) => {
        const { symbol, timeframe } = e.detail;
        await narrator.loadAnalysis(symbol, timeframe, { swingOnly: true });
    });
    
    // Optional: Update on zoom/pan (re-analyze visible range)
    document.addEventListener('chartZoomed', async () => {
        // Update scales first
        narrator.updateScales(xScale, yScale);
        
        // Reload analysis for new visible range
        if (narrator.currentSymbol && narrator.currentTimeframe) {
            await narrator.refresh();
        }
    });
}

// Example: Manual control functions
function showNarrator() {
    window.chartNarrator?.show();
}

function hideNarrator() {
    window.chartNarrator?.hide();
}

function toggleNarrator() {
    window.chartNarrator?.toggle();
}

// Example: Navigation controls
function nextStep() {
    window.chartNarrator?.narrator?.next();
}

function prevStep() {
    window.chartNarrator?.narrator?.prev();
}

function startAutoplay() {
    window.chartNarrator?.startAutoplay();
}

// Keyboard shortcuts (automatically enabled)
// ← : Previous step
// → : Next step
// Space : Toggle autoplay
// Escape : Hide narrator

// Export for use
export {
    initializeChartNarrator,
    showNarrator,
    hideNarrator,
    toggleNarrator,
    nextStep,
    prevStep,
    startAutoplay
};

/* ========================================
   USAGE EXAMPLE IN YOUR CHART CODE
   ======================================== */

/*
// 1. After your chart is initialized:
import { initializeChartNarrator } from './chart-narrator-demo.js';

// 2. Call when chart is ready
window.addEventListener('load', async () => {
    // Your chart setup code...
    
    // Initialize narrator
    await initializeChartNarrator();
    
    // Optionally show it immediately
    window.chartNarrator.show();
});

// 3. That's it! The narrator will:
//    - Show a 💡 button to toggle
//    - Analyze BOS/CHoCH in the visible range
//    - Show popup cards with step-by-step explanations
//    - Highlight the relevant chart elements
//    - Support keyboard navigation (arrows, space, escape)
*/

/* ========================================
   DIRECT API USAGE (NO UI)
   ======================================== */

/*
// If you just want the narration data without UI:
async function getNarrationData(symbol, timeframe) {
    const response = await fetch(
        `http://localhost:8000/api/narrator/analysis?` +
        `symbol=${symbol}&timeframe=${timeframe}&swing_only=true`
    );
    
    const data = await response.json();
    
    // data.steps = array of narration steps
    // Each step has: title, description, category, highlights
    
    return data;
}
*/
