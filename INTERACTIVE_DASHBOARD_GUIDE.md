# ConfigDrift Interactive Research Platform

## ✅ Dashboard Now Running

**Local URL:** `http://localhost:8501`

---

## 🎯 Five Sophisticated Workspaces

### 1. 🏠 Research Overview
**Landing page with comprehensive metrics dashboard**
- Key metrics: 14 divergences, 5 repositories, 3 tools, maintenance events
- Repository distribution pie chart
- Annotation classification summary
- Navigation guide to other workspaces

### 2. 📡 Repository Observatory
**Multi-repository comparison with maintenance timelines**
- Select multiple repositories for comparative analysis
- Repository metrics table (divergences, tools, environments, maintenance events)
- Scatter plot timeline showing actual maintenance events over time
- Recent maintenance events list with dates and categories
- Temporal understanding of configuration changes

### 3. 🔎 Divergence Investigation
**Deep dive into specific configuration divergences**
- Triple filtering: Repository + Tool + Environment
- Interactive divergence browser (shows 15 at a time)
- For each divergence:
  - Repository, tool, and environment information
  - Impact level indicator
  - Expandable details showing:
    - Full metadata (divergence ID, paths)
    - Classification information (category, intent, impact, evidence)
    - Related annotations

### 4. 🧪 Classification Lab
**Understanding classifications and evidence trails**
- Key metrics: Total annotations, flagged items, high confidence, value changes
- Classification distribution pie chart
- Confidence stratification box plots
- Value comparison viewer showing:
  - `value_env_a` → `value_env_b` comparisons
  - Provisional label for each annotation
  - Confidence scores
  - Supporting evidence snippets

### 5. 📊 Evidence Explorer
**Cross-dimensional pattern analysis**
- Environment pair distribution bar chart
- Top resource kinds (Kubernetes resource types)
- Confidence stratification stacked bar chart
- Shows patterns across all 164 annotations

---

## 📊 Data Sources Utilized

**14 Empirical Divergences**
- From `data/multi_repo_collection_v2/divergences.csv`
- Repository, tool, environment, and configuration metadata

**164 AI-Provisional Annotations (Demonstration)**
- From `data/annotations/ai_provisional_labels.csv`
- Provisional labels, confidence scores, diff types, value comparisons
- Supporting evidence and resource metadata
- Clearly labeled as demonstration data

**44 Maintenance Events (Temporal Data)**
- From `data/annotations/maintenance_validation_worksheet.csv`
- Real event dates, categories, repository associations
- Enables timeline visualization and temporal analysis

**Classifications with Evidence**
- From `data/divergence_classification/classifications.json`
- Operational category, likely intent, impact level
- Heuristic flags and evidence explanations

---

## 🎨 Design Features

**Professional Dark Theme**
- Deep black background with subtle gradients
- Glass-morphism panels with backdrop blur
- Light text with high contrast
- Elegant typography

**Interactive Components**
- Multi-select filtering
- Expandable detail cards
- Interactive Plotly visualizations
- Hover tooltips and cross-dimensional filtering

**Information Hierarchy**
- Key metrics prominently displayed
- Progressive disclosure (expandable sections)
- Contextual help text throughout
- Semantic color coding

---

## 🔗 Investigation Flow Example

1. **Start** at Research Overview
   - See key metrics and repository distribution
   - Understand the dataset at a glance

2. **Explore** Repository Observatory
   - Select 2-3 repositories for comparison
   - See their maintenance timelines
   - Identify patterns across time

3. **Investigate** specific divergences
   - Use Divergence Investigation workspace
   - Filter by repository, tool, environment
   - Click expandable details to see classifications

4. **Understand** classifications
   - Switch to Classification Lab
   - See how annotations were labeled
   - Review confidence and evidence

5. **Discover patterns**
   - Use Evidence Explorer
   - Analyze environment pairs, resource types
   - See confidence stratification

---

## 🚀 For Your Demo

**Show This Sequence:**

1. Open `http://localhost:8501`
2. Start at **Research Overview** (shows the big picture)
3. Jump to **Repository Observatory** (show multi-repo comparison)
4. Go to **Divergence Investigation** (interactive filtering)
5. Show **Classification Lab** (value comparisons and evidence)
6. End at **Evidence Explorer** (pattern discoveries)

**Key Points to Highlight:**
- Interactive filtering across multiple dimensions
- Real data: maintenance timelines, actual value comparisons
- Evidence trails showing classification rationale
- Temporal analysis of configuration changes
- Professional research platform quality

---

## ✨ Sophisticated Capabilities

✓ Multi-repository comparative analysis  
✓ Maintenance timeline visualization with real temporal data  
✓ Configuration value diff viewer (actual environment comparisons)  
✓ Classification evidence transparency  
✓ Hierarchical pattern analysis  
✓ Cross-linked investigation workflows  
✓ Advanced multi-dimensional filtering  
✓ Confidence stratification analysis  

---

## 🔐 Research Integrity

✅ 14 empirical divergences - unchanged  
✅ 164 AI-provisional annotations - clearly labeled as demonstration  
✅ 44 real maintenance events - actual temporal data  
✅ No synthetic statistics  
✅ No fabricated research metrics  
✅ Clear data provenance  

---

## Status

✅ Application running at `http://localhost:8501`  
✅ All data loaded and cached  
✅ No errors  
✅ Ready for demonstration

**Visit http://localhost:8501 now!**
