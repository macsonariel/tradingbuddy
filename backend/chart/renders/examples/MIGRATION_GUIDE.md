# Migration Guide: Moving to New Render Architecture

This guide helps you migrate from the legacy render files to the new architecture.

## 📋 Overview

**Before (Legacy):**
- Single render file: `macro-swing-render.js`
- Same code used for both admin and user
- Hard to customize per side
- Difficult to add animations

**After (New Architecture):**
- Core logic: `core/macro-swing-render-core.js`
- Admin version: `admin/macro-swing-render.js`
- User version: `user/macro-swing-render.js`
- Orchestrator for controlling multiple renders

## 🔄 Step-by-Step Migration

### Step 1: Keep Legacy File (Temporarily)

First, **don't delete** your existing `macro-swing-render.js`. Move it to a backup:

```bash
# Backup existing file
mv backend/chart/renders/macro-swing-render.js backend/chart/renders/macro-swing-render.js.backup
```

### Step 2: Extract Core Logic

The core logic has already been extracted to `core/macro-swing-render-core.js`. This includes:
- Break line drawing
- Swing line drawing
- Label drawing
- Coordinate calculations

### Step 3: Update Admin Code

**Old Admin Code:**
```javascript
// Old approach
import { renderSwingsD3Enhanced } from '../renders/macro-swing-render.js';

// In your chart code
renderSwingsD3Enhanced(swings, chartData, overlay, xScale, yScale, {
    showLabels: true,
    showBOS: true,
    showCHOCH: true
});
```

**New Admin Code:**
```javascript
// New approach
import { AdminMacroSwingRender } from '../renders/admin/macro-swing-render.js';

// Create renderer once (can reuse)
const renderer = new AdminMacroSwingRender(chart, {
    showLabels: true,
    showBOS: true,
    showCHOCH: true
});

// Render
renderer.render(swings, chartData, overlay, xScale, yScale);
```

**Or use orchestrator (recommended):**
```javascript
import { AdminMacroSwingRender } from '../renders/admin/macro-swing-render.js';
import { AdminRenderOrchestrator } from '../renders/admin/render-orchestrator.js';

// Create orchestrator
const orchestrator = new AdminRenderOrchestrator(chart);

// Register renderer
const macroRenderer = new AdminMacroSwingRender(chart);
orchestrator.register('macro-swings', macroRenderer);

// Render
orchestrator.renderAll({
    'macro-swings': swings
}, {
    overlay,
    xScale,
    yScale,
    chartData
});
```

### Step 4: Create User Code

For the user side, create new code with animations:

```javascript
import { UserMacroSwingRender } from '../renders/user/macro-swing-render.js';
import { UserRenderOrchestrator } from '../renders/user/render-orchestrator.js';

// Create orchestrator with animations
const orchestrator = new UserRenderOrchestrator(chart, {
    enableAnimations: true,
    globalAnimationDelay: 200
});

// Register macro swings
const macroRenderer = new UserMacroSwingRender(chart, {
    animationDuration: 800,
    enableAnimations: true
});

orchestrator.register('macro-swings', macroRenderer, {
    priority: 10,
    delay: 0
});

// Register micro swings (when ready)
const microRenderer = new UserMicroSwingRender(chart, {
    animationDuration: 600,
    enableAnimations: true
});

orchestrator.register('micro-swings', microRenderer, {
    priority: 5,
    delay: 400  // Starts 400ms after macro
});

// Render with beautiful animations
await orchestrator.renderAll({
    'macro-swings': macroSwingsData,
    'micro-swings': microSwingsData
}, {
    overlay,
    xScale,
    yScale,
    chartData
});
```

### Step 5: Handle Micro Swings

When you're ready to migrate micro swings:

1. Create `core/micro-swing-render-core.js` (similar to macro)
2. Create `admin/micro-swing-render.js`
3. Create `user/micro-swing-render.js`
4. Register both in orchestrator

## 🎨 Customizing Styles

### Admin Customization

If you want custom admin colors:

```javascript
// admin/macro-swing-render.js
export class AdminMacroSwingRender extends MacroSwingRenderCore {
    getBreakLineStyling(isCHOCH, isBOS, swingType) {
        // Your custom admin colors
        if (isCHOCH) {
            return {
                color: '#YOUR_CHOCH_COLOR',
                strokeWidth: 2,
                dashArray: '5,3',
                opacity: 0.9
            };
        }
        // ... more customization
    }
}
```

### User Customization

For custom user animations:

