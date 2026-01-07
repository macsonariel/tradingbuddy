# Trading Dashboard UI Architecture

## Problem Statement

The current dashboard shows all information in a single right panel, leading to:
- Information overload
- Redundant data (engine-specific repeating Core data)
- No clear hierarchy of importance
- Unclear distinction between universal facts vs concept interpretations

## Design Principles

| Principle | Description |
|-----------|-------------|
| **Layered Information** | Core facts first, then engine interpretation |
| **Progressive Disclosure** | Show summary → expand for details |
| **No Redundancy** | Engines only show what Core doesn't |
| **Actionable Focus** | Prioritize what matters NOW |
| **Visual Hierarchy** | Most important = most prominent |

---

## Proposed Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│  HEADER: Symbol | Price | Change | Engine Selector Tabs            │
├──────────────────────────────────────────────────────────┬──────────┤
│                                                          │          │
│                                                          │  CORE    │
│               MAIN CHART                                 │  PANEL   │
│             (Candlesticks)                               │          │
│                                                          │ (Always  │
│                                                          │  Visible)│
├──────────────────────────────────────────────────────────┼──────────┤
│  BOTTOM BAR: Key Metrics | Quick Actions | Mode Toggle   │ ENGINE   │
│                                                          │  PANEL   │
│                                                          │(Concept) │
└──────────────────────────────────────────────────────────┴──────────┘
```

---

## Panel Breakdown

### 1. Core Panel (Right Side - Always Visible)

**Purpose**: Universal market facts - same regardless of trading concept.

| Section | Content | Display |
|---------|---------|---------|
| **Structure** | HTF direction, current state (trending/ranging) | Badge + text |
| **Key Levels** | Protected high/low, nearest support/resistance | Price lines |
| **Liquidity** | Buy-side pools above, Sell-side pools below | Simple list |
| **Recent Events** | Last 3 structure breaks/sweeps | Timeline |
| **Invalidation** | What price breaks the current thesis | Alert box |

```
┌─ CORE FACTS ────────────────┐
│ 📊 STRUCTURE                │
│ HTF: Bullish ▲              │
│ State: Ranging              │
│                             │
│ 📍 KEY LEVELS               │
│ ▲ 94,789 (protected high)   │
│ ▼ 90,863 (protected low)    │
│                             │
│ 💧 LIQUIDITY                │
│ Above: 94.7K, 93.8K         │
│ Below: 92.2K, 91.2K         │
│                             │
│ ⚡ LAST EVENT               │
│ CHoCH ↓ at 91,263          │
│                             │
│ ⚠️ INVALIDATION             │
│ Break below 90,863          │
└─────────────────────────────┘
```

---

### 2. Engine Panel (Below Core - Concept-Specific)

**Purpose**: Interpretation layer that adds meaning to Core facts.

Only shows information NOT already in Core panel.

#### Price Action Engine Tab
| Section | Content |
|---------|---------|
| **Phase** | Current market phase (Markup, Distribution, etc.) |
| **Patterns** | Candlestick patterns detected |
| **Legs** | Current leg analysis |
| **Trade Setup** | If valid setup exists |

#### SMC Engine Tab
| Section | Content |
|---------|---------|
| **Order Blocks** | Valid OBs near price |
| **Fair Value Gaps** | Unfilled FVGs |
| **Mitigation** | What's been mitigated |
| **Narrative** | SMC-specific story |

#### ICT Engine Tab (Future)
| Section | Content |
|---------|---------|
| **Killzones** | Current session context |
| **Judas Swing** | If detected |
| **PD Arrays** | Premium/Discount zones |

---

### 3. Bottom Bar (Quick Glance)

Single-line summary for at-a-glance reading:

```
📊 BULLISH | 🎯 Targeting 94.7K | ⚠️ Invalid below 90.8K | 🔥 3 setups active
```

---

## Information Flow

```mermaid
flowchart TD
    subgraph Backend
        CORE[Core Engine] --> |Universal Facts| API
        PA[PA Engine] --> |Concept Interpretation| API
        SMC[SMC Engine] --> |Concept Interpretation| API
    end
    
    subgraph Frontend
        API --> CorePanel[Core Panel]
        API --> EnginePanel[Engine Panel]
        CorePanel --> |"Structure, Levels, Liquidity"| Display
        EnginePanel --> |"Phase, Patterns, Setups"| Display
    end
