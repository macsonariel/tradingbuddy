# Chart Narrator - Testing Guide (Swing-Only Mode)

The Chart Narrator now focuses exclusively on **swing structure analysis** (BOS and CHoCH) and only narrates what's **visible in the current viewport**.

## What Was Changed

### Backend
- ✅ Added `generate_swing_narration()` - simplified function for swing-only analysis
- ✅ Added viewport filtering via `visible_start_index` and `visible_end_index` parameters
- ✅ Updated API to default to `swing_only=true`
- ✅ API now accepts `visible_start` and `visible_end` query parameters

### Frontend
- ✅ Added `getVisibleRange()` - automatically detects visible chart indices
- ✅ Updated `loadAnalysis()` to pass visible range to API
- ✅ Defaults to swing-only mode (`swingOnly: true`)

## Quick Test

### 1. Start Backend
```powershell
py backend/main.py
```

### 2. Test API Directly
Open browser and visit:
```
http://localhost:8000/api/narrator/analysis?symbol=BTCUSDT&timeframe=1h&swing_only=true&max_steps=10
```

You should see JSON response like:
```json
{
  "symbol": "BTCUSDT",
  "timeframe": "1h",
  "total_steps": 5,
  "swing_only": true,
  "steps": [
    {
      "id": 1,
      "title": "Market Overview",
      "description": "The market is currently in a BULLISH structure...",
      "category": "overview",
      "importance": "high"
    },
    ...
  ]
}
```

### 3. Open Demo Page
```
file:///c:/Users/moeme/repos/tradingbuddy/narrator-demo.html
```

Click "Test API" button to verify connection.

## Integration with Your Chart

### Step 1: Include CSS
In your HTML:
```html
<link rel="stylesheet" href="/css/dashboard/chart-narrator.css">
```

### Step 2: Initialize After Chart is Ready
```javascript
import { createChartNarrator } from './backend/chart/renders/core/narrator-integration.js';

// After your chart setup
const narrator = createChartNarrator(chart, {
    apiBaseUrl: 'http://localhost:8000',
    showToggleButton: true,
    initiallyVisible: false
});

await narrator.init(overlay, xScale, yScale, chartData);
```

### Step 3: Load Analysis
```javascript
// Load swing analysis for visible viewport
await narrator.loadAnalysis('BTCUSDT', '1h', {
    swingOnly: true,    // Only BOS/CHoCH (default)
    maxSteps: 10        // Maximum steps to show
});

// The narrator will automatically:
// 1. Detect visible range from xScale.domain()
// 2. Send visible_start and visible_end to API
// 3. Show only swings in viewport
```

### Step 4: Handle Zoom/Pan
```javascript
// Update narrator when user zooms or pans
document.addEventListener('chartZoomed', async () => {
    narrator.updateScales(xScale, yScale);
    await narrator.refresh();  // Re-analyze new visible range
});
```

## Expected Behavior

### What You'll See

1. **💡 Toggle Button** appears on chart (bottom-right)
2. Click to show **popup card** at bottom-center
3. Card shows steps like:

```
Step 1 of 5 | 📊 Structure

Market Overview

The market is currently in a BULLISH structure, making Higher Highs 
and Higher Lows. This indicates sustained buying pressure with demand 
outpacing supply.

[← Prev]  [▶ Play]  [Next →]
```

4. **Chart highlights** appear:
   - Circles around swing points
   - Lines connecting BOS/CHoCH breaks
   - Pulsing glow animation

### Navigation
- **← →** keys: Navigate steps
- **Space**: Toggle autoplay
- **Escape**: Hide narrator
- **Mouse**: Click prev/next buttons

### Visible Range Example
If chart shows bars 50-100:
- Narrator only analyzes swings within indices 50-100
- Steps outside this range are excluded
- When you zoom/pan, narrator updates automatically

## What It Narrates

### 1. Market Overview
> "The market is currently in a BULLISH structure, making Higher Highs and Higher Lows..."

### 2. BOS (Break of Structure) - Continuation
> "Continuation Signal: Price broke above the previous swing high at 42,500.00, 
> creating a new Higher High at 43,200.00. This confirms the uptrend is intact..."

### 3. CHoCH (Change of Character) - Reversal
> "🔄 Potential Trend Reversal: After a series of Higher Highs and Higher Lows, 
> price has now broken below the previous Higher Low at 41,800.00, creating a 
> Lower Low at 41,200.00..."

## Troubleshooting

### No Steps Shown
- Check if there are BOS/CHoCH in the visible range
- Try zooming out to see more swings
- Check console for errors

### API Errors
```powershell
# Verify backend is running
curl http://localhost:8000/api/health

# Test narrator endpoint
curl "http://localhost:8000/api/narrator/analysis?symbol=BTCUSDT&timeframe=1h&swing_only=true"
```

### Highlights Not Showing
- Verify `overlay` is a D3 SVG selection
- Verify `xScale` and `yScale` are D3 scales
- Check that swing indices match chart data indices

### Wrong Visible Range
- Verify `xScale.domain()` returns [timestamp_start, timestamp_end]
- Verify `chartData.x` contains timestamps matching scale domain
- Call `narrator.updateScales(xScale, yScale)` after zoom/pan

## API Reference

### GET /api/narrator/analysis

**Query Parameters:**
- `symbol` (string): Trading symbol (e.g., "BTCUSDT")
- `timeframe` (string): Chart timeframe (e.g., "1h", "4h", "1d")
- `swing_only` (bool): **Default: true** - Only swing analysis
- `max_steps` (int): Maximum narration steps (default: 10)
- `visible_start` (int): Optional - start index of visible range
- `visible_end` (int): Optional - end index of visible range

**Example:**
```
GET /api/narrator/analysis?symbol=BTCUSDT&timeframe=1h&swing_only=true&visible_start=50&visible_end=100
```

**Response:**
```json
{
  "symbol": "BTCUSDT",
  "timeframe": "1h",
  "swing_only": true,
  "total_steps": 5,
  "visible_range": {
    "start": 50,
    "end": 100
  },
  "steps": [...]
}
```

## Files Created/Modified

### New Files
- `backend/chart/narrator/chart_narrator.py` - Narrator logic
- `backend/api/narrator_api.py` - API endpoints
- `backend/chart/renders/narrator-render.js` - UI renderer
- `backend/chart/renders/core/narrator-integration.js` - Integration helper
- `css/dashboard/chart-narrator.css` - Styling
- `chart-narrator-demo.js` - Usage example
- `narrator-demo.html` - Test page

### Modified Files
- `backend/main.py` - Added narrator router
- `backend/chart/renders/init-renders.js` - Added narrator exports

## Next Steps

1. **Test API**: Verify backend is working
2. **Test with real chart**: Integrate with your TradingView chart
3. **Add zoom handler**: Update narrator on viewport changes
4. **Customize styling**: Adjust CSS variables for your theme
5. **Enable other analyses**: Set `swingOnly: false` to include volume/momentum (when ready)

## Performance Notes

- Swing-only mode is very fast (no extra scanners)
- Viewport filtering reduces API payload size
- Highlights use CSS animations (GPU accelerated)
- Only visible elements are animated
