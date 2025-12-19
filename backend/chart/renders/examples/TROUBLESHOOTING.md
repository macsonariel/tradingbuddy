# Troubleshooting Guide

## Module Import Errors

### Error: "Unexpected token 'export'"

**Cause**: Browser trying to load ES6 module as a regular script

**Fix**: Ensure the file is only loaded via `import` statements, not via `<script>` tags without `type="module"`

**Correct HTML**:
```html
<!-- ✅ CORRECT: Only load the main module -->
<script type="module" src="../../script/fragments/market-chart.js"></script>

<!-- ❌ WRONG: Don't load render modules directly -->
<script type="module" src="../../backend/chart/renders/admin/macro-swing-render.js"></script>
```

### Error: "Cannot use import statement outside a module"

**Cause**: The file with `import` statements doesn't have `type="module"` in its script tag

**Fix**: Add `type="module"` to the script tag:
```html
<script type="module" src="../../script/fragments/market-chart.js"></script>
```

### Error: Module not found or failed to resolve

**Cause**: Incorrect relative path in import statement

**Fix**: Check the relative path from the importing file:
```javascript
// In: script/fragments/market-chart.js
// To:  backend/chart/renders/init-renders.js
// Path: ../../backend/chart/renders/init-renders.js ✅
```

## Runtime Errors

### Error: "initializeRenderSystem is not a function"

**Cause**: Module didn't load or export wasn't found

**Check**:
1. Browser console for module loading errors
2. Network tab to see if file loaded (200 status)
3. Export statement exists in `init-renders.js`

### Error: "AdminMacroSwingRender is not a constructor"

**Cause**: Class wasn't properly exported or imported

**Fix**: Verify export in the file:
```javascript
// ✅ CORRECT
export class AdminMacroSwingRender extends MacroSwingRenderCore { }

// ❌ WRONG
class AdminMacroSwingRender extends MacroSwingRenderCore { }
export AdminMacroSwingRender;
```

### Error: "MacroSwingRenderCore is not defined"

**Cause**: Missing import in child class

**Fix**: Add import at top of file:
```javascript
import { MacroSwingRenderCore } from '../core/macro-swing-render-core.js';
```

## D3.js Related Errors

### Error: "d3 is not defined"

**Cause**: D3.js not loaded before module execution

**Fix**: Ensure D3 script loads before market-chart.js:
```html
<!-- Load D3 first -->
<script src="https://d3js.org/d3.v7.min.js"></script>

<!-- Then load your module -->
<script type="module" src="../../script/fragments/market-chart.js"></script>
```

### Error: "Cannot read property 'transition' of undefined"

**Cause**: D3 selection is undefined or element doesn't exist

**Fix**: Check that:
1. Element exists in DOM
2. Overlay group was created
3. XScale and YScale are defined

## Animation Issues

### Animations not playing

**Checklist**:
- [ ] User render mode is enabled (checkbox checked)
- [ ] `userOrchestrator` is initialized
- [ ] `enableAnimations: true` in config
- [ ] Using `await` when calling `orchestrator.renderAll()`
- [ ] D3.js v7 is loaded

**Debug**:
```javascript
console.log('User mode:', isUserRenderMode);
console.log('Orchestrator:', userOrchestrator);
console.log('Render mode:', isUserRenderMode ? 'User' : 'Admin');
```

### Animations too fast/slow

**Fix**: Adjust animation duration:
```javascript
// In init-renders.js
const userMacroRenderer = new UserMacroSwingRender(null, {
    animationDuration: 1200,  // Slower (was 800)
    enableAnimations: true
});
```

## Toggle Not Working

### Toggle doesn't appear

**Check**:
1. HTML element exists: `<input type="checkbox" id="userRenderMode">`
2. CSS file is loaded
3. Element is not hidden by CSS

### Toggle doesn't switch modes

**Debug**:
```javascript
// Add to console
document.getElementById('userRenderMode').addEventListener('change', (e) => {
    console.log('Toggle changed:', e.target.checked);
});
```

**Check**:
1. Event listener is attached (check console for "✅ Render mode toggle initialized")
2. `isUserRenderMode` variable updates
3. `renderAlgorithms()` is called after toggle

## Browser Compatibility

### Works in Chrome but not Firefox/Safari

**Cause**: Different ES6 module support

**Fix**: Ensure using modern browser versions:
- Chrome 61+
- Firefox 60+
- Safari 11+
- Edge 16+

### CORS errors in browser

**Cause**: Loading files via `file://` protocol

**Fix**: Use a local server:
```bash
# Python 3
python -m http.server 8000

# Node.js
npx http-server

# Then open: http://localhost:8000/html/fragments/market-chart.html
```

## Performance Issues

### Page loads slowly

**Cause**: Too many modules or large files

**Solution**:
1. Use browser DevTools Network tab to identify slow files
2. Consider bundling modules for production
3. Lazy load non-critical modules

### Animations are janky

**Cause**: Too many elements animating or low-end device

**Solution**:
1. Reduce animation duration
2. Use admin mode on low-end devices
3. Simplify animations (fewer transitions)

## Quick Fixes

### Hard Refresh
Sometimes the browser caches old modules. Try:
- **Windows/Linux**: Ctrl + Shift + R
- **Mac**: Cmd + Shift + R

### Clear Browser Cache
If hard refresh doesn't work:
1. Open DevTools (F12)
2. Right-click refresh button
3. Select "Empty Cache and Hard Reload"

### Check Console
Always check browser console (F12) for errors:
- Red errors = something broke
- Yellow warnings = something might be wrong
- Blue info = helpful information

## Still Having Issues?

1. **Check file paths**: Ensure all imports use correct relative paths
2. **Verify exports**: Each file exports what it should
3. **Test in isolation**: Try loading just one module at a time
4. **Use legacy renderer**: Temporarily switch to old `macro-swing-render.js` to isolate issue
5. **Check examples**: Load `examples/user-example.html` to see if it works

## Debug Checklist

Run this in browser console to diagnose:

```javascript
// Check if modules loaded
console.log('Admin Orchestrator:', typeof adminOrchestrator);
console.log('User Orchestrator:', typeof userOrchestrator);
console.log('Render Mode:', isUserRenderMode ? 'User' : 'Admin');

// Check D3
console.log('D3 loaded:', typeof d3 !== 'undefined');

// Check toggle
console.log('Toggle element:', document.getElementById('userRenderMode'));

// Test rendering
if (adminOrchestrator) {
    console.log('Admin status:', adminOrchestrator.getStatus());
}
if (userOrchestrator) {
    console.log('User status:', userOrchestrator.getStatus());
}
```

Expected output:
```
Admin Orchestrator: object
User Orchestrator: object
Render Mode: User
D3 loaded: true
Toggle element: <input type="checkbox" id="userRenderMode" checked>
Admin status: { isRendering: false, totalRenderers: 1, enabledRenderers: ['macro-swings'], ... }
User status: { isRendering: false, totalRenderers: 1, enabledRenderers: ['macro-swings'], ... }
```

---

**Last Updated**: 2025-12-19
**Version**: 1.0.0
