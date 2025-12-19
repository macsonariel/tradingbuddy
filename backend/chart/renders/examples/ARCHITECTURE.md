# Render Architecture Diagram

## 🏗️ System Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         RENDER ARCHITECTURE                              │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│                           CORE LAYER (Shared)                            │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │  BaseRender (base-render.js)                                     │  │
│  │  • Common utilities (distance, lerp, easing)                     │  │
│  │  • Canvas context helpers                                        │  │
│  │  • Coordinate conversions                                        │  │
│  │  • Element tracking                                              │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                               ▲                                          │
│                               │                                          │
│                   ┌───────────┴───────────┐                             │
│                   │                       │                             │
│  ┌────────────────┴─────────┐  ┌─────────┴────────────┐                │
│  │ MacroSwingRenderCore     │  │ MicroSwingRenderCore │                │
│  │ (macro-swing-render-core)│  │ (micro-swing-render) │                │
│  │ • Break line drawing     │  │ • Break line drawing │                │
│  │ • Swing line drawing     │  │ • Swing line drawing │                │
│  │ • Label drawing          │  │ • Label drawing      │                │
│  │ • Coordinate calc        │  │ • Coordinate calc    │                │
│  └──────────────────────────┘  └──────────────────────┘                │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
                                 ▲
                    ┌────────────┴────────────┐
                    │                         │
┌───────────────────┴──────────┐  ┌──────────┴─────────────────┐
│      ADMIN LAYER             │  │      USER LAYER            │
│   (Clean, Technical)         │  │   (Animated, Appealing)    │
├──────────────────────────────┤  ├────────────────────────────┤
│                              │  │                            │
│  AdminMacroSwingRender       │  │  UserMacroSwingRender      │
│  • High contrast colors      │  │  • Soft colors             │
│  • Bold strokes              │  │  • Smooth animations       │
│  • All info visible          │  │  • Fade-in effects         │
│  • No animations             │  │  • Draw animations         │
│                              │  │  • Pop-in labels           │
│  AdminMicroSwingRender       │  │  • Staggered timing        │
│  • Same style as macro       │  │                            │
│  • Immediate rendering       │  │  UserMicroSwingRender      │
│                              │  │  • Coordinated animations  │
│                              │  │  • Custom easing           │
├──────────────────────────────┤  ├────────────────────────────┤
│  AdminRenderOrchestrator     │  │  UserRenderOrchestrator    │
│  • Priority-based rendering  │  │  • Animated sequencing     │
│  • Synchronous execution     │  │  • Delay management        │
│  • Simple control            │  │  • Global timing           │
│                              │  │  • Async rendering         │
└──────────────────────────────┘  └────────────────────────────┘
```

## 🔄 Data Flow

```
                           USER INTERACTION
                                  │
                                  ▼
                          ┌───────────────┐
                          │ Chart Manager │
                          └───────┬───────┘
                                  │
                ┌─────────────────┴─────────────────┐
                │                                   │
                ▼                                   ▼
    ┌──────────────────────┐           ┌──────────────────────┐
    │  Admin Side          │           │  User Side           │
    │  - market-chart.js   │           │  - user-chart.js     │
    └──────────┬───────────┘           └──────────┬───────────┘
               │                                   │
               ▼                                   ▼
    ┌──────────────────────┐           ┌──────────────────────┐
    │  Admin Orchestrator  │           │  User Orchestrator   │
    │  - Register renders  │           │  - Register renders  │
    │  - Set priorities    │           │  - Set delays        │
    └──────────┬───────────┘           └──────────┬───────────┘
               │                                   │
               ├────────────────┬──────────────────┤
               ▼                ▼                  ▼
         ┌─────────┐      ┌─────────┐       ┌─────────┐
         │ Macro   │      │ Micro   │       │  Other  │
         │ Renderer│      │ Renderer│       │ Renders │
         └────┬────┘      └────┬────┘       └────┬────┘
              │                │                 │
              └────────┬───────┴─────────────────┘
                       │
                       ▼
              ┌────────────────┐
              │  Core Renders  │
              │  (Shared Logic)│
              └────────┬───────┘
                       │
                       ▼
                ┌──────────────┐
                │  D3 Overlay  │
                │  SVG Canvas  │
                └──────────────┘
```

## 📊 Render Sequence (User Side)

```
Timeline →

0ms                     [Global Delay: 200ms]
│
200ms    ┌─────────────────────────────────────────────────┐
         │ Macro Swings Start (Priority: 10)              │
         │ ┌─────────────┐ ┌─────────────┐ ┌───────────┐ │
         │ │ Break Lines │→│ Swing Lines │→│  Labels   │ │
         │ │  (Fade-in)  │ │   (Draw)    │ │ (Pop-in)  │ │
         │ └─────────────┘ └─────────────┘ └───────────┘ │
         └─────────────────────────────────────────────────┘
│
│
600ms    ┌─────────────────────────────────────────────────┐
         │ Micro Swings Start (Priority: 5, Delay: 400ms) │
         │ ┌─────────────┐ ┌─────────────┐ ┌───────────┐ │
         │ │ Break Lines │→│ Swing Lines │→│  Labels   │ │
         │ │  (Fade-in)  │ │   (Draw)    │ │ (Pop-in)  │ │
         │ └─────────────┘ └─────────────┘ └───────────┘ │
         └─────────────────────────────────────────────────┘