```

---

## API Structure

### `/api/core/analysis`
Returns universal facts only:
```json
{
  "structure": { "htf_direction": "bullish", "state": "ranging" },
  "levels": { "protected_high": 94789, "protected_low": 90863 },
  "liquidity": { "buy_side": [...], "sell_side": [...] },
  "events": [...],
  "invalidation": { "price": 90863, "signal": "break below" }
}
```

### `/api/price-action/interpretation`
Returns PA-specific additions (no Core data repeated):
```json
{
  "phase": "markup",
  "patterns": [...],
  "legs": [...],
  "setup": { "valid": true, "type": "continuation", "entry": 92500 }
}
```

---

## Visual Hierarchy

| Priority | Element | Treatment |
|----------|---------|-----------|
| **1** | Current Price | Large, centered |
| **2** | HTF Direction | Color-coded badge (green/red) |
| **3** | Invalidation | Warning box, always visible |
| **4** | Next Target | Highlighted level |
| **5** | Recent Event | Timeline entry |
| **6** | Engine Details | Collapsed by default |

---

## Current UI Issues to Fix

1. **Right panel too dense** → Split into Core + Engine tabs
2. **No visual hierarchy** → Use size/color to prioritize
3. **All sections expanded** → Collapse by default, expand on click
4. **Redundant timeframe data** → Single alignment bar, not per-section
5. **Loading states visible** → Show skeleton or hide until ready
6. **Key Levels showing "--"** → Hide section if no data

---

## Implementation Steps

1. [ ] Refactor right panel into 2 sections: Core (top) + Engine (bottom)
2. [ ] Create `/api/core/summary` endpoint (compact version)
3. [ ] Create `/api/{engine}/interpretation` endpoints
4. [ ] Implement engine selector tabs
5. [ ] Add collapsible sections with local storage persistence
6. [ ] Implement visual hierarchy (badges, colors, sizing)
7. [ ] Add bottom bar quick summary
8. [ ] Add loading skeletons instead of "Analyzing..." text

## New File Structure (Fresh Start)

**Old files to archive:**
```
app/js/fragments/market-narrator.js → app/js/_archive/
app/css/dashboard/chart-narrator.css → app/css/_archive/
```

**New Panel Architecture:**
```
app/
├── js/
│   ├── panels/                    ← NEW FOLDER
│   │   ├── panel-controller.js    ← Main coordinator
│   │   ├── core-panel.js          ← Universal facts
│   │   └── engine-panel.js        ← Concept interpretation
│   └── _archive/                  ← OLD FILES
│       └── market-narrator.js
├── css/
│   ├── panels/                    ← NEW FOLDER
│   │   ├── panel-base.css         ← Shared styles
│   │   ├── core-panel.css         ← Core section styling
│   │   └── engine-panel.css       ← Engine tabs styling
│   └── _archive/
│       └── chart-narrator.css
└── html/dashboard/
    └── dashboard.html             ← MODIFY