```javascript
// user/macro-swing-render.js
export class UserMacroSwingRender extends MacroSwingRenderCore {
    async drawBreakLinesAnimated(swings, chartData, swingsGroup, xScale, yScale) {
        // Your custom animation logic
        const duration = this.config.animationDuration;

        // Example: Different animation style
        swings.forEach((swing, i) => {
            // Custom animation here
            setTimeout(() => {
                // Draw swing with your custom animation
            }, i * 100); // Stagger by 100ms
        });
    }
}
```

## 🔧 Backwards Compatibility

The new architecture includes **legacy function wrappers** for backward compatibility:

```javascript
// This still works!
import { renderSwingsD3Enhanced } from '../renders/admin/macro-swing-render.js';

renderSwingsD3Enhanced(swings, chartData, overlay, xScale, yScale, options);
```

Under the hood, it creates a renderer instance and calls `render()`.

## 📝 File Mapping

Here's how the old files map to the new structure:

| Old File | New Files |
|----------|-----------|
| `macro-swing-render.js` | `core/macro-swing-render-core.js`<br>`admin/macro-swing-render.js`<br>`user/macro-swing-render.js` |
| `micro-swing-render.js` | `core/micro-swing-render-core.js`<br>`admin/micro-swing-render.js`<br>`user/micro-swing-render.js` |
| _(none)_ | `core/base-render.js` (new utilities) |
| _(none)_ | `admin/render-orchestrator.js` (new) |
| _(none)_ | `user/render-orchestrator.js` (new) |

## ⚠️ Breaking Changes

### 1. Async Rendering

User-side rendering is now **async** due to animations:

```javascript
// OLD (sync)
renderSwingsD3Enhanced(swings, ...);

// NEW (async)
await renderer.render(swings, ...);
await orchestrator.renderAll(...);
```

### 2. Different Imports

```javascript
// OLD
import { renderSwingsD3Enhanced } from '../renders/macro-swing-render.js';

// NEW - Admin
import { AdminMacroSwingRender } from '../renders/admin/macro-swing-render.js';

// NEW - User
import { UserMacroSwingRender } from '../renders/user/macro-swing-render.js';
```

### 3. Configuration Format

```javascript
// OLD
renderSwingsD3Enhanced(swings, chartData, overlay, xScale, yScale, {
    showLabels: true,
    showBOS: true
});

// NEW
const renderer = new UserMacroSwingRender(chart, {
    showLabels: true,
    showBOS: true,
    animationDuration: 800  // New option!
});

await renderer.render(swings, chartData, overlay, xScale, yScale);
```

## ✅ Checklist

- [ ] Backup existing render files
- [ ] Update admin imports
- [ ] Test admin rendering (should work without changes)
- [ ] Create user rendering code
- [ ] Test user animations
- [ ] Register all renderers in orchestrator
- [ ] Test render priority and timing
- [ ] Update any direct function calls to use classes
- [ ] Remove backups once migration is complete

## 🆘 Troubleshooting

### Issue: "Module not found"

**Solution:** Check your import paths. Paths are relative to your current file:

```javascript
// If you're in: backend/chart/components/chart.js
import { AdminMacroSwingRender } from '../renders/admin/macro-swing-render.js';

// If you're in: script/dashboard/market-chart.js
import { UserMacroSwingRender } from '../../backend/chart/renders/user/macro-swing-render.js';
```

### Issue: Animations not working

**Solution:** Ensure D3 is loaded and check:

```javascript
// 1. Animations enabled in config
const renderer = new UserMacroSwingRender(chart, {
    enableAnimations: true  // ← Must be true
});

// 2. Using await
await renderer.render(...);  // ← Don't forget await

// 3. D3 transitions work
d3.select('#test').transition().duration(1000).style('opacity', 1);
```

### Issue: Renders appear in wrong order

**Solution:** Set priorities in orchestrator:

```javascript
orchestrator.register('macro-swings', macroRenderer, {
    priority: 10  // ← Higher number = renders first
});

orchestrator.register('micro-swings', microRenderer, {
    priority: 5   // ← Lower number = renders after
});
```

## 🎯 Best Practices

1. **Use Orchestrator**: Always prefer orchestrator for multiple renders
2. **Separate Concerns**: Keep admin and user code completely separate
3. **Override Minimally**: Only override styling methods, not core logic
4. **Test Both Sides**: Changes to core affect both admin and user
5. **Document Customizations**: Add comments explaining custom animations

## 📞 Need Help?

If you encounter issues during migration:

1. Check the [README.md](README.md) for detailed documentation
2. Look at [examples/user-example.html](examples/user-example.html) for working code
3. Compare with your backup files to see what changed
4. Test in isolation (one renderer at a time)

---

**Remember:** You can migrate gradually. Use backward-compatible wrappers while transitioning!
