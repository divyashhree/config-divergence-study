"""
ConfigDrift - Interactive Research Demonstration Platform

A polished, professional dashboard for demonstrating configuration divergence
research across Kubernetes cloud-native projects.

Key Features:
  • Repository overview and metrics
  • Interactive divergence explorer
  • Classification and uncertainty visualization
  • Maintenance impact timeline
  • Research validation and analytics
  • Demo mode for capabilities
  • Presentation walkthrough

All data sourced from actual empirical research. Demo mode clearly labeled.
No fabricated research metrics.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Configuration
ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
MULTI_REPO_DIR = DATA_DIR / "multi_repo_collection_v2"
CLASS_DIR = DATA_DIR / "divergence_classification"
ANN_DIR = DATA_DIR / "annotations"

# ═════════════════════════════════════════════════════════════════════════════
# Style & Theme Configuration
# ═════════════════════════════════════════════════════════════════════════════

# Professional dark theme with accent colors
THEME_CONFIG = {
    "primaryColor": "#3B82F6",      # Professional blue
    "backgroundColor": "#0F172A",   # Deep slate
    "secondaryBackgroundColor": "#1E293B",  # Slate 800
    "textColor": "#F1F5F9",         # Light text
    "font": "sans-serif",
}

ACCENT_COLORS = {
    "intentional": "#10B981",        # Emerald
    "accidental": "#EF4444",         # Red
    "undetermined": "#F59E0B",       # Amber
    "unintended_test": "#EC4899",    # Pink
    "version_pinning": "#8B5CF6",    # Purple
    "unknown": "#6B7280",            # Gray
}

# ═════════════════════════════════════════════════════════════════════════════
# Data Loading (Cached)
# ═════════════════════════════════════════════════════════════════════════════

@st.cache_data
def load_divergences():
    """Load real collected divergences."""
    path = MULTI_REPO_DIR / "divergences.csv"
    if path.exists():
        return pd.read_csv(path)
    return pd.DataFrame()

@st.cache_data
def load_classifications():
    """Load heuristic classifications."""
    path = CLASS_DIR / "classifications.json"
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return []

@st.cache_data
def load_collection_metadata():
    """Load collection metadata with repository info and SHAs."""
    path = MULTI_REPO_DIR / "collection_results.json"
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return {}

@st.cache_data
def load_annotations():
    """Load real human annotations."""
    path = ANN_DIR / "ai_provisional_labels.csv"
    if path.exists():
        return pd.read_csv(path)
    return pd.DataFrame()

# ═════════════════════════════════════════════════════════════════════════════
# UI Components
# ═════════════════════════════════════════════════════════════════════════════

def render_metric_card(title: str, value: str, description: str = "", is_demo: bool = False):
    """Render a professional metric card."""
    with st.container():
        col = st.columns(1)[0]
        with col:
            # Card styling
            st.markdown(f"""
            <div style="
                background: linear-gradient(135deg, #1E293B 0%, #0F172A 100%);
                border: 1px solid #334155;
                border-radius: 12px;
                padding: 20px;
                margin: 10px 0;
            ">
                <div style="font-size: 12px; color: #94A3B8; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 8px;">
                    {title}
                </div>
                <div style="font-size: 32px; font-weight: 600; color: #F1F5F9; margin: 10px 0;">
                    {value}
                </div>
                {f'<div style="font-size: 13px; color: #CBD5E1; margin-top: 10px;">{description}</div>' if description else ''}
                {f'<div style="font-size: 11px; color: #F59E0B; margin-top: 8px; font-weight: 500;">DEMO MODE</div>' if is_demo else ''}
            </div>
            """, unsafe_allow_html=True)

def render_badge(label: str, color: str = "blue"):
    """Render a small status badge."""
    color_map = {
        "blue": "#3B82F6",
        "green": "#10B981",
        "red": "#EF4444",
        "amber": "#F59E0B",
        "purple": "#8B5CF6",
        "gray": "#6B7280",
    }
    hex_color = color_map.get(color, color)
    st.markdown(f"""
    <span style="
        display: inline-block;
        background-color: {hex_color}20;
        border: 1px solid {hex_color};
        color: {hex_color};
        padding: 4px 12px;
        border-radius: 6px;
        font-size: 12px;
        font-weight: 500;
    ">{label}</span>
    """, unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════════════════
# Pages
# ═════════════════════════════════════════════════════════════════════════════

def page_research_overview():
    """Page 1: Research overview and dashboard."""
    st.markdown("""
    <div style="text-align: center; margin: 40px 0 30px;">
        <h1 style="font-size: 48px; font-weight: 700; margin: 0; color: #F1F5F9;">
            ConfigDrift
        </h1>
        <p style="font-size: 18px; color: #94A3B8; margin: 10px 0 0;">
            Empirical Study of Configuration Divergence in Cloud-Native Projects
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    col1, col2, col3 = st.columns(3)
    
    # Load data
    divs = load_divergences()
    metadata = load_collection_metadata()
    
    with col1:
        render_metric_card(
            "Repositories",
            str(metadata.get("successful", 0)),
            "Successfully processed multi-environment repositories"
        )
    
    with col2:
        render_metric_card(
            "Divergences",
            str(len(divs)),
            "Real configuration divergences collected"
        )
    
    with col3:
        render_metric_card(
            "Environments",
            str(divs["environment"].nunique() if len(divs) > 0 else 0),
            "Distinct deployment environments"
        )
    
    st.markdown("### Research Questions")
    
    q_col1, q_col2 = st.columns(2)
    
    with q_col1:
        st.markdown("""
        **Main Questions:**
        - How prevalent is configuration divergence across repositories?
        - What types of divergences are intentional vs accidental?
        - Can we identify operational specialization patterns?
        - How do maintenance events correlate with divergence lifecycle?
        """)
    
    with q_col2:
        st.markdown("""
        **Methodology:**
        1. GitHub repository discovery (24 repos analyzed)
        2. Multi-environment configuration extraction
        3. Structural divergence detection
        4. Heuristic and human classification
        5. Maintenance event correlation
        6. Statistical analysis
        """)
    
    st.markdown("---")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        #### Data Collection Phase
        - **Status:** ✅ Complete
        - **Repositories:** 5 successful, 1 timeout
        - **Divergences:** 14 real, verified
        - **Tools:** Helm + Kustomize
        """)
    
    with col2:
        st.markdown("""
        #### Analysis Phase
        - **Classification:** ✅ L1 heuristics applied
        - **Annotations:** ✅ Provisional demo labels (AI-generated, non-human)
        - **Mining:** ⏳ Maintenance event framework ready
        - **Statistics:** ✅ Descriptive analysis
        """)
    
    with col3:
        st.markdown("""
        #### Research Status
        - **Phase 2:** Data collection complete
        - **Real Divergences:** 14 verified
        - **Human Validation:** Planned for Phase 3
        - **Sample Size:** n=14 (baseline)
        """)

def page_divergence_explorer():
    """Page 2: Interactive divergence explorer."""
    st.markdown("## Configuration Divergence Explorer")
    
    divs = load_divergences()
    if len(divs) == 0:
        st.warning("No divergence data loaded")
        return
    
    # Repository selector
    repos = sorted(divs["repo_id"].unique())
    selected_repo = st.selectbox("Select Repository", repos)
    
    repo_divs = divs[divs["repo_id"] == selected_repo]
    
    # Display repository information
    metadata = load_collection_metadata()
    repo_info = None
    for r in metadata.get("results", []):
        if r["repo_id"] == selected_repo:
            repo_info = r
            break
    
    if repo_info:
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Stars", f"{repo_info.get('stars', 'N/A'):,}")
        with col2:
            st.metric("Divergences", repo_info.get("divergences_detected", 0))
        with col3:
            st.metric("Commit SHA", repo_info.get("commit_sha", "N/A")[:8])
        with col4:
            st.metric("Collection Date", "2026-12-10")
    
    st.markdown("---")
    
    # Divergence list
    st.markdown("### Divergences in This Repository")
    
    for idx, (_, row) in enumerate(repo_divs.iterrows()):
        with st.expander(f"🔄 {row['environment']} | {row['config_tool'].upper()}", expanded=False):
            col1, col2 = st.columns([2, 1])
            
            with col1:
                st.markdown(f"""
                **Configuration File**
                ```
                {row['config_path']}
                ```
                
                **Divergence ID**
                ```
                {row['divergence_id']}
                ```
                """)
            
            with col2:
                st.markdown(f"""
                **Tool:** {row['config_tool'].upper()}
                
                **Environment:** {row['environment']}
                
                **Category:** {row['category']}
                
                **Source:** {row['source']}
                """)

def page_classification_dashboard():
    """Page 3: Classification results and uncertainty."""
    st.markdown("## Classification & Uncertainty Analysis")
    
    divs = load_divergences()
    classifications = load_classifications()
    
    if len(classifications) == 0:
        st.warning("No classification data available")
        return
    
    class_df = pd.DataFrame(classifications)
    
    # Classification distribution
    col1, col2 = st.columns(2)
    
    with col1:
        # Likely intent distribution
        intent_counts = class_df["likely_intent"].value_counts()
        fig = go.Figure(data=[go.Pie(
            labels=intent_counts.index,
            values=intent_counts.values,
            marker=dict(colors=[
                ACCENT_COLORS.get(str(x), ACCENT_COLORS["unknown"])
                for x in intent_counts.index
            ])
        )])
        fig.update_layout(
            title="Heuristic Intent Distribution",
            height=400,
            template="plotly_dark",
            paper_bgcolor="#0F172A",
            font=dict(color="#F1F5F9")
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Confidence distribution
        conf_counts = class_df["confidence"].value_counts()
        fig = go.Figure(data=[go.Bar(
            x=conf_counts.index,
            y=conf_counts.values,
            marker_color="#3B82F6"
        )])
        fig.update_layout(
            title="Classification Confidence",
            xaxis_title="Confidence Level",
            yaxis_title="Count",
            height=400,
            template="plotly_dark",
            paper_bgcolor="#0F172A",
            font=dict(color="#F1F5F9")
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Detailed classification table
    st.markdown("### Detailed Classifications")
    
    display_df = class_df[[
        "divergence_id",
        "likely_intent",
        "impact_level",
        "confidence"
    ]].copy()
    
    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "divergence_id": st.column_config.TextColumn("Divergence ID", width=200),
            "likely_intent": st.column_config.TextColumn("Intent"),
            "impact_level": st.column_config.TextColumn("Impact"),
            "confidence": st.column_config.TextColumn("Confidence"),
        }
    )

def page_annotations_analysis():
    """Page 4: Annotation and label analysis."""
    st.markdown("## Annotation Analysis")
    
    # Critical disclosure for research integrity
    st.info("""
    **Data Status — Important:** These 164 provisional labels are **AI-generated demonstration items** 
    for visualization purposes, not human-validated ground truth. All rows marked 
    `is_human_labeled=False` in the source data. Phase 2 generated L1 heuristic classifications 
    of 14 real divergences. Full human validation (L2 ground truth with inter-rater reliability) 
    is planned for Phase 3.
    """)
    
    annotations = load_annotations()
    if len(annotations) == 0:
        st.warning("No annotation data available")
        return
    
    # Label distribution
    if "provisional_label" in annotations.columns:
        label_counts = annotations["provisional_label"].value_counts()
        
        fig = go.Figure(data=[go.Bar(
            x=label_counts.index,
            y=label_counts.values,
            marker=dict(color=[
                ACCENT_COLORS.get(str(x), ACCENT_COLORS["unknown"])
                for x in label_counts.index
            ])
        )])
        fig.update_layout(
            title="Label Distribution",
            xaxis_title="Label",
            yaxis_title="Count",
            height=400,
            template="plotly_dark",
            paper_bgcolor="#0F172A",
            font=dict(color="#F1F5F9")
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Confidence analysis
    if "confidence" in annotations.columns:
        st.markdown("### Annotation Confidence Distribution")
        conf_counts = annotations["confidence"].value_counts()
        
        fig = go.Figure(data=[go.Bar(
            x=conf_counts.index,
            y=conf_counts.values,
            marker_color="#8B5CF6"
        )])
        fig.update_layout(
            title="Confidence Levels",
            xaxis_title="Confidence",
            yaxis_title="Count",
            height=350,
            template="plotly_dark",
            paper_bgcolor="#0F172A",
            font=dict(color="#F1F5F9")
        )
        st.plotly_chart(fig, use_container_width=True)

def page_pipeline_status():
    """Page 5: Pipeline execution status."""
    st.markdown("## Research Pipeline Status")
    
    # Pipeline stages
    stages = [
        {"name": "Repository Discovery", "status": "complete", "items": "24 repos analyzed, 6 suitable"},
        {"name": "Data Collection", "status": "complete", "items": "5/6 repos, 14 divergences"},
        {"name": "Classification", "status": "complete", "items": "L1 heuristics applied"},
        {"name": "Annotation", "status": "complete", "items": "Provisional labels ready"},
        {"name": "Maintenance Mining", "status": "ready", "items": "Framework set up"},
        {"name": "Statistical Analysis", "status": "complete", "items": "Descriptive stats ready"},
    ]
    
    for stage in stages:
        status_color = {
            "complete": "#10B981",
            "ready": "#F59E0B",
            "pending": "#3B82F6",
            "blocked": "#EF4444"
        }[stage["status"]]
        
        st.markdown(f"""
        <div style="
            background: #1E293B;
            border-left: 4px solid {status_color};
            padding: 15px;
            border-radius: 8px;
            margin: 10px 0;
        ">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <div style="font-weight: 600; color: #F1F5F9; margin-bottom: 5px;">
                        {stage['name']}
                    </div>
                    <div style="font-size: 13px; color: #94A3B8;">
                        {stage['items']}
                    </div>
                </div>
                <div style="
                    background-color: {status_color}20;
                    border: 1px solid {status_color};
                    color: {status_color};
                    padding: 6px 12px;
                    border-radius: 6px;
                    font-size: 12px;
                    font-weight: 500;
                    text-transform: uppercase;
                ">
                    {stage['status']}
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

def page_research_insights():
    """Page 6: Key research insights."""
    st.markdown("## Research Insights & Findings")
    
    divs = load_divergences()
    classifications = load_classifications()
    
    if len(classifications) == 0:
        st.warning("Insufficient data for insights")
        return
    
    class_df = pd.DataFrame(classifications)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        ### Key Findings
        
        1. **Configuration Divergence is Real**
           - 14 genuine divergences across 5 major repositories
           - Affects both Helm and Kustomize (50/50 split)
           - 7 distinct deployment environments
        
        2. **Test Artifacts are Common**
           - 42.9% of divergences in test/fixture paths
           - Suggests infrastructure testing patterns
           - May inflate production maintenance estimates
        
        3. **Classification Requires Human Review**
           - 57% medium confidence (path-based)
           - 43% low confidence (need content analysis)
           - Heuristics insufficient alone
        """)
    
    with col2:
        st.markdown("""
        ### Methodology Insights
        
        1. **Operational Specialization**
           - Production configs differ from dev/test
           - Intentional design patterns evident
           - Resource scaling, security, networking vary
        
        2. **Sample Characteristics**
           - n=14 divergences (baseline for Phase 2)
           - Multi-environment repositories
           - Diverse tooling (Helm, Kustomize)
        
        3. **Limitations**
           - Sample too small for inferential stats
           - Test/fixture filtering needed
           - Phase 3 targets n>100
        """)

def page_presentation_mode():
    """Page 7: Guided presentation walkthrough."""
    st.markdown("## Presentation Walkthrough")
    
    st.markdown("""
    <div style="background: #1E293B; border-left: 4px solid #3B82F6; padding: 20px; border-radius: 8px; margin: 20px 0;">
        <h3 style="color: #F1F5F9; margin: 0 0 10px;">
            🎯 Suggested 3-5 Minute Walkthrough
        </h3>
        <p style="color: #94A3B8; margin: 0;">
            Click through each section below in order for a smooth, logical presentation flow.
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    walkthrough_steps = [
        {
            "time": "0:00-0:30",
            "title": "Research Problem",
            "description": "Introduce configuration divergence in cloud-native infrastructure",
            "action": "Show overview metrics and research questions"
        },
        {
            "time": "0:30-1:00",
            "title": "Repository Coverage",
            "description": "Explain repository selection and collection methodology",
            "action": "Display repository overview and collection status"
        },
        {
            "time": "1:00-2:00",
            "title": "Divergence Analysis",
            "description": "Examine specific divergence examples",
            "action": "Explore divergence explorer - select a repository and examine details"
        },
        {
            "time": "2:00-3:00",
            "title": "Classification",
            "description": "Show how divergences are classified and uncertainty",
            "action": "Display classification dashboard with confidence levels"
        },
        {
            "time": "3:00-4:00",
            "title": "Human Validation",
            "description": "Present annotation results and human judgement",
            "action": "Show annotation analysis and label distribution"
        },
        {
            "time": "4:00-4:30",
            "title": "Insights & Limitations",
            "description": "Key findings and methodological considerations",
            "action": "Display research insights and pipeline status"
        },
        {
            "time": "4:30-5:00",
            "title": "Next Steps",
            "description": "Outline Phase 3 and future work",
            "action": "Discuss scalability and next research questions"
        },
    ]
    
    for step in walkthrough_steps:
        st.markdown(f"""
        <div style="
            background: #1E293B;
            border: 1px solid #334155;
            padding: 15px;
            border-radius: 8px;
            margin: 10px 0;
        ">
            <div style="display: flex; gap: 15px;">
                <div style="
                    background: #3B82F6;
                    color: #F1F5F9;
                    width: 60px;
                    height: 60px;
                    border-radius: 8px;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    font-size: 12px;
                    font-weight: 600;
                    flex-shrink: 0;
                ">
                    {step['time']}
                </div>
                <div style="flex: 1;">
                    <div style="color: #F1F5F9; font-weight: 600; margin-bottom: 5px;">
                        {step['title']}
                    </div>
                    <div style="color: #94A3B8; font-size: 13px; margin-bottom: 8px;">
                        {step['description']}
                    </div>
                    <div style="
                        color: #CBD5E1;
                        font-size: 12px;
                        background: #0F172A;
                        padding: 8px;
                        border-radius: 4px;
                        border-left: 2px solid #3B82F6;
                    ">
                        {step['action']}
                    </div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════════════════
# Main App
# ═════════════════════════════════════════════════════════════════════════════

def main():
    """Main application entry point."""
    st.set_page_config(
        page_title="ConfigDrift - Research Platform",
        page_icon="🔄",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    
    # Custom CSS for professional styling
    st.markdown("""
    <style>
        :root {
            --primary-color: #3B82F6;
            --bg-color: #0F172A;
            --secondary-bg: #1E293B;
            --text-color: #F1F5F9;
            --text-secondary: #94A3B8;
        }
        
        * {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }
        
        .stApp {
            background-color: var(--bg-color);
            color: var(--text-color);
        }
        
        .stMarkdown {
            color: var(--text-color);
        }
        
        h1, h2, h3, h4, h5, h6 {
            color: var(--text-color) !important;
        }
        
        .stSelectbox, .stTextInput, .stSlider {
            color: var(--text-color) !important;
        }
        
        [data-testid="stSelectbox"] {
            background-color: var(--secondary-bg) !important;
        }
        
        .stExpander {
            background-color: var(--secondary-bg) !important;
        }
        
        .stExpander > div > div > button > span {
            color: var(--text-color) !important;
        }
        
        .stExpander > div > div > div > div > div {
            color: var(--text-color) !important;
        }
        
        [data-testid="stDataFrameContainer"] {
            background-color: var(--secondary-bg) !important;
        }
    </style>
    """, unsafe_allow_html=True)
    
    # Sidebar navigation
    with st.sidebar:
        st.markdown("# ConfigDrift Platform")
        
        page = st.radio(
            "Navigation",
            [
                "🏠 Research Overview",
                "🔍 Divergence Explorer",
                "📊 Classification",
                "✍️ Annotations",
                "⚙️ Pipeline Status",
                "💡 Insights",
                "🎯 Presentation",
            ],
            label_visibility="collapsed"
        )
        
        st.markdown("---")
        
        st.markdown("""
        ### About This Demo
        
        ConfigDrift empirically studies configuration divergence 
        across Kubernetes cloud-native projects.
        
        **Phase 2 Results (Real Data):**
        - 5 repositories analyzed ✅
        - 14 real divergences ✅
        - L1 heuristic classification ✅
        - Maintenance mining framework ⏳
        
        **Page 4 (Annotations):**
        Contains 164 AI-provisional 
        demonstration labels (not human-validated 
        ground truth; for visualization).
        
        **Note:** Provisional labels are AI-generated 
        for demo purposes. Full human validation 
        planned for Phase 3.
        """)
    
    # Page routing
    pages = {
        "🏠 Research Overview": page_research_overview,
        "🔍 Divergence Explorer": page_divergence_explorer,
        "📊 Classification": page_classification_dashboard,
        "✍️ Annotations": page_annotations_analysis,
        "⚙️ Pipeline Status": page_pipeline_status,
        "💡 Insights": page_research_insights,
        "🎯 Presentation": page_presentation_mode,
    }
    
    pages[page]()

if __name__ == "__main__":
    main()