```

---

## File Specifications

### 1. `panel-controller.js`
Main coordinator that manages data flow and tab switching.

```javascript
const PanelController = {
    // State
    currentEngine: 'pa',  // 'pa' | 'smc' | 'ict'
    symbol: 'BTCUSDT',
    timeframe: '1h',
    
    // Initialize
    init() {
        this._bindTabs();
        this._startDataFetch();
    },
    
    // Fetch core data and update panels
    async refresh() {
        const coreData = await this._fetchCore();
        const engineData = await this._fetchEngine(this.currentEngine);
        
        CorePanel.update(coreData);
        EnginePanel.update(this.currentEngine, engineData);
    },
    
    // Tab switching
    switchEngine(engine) {
        this.currentEngine = engine;
        EnginePanel.switchTo(engine);
        this.refresh();
    },
    
    // API calls
    async _fetchCore() {
        const resp = await fetch(`/api/core/summary?symbol=${this.symbol}&timeframe=${this.timeframe}`);
        return resp.json();
    },
    
    async _fetchEngine(engine) {
        const endpoint = engine === 'pa' ? '/api/price-action/interpretation' : '/api/smc/interpretation';
        const resp = await fetch(`${endpoint}?symbol=${this.symbol}&timeframe=${this.timeframe}`);
        return resp.json();
    }
};
```

---

### 2. `core-panel.js`
Displays universal market facts (same for all engines).

```javascript
const CorePanel = {
    // Update all core sections
    update(data) {
        this._updateStructure(data.structure);
        this._updateLevels(data.levels);
        this._updateLiquidity(data.liquidity);
        this._updateInvalidation(data.invalidation);
        this._updateSummary(data);
    },
    
    _updateStructure(structure) {
        document.getElementById('coreDirection').textContent = structure.direction.toUpperCase();
        document.getElementById('coreState').textContent = structure.state;
    },
    
    _updateLevels(levels) {
        document.getElementById('protectedHigh').textContent = levels.high.toLocaleString();
        document.getElementById('protectedLow').textContent = levels.low.toLocaleString();
    },
    
    _updateLiquidity(liquidity) {
        const above = liquidity.above.slice(0, 3).map(p => p.toLocaleString()).join(', ');
        const below = liquidity.below.slice(0, 3).map(p => p.toLocaleString()).join(', ');
        document.getElementById('buyLiquidity').textContent = above;
        document.getElementById('sellLiquidity').textContent = below;
    },
    
    _updateInvalidation(invalidation) {
        document.getElementById('invalidationPrice').textContent = invalidation.price.toLocaleString();
        document.getElementById('invalidationSignal').textContent = invalidation.signal;
    },
    
    _updateSummary(data) {
        const summary = `📊 ${data.structure.direction.toUpperCase()} | 🎯 ${data.levels.high.toLocaleString()} | ⚠️ ${data.invalidation.price.toLocaleString()}`;
        document.getElementById('quickSummary').textContent = summary;
    }
};
```

---

### 3. `engine-panel.js`
Displays engine-specific interpretation (different per engine).

```javascript
const EnginePanel = {
    // Switch visible engine content
    switchTo(engine) {
        document.querySelectorAll('.engine-content').forEach(el => el.style.display = 'none');
        document.querySelector(`.engine-content[data-engine="${engine}"]`).style.display = 'block';
        
        document.querySelectorAll('.engine-tab').forEach(t => t.classList.remove('active'));
        document.querySelector(`.engine-tab[data-engine="${engine}"]`).classList.add('active');
    },
    
    // Update engine content
    update(engine, data) {
        if (engine === 'pa') this._updatePA(data);
        else if (engine === 'smc') this._updateSMC(data);
    },
    
    _updatePA(data) {
        document.getElementById('paPhase').textContent = data.phase || 'N/A';
        
        const patternsEl = document.getElementById('paPatterns');
        if (data.patterns && data.patterns.length > 0) {
            patternsEl.innerHTML = data.patterns.map(p => 
                `<div class="pattern-item">${p.type} at ${p.price.toLocaleString()}</div>`
            ).join('');
        } else {
            patternsEl.textContent = 'No patterns detected';
        }
    },
    
    _updateSMC(data) {
        document.getElementById('smcOrderBlocks').textContent = 
            data.orderBlocks?.length ? `${data.orderBlocks.length} active` : 'None';
        document.getElementById('smcNarrative').textContent = data.narrative || 'Analyzing...';
    }
};
```

---

### 4. New HTML Structure for `dashboard.html`

Replace lines 240-469 (narrator-panel aside) with:

```html
<!-- Market Analysis Panel -->
<aside class="analysis-panel" id="analysisPanel">
    <!-- Engine Tabs -->
    <div class="engine-tabs">
        <button class="engine-tab active" data-engine="pa" onclick="PanelController.switchEngine('pa')">
            Price Action
        </button>
        <button class="engine-tab" data-engine="smc" onclick="PanelController.switchEngine('smc')">
            SMC
        </button>
    </div>
    
    <!-- CORE PANEL (Always visible) -->
    <div class="core-panel" id="corePanel">
        <!-- Structure -->
        <section class="panel-section">
            <div class="section-header">📊 STRUCTURE</div>
            <div class="section-content">
                <div class="info-row">
                    <span class="label">Direction</span>
                    <span class="value badge" id="coreDirection">--</span>
                </div>
                <div class="info-row">
                    <span class="label">State</span>
                    <span class="value" id="coreState">--</span>
                </div>
            </div>
        </section>
        
        <!-- Key Levels -->
        <section class="panel-section">
            <div class="section-header">📍 KEY LEVELS</div>
            <div class="section-content">
                <div class="level-row resistance">
                    <span>▲</span>
                    <span id="protectedHigh">--</span>
                    <span class="label">protected high</span>
                </div>
                <div class="level-row support">
                    <span>▼</span>
                    <span id="protectedLow">--</span>
                    <span class="label">protected low</span>
                </div>
            </div>
        </section>
        
        <!-- Liquidity -->
        <section class="panel-section">
            <div class="section-header">💧 LIQUIDITY</div>
            <div class="section-content">
                <div class="info-row">
                    <span class="label">Above</span>
                    <span class="value" id="buyLiquidity">--</span>
                </div>
                <div class="info-row">
                    <span class="label">Below</span>
                    <span class="value" id="sellLiquidity">--</span>
                </div>
            </div>
        </section>
        
        <!-- Invalidation -->
        <section class="panel-section invalidation">
            <div class="section-header">⚠️ INVALIDATION</div>
            <div class="section-content">
                <div id="invalidationPrice" class="invalidation-price">--</div>
                <div id="invalidationSignal" class="invalidation-signal">--</div>
            </div>
        </section>
    </div>
    
    <!-- ENGINE PANEL (Tab content) -->
    <div class="engine-panel" id="enginePanel">
        <!-- Price Action -->
        <div class="engine-content" data-engine="pa">
            <section class="panel-section">
                <div class="section-header">📈 PHASE</div>
                <div class="section-content">
                    <span id="paPhase" class="phase-badge">--</span>
                </div>
            </section>
            <section class="panel-section">
                <div class="section-header">🕯️ PATTERNS</div>
                <div class="section-content" id="paPatterns">
                    No patterns detected
                </div>
            </section>
        </div>
        
        <!-- SMC -->
        <div class="engine-content" data-engine="smc" style="display: none;">
            <section class="panel-section">
                <div class="section-header">📦 ORDER BLOCKS</div>
                <div class="section-content" id="smcOrderBlocks">None</div>
            </section>
            <section class="panel-section">
                <div class="section-header">📖 NARRATIVE</div>
                <div class="section-content" id="smcNarrative">Analyzing...</div>
            </section>
        </div>
    </div>
    
    <!-- Quick Summary Bar -->
    <div class="quick-summary" id="quickSummary">
        📊 -- | 🎯 -- | ⚠️ --
    </div>
