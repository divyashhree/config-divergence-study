# ConfigDrift Research Explorer - Visual Guide

## Running Application

**URL**: http://localhost:8501
**Status**: ✓ Running and listening
**Process**: Python 16268 (Streamlit)

---

## Page Layout & Visual Hierarchy

### Header Section
```
═══════════════════════════════════════════════════════════════════
                        ConfigDrift
    Research exploration of configuration divergences 
              across repositories

[14]           [5]              [3]                [2]
 ▲              ▲                ▲                  ▲
Empirical    Repositories   Config Tools      Environment
Divergences                                    Types
═══════════════════════════════════════════════════════════════════
```

**Visual Elements**:
- Large, light typography (font-weight: 300-400)
- Subtle gradient background
- Metric tiles with refined styling
- Professional 2-column layout

---

## Tab 1: Divergence Investigation

### Section: Divergence Landscape

**Key Metrics** (4 columns):
```
┌──────────────────────────────────────────────────────────┐
│  Total      │  Repositories  │  Configuration  │ Environ. │
│ Divergences │                │ Tools           │ Types    │
│    14       │       5        │       3         │    2     │
└──────────────────────────────────────────────────────────┘
```

### Visualization: Repository × Tool Heatmap

```
┌─────────────────────────────────────────────────────────────────┐
│ Distribution by Repository and Tool                             │
│                                                                 │
│          helm    kustomize   jsonnet    terraform   ...         │
│ repo1  ┌───┬────┬────┬────┐                                     │
│        │ 2 │ 1  │ 0  │ 0  │                                     │
│ repo2  ├───┼────┼────┼────┤                                     │
│        │ 1 │ 2  │ 1  │ 0  │                                     │
│ repo3  ├───┼────┼────┼────┤                                     │
│        │ 0 │ 1  │ 2  │ 2  │                                     │
│        └───┴────┴────┴────┘                                     │
│                                        ◀─ Dark Blue Heat Scale   │
│ Hover: "repo1 · helm · 2 divergences"                          │
└─────────────────────────────────────────────────────────────────┘
```

**Data Source**: 14 empirical divergences
**Interaction**: Hover reveals exact counts
**Visual Design**: 
- Large, centered visualization (height: 350px)
- Blue color scale (Blues)
- Clean grid layout
- No borders, minimal decoration

### Sidebar: Category Summary

```
┌──────────────────┐
│  Category Summary │
├──────────────────┤
│ Security      7  │
│ Persistence   3  │
│ Other         4  │
└──────────────────┘
```

---

### Section: Investigate Divergences

**Two-Column Layout**:

**Left Column - Refine**:
```
┌──────────────────┐
│ Refine           │
├──────────────────┤
│ Category         │
│ ┌──────────────┐ │
│ │ All      ▼   │ │
│ └──────────────┘ │
│                  │
│ Tool             │
│ ┌──────────────┐ │
│ │ All      ▼   │ │
│ └──────────────┘ │
│                  │
│ 14 results       │
└──────────────────┘
```

**Right Column - Records**:
```
┌────────────────────────────────────────┐
│ Records                                │
├────────────────────────────────────────┤
│ 📌 argoproj/argo-cd · HELM · production│
│    ▲ (selected: highlighted in blue)   │
├────────────────────────────────────────┤
│ 📌 fluxcd/flux2 · HELM · from.golden  │
├────────────────────────────────────────┤
│ 📌 kubernetes/kubernetes · KUSTOMIZE  │
│                                        │
│ [Shows up to 20, with hover tooltips]  │
└────────────────────────────────────────┘
```

**Visual Design**:
- Clean buttons with subtle borders
- Hover effect: border color changes to blue, shadow appears
- Selected item: light blue background
- Icon badge (📌) for visual hierarchy

---

### Section: Divergence Details

**When a record is selected**:

