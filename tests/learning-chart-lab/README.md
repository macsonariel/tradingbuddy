# Interactive Learning Chart Lab

A hybrid system for creating dynamic, interactive charts for the TradingBuddy Learning Hub.

## Purpose

This lab provides tools to create educational chart content that can:
- Display swing points, FVGs, key levels, and other trading concepts
- Toggle layers on/off for progressive learning
- Highlight specific elements during explanations
- Be populated from historic data OR manually plotted
- Support quizzes and interactive exercises

## Architecture

```
learning-chart-lab/
├── frontend/
│   ├── index.html          # Main lab interface
│   ├── css/
│   │   └── chart-lab.css   # Styling for the lab
│   └── js/
│       ├── chart-renderer.js   # Canvas-based chart rendering
│       ├── layer-manager.js    # Toggle layers on/off
│       ├── data-loader.js      # Load historic or custom data
│       └── manual-plotter.js   # Manual plotting tools
├── backend/
│   ├── api.py              # API endpoints for chart data
│   └── data_provider.py    # Historic data fetching & analysis
└── data/
    └── lessons/            # Saved lesson chart configurations
```

## Getting Started

1. Start the backend server (from project root):
   ```bash
   python backend/main.py
   ```

2. Open the lab in your browser:
   ```
   http://localhost:8000/tests/learning-chart-lab/frontend/index.html
   ```

## Features

### Historic Data Mode
- Search for symbols and timeframes
- Auto-analyze swing points, FVGs, key levels
- Select date ranges with clear examples
- Save as lesson chart

### Manual Plotting Mode
- Draw custom swing points
- Add FVGs and key levels manually
- Create ideal teaching examples
- Export/import configurations

### Layer Controls
- Toggle individual layers (swings, FVGs, levels)
- Highlight mode for emphasis
- Animation controls for progressive reveal
