# Chart Narrator - Step-by-Step Analysis Assistant

The Chart Narrator provides intelligent, step-by-step explanations of chart patterns, highlighting important elements like BOS (Break of Structure), CHoCH (Change of Character), momentum shifts, volume patterns, and consolidation zones.

## Features

- 📊 **Market Structure Analysis**: Explains BOS and CHoCH events with detailed context
- 📈 **Momentum Insights**: Describes momentum shifts and their significance
- 📦 **Range Detection**: Highlights consolidation zones and breakouts
- 🔊 **Volume Analysis**: Points out significant volume spikes and their implications
- 🔄 **Phase Transitions**: Explains market phase changes (uptrend, downtrend, range)
- 🎯 **Step-by-Step Navigation**: Navigate through insights at your own pace
- ⏯️ **Autoplay Mode**: Automatically cycle through steps
- ⌨️ **Keyboard Controls**: Arrow keys, Space, Escape for navigation

## Quick Start

### 1. Include the CSS

Add the narrator stylesheet to your HTML:

```html
<link rel="stylesheet" href="/css/dashboard/chart-narrator.css">
```

### 2. Include the HTML Fragment (Optional)

```html
<!-- Include the narrator fragment -->
<div id="chart-narrator-mount"></div>
<script>
    fetch('/html/fragments/chart-narrator.html')
        .then(r => r.text())
        .then(html => {
            document.getElementById('chart-narrator-mount').innerHTML = html;
        });
</script>
```

### 3. Initialize with Your Chart

```javascript
import { createChartNarrator } from '/backend/chart/renders/core/narrator-integration.js';

// After your chart is ready
const narrator = createChartNarrator(chart, {
    apiBaseUrl: 'http://localhost:8000',
    showToggleButton: true,
    initiallyVisible: false
});

await narrator.init(overlay, xScale, yScale, chartData);

// Load analysis for current symbol/timeframe
await narrator.loadAnalysis('BTCUSDT', '1h');
```

## API Endpoints

### GET /api/narrator/analysis

Fetches step-by-step narrative analysis for a symbol.

**Parameters:**
- `symbol` (string): Trading symbol (default: "BTCUSDT")
- `timeframe` (string): Chart timeframe (default: "1h")
- `periods` (int): Number of candles to analyze (default: 200)
- `max_steps` (int): Maximum narration steps (default: 15)
- `include_momentum` (bool): Include momentum analysis (default: true)
- `include_volume` (bool): Include volume analysis (default: true)
- `include_range` (bool): Include range analysis (default: true)
- `include_phases` (bool): Include phase analysis (default: true)

**Example:**
```bash
curl "http://localhost:8000/api/narrator/analysis?symbol=BTCUSDT&timeframe=1h"
```

**Response:**
```json
{
  "symbol": "BTCUSDT",
  "timeframe": "1h",
  "total_steps": 8,
  "steps": [
    {
      "id": 1,
      "title": "Market Overview",
      "description": "The market is currently in a **BULLISH** structure...",
      "category": "overview",
      "importance": "high",
      "highlights": [...],
      "index_start": 0,
      "index_end": 199
    },
    ...
  ],
  "categories": ["overview", "structure", "momentum"]
}
```

### POST /api/narrator/analyze-chart

Analyze provided chart data directly.

**Body:**
```json
{
  "x": [1703030400, 1703034000, ...],
  "open": [42000, 42100, ...],
  "high": [42200, 42300, ...],
  "low": [41900, 42000, ...],
  "close": [42100, 42200, ...],
  "volume": [1000, 1200, ...],
  "timeframe": "1h",
  "max_steps": 15
}
```

## Narration Categories

| Category | Icon | Description |
|----------|------|-------------|
| `overview` | 🌐 | General market condition summary |
| `structure` | 📊 | BOS, CHoCH, swing structure |
| `momentum` | 📈 | Momentum shifts and strength |
| `volume` | 📊 | Volume spikes and patterns |
| `range` | 📦 | Consolidation zones, breakouts |
| `phase` | 🔄 | Market phase transitions |

## Step Importance Levels

- **Critical** (🔴): Major events like CHoCH (trend reversals)
- **High** (🟡): Important events like BOS (trend continuation)
- **Normal** (⚪): Standard observations
- **Low** (⚫): Minor notes

## Keyboard Shortcuts

| Key | Action |
|-----|--------|
| `←` | Previous step |
| `→` | Next step |
| `Space` | Toggle autoplay |
| `Escape` | Hide narrator |

## Highlight Types

The narrator can highlight various chart elements:

- **swing_high / swing_low**: Circle around swing points
- **bos_line / choch_line**: Line connecting broken structure
- **range_zone**: Rectangle showing consolidation area
- **volume_bar**: Vertical band at volume spike
- **momentum_zone**: Highlighted momentum area
- **price_range**: Horizontal price zone

## Configuration Options

```javascript
const narrator = createChartNarrator(chart, {
    apiBaseUrl: 'http://localhost:8000',  // API server URL
    showToggleButton: true,               // Show 💡 toggle button
    initiallyVisible: false,              // Start hidden
    autoplay: false,                      // Start in autoplay
    autoplayInterval: 5000                // Time between steps (ms)
});
```

## Customization

### CSS Variables

Override these CSS variables to customize appearance:

```css
:root {
    --narrator-bg: rgba(17, 24, 39, 0.95);
    --narrator-border: rgba(255, 255, 255, 0.1);
    --narrator-accent: #8b5cf6;
    --narrator-text: #f9fafb;
    --narrator-text-muted: rgba(255, 255, 255, 0.75);
}
```

### Category Colors

Each category has a distinct color:
- Structure: `#a78bfa` (purple)
- Momentum: `#60a5fa` (blue)
- Volume: `#34d399` (green)
- Range: `#fbbf24` (yellow)
- Phase: `#f472b6` (pink)
- Overview: `#94a3b8` (gray)

## File Structure

```
backend/
├── api/
│   └── narrator_api.py          # API endpoints
├── chart/
│   ├── narrator/
│   │   ├── __init__.py
│   │   └── chart_narrator.py    # Narration generator
│   └── renders/
│       ├── narrator-render.js   # UI renderer
│       ├── core/
│       │   └── narrator-integration.js  # Chart integration
│       └── init-renders.js      # Updated with narrator exports

css/
└── dashboard/
    └── chart-narrator.css       # Popup card styles

html/
└── fragments/
    └── chart-narrator.html      # Include fragment
```

## Example Output

Here's an example of what the narrator produces:

**Step 1: Market Overview**
> The market is currently in a **BULLISH** structure, making Higher Highs and Higher Lows. Over the visible range, we see 4 swing highs and 3 swing lows. This indicates sustained buying pressure with demand outpacing supply.

**Step 2: Bullish Break of Structure (BOS)**
> **Continuation Signal**: Price broke above the previous swing high at **42,500.00**, creating a new Higher High at **43,200.00**. This confirms the uptrend is intact as buyers pushed price to new highs. The broken level now acts as support.

**Step 3: 🔄 Bearish Change of Character (CHoCH)**
> **Potential Trend Reversal**: After a series of Higher Highs and Higher Lows, price has now broken below the previous Higher Low at **41,800.00**, creating a Lower Low at **41,200.00**. This is a significant shift indicating the uptrend may be ending. Watch for follow-through with a Lower High to confirm the new downtrend.