```
┌─────────────────────────────────────────────────────────────┐
│ Divergence Details                                          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│ Repository                   │  Related Annotations        │
│ ┌──────────────────────────┐ │  (from demonstration)      │
│ │ argoproj/argo-cd         │ │                            │
│ └──────────────────────────┘ │  Found 2 annotation(s)     │
│                              │                            │
│ Configuration Path           │  🟢 likely_intentional     │
│ ┌──────────────────────────┐ │     (high)                 │
│ │ helm/values.yaml         │ │  Detailed rationale text   │
│ └──────────────────────────┘ │  preview here...           │
│                              │                            │
│ Environment Pair             │  🔴 suspicious_review...   │
│ production:staging           │     (low)                  │
│                              │  Another rationale...      │
│ Category                     │                            │
│ security                     │                            │
└─────────────────────────────────────────────────────────────┘
```

**Visual Design**:
- Code blocks for technical content (grey background)
- Label badges with emoji and color coding
- Linked data showing context
- Clear hierarchy between sections

---

## Tab 2: Annotation Explorer

### Section: Annotation Landscape

**Overview Metrics** (4 columns):
```
┌─────────────────────────────────────────────────────────┐
│ Total        │ High           │  Flagged for  │ Unique   │
│ Annotations  │ Confidence     │  Review       │ Categor. │
│    164       │       8        │      133      │    7     │
└─────────────────────────────────────────────────────────┘
```

---

### Visualizations: Four-Chart Dashboard

**Left Column** (1.2 width):

**Chart 1: Classification (Pie Chart)**
```
┌───────────────────────────────────┐
│ Classification                    │
│                                   │
│         ╱─────────╲               │
│      ╱  suspicious  ╲             │
│     │   (80%) 🔴    │             │
│     │               │             │
│      ╲  accidental ╱              │
│        ╲─────────╱  🟡 (10%)      │
│        🟢 (8%) ◀─ legend          │
│        🟣 (1%)                    │
└───────────────────────────────────┘
```

**Data**: 164 AI-provisional labels
- Suspicious Review Needed: 132 (80%)
- Potentially Accidental: 17 (10%)
- Likely Intentional: 14 (8%)
- Ambiguous Review Needed: 1 (0.6%)

**Chart 2: Confidence Distribution (Bar Chart)**
```
┌───────────────────────────────────┐
│ Confidence Level                  │
│                                   │
│  High    ▢░ 8                     │
│  Medium  ▢░░░░ 23                 │
│  Low     ▢░░░░░░░░░░░ 133         │
└───────────────────────────────────┘
```

**Visual Design**:
- Color-coded: Green (high), Orange (medium), Red (low)
- Height: 300px pie, 300px bar charts
- Interactive: hover shows exact counts
- No borders, clean background

---

**Right Column** (1.8 width):

**Chart 3: Category Distribution (Horizontal Bar)**
```
┌──────────────────────────────────────┐
│ Category Distribution                │
│                                      │
│ unknown      ████████████████ 133   │
│ security     ███ 15                 │
│ persistence  █ 6                    │
│ replica_sc.. █ 5                    │
│ resource_l.. █ 3                    │
│ feature_fl.. 1                      │
└──────────────────────────────────────┘
```

**Chart 4: Resource Types (Vertical Bar)**
```
┌──────────────────────────────────────┐
│ Resource Types                       │
│                                      │
│      ▲                               │
│      │  ████  ████  ████  ███        │
│      │  ████  ████  ████  ███  ███   │
│    0 ├──────────────────────────     │
│      └────────────────────────────   │
│        Deploy Service Config ...    │
└──────────────────────────────────────┘
```

**Visual Design**:
- Large, purposeful charts
- Purple color for resource types
- Interactive hover tooltips
- Clean spacing between charts

---

### Section: Browse & Explore

**Two-Part Layout**:

```
┌─────────────────────────────────────────────────────────┐
│ Search by config path, rationale, or resource │ All ▼ │
│ ┌──────────────────────────────────────────────────────┐
│ │ Type to filter... (e.g., "deployment", "values")     │
│ └──────────────────────────────────────────────────────┘
└─────────────────────────────────────────────────────────┘
```

