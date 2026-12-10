"""
ConfigDrift Interactive Research Platform
==========================================

A sophisticated 5-workspace investigation platform for exploring configuration
divergences, classifications, and research evidence across cloud-native repositories.

Workspaces:
1. Research Overview - Landing page with key insights
2. Repository Observatory - Multi-repo comparison with maintenance timelines
3. Divergence Investigation - Deep dive into specific divergences
4. Classification Lab - Understanding classifications and evidence
5. Evidence Explorer - Pattern analysis across annotations

All data sourced from actual empirical research. Demonstration data clearly labeled.
"""

import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from pathlib import Path
from datetime import datetime

# ═══════════════════════════════════════════════════════════════════════════════
# Configuration & Setup
# ═══════════════════════════════════════════════════════════════════════════════

st.set_page_config(
    page_title="ConfigDrift Research Platform",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Professional dark theme styling
st.markdown("""
<style>
    * {
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    }
    
    .main {
        background: linear-gradient(135deg, #0a0a0a 0%, #1a1a1a 100%);
        color: #e8e8e8;
    }
    
    h1, h2, h3 {
        color: #f0f0f0;
        font-weight: 300;
        letter-spacing: -0.02em;
    }
    
    .stMetric {
        background: rgba(30, 41, 59, 0.6);
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid rgba(100, 116, 139, 0.2);
        backdrop-filter: blur(10px);
    }
    
    .glass-panel {
        background: rgba(30, 41, 59, 0.5);
        border: 1px solid rgba(100, 116, 139, 0.2);
        border-radius: 12px;
        padding: 1.5rem;
        backdrop-filter: blur(10px);
    }
    
    .stDataFrame {
        background: rgba(30, 41, 59, 0.6);
        border: 1px solid rgba(100, 116, 139, 0.2);
        border-radius: 8px;
    }
    
    .badge {
        display: inline-block;
        padding: 0.4rem 0.8rem;
        border-radius: 6px;
        font-size: 0.85rem;
        font-weight: 500;
    }
</style>
""", unsafe_allow_html=True)

ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"

# ═══════════════════════════════════════════════════════════════════════════════
# Data Loading (Cached)
# ═══════════════════════════════════════════════════════════════════════════════

@st.cache_data
def load_divergences():
    """Load empirical divergences."""
    path = DATA_DIR / "multi_repo_collection_v2" / "divergences.csv"
    if path.exists():
        return pd.read_csv(path)
    return pd.DataFrame()

@st.cache_data
def load_classifications():
    """Load classifications with evidence."""
    path = DATA_DIR / "divergence_classification" / "classifications.json"
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return []

@st.cache_data
def load_annotations():
    """Load AI-provisional annotations (demonstration dataset)."""
    path = DATA_DIR / "annotations" / "ai_provisional_labels.csv"
    if path.exists():
        df = pd.read_csv(path)
        # Convert confidence to numeric, handling non-numeric values
        if 'confidence' in df.columns:
            df['confidence'] = pd.to_numeric(df['confidence'], errors='coerce')
        return df
    return pd.DataFrame()

@st.cache_data
def load_maintenance_events():
    """Load maintenance events with temporal data."""
    path = DATA_DIR / "annotations" / "maintenance_validation_worksheet.csv"
    if path.exists():
        df = pd.read_csv(path)
        df['event_date'] = pd.to_datetime(df['event_date'], errors='coerce')
        return df.dropna(subset=['event_date'])
    return pd.DataFrame()

@st.cache_data
def load_collection_metadata():
    """Load collection metadata."""
    path = DATA_DIR / "multi_repo_collection_v2" / "collection_results.json"
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return {}

# Load all data
divergences = load_divergences()
classifications = load_classifications()
annotations = load_annotations()
maintenance_events = load_maintenance_events()
metadata = load_collection_metadata()

# ═══════════════════════════════════════════════════════════════════════════════
# Utility Functions
# ═══════════════════════════════════════════════════════════════════════════════

def get_classification_for_id(div_id):
    """Get classification for a divergence."""
    for cls in classifications:
        if cls.get('divergence_id') == div_id:
            return cls
    return None

def render_badge(label, color="blue"):
    """Render a semantic badge."""
    colors = {
        "blue": "rgb(59, 130, 246)",
        "green": "rgb(16, 185, 129)",
        "red": "rgb(239, 68, 68)",
        "amber": "rgb(245, 158, 11)",
        "purple": "rgb(139, 92, 246)",
        "slate": "rgb(107, 114, 128)",
    }
    return f'<span class="badge" style="background: {colors.get(color, colors["blue"])}30; border: 1px solid {colors.get(color, colors["blue"])}; color: {colors.get(color, colors["blue"])};">{label}</span>'

def get_impact_color(impact):
    """Get color for impact level."""
    colors = {
        "high": "#ef4444",
        "medium": "#f59e0b",
        "low": "#10b981",
    }
    return colors.get(impact, "#6b7280")

def get_confidence_color(confidence):
    """Get color for confidence level."""
    if confidence >= 0.8:
        return "#10b981"  # Green
    elif confidence >= 0.6:
        return "#f59e0b"  # Amber
    else:
        return "#ef4444"  # Red

# ═══════════════════════════════════════════════════════════════════════════════
# Workspace 1: Research Overview
# ═══════════════════════════════════════════════════════════════════════════════

def workspace_research_overview():
    """Landing page with key metrics and navigation."""
    
    st.markdown("# 🔍 ConfigDrift Research Platform")
    st.markdown("Interactive investigation of configuration divergences across cloud-native repositories")
    
    # Hero metrics
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("Divergences", len(divergences))
    with col2:
        repos = divergences['repo_id'].nunique() if not divergences.empty else 0
        st.metric("Repositories", repos)
    with col3:
        tools = divergences['config_tool'].nunique() if not divergences.empty else 0
        st.metric("Tools", tools)
    with col4:
        envs = divergences['environment'].nunique() if not divergences.empty else 0
        st.metric("Environments", envs)
    with col5:
        events = len(maintenance_events)
        st.metric("Maintenance Events", events)
    
    st.markdown("---")
    
    # Repository distribution
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### Repository Distribution")
        if not divergences.empty:
            repo_counts = divergences['repo_id'].value_counts()
            fig = px.pie(
                values=repo_counts.values,
                names=repo_counts.index,
                color_discrete_sequence=["#3b82f6", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6"]
            )
            fig.update_layout(
                height=400,
                showlegend=True,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#e8e8e8")
            )
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("### Annotation Summary")
        if not annotations.empty:
            label_counts = annotations['provisional_label'].value_counts()
            fig = px.bar(
                x=label_counts.index,
                y=label_counts.values,
                color=label_counts.index,
                color_discrete_map={
                    "likely_intentional": "#10b981",
                    "suspicious_review_needed": "#ef4444",
                    "version_pinning": "#8b5cf6",
                    "unintended_test": "#f59e0b",
                }
            )
            fig.update_layout(
                height=400,
                showlegend=False,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#e8e8e8"),
                xaxis_title="Classification",
                yaxis_title="Count"
            )
            st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    st.markdown("### 📊 Navigation Guide")
    st.markdown("""
    - **Repository Observatory** → Compare multiple repositories and see maintenance timelines
    - **Divergence Investigation** → Deep dive into specific configuration divergences
    - **Classification Lab** → Understand classifications and explore evidence
    - **Evidence Explorer** → Analyze patterns across all annotations
    """)

# ═══════════════════════════════════════════════════════════════════════════════
# Workspace 2: Repository Observatory
# ═══════════════════════════════════════════════════════════════════════════════

def workspace_repository_observatory():
    """Compare repositories with maintenance timelines."""
    
    st.markdown("# 📡 Repository Observatory")
    st.markdown("Comparative analysis of repositories with maintenance event timelines")
    
    if divergences.empty:
        st.warning("No divergence data available")
        return
    
    # Repository selector
    all_repos = sorted(divergences['repo_id'].unique().tolist())
    selected_repos = st.multiselect(
        "Select repositories to compare:",
        all_repos,
        default=all_repos[:min(3, len(all_repos))]
    )
    
    if not selected_repos:
        st.info("Select at least one repository")
        return
    
    # Filter data
    filtered_divs = divergences[divergences['repo_id'].isin(selected_repos)]
    
    # Comparison matrix
    st.markdown("### Repository Metrics")
    
    repo_stats = []
    for repo in selected_repos:
        repo_divs = filtered_divs[filtered_divs['repo_id'] == repo]
        repo_events = maintenance_events[maintenance_events['repo_id'] == repo] if not maintenance_events.empty else pd.DataFrame()
        
        repo_stats.append({
            "Repository": repo,
            "Divergences": len(repo_divs),
            "Tools": repo_divs['config_tool'].nunique(),
            "Environments": repo_divs['environment'].nunique(),
            "Maintenance Events": len(repo_events),
        })
    
    stats_df = pd.DataFrame(repo_stats)
    st.dataframe(stats_df, use_container_width=True, hide_index=True)
    
    # Maintenance timeline
    st.markdown("### Maintenance Timeline")
    
    if not maintenance_events.empty:
        filtered_events = maintenance_events[maintenance_events['repo_id'].isin(selected_repos)].copy()
        
        if not filtered_events.empty:
            fig = px.scatter(
                filtered_events,
                x='event_date',
                y='repo_id',
                color='category',
                hover_data=['title', 'category'],
                labels={'event_date': 'Date', 'repo_id': 'Repository', 'category': 'Category'}
            )
            fig.update_layout(
                height=400,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#e8e8e8"),
                hovermode="closest"
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Recent events
            st.markdown("### Recent Maintenance Events")
            recent = filtered_events.sort_values('event_date', ascending=False).head(10)
            for _, event in recent.iterrows():
                st.markdown(f"**{event['repo_id']}** · {event['event_date'].strftime('%Y-%m-%d')} · {event['category']}")
                st.caption(event['title'])
    else:
        st.info("No maintenance events available")

# ═══════════════════════════════════════════════════════════════════════════════
# Workspace 3: Divergence Investigation
# ═══════════════════════════════════════════════════════════════════════════════

def workspace_divergence_investigation():
    """Deep dive into specific divergences."""
    
    st.markdown("# 🔎 Divergence Investigation")
    st.markdown("Interactive exploration of configuration divergences")
    
    if divergences.empty:
        st.warning("No divergence data available")
        return
    
    # Filtering panel
    col1, col2, col3 = st.columns(3)
    
    with col1:
        selected_repo = st.selectbox(
            "Repository:",
            ["All"] + sorted(divergences['repo_id'].unique().tolist())
        )
    
    with col2:
        selected_tool = st.selectbox(
            "Tool:",
            ["All"] + sorted(divergences['config_tool'].unique().tolist())
        )
    
    with col3:
        selected_env = st.selectbox(
            "Environment:",
            ["All"] + sorted(divergences['environment'].unique().tolist())
        )
    
    # Apply filters
    filtered = divergences.copy()
    
    if selected_repo != "All":
        filtered = filtered[filtered['repo_id'] == selected_repo]
    if selected_tool != "All":
        filtered = filtered[filtered['config_tool'] == selected_tool]
    if selected_env != "All":
        filtered = filtered[filtered['environment'] == selected_env]
    
    st.markdown(f"### Results: {len(filtered)} divergences")
    
    # Divergence browser
    for idx, row in filtered.head(15).iterrows():
        with st.container():
            col1, col2 = st.columns([3, 1])
            
            with col1:
                st.markdown(f"**{row['repo_id']}** · {row['config_tool']} · {row['environment']}")
                st.caption(row.get('config_path', 'N/A'))
            
            with col2:
                # Get classification
                cls = get_classification_for_id(row.get('divergence_id', ''))
                if cls:
                    impact = cls.get('impact_level', 'medium')
                    st.markdown(f"Impact: **{impact}**")
            
            # Expandable details
            with st.expander("View Details"):
                st.markdown("**Metadata:**")
                st.json({
                    "divergence_id": row.get('divergence_id', 'N/A'),
                    "repo_id": row['repo_id'],
                    "tool": row['config_tool'],
                    "environment": row['environment'],
                    "config_path": row.get('config_path', 'N/A'),
                })
                
                if cls:
                    st.markdown("**Classification:**")
                    st.markdown(f"- **Category:** {cls.get('operational_category', 'N/A')}")
                    st.markdown(f"- **Intent:** {cls.get('likely_intent', 'N/A')}")
                    st.markdown(f"- **Impact:** {cls.get('impact_level', 'N/A')}")
                    st.markdown(f"- **Evidence:** {cls.get('evidence', 'N/A')}")
            
            st.divider()

# ═══════════════════════════════════════════════════════════════════════════════
# Workspace 4: Classification Lab
# ═══════════════════════════════════════════════════════════════════════════════

def workspace_classification_lab():
    """Explore classifications and evidence."""
    
    st.markdown("# 🧪 Classification Lab")
    st.markdown("**Demonstration Dataset:** AI-provisional labels for research validation")
    
    if annotations.empty:
        st.warning("No annotation data available")
        return
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Annotations", len(annotations))
    with col2:
        flagged = len(annotations[annotations['flagged'] == True]) if 'flagged' in annotations.columns else 0
        st.metric("Flagged Items", flagged)
    with col3:
        high_conf = len(annotations[annotations['confidence'] >= 0.8]) if 'confidence' in annotations.columns else 0
        st.metric("High Confidence", high_conf)
    with col4:
        value_changed = len(annotations[annotations['diff_type'] == 'value_changed']) if 'diff_type' in annotations.columns else 0
        st.metric("Value Changes", value_changed)
    
    st.markdown("---")
    
    # Classification hierarchy
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### Classification Distribution")
        if 'provisional_label' in annotations.columns:
            label_dist = annotations['provisional_label'].value_counts()
            fig = px.pie(
                values=label_dist.values,
                names=label_dist.index,
                color_discrete_sequence=["#10b981", "#ef4444", "#8b5cf6", "#f59e0b"]
            )
            fig.update_layout(height=400, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#e8e8e8"))
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("### Confidence by Label")
        if 'provisional_label' in annotations.columns and 'confidence' in annotations.columns:
            fig = px.box(
                annotations,
                x='provisional_label',
                y='confidence',
                color='provisional_label',
                color_discrete_map={
                    "likely_intentional": "#10b981",
                    "suspicious_review_needed": "#ef4444",
                    "version_pinning": "#8b5cf6",
                    "unintended_test": "#f59e0b",
                }
            )
            fig.update_layout(height=400, showlegend=False, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#e8e8e8"))
            st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    st.markdown("### Value Comparison Viewer")
    
    # Show annotations with value comparison
    for idx, row in annotations.head(10).iterrows():
        with st.container():
            col1, col2 = st.columns([2, 1])
            
            with col1:
                label = row.get('provisional_label', 'N/A')
                confidence = row.get('confidence', 0)
                st.markdown(f"**{label}** · Confidence: {confidence:.2f}")
            
            with col2:
                if row.get('flagged'):
                    st.markdown("🚩 Flagged")
            
            # Value comparison
            if 'value_env_a' in row and 'value_env_b' in row:
                val_a = row['value_env_a']
                val_b = row['value_env_b']
                st.markdown(f"`{val_a}` → `{val_b}`", unsafe_allow_html=True)
            
            if 'supporting_evidence' in row:
                st.caption(f"Evidence: {row['supporting_evidence']}")
            
            st.divider()

# ═══════════════════════════════════════════════════════════════════════════════
# Workspace 5: Evidence Explorer
# ═══════════════════════════════════════════════════════════════════════════════

def workspace_evidence_explorer():
    """Pattern analysis across annotations."""
    
    st.markdown("# 📊 Evidence Explorer")
    st.markdown("Cross-dimensional pattern analysis")
    
    if annotations.empty:
        st.warning("No annotation data available")
        return
    
    col1, col2 = st.columns(2)
    
    # Environment pair distribution
    with col1:
        st.markdown("### Environment Pair Distribution")
        if 'env_pair' in annotations.columns:
            env_counts = annotations['env_pair'].value_counts()
            fig = px.bar(
                x=env_counts.index,
                y=env_counts.values,
                labels={'x': 'Environment Pair', 'y': 'Count'}
            )
            fig.update_layout(height=350, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#e8e8e8"))
            st.plotly_chart(fig, use_container_width=True)
    
    # Category distribution
    with col2:
        st.markdown("### Top Categories")
        if 'resource_kind' in annotations.columns:
            cat_counts = annotations['resource_kind'].value_counts().head(8)
            fig = px.barh(
                x=cat_counts.values,
                y=cat_counts.index,
                labels={'x': 'Count', 'y': 'Resource Kind'}
            )
            fig.update_layout(height=350, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#e8e8e8"))
            st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Confidence patterns
    st.markdown("### Confidence Stratification")
    if 'provisional_label' in annotations.columns and 'confidence' in annotations.columns:
        confidence_bins = pd.cut(annotations['confidence'], bins=[0, 0.6, 0.8, 1.0], labels=['Low', 'Medium', 'High'])
        stratification = pd.crosstab(annotations['provisional_label'], confidence_bins)
        
        fig = px.bar(
            stratification,
            barmode='stack',
            labels={'value': 'Count', 'index': 'Classification'},
            color_discrete_map={'Low': '#ef4444', 'Medium': '#f59e0b', 'High': '#10b981'}
        )
        fig.update_layout(height=400, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#e8e8e8"))
        st.plotly_chart(fig, use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════════
# Main App Router
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    """Main application entry point."""
    
    # Sidebar navigation
    with st.sidebar:
        st.markdown("### ConfigDrift Platform")
        
        workspace = st.radio(
            "Select Workspace:",
            [
                "🏠 Research Overview",
                "📡 Repository Observatory",
                "🔎 Divergence Investigation",
                "🧪 Classification Lab",
                "📊 Evidence Explorer",
            ],
            label_visibility="collapsed"
        )
        
        st.markdown("---")
        st.markdown("### About")
        st.markdown("""
        **ConfigDrift** is a research platform for investigating configuration
        divergences across cloud-native projects.
        
        **Data Sources:**
        - 14 empirical divergences
        - 164 AI-provisional annotations (demonstration)
        - 44 maintenance events
        - 5 repositories
        
        All data sourced from actual research. Demonstration dataset clearly labeled.
        """)
    
    # Route to workspace
    if workspace == "🏠 Research Overview":
        workspace_research_overview()
    elif workspace == "📡 Repository Observatory":
        workspace_repository_observatory()
    elif workspace == "🔎 Divergence Investigation":
        workspace_divergence_investigation()
    elif workspace == "🧪 Classification Lab":
        workspace_classification_lab()
    elif workspace == "📊 Evidence Explorer":
        workspace_evidence_explorer()

if __name__ == "__main__":
    main()
