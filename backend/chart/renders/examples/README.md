# Chart Renders Architecture

This directory contains a flexible, extensible rendering system for chart visualizations that supports both **admin** and **user** interfaces with shared core logic.

## 📁 Directory Structure

```
backend/chart/renders/
├── core/                          # Shared core rendering logic
│   ├── base-render.js            # Base class for all renders
│   ├── macro-swing-render-core.js # Core macro swing logic
│   └── micro-swing-render-core.js # Core micro swing logic (TODO)
│
├── admin/                         # Admin-specific renders
│   ├── macro-swing-render.js     # Admin macro swings (clean, technical)
│   ├── micro-swing-render.js     # Admin micro swings (TODO)
│   └── render-orchestrator.js    # Admin orchestrator (immediate rendering)
│
└── user/                          # User-specific renders
    ├── macro-swing-render.js     # User macro swings (animated, appealing)
    ├── micro-swing-render.js     # User micro swings (TODO)
    └── render-orchestrator.js    # User orchestrator (animated, timed)
```

## 🏗️ Architecture

### Three-Layer Design

1. **Core Layer** (`core/`)
   - Contains shared rendering logic
   - Abstract base classes and utilities
   - No styling or animations
   - Pure drawing algorithms

2. **Admin Layer** (`admin/`)
   - Extends core with admin-specific styling
   - Clean, technical appearance
   - All information visible
   - No animations (immediate rendering)
   - Focus: Accuracy and completeness

3. **User Layer** (`user/`)
   - Extends core with user-specific styling
   - Animated, appealing appearance
   - Softer colors and smoother transitions
   - Controlled timing and sequencing
   - Focus: User experience and aesthetics

### Class Hierarchy

```
BaseRender (core/base-render.js)
    │
    ├── MacroSwingRenderCore (core/macro-swing-render-core.js)
    │   │
    │   ├── AdminMacroSwingRender (admin/macro-swing-render.js)
    │   └── UserMacroSwingRender (user/macro-swing-render.js)
    │
    └── MicroSwingRenderCore (core/micro-swing-render-core.js)
        │
        ├── AdminMicroSwingRender (admin/micro-swing-render.js)
        └── UserMicroSwingRender (user/micro-swing-render.js)
```

## 🎯 Key Benefits

1. **DRY Principle**: Core logic written once, used everywhere
2. **Easy Customization**: Override styling methods in subclasses
3. **Independent Evolution**: Admin and user sides can evolve separately
4. **Maintainability**: Bug fixes in core benefit both sides
5. **Flexibility**: Easy to add new render types

## 📖 Usage Examples

### Admin Side (Simple, Immediate)

```javascript
import { AdminMacroSwingRender } from './admin/macro-swing-render.js';
import { AdminRenderOrchestrator } from './admin/render-orchestrator.js';

// Create orchestrator
const orchestrator = new AdminRenderOrchestrator(chart);

// Register renderers
const macroSwingRenderer = new AdminMacroSwingRender(chart);
orchestrator.register('macro-swings', macroSwingRenderer, {
    priority: 10,
    enabled: true
});

// Render immediately (no animations)
orchestrator.renderAll({
    'macro-swings': macroSwingsData
}, {
    overlay: d3Overlay,
    xScale: xScale,
    yScale: yScale,
    chartData: ohlcvData
});
```

### User Side (Animated, Orchestrated)

```javascript
import { UserMacroSwingRender } from './user/macro-swing-render.js';
import { UserMicroSwingRender } from './user/micro-swing-render.js';
import { UserRenderOrchestrator } from './user/render-orchestrator.js';

// Create orchestrator with global settings
const orchestrator = new UserRenderOrchestrator(chart, {
    enableAnimations: true,
    globalAnimationDelay: 200  // Wait 200ms before starting
});

// Register macro swings (renders first)
const macroSwingRenderer = new UserMacroSwingRender(chart, {
    animationDuration: 800,
    enableAnimations: true
});
orchestrator.register('macro-swings', macroSwingRenderer, {
    priority: 10,      // Higher priority = renders first
    delay: 0,          // No additional delay
    zIndex: 1
});

// Register micro swings (renders after macro)
const microSwingRenderer = new UserMicroSwingRender(chart, {
    animationDuration: 600,
    enableAnimations: true
});
orchestrator.register('micro-swings', microSwingRenderer, {
    priority: 5,       // Lower priority = renders after
    delay: 400,        // Wait 400ms after macro starts
    zIndex: 2
});

// Render all with beautiful animations
await orchestrator.renderAll({
    'macro-swings': macroSwingsData,
    'micro-swings': microSwingsData
}, {
    overlay: d3Overlay,
    xScale: xScale,
    yScale: yScale,
    chartData: ohlcvData
});
```

### Direct Usage (Without Orchestrator)