│
│
1400ms   [All Animations Complete]
```

## 🎨 Styling Inheritance

```
BaseRender
    │
    ├─ Default Methods (can be overridden)
    │  ├─ getBreakLineStyling()
    │  ├─ getSwingLineStyling()
    │  └─ getSwingLabelStyling()
    │
    ├─ Core Methods (shouldn't override)
    │  ├─ render()
    │  ├─ clear()
    │  └─ setVisibility()
    │
    └─ Utility Methods (use as-is)
       ├─ getScaledContext()
       ├─ timestampToCoordinate()
       └─ priceToCoordinate()

MacroSwingRenderCore extends BaseRender
    │
    ├─ Drawing Methods (core logic)
    │  ├─ drawBreakLines()
    │  ├─ drawSwingLines()
    │  └─ drawSwingLabels()
    │
    ├─ Calculation Methods
    │  └─ calculateBreakLineCoordinates()
    │
    └─ Styling Methods (override these)
       ├─ getBreakLineStyling()      ← Override for custom colors
       ├─ getSwingLineStyling()      ← Override for custom lines
       └─ getSwingLabelStyling()     ← Override for custom labels

AdminMacroSwingRender extends MacroSwingRenderCore
    │
    └─ Overridden Styling (admin-specific)
       ├─ getBreakLineStyling()      → Clean, high contrast
       ├─ getSwingLineStyling()      → Bold, technical
       └─ getSwingLabelStyling()     → All info visible

UserMacroSwingRender extends MacroSwingRenderCore
    │
    ├─ Overridden Styling (user-specific)
    │  ├─ getBreakLineStyling()      → Soft, appealing colors
    │  ├─ getSwingLineStyling()      → Smooth, gradient-like
    │  └─ getSwingLabelStyling()     → Larger, prominent
    │
    └─ Animation Methods (user-only)
       ├─ renderAnimated()
       ├─ drawBreakLinesAnimated()
       ├─ drawSwingLinesAnimated()
       └─ drawSwingLabelsAnimated()
```

## 🔧 Orchestrator Control Flow

```
┌───────────────────────────────────────────────────────────┐
│                  ORCHESTRATOR                             │
├───────────────────────────────────────────────────────────┤
│                                                           │
│  1. REGISTRATION                                          │
│     ┌─────────────────────────────────────────────────┐  │
│     │ register(id, renderer, options)                 │  │
│     │ • Store renderer reference                      │  │
│     │ • Save options (priority, delay, enabled)       │  │
│     └─────────────────────────────────────────────────┘  │
│                                                           │
│  2. RENDER PREPARATION                                    │
│     ┌─────────────────────────────────────────────────┐  │
│     │ renderAll(dataByRenderer, sharedContext)        │  │
│     │ • Filter enabled renderers                      │  │
│     │ • Sort by priority (high to low)                │  │
│     │ • Build render queue                            │  │
│     └─────────────────────────────────────────────────┘  │
│                                                           │
│  3. SEQUENTIAL EXECUTION                                  │
│     ┌─────────────────────────────────────────────────┐  │
│     │ for each renderer in queue:                     │  │
│     │   1. Wait for global delay (if first)           │  │
│     │   2. Wait for renderer-specific delay           │  │
│     │   3. Execute renderer.render(data, context)     │  │
│     │   4. Handle errors gracefully                   │  │
│     └─────────────────────────────────────────────────┘  │
│                                                           │
│  4. CONTROL METHODS                                       │
│     ┌─────────────────────────────────────────────────┐  │
│     │ • setRendererEnabled(id, enabled)               │  │
│     │ • updateRendererOptions(id, options)            │  │
│     │ • clearAll() / clearSpecific(ids)               │  │
│     │ • getStatus()                                   │  │
│     └─────────────────────────────────────────────────┘  │
│                                                           │
└───────────────────────────────────────────────────────────┘
```

## 📦 Module Dependencies

```
base-render.js
    ↓
macro-swing-render-core.js  (imports BaseRender)
    ↓
    ├── admin/macro-swing-render.js  (imports MacroSwingRenderCore)
    └── user/macro-swing-render.js   (imports MacroSwingRenderCore)

admin/render-orchestrator.js  (standalone, no imports)
user/render-orchestrator.js   (standalone, no imports)
```

## 🎯 Decision Tree: Which Renderer to Use?

```
                    Need to render swings?
                            │
                            ▼
                    ┌───────────────┐
                    │   Which side? │
                    └───┬───────┬───┘
                        │       │
                Admin ──┘       └── User
                    │               │
                    ▼               ▼
        ┌──────────────────┐   ┌──────────────────┐
        │ AdminMacroSwing  │   │ UserMacroSwing   │
        │ AdminMicroSwing  │   │ UserMicroSwing   │
        └─────────┬────────┘   └────────┬─────────┘
                  │                     │
        Multiple renders?      Multiple renders?
                  │                     │
             Yes ─┴─ No            Yes ─┴─ No
                  │                     │
                  ▼                     ▼
        ┌──────────────────┐   ┌──────────────────┐
        │ Admin            │   │ User             │
        │ RenderOrchestrator│  │ RenderOrchestrator│
        │ • No animations  │   │ • With animations│
        │ • Immediate      │   │ • Timed          │
        └──────────────────┘   └──────────────────┘
```

## 💡 Key Design Principles

1. **Separation of Concerns**
   - Core = Drawing logic
   - Admin = Technical styling
   - User = Appealing styling + animations

2. **DRY (Don't Repeat Yourself)**
   - Write core logic once
   - Reuse across admin and user

3. **Open/Closed Principle**
   - Core is closed for modification
   - Open for extension (subclasses)

4. **Single Responsibility**
   - Each class has one job
   - Orchestrator manages timing
   - Renderers handle drawing

5. **Dependency Inversion**
   - Admin/User depend on abstractions (core)
   - Not on concrete implementations

---

This architecture provides:
✅ **Maintainability** - Easy to update and fix
✅ **Flexibility** - Easy to customize per side
✅ **Scalability** - Easy to add new renders
✅ **Testability** - Easy to test in isolation
✅ **Performance** - Optimized rendering flow