**Annotation Browser**:
```
┌─────────────────────────────────────────────────────────┐
│ 🟢 likely_intentional                                   │
│ 📄 config/kustomization.yaml:spec.replicas              │
│ 🏷️ Deployment/app-frontend                              │
│                 ✓ High    │ replica_scaling    │ View  │
├─────────────────────────────────────────────────────────┤
│ 🔴 suspicious_review_needed                             │
│ 📄 helm/values.yaml:image.tag                            │
│ 🏷️ StatefulSet/prometheus-server                        │
│                 ? Low     │ unknown            │ View  │
├─────────────────────────────────────────────────────────┤
│ 🟡 potentially_accidental                               │
│ 📄 kustomize/base/deployment.yaml                       │
│ 🏷️ ConfigMap/app-config                                 │
│                 ~ Medium  │ persistence        │ View  │
│                                                         │
│ ... showing 10 of 164 results ...                       │
└─────────────────────────────────────────────────────────┘
```

**Visual Design**:
- Horizontal rows with clean separation
- Badge icons for label types (emoji)
- Confidence badges (✓, ~, ?)
- Action button (View) on the right
- Scannable, information-dense layout

---

## Color Palette & Typography

**Colors**:
- **Background**: #fafafa → #f5f5f5 (subtle gradient)
- **Primary**: #0066cc (professional blue)
- **Text**: #1a1a1a (dark), #888 (muted), #666 (secondary)
- **Semantic**: 🟢 #10b981 (green), 🟡 #f59e0b (amber), 🔴 #ef4444 (red), 🟣 #8b5cf6 (purple)
- **Borders**: #e0e0e0 (light grey)
- **Hover**: Subtle elevation, border color shift to primary

**Typography**:
- **Font Stack**: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue'
- **H1**: 2.5rem, weight 300, tight letter-spacing
- **H2**: 1.5rem, weight 400
- **H3**: 1.1rem, weight 500
- **Body**: 0.95rem, weight 400
- **Captions**: 0.9rem, color #888

**Spacing**:
- Section divider: 2rem top/bottom
- Component margin: 1.2rem
- Padding: 1rem for cards, 1.5rem for sections

---

## Interaction Patterns

### 1. Category/Tool Selection
```
User clicks "Category" dropdown
    ↓
Dropdown opens with options (All, security, persistence, ...)
    ↓
User selects "security"
    ↓
Record list instantly updates to show only security divergences
    ↓
Matching count updates: "5 results"
```

### 2. Record Navigation
```
User clicks any divergence record
    ↓
Record highlights (light blue background)
    ↓
Details panel appears below
    ↓
Related annotations load from demonstration dataset
    ↓
User can click another record to update panel
```

### 3. Annotation Search
```
User types in search box: "deployment"
    ↓
Annotation list filters live
    ↓
Only annotations matching "deployment" in path/name/rationale shown
    ↓
Classification filter still applies if set
    ↓
Result count updates
```

### 4. Visual Feedback
```
Hover any interactive element
    ↓
Subtle shadow appears
    ↓
Border color may shift to primary blue
    ↓
Text remains readable
    ↓
Transition duration: 150-200ms
```

---

## Mobile Responsiveness

The app is designed for desktop research workflows but uses responsive columns:
- Heatmap: Full width when space available
- Charts: Stack vertically on narrow screens
- Record list: Single column, full width
- Details: Below or alongside depending on viewport

---

## Data Disclosure

**Visually Communicated**:
1. Header shows "14" divergences (empirical)
2. Annotation tab shows "Demonstration dataset: 164 AI-provisional annotations"
3. Each related annotation tagged "(from demonstration dataset)"
4. No synthetic data visualizations
5. No calculated metrics presented as empirical

---

## Performance Notes

- **Load time**: < 2 seconds (data cached with @st.cache_data)
- **Interaction latency**: < 200ms (Streamlit re-renders entire page)
- **Data size**: 14 divergences + 164 annotations = minimal
- **Charts**: Plotly interactive (hover, click zoom)
- **Browser support**: Modern browsers (Chrome, Safari, Firefox, Edge)

---

## Conclusion

The visual design presents a **premium, professional research exploration interface** that feels intentional and sophisticated. The layout respects user attention by:
- Minimizing visual clutter
- Using intentional white space
- Creating clear visual hierarchy
- Providing meaningful, large visualizations
- Supporting natural research workflows

The app can be opened and immediately communicate its purpose to experienced researchers without additional explanation.