```javascript
import { UserMacroSwingRender } from './user/macro-swing-render.js';

// Create renderer
const renderer = new UserMacroSwingRender(chart, {
    showLabels: true,
    showBOS: true,
    showCHOCH: true,
    animationDuration: 1000,
    enableAnimations: true
});

// Render directly
await renderer.render(
    macroSwingsData,
    chartData,
    overlay,
    xScale,
    yScale
);
```

## 🎨 Customizing Renders

### Creating a Custom Render

To create a new custom render, extend the appropriate core class:

```javascript
import { MacroSwingRenderCore } from '../core/macro-swing-render-core.js';

export class CustomMacroSwingRender extends MacroSwingRenderCore {
    constructor(chart, config = {}) {
        super(chart, {
            // Your custom defaults
            customOption: true,
            ...config
        });
    }

    // Override styling methods
    getBreakLineStyling(isCHOCH, isBOS, swingType) {
        // Your custom colors and styles
        return {
            color: isCHOCH ? '#custom-color' : '#another-color',
            strokeWidth: 3,
            dashArray: '8,4',
            opacity: 0.9
        };
    }

    getSwingLineStyling(swing) {
        // Custom swing line styling
        return {
            color: '#my-custom-color',
            strokeWidth: 2,
            opacity: 0.8
        };
    }

    // Add custom functionality
    async render(swings, chartData, overlay, xScale, yScale) {
        // Pre-processing
        console.log('Custom pre-processing');

        // Call parent render
        const result = await super.render(swings, chartData, overlay, xScale, yScale);

        // Post-processing
        console.log('Custom post-processing');

        return result;
    }
}
```

## 🔧 Orchestrator API

### Registration

```javascript
orchestrator.register(id, renderer, options);
```

**Options:**
- `enabled` (boolean): Whether renderer is active
- `priority` (number): Render order (higher = first)
- `delay` (number): Delay in ms before rendering
- `zIndex` (number): Layering order
- `animationDuration` (number): Animation duration in ms

### Rendering

```javascript
// Render all registered renderers
await orchestrator.renderAll(dataByRenderer, sharedContext);

// Render specific renderers
await orchestrator.renderSpecific(['macro-swings'], dataByRenderer, sharedContext);
```

### Control

```javascript
// Enable/disable specific renderer
orchestrator.setRendererEnabled('macro-swings', false);

// Update renderer options
orchestrator.updateRendererOptions('macro-swings', {
    delay: 600,
    priority: 5
});

// Clear all
orchestrator.clearAll();

// Clear specific
orchestrator.clearSpecific(['macro-swings']);

// Get status
const status = orchestrator.getStatus();
```

## 🎬 Animation System (User Side)

The user-side renders include a powerful animation system:

### Animation Types

1. **Fade-in**: Elements appear gradually
2. **Draw**: Lines grow from point to point
3. **Pop-in**: Labels scale up with bounce effect
4. **Stagger**: Sequential animation with delays

### Timing Control

```javascript
const renderer = new UserMacroSwingRender(chart, {
    enableAnimations: true,
    animationDuration: 800,    // Total animation time
    animationDelay: 200        // Delay before starting
});
```

### Easing Functions

Available in `core/base-render.js`:
- `Easing.linear`
- `Easing.easeInQuad`
- `Easing.easeOutQuad`
- `Easing.easeInOutQuad`
- `Easing.easeInCubic`
- `Easing.easeOutCubic`
- `Easing.easeInOutCubic`

## 📝 Migration Guide

### From Legacy Code

**Old approach:**
```javascript
// Direct function call
renderSwingsD3Enhanced(swings, chartData, overlay, xScale, yScale, options);
```

**New approach:**
```javascript
// Use class-based renderer
import { AdminMacroSwingRender } from './admin/macro-swing-render.js';

const renderer = new AdminMacroSwingRender(chart, options);
await renderer.render(swings, chartData, overlay, xScale, yScale);
```

**Note**: Legacy function wrappers are still available for backward compatibility.

## 🚀 Best Practices

1. **Use Orchestrator**: For multiple renders, always use the orchestrator
2. **Set Priorities**: Higher priority for foundation elements (macro swings before micro)
3. **Delay Strategically**: Stagger animations for visual flow
4. **Override Sparingly**: Only override methods you need to customize
5. **Test Both Sides**: Ensure changes work for admin and user

## 🔮 Future Extensions

Planned additions:
- [ ] Micro swing renders
- [ ] Phase renders
- [ ] Volume renders
- [ ] Indicator renders
- [ ] Custom annotation renders
- [ ] Interactive hover effects
- [ ] Real-time update support

## 📚 Additional Resources

- **Base Render**: [core/base-render.js](core/base-render.js) - Utilities and base class
- **Core Renders**: [core/](core/) - Shared drawing logic
- **Admin Renders**: [admin/](admin/) - Clean, technical rendering
- **User Renders**: [user/](user/) - Animated, appealing rendering

---

**Version**: 1.0.0
**Last Updated**: 2025-12-19
**Maintainer**: Trading Buddy Team