</aside>
```

---

### 5. CSS Files

#### `panel-base.css`
```css
.analysis-panel {
    width: 280px;
    background: #ffffff;
    border-left: 1px solid #e5e7eb;
    display: flex;
    flex-direction: column;
    height: 100%;
    overflow: hidden;
}

.panel-section {
    padding: 12px;
    border-bottom: 1px solid #f3f4f6;
}

.section-header {
    font-size: 11px;
    font-weight: 600;
    color: #6b7280;
    margin-bottom: 8px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

.section-content {
    font-size: 13px;
}

.info-row {
    display: flex;
    justify-content: space-between;
    padding: 4px 0;
}

.label { color: #9ca3af; }
.value { color: #1f2937; font-weight: 500; }
.badge { 
    background: #10b981; 
    color: white; 
    padding: 2px 8px; 
    border-radius: 4px; 
    font-size: 11px;
}
```

#### `core-panel.css`
```css
.core-panel {
    background: #f8fafc;
    flex-shrink: 0;
}

.level-row {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 4px 0;
    font-family: monospace;
}

.level-row.resistance { color: #ef4444; }
.level-row.support { color: #22c55e; }

.invalidation {
    background: #fef2f2;
    border-left: 3px solid #ef4444;
}

.invalidation-price {
    font-size: 18px;
    font-weight: 600;
    color: #ef4444;
}
```

#### `engine-panel.css`
```css
.engine-tabs {
    display: flex;
    border-bottom: 1px solid #e5e7eb;
    flex-shrink: 0;
}

.engine-tab {
    flex: 1;
    padding: 10px;
    border: none;
    background: transparent;
    cursor: pointer;
    font-size: 12px;
    font-weight: 500;
    color: #6b7280;
    transition: all 0.2s;
}

.engine-tab:hover { background: #f9fafb; }
.engine-tab.active {
    color: #3b82f6;
    border-bottom: 2px solid #3b82f6;
}

.engine-panel {
    flex: 1;
    overflow-y: auto;
}

.engine-content {
    animation: fadeIn 0.2s ease;
}

.quick-summary {
    position: sticky;
    bottom: 0;
    background: #1e293b;
    color: white;
    padding: 10px 12px;
    font-size: 12px;
    font-weight: 500;
    flex-shrink: 0;
}

@keyframes fadeIn {
    from { opacity: 0; }
    to { opacity: 1; }
}
```

---

## Implementation Order

1. [ ] Create folder structure: `app/js/panels/`, `app/css/panels/`
2. [ ] Create `panel-controller.js`
3. [ ] Create `core-panel.js`
4. [ ] Create `engine-panel.js`
5. [ ] Create CSS files: `panel-base.css`, `core-panel.css`, `engine-panel.css`
6. [ ] Add `/api/core/summary` endpoint to `core_api.py`
7. [ ] Modify `dashboard.html` with new panel structure
8. [ ] Update script/style imports in `dashboard.html`
9. [ ] Archive old files to `_archive/` folders
10. [ ] Test and verify data flow


### Current File Structure
```
app/
├── html/dashboard/
│   ├── dashboard.html (520 lines) - Main layout
│   └── user_sidebar.html
├── js/
│   ├── dashboard/
│   │   ├── app.js (21KB) - Main app controller
│   │   └── market-analysis.js (49KB)
│   └── fragments/
│       ├── market-narrator.js (671 lines) - Right panel controller ⚠️ KEY FILE
│       └── market-chart.js (254KB) - Chart rendering
└── css/dashboard/
    └── chart-narrator.css - Panel styling
```

---

### HTML Changes: `dashboard.html`

**Current Structure (lines 240-469):**
```html
<aside class="narrator-panel" id="narratorPanel">
    <!-- All sections mixed together -->
    <section class="structure-overview-section">...</section>
    <section class="events-section">...</section>
    <section class="levels-section">...</section>
    <section class="warnings-section">...</section>
    <section class="alignment-section">...</section>
</aside>
```

**Proposed Structure:**
```html
<aside class="narrator-panel" id="narratorPanel">
    <!-- Engine Selector Tabs -->
    <div class="engine-tabs">
        <button class="engine-tab active" data-engine="core">Core</button>
        <button class="engine-tab" data-engine="pa">Price Action</button>
        <button class="engine-tab" data-engine="smc">SMC</button>
    </div>
    
    <!-- CORE PANEL (Always visible, top) -->
    <div class="core-panel" id="corePanel">
        <section class="structure-section">...</section>
        <section class="levels-section">...</section>
        <section class="liquidity-section">...</section>  <!-- NEW -->
        <section class="invalidation-section">...</section>  <!-- NEW -->
    </div>
    
    <!-- ENGINE PANEL (Shows based on selected tab) -->
    <div class="engine-panel" id="enginePanel">
        <!-- Price Action content -->
        <div class="engine-content" data-engine="pa">
            <section class="phase-section">...</section>
            <section class="patterns-section">...</section>
        </div>
        <!-- SMC content -->
        <div class="engine-content" data-engine="smc" style="display:none">
            <section class="orderblocks-section">...</section>
            <section class="narrative-section">...</section>
        </div>
    </div>
    
    <!-- BOTTOM SUMMARY BAR -->
    <div class="quick-summary" id="quickSummary">
        📊 BULLISH | 🎯 Target: 94.7K | ⚠️ Invalid: 90.8K
    </div>
</aside>
```

---

### JavaScript Changes: `market-narrator.js`

**Current Functions (26 total):**
| Function | Purpose | Keep/Modify/Remove |
|----------|---------|-------------------|
| `_updateStructureOverview` | Phase, HTF, LTF, Bias | SPLIT → Core + PA |
| `_updateEventsSection` | Recent events | KEEP (move to Core) |
| `_updateWarningsSection` | Warnings display | MODIFY (simplify) |
| `_updateKeyLevels` | Support/Resistance | KEEP (move to Core) |
| `_updateTFAlignment` | TF alignment bars | REMOVE (redundant) |

**New Functions Needed:**
```javascript
// Core Panel
_updateCorePanel(coreData) {
    _updateCoreLiquidity(coreData.liquidity);
    _updateCoreInvalidation(coreData.invalidation);
    _updateCoreEvents(coreData.events);
}

// Engine Panel
_updateEnginePanel(engineType, engineData) {
    if (engineType === 'pa') {
        _updatePAPhase(engineData.phase);
        _updatePAPatterns(engineData.patterns);
    } else if (engineType === 'smc') {
        _updateSMCOrderBlocks(engineData.orderBlocks);
        _updateSMCNarrative(engineData.narrative);
    }
}

// Quick Summary
_updateQuickSummary(coreData) {
    const summary = `📊 ${coreData.bias} | 🎯 ${coreData.target} | ⚠️ ${coreData.invalidation}`;
    document.getElementById('quickSummary').textContent = summary;
}
```

---

### CSS Changes: `chart-narrator.css`

**Add:**
```css
/* Engine Tabs */
.engine-tabs { display: flex; border-bottom: 1px solid #e5e7eb; }
.engine-tab { flex: 1; padding: 8px; cursor: pointer; }
.engine-tab.active { border-bottom: 2px solid #3b82f6; }

/* Core Panel - Always visible, more prominent */
.core-panel { background: #f8fafc; border-bottom: 2px solid #e5e7eb; }

/* Engine Panel - Collapsible, secondary */
.engine-panel { background: #ffffff; }

/* Quick Summary Bar */
.quick-summary { 
    position: sticky; bottom: 0; 
    background: #1e293b; color: white; 
    padding: 8px 12px; font-size: 12px; 
}
```

---

### Backend API Changes

**Add to `core_api.py`:**
```python
@router.get("/api/core/summary")
async def core_summary(symbol, timeframe, periods):
    """Compact core data for UI display."""
    return {
        "structure": {"direction": "bullish", "state": "ranging"},
        "levels": {"high": 94789, "low": 90863},
        "liquidity": {"above": [94789, 93845], "below": [92236, 91263]},
        "invalidation": {"price": 90863, "signal": "Break below"},
        "events": [{"type": "CHoCH", "direction": "down", "price": 91263}]
    }
```

**Add to `price_action_api.py`:**
```python
@router.get("/api/price-action/interpretation")
async def pa_interpretation(symbol, timeframe, periods):
    """PA-specific data NOT in Core."""
    return {
        "phase": "markup",
        "patterns": [...],
        "legs": [...],
        "setup": {"valid": true, "type": "continuation"}
    }
```

---

## Implementation Order

1. [ ] **Backend First** - Add `/api/core/summary` endpoint
2. [ ] **HTML Structure** - Modify `dashboard.html` panel layout
3. [ ] **CSS Styling** - Update `chart-narrator.css` for new layout
4. [ ] **JS Core Panel** - Add core panel update functions
5. [ ] **JS Engine Tabs** - Add engine tab switching logic
6. [ ] **Remove Redundancy** - Clean up duplicate data display
7. [ ] **Quick Summary** - Add bottom summary bar
8. [ ] **Test & Polish** - Verify data flows correctly

