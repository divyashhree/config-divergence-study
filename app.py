"""
ConfigDrift - Visual Research Journey Dashboard
Interactive visualization of the complete research pipeline with animations and flow diagrams
"""

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import streamlit as st
from pathlib import Path
import numpy as np
from datetime import datetime

st.set_page_config(page_title="ConfigDrift Research Journey", layout="wide", initial_sidebar_state="expanded")

# Ultra-modern CSS with animations and visual effects
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    * { 
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        -webkit-font-smoothing: antialiased;
    }
    
    html, body, [class*="css"] {
        background: radial-gradient(ellipse at top, #0f1419 0%, #0a0e1a 50%, #050810 100%);
        color: #e8eaf0;
    }
    
    .main {
        background: transparent;
        padding-top: 1rem;
    }
    
    h1 {
        font-size: 3.5rem;
        font-weight: 700;
        letter-spacing: -2px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 25%, #f093fb 50%, #667eea 100%);
        background-size: 300% 300%;
        background-clip: text;
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        animation: gradientShift 8s ease infinite;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    
    @keyframes gradientShift {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }
    
    h2 {
        font-size: 2rem;
        font-weight: 600;
        color: #c7d2fe;
        margin-top: 2rem;
        margin-bottom: 1.5rem;
        border-left: 4px solid #667eea;
        padding-left: 1rem;
    }
    
    h3 {
        font-size: 1.5rem;
        font-weight: 500;
        color: #a5b4fc;
        margin-top: 1.5rem;
    }
    
    .stMetric {
        background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
        border: 2px solid rgba(102, 126, 234, 0.3);
        border-radius: 20px;
        padding: 2rem;
        backdrop-filter: blur(20px);
        box-shadow: 0 8px 32px rgba(102, 126, 234, 0.1);
        transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
    }
    
    .stMetric::before {
        content: '';
        position: absolute;
        top: -50%;
        left: -50%;
        width: 200%;
        height: 200%;
        background: linear-gradient(45deg, transparent, rgba(102, 126, 234, 0.1), transparent);
        transform: rotate(45deg);
        animation: shimmer 3s infinite;
    }
    
    @keyframes shimmer {
        0% { transform: translateX(-100%) rotate(45deg); }
        100% { transform: translateX(100%) rotate(45deg); }
    }
    
    .stMetric:hover {
        transform: translateY(-8px) scale(1.02);
        border-color: rgba(102, 126, 234, 0.6);
        box-shadow: 0 16px 48px rgba(102, 126, 234, 0.2);
    }
    
    .pipeline-stage {
        background: linear-gradient(135deg, rgba(102, 126, 234, 0.08) 0%, rgba(118, 75, 162, 0.08) 100%);
        border: 2px solid rgba(102, 126, 234, 0.2);
        border-radius: 16px;
        padding: 2rem;
        margin: 1.5rem 0;
        position: relative;
        transition: all 0.3s ease;
    }
    
    .pipeline-stage:hover {
        border-color: rgba(102, 126, 234, 0.5);
        transform: translateX(8px);
    }
    
    .pipeline-stage::before {
        content: '';
        position: absolute;
        left: -2rem;
        top: 50%;
        width: 1rem;
        height: 1rem;
        background: linear-gradient(135deg, #667eea, #764ba2);
        border-radius: 50%;
        box-shadow: 0 0 20px rgba(102, 126, 234, 0.5);
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0%, 100% { transform: translateY(-50%) scale(1); opacity: 1; }
        50% { transform: translateY(-50%) scale(1.2); opacity: 0.8; }
    }
    
    .status-complete {
        color: #34d399;
        font-weight: 600;
    }
    
    .status-blocked {
        color: #f87171;
        font-weight: 600;
    }
    
    .status-progress {
        color: #fbbf24;
        font-weight: 600;
    }
    
    .card-glass {
        background: linear-gradient(135deg, rgba(15, 20, 35, 0.8) 0%, rgba(20, 25, 45, 0.6) 100%);
        border: 1px solid rgba(102, 126, 234, 0.2);
        border-radius: 20px;
        padding: 2.5rem;
        backdrop-filter: blur(20px);
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
        margin: 1.5rem 0;
        transition: all 0.3s ease;
    }
    
    .card-glass:hover {
        border-color: rgba(102, 126, 234, 0.4);
        box-shadow: 0 16px 48px rgba(102, 126, 234, 0.1);
    }
    
    .progress-bar-container {
        width: 100%;
        height: 8px;
        background: rgba(102, 126, 234, 0.1);
        border-radius: 10px;
        overflow: hidden;
        margin: 1rem 0;
    }
    
    .progress-bar-fill {
        height: 100%;
        background: linear-gradient(90deg, #667eea, #764ba2, #f093fb);
        background-size: 200% 100%;
        border-radius: 10px;
        animation: progressFlow 2s ease infinite;
    }
    
    @keyframes progressFlow {
        0% { background-position: 0% 0%; }
        100% { background-position: 200% 0%; }
    }
    
    .stTabs [data-baseweb="tab-list"] {
        gap: 1rem;
        background: rgba(15, 20, 35, 0.6);
        padding: 1rem;
        border-radius: 16px;
        border: 1px solid rgba(102, 126, 234, 0.2);
    }
    
    .stTabs [data-baseweb="tab"] {
        padding: 1rem 2rem;
        font-size: 1rem;
        font-weight: 600;
        color: #a5b4fc;
        border-radius: 12px;
        transition: all 0.3s ease;
        border: 2px solid transparent;
    }
    
    .stTabs [data-baseweb="tab"]:hover {
        background: rgba(102, 126, 234, 0.1);
        color: #667eea;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, rgba(102, 126, 234, 0.2), rgba(118, 75, 162, 0.2));
        color: #667eea;
        border-color: #667eea;
        box-shadow: 0 4px 16px rgba(102, 126, 234, 0.2);
    }
    
    .divergence-node {
        background: linear-gradient(135deg, rgba(102, 126, 234, 0.1), rgba(118, 75, 162, 0.1));
        border: 2px solid rgba(102, 126, 234, 0.3);
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
        transition: all 0.3s ease;
    }
    
    .divergence-node:hover {
        border-color: rgba(102, 126, 234, 0.6);
        transform: scale(1.02);
        box-shadow: 0 8px 24px rgba(102, 126, 234, 0.2);
    }
    
    .badge {
        display: inline-block;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        margin: 0.3rem;
        transition: all 0.2s ease;
    }
    
    .badge:hover {
        transform: scale(1.1);
    }
    
    .badge-success { background: rgba(52, 211, 153, 0.2); color: #34d399; border: 1px solid #34d399; }
    .badge-warning { background: rgba(251, 191, 36, 0.2); color: #fbbf24; border: 1px solid #fbbf24; }
    .badge-error { background: rgba(248, 113, 113, 0.2); color: #f87171; border: 1px solid #f87171; }
    .badge-info { background: rgba(102, 126, 234, 0.2); color: #667eea; border: 1px solid #667eea; }
    .badge-purple { background: rgba(167, 139, 250, 0.2); color: #a78bfa; border: 1px solid #a78bfa; }
    
    .timeline-connector {
        width: 2px;
        height: 60px;
        background: linear-gradient(180deg, #667eea, transparent);
        margin: 0.5rem auto;
        animation: flowDown 2s ease infinite;
    }
    
    @keyframes flowDown {
        0% { opacity: 0.3; }
        50% { opacity: 1; }
        100% { opacity: 0.3; }
    }
    
    .stat-highlight {
        font-size: 2.5rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea, #764ba2);
        background-clip: text;
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    
    .stExpander {
        background: rgba(102, 126, 234, 0.05);
        border: 1px solid rgba(102, 126, 234, 0.2);
        border-radius: 12px;
    }
</style>
""", unsafe_allow_html=True)

# Load data with caching
@st.cache_data
def load_all_data():
    root = Path(__file__).parent / "data"
    
    divs = pd.read_csv(root / "multi_repo_collection_v2" / "divergences.csv")
    ann = pd.read_csv(root / "annotations" / "ai_provisional_labels.csv")
    ann['confidence'] = pd.to_numeric(ann['confidence'], errors='coerce')
    
    try:
        maint = pd.read_csv(root / "annotations" / "maintenance_validation_worksheet.csv")
        maint['event_date'] = pd.to_datetime(maint['event_date'], errors='coerce')
    except:
        maint = pd.DataFrame()
    
    return divs, ann, maint

divs, ann, maint = load_all_data()

# Sidebar with animated navigation
with st.sidebar:
    st.markdown("""
    <div style="text-align: center; padding: 2rem 0;">
        <div style="font-size: 2rem;">🔍</div>
        <h2 style="border: none; padding: 0;">ConfigDrift</h2>
        <p style="color: #a5b4fc; font-size: 0.9rem;">Interactive Research Journey</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    st.markdown("""
    <div class="card-glass" style="padding: 1.5rem;">
        <div style="margin-bottom: 1rem;">
            <div class="stat-highlight">14</div>
            <div style="color: #a5b4fc; font-size: 0.85rem;">Empirical Divergences</div>
        </div>
        <div style="margin-bottom: 1rem;">
            <div class="stat-highlight">5</div>
            <div style="color: #a5b4fc; font-size: 0.85rem;">Repositories Analyzed</div>
        </div>
        <div style="margin-bottom: 1rem;">
            <div class="stat-highlight">164</div>
            <div style="color: #a5b4fc; font-size: 0.85rem;">Annotations</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    st.markdown("""
    ### 📊 Quick Nav
    - 🎯 Research Journey
    - 🔬 Pipeline Flow
    - 📈 Data Explorer
    - 🧪 Analysis Lab
    - 🎨 Visualizations
    - 📋 Technical Deep Dive
    """)

# Main header with animation
st.markdown("# 🔍 ConfigDrift Research Journey")
st.markdown("""
<p style="text-align: center; font-size: 1.2rem; color: #a5b4fc; margin-bottom: 2rem;">
    Interactive Visualization of Configuration Divergence Research Pipeline
</p>
""", unsafe_allow_html=True)

# Create tabs
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "🎯 Research Journey",
    "🔬 Pipeline Flow", 
    "📈 Data Explorer",
    "🧪 Analysis Lab",
    "🎨 Visual Gallery",
    "📋 Technical Details"
])

# ═══════════════════════════════════════════════════════════════════════════
# TAB 1: RESEARCH JOURNEY - Complete story with animated pipeline
# ═══════════════════════════════════════════════════════════════════════════
with tab1:
    st.markdown("## The Complete Research Story")
    
    # Hero metrics with animation
    col1, col2, col3, col4, col5 = st.columns(5)
    
    metrics_data = [
        ("🎯", "Phases", "5", "Research stages"),
        ("📦", "Divergences", "14", "Empirical"),
        ("🏢", "Repos", "5", "Analyzed"),
        ("👥", "Reviewers", "3", "Independent"),
        ("✅", "Consensus", "15", "Cases")
    ]
    
    for col, (icon, label, value, delta) in zip([col1, col2, col3, col4, col5], metrics_data):
        with col:
            st.metric(f"{icon} {label}", value, delta)
    
    st.markdown("---")
    
    # Visual Pipeline Flow
    st.markdown("## 🔄 Research Pipeline Flow")
    
    # Phase 1
    st.markdown("""
    <div class="pipeline-stage">
        <h3 style="margin-top: 0;">Phase 1: Repository Discovery <span class="badge badge-success">✓ Complete</span></h3>
        <p style="color: #a5b4fc; margin-bottom: 1rem;">Identifying eligible repositories with environment-specific configurations</p>
        <div class="progress-bar-container">
            <div class="progress-bar-fill" style="width: 100%;"></div>
        </div>
        <div style="display: flex; gap: 0.5rem; margin-top: 1rem; flex-wrap: wrap;">
            <span class="badge badge-info">6 repositories screened</span>
            <span class="badge badge-info">5 eligible</span>
            <span class="badge badge-success">Active maintenance verified</span>
        </div>
    </div>
    <div class="timeline-connector"></div>
    """, unsafe_allow_html=True)
    
    # Phase 2
    st.markdown("""
    <div class="pipeline-stage">
        <h3 style="margin-top: 0;">Phase 2: Divergence Collection <span class="badge badge-success">✓ Complete</span></h3>
        <p style="color: #a5b4fc; margin-bottom: 1rem;">Extracting environment-specific configuration variants from repositories</p>
        <div class="progress-bar-container">
            <div class="progress-bar-fill" style="width: 100%;"></div>
        </div>
        <div style="display: flex; gap: 0.5rem; margin-top: 1rem; flex-wrap: wrap;">
            <span class="badge badge-info">20 candidates collected</span>
            <span class="badge badge-info">3 config tools</span>
            <span class="badge badge-success">Multi-repo coverage</span>
        </div>
    </div>
    <div class="timeline-connector"></div>
    """, unsafe_allow_html=True)
    
    # Phase 3
    st.markdown("""
    <div class="pipeline-stage">
        <h3 style="margin-top: 0;">Phase 3: Manual Annotation <span class="badge badge-success">✓ Complete</span></h3>
        <p style="color: #a5b4fc; margin-bottom: 1rem;">Independent human review and consensus labeling</p>
        <div class="progress-bar-container">
            <div class="progress-bar-fill" style="width: 100%;"></div>
        </div>
        <div style="display: flex; gap: 0.5rem; margin-top: 1rem; flex-wrap: wrap;">
            <span class="badge badge-info">3 reviewers</span>
            <span class="badge badge-success">15 unanimous</span>
            <span class="badge badge-warning">4 adjudicated</span>
            <span class="badge badge-info">1 duplicate removed</span>
        </div>
    </div>
    <div class="timeline-connector"></div>
    """, unsafe_allow_html=True)
    
    # Phase 4
    st.markdown("""
    <div class="pipeline-stage">
        <h3 style="margin-top: 0;">Phase 4: Classifier Evaluation <span class="badge badge-error">✗ Blocked</span></h3>
        <p style="color: #a5b4fc; margin-bottom: 1rem;">Multi-class classifier assessment</p>
        <div class="progress-bar-container">
            <div class="progress-bar-fill" style="width: 60%; background: linear-gradient(90deg, #fbbf24, #f87171);"></div>
        </div>
        <div style="display: flex; gap: 0.5rem; margin-top: 1rem; flex-wrap: wrap;">
            <span class="badge badge-error">Single-class data</span>
            <span class="badge badge-warning">15 cases all "intentional"</span>
            <span class="badge badge-error">Insufficient for multi-class eval</span>
        </div>
        <details style="margin-top: 1rem; color: #a5b4fc;">
            <summary style="cursor: pointer; font-weight: 600;">📊 Why Blocked?</summary>
            <p style="padding: 1rem; background: rgba(248, 113, 113, 0.1); border-radius: 8px; margin-top: 0.5rem;">
                All 15 eligible divergences were labeled "intentional" by reviewers. Multi-class classifiers 
                require at least 2 classes with ≥3 samples each. Proceeding would require fabrication, 
                violating research integrity.
            </p>
        </details>
    </div>
    <div class="timeline-connector"></div>
    """, unsafe_allow_html=True)
    
    # Phase 5
    st.markdown("""
    <div class="pipeline-stage">
        <h3 style="margin-top: 0;">Phase 5: Real Collection <span class="badge badge-success">✓ Executed</span></h3>
        <p style="color: #a5b4fc; margin-bottom: 1rem;">Pragmatic Git-based divergence extraction and verification</p>
        <div class="progress-bar-container">
            <div class="progress-bar-fill" style="width: 100%;"></div>
        </div>
        <div style="display: flex; gap: 0.5rem; margin-top: 1rem; flex-wrap: wrap;">
            <span class="badge badge-success">1 verified divergence</span>
            <span class="badge badge-info">Prometheus Docker vs DockerSwarm</span>
            <span class="badge badge-success">Fully reproducible</span>
            <span class="badge badge-warning">Scaling constraints identified</span>
        </div>
        <details style="margin-top: 1rem; color: #a5b4fc;">
            <summary style="cursor: pointer; font-weight: 600;">🔍 Lessons Learned</summary>
            <p style="padding: 1rem; background: rgba(102, 126, 234, 0.1); border-radius: 8px; margin-top: 0.5rem;">
                Automated large-scale collection faces practical constraints: large repos timeout, 
                shallow clones fail verification. Manual identification + verification is slower but reliable.
            </p>
        </details>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Key outcomes
    st.markdown("## 🎯 Research Outcomes")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div class="card-glass">
            <h3 style="margin-top: 0;">✅ Successes</h3>
            <ul style="color: #34d399; line-height: 2;">
                <li>5-phase methodology executed</li>
                <li>14 real divergences collected</li>
                <li>15 consensus annotations</li>
                <li>1 verified Git divergence</li>
                <li>Full transparency maintained</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="card-glass">
            <h3 style="margin-top: 0;">⚠️ Challenges</h3>
            <ul style="color: #fbbf24; line-height: 2;">
                <li>Single-class pilot data</li>
                <li>Phase 4 blocked</li>
                <li>Large repos timeout</li>
                <li>Verification complexity</li>
                <li>Scaling constraints</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="card-glass">
            <h3 style="margin-top: 0;">💡 Insights</h3>
            <ul style="color: #a78bfa; line-height: 2;">
                <li>Multi-class data critical</li>
                <li>Manual verification reliable</li>
                <li>Research integrity paramount</li>
                <li>Transparent blockers valuable</li>
                <li>Future work needed</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════
# TAB 2: PIPELINE FLOW - Animated Sankey diagram
# ═══════════════════════════════════════════════════════════════════════════
with tab2:
    st.markdown("## 🔬 Data Flow Pipeline")
    
    # Create Sankey diagram showing data flow
    fig = go.Figure(data=[go.Sankey(
        node=dict(
            pad=15,
            thickness=20,
            line=dict(color="#667eea", width=2),
            label=[
                "Phase 1<br>Discovery", 
                "Phase 2<br>Collection",
                "Phase 3<br>Annotation",
                "Phase 4<br>Evaluation",
                "Phase 5<br>Verification",
                "6 Repos<br>Screened",
                "20 Divergences<br>Collected",
                "15 Consensus<br>Labels",
                "BLOCKED<br>Single-Class",
                "1 Verified<br>Divergence",
                "5 Eligible<br>Repos",
                "14 Empirical<br>Divergences",
                "164 AI<br>Annotations"
            ],
            color=["#667eea", "#667eea", "#667eea", "#f87171", "#34d399", 
                   "#a78bfa", "#a78bfa", "#34d399", "#f87171", "#34d399",
                   "#667eea", "#667eea", "#667eea"]
        ),
        link=dict(
            source=[0, 0, 1, 1, 2, 2, 2, 3, 4],
            target=[5, 10, 6, 11, 7, 12, 3, 8, 9],
            value=[6, 5, 20, 14, 15, 164, 15, 15, 1],
            color=["rgba(102, 126, 234, 0.3)", "rgba(102, 126, 234, 0.4)",
                   "rgba(102, 126, 234, 0.3)", "rgba(102, 126, 234, 0.4)",
                   "rgba(102, 126, 234, 0.3)", "rgba(102, 126, 234, 0.3)",
                   "rgba(102, 126, 234, 0.4)", "rgba(248, 113, 113, 0.4)",
                   "rgba(52, 211, 153, 0.4)"]
        )
    )])
    
    fig.update_layout(
        title="Research Pipeline Data Flow",
        font=dict(size=12, color="#e8eaf0"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=600
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Detailed metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("### Input Metrics")
        st.metric("Repositories Screened", "6", "Phase 1")
        st.metric("Divergences Collected", "20", "Phase 2")
        st.metric("Annotation Records", "164", "AI-provisional")
    
    with col2:
        st.markdown("### Processing Metrics")
        st.metric("Eligible Repos", "5", "83% pass rate")
        st.metric("Consensus Cases", "15", "75% agreement")
        st.metric("Verified Divergences", "1", "Phase 5")
    
    with col3:
        st.markdown("### Quality Metrics")
        st.metric("Reviewer Agreement", "15/20", "75% unanimous")
        st.metric("High Confidence", f"{len(ann[ann['confidence'] >= 0.8])}", f"{100*len(ann[ann['confidence'] >= 0.8])/len(ann):.0f}%")
        st.metric("Quarantined", "12", "Integrity check")

# ═══════════════════════════════════════════════════════════════════════════
# TAB 3: DATA EXPLORER - Interactive visualization
# ═══════════════════════════════════════════════════════════════════════════
with tab3:
    st.markdown("## 📈 Interactive Data Explorer")
    
    # Multi-dimensional filtering
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        repo_filter = st.selectbox("🏢 Repository", ["All"] + sorted(divs['repo_id'].unique().tolist()))
    with col2:
        tool_filter = st.selectbox("🔧 Config Tool", ["All"] + sorted(divs['config_tool'].unique().tolist()))
    with col3:
        env_filter = st.selectbox("🌍 Environment", ["All"] + sorted(divs['environment'].unique().tolist()))
    with col4:
        cat_filter = st.selectbox("📂 Category", ["All"] + sorted(divs['category'].unique().tolist()))
    
    # Apply filters
    filtered_divs = divs.copy()
    if repo_filter != "All":
        filtered_divs = filtered_divs[filtered_divs['repo_id'] == repo_filter]
    if tool_filter != "All":
        filtered_divs = filtered_divs[filtered_divs['config_tool'] == tool_filter]
    if env_filter != "All":
        filtered_divs = filtered_divs[filtered_divs['environment'] == env_filter]
    if cat_filter != "All":
        filtered_divs = filtered_divs[filtered_divs['category'] == cat_filter]
    
    st.markdown(f"### Showing **{len(filtered_divs)}** / {len(divs)} divergences")
    
    # Visualizations
    col1, col2 = st.columns(2)
    
    with col1:
        # Sunburst chart
        fig = px.sunburst(
            divs,
            path=['repo_id', 'config_tool', 'environment'],
            title="Hierarchical Breakdown: Repo → Tool → Environment"
        )
        fig.update_layout(
            height=500,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e8eaf0")
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Treemap
        fig = px.treemap(
            divs,
            path=[px.Constant("All"), 'config_tool', 'repo_id'],
            title="Tool Distribution Treemap"
        )
        fig.update_layout(
            height=500,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e8eaf0")
        )
        st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Heatmap
    pivot = divs.groupby(['repo_id', 'config_tool']).size().unstack(fill_value=0)
    fig = px.imshow(
        pivot,
        color_continuous_scale=["#0f1419", "#667eea", "#f093fb"],
        title="Repository × Tool Heatmap",
        labels=dict(x="Config Tool", y="Repository", color="Count")
    )
    fig.update_layout(
        height=400,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e8eaf0")
    )
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Detailed list
    st.markdown("### 📋 Divergence Details")
    
    for idx, row in filtered_divs.head(20).iterrows():
        st.markdown(f"""
        <div class="divergence-node">
            <div style="display: flex; justify-content: space-between; align-items: start;">
                <div style="flex: 1;">
                    <h4 style="color: #667eea; margin: 0 0 0.5rem 0;">{row['repo_id']}</h4>
                    <p style="color: #a5b4fc; margin: 0.3rem 0; font-size: 0.9rem;">📍 {row.get('config_path', 'N/A')}</p>
                </div>
                <div style="text-align: right;">
                    <span class="badge badge-info">{row['config_tool']}</span>
                    <span class="badge badge-purple">{row['environment']}</span>
                    <span class="badge badge-warning">{row.get('category', 'N/A')}</span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════
# TAB 4: ANALYSIS LAB - Statistical analysis
# ═══════════════════════════════════════════════════════════════════════════
with tab4:
    st.markdown("## 🧪 Statistical Analysis Lab")
    
    # Key statistics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Mean Confidence", f"{ann['confidence'].mean():.3f}", "Avg across all")
    with col2:
        st.metric("Std Deviation", f"{ann['confidence'].std():.3f}", "Confidence spread")
    with col3:
        high_conf = len(ann[ann['confidence'] >= 0.8])
        st.metric("High Conf %", f"{100*high_conf/len(ann):.1f}%", f"{high_conf}/{len(ann)}")
    with col4:
        st.metric("Value Changes", len(ann[ann['diff_type'] == 'value_changed']), f"{100*len(ann[ann['diff_type'] == 'value_changed'])/len(ann):.0f}%")
    
    st.markdown("---")
    
    # Confidence distribution
    col1, col2 = st.columns(2)
    
    with col1:
        fig = px.histogram(
            ann,
            x='confidence',
            nbins=20,
            title="Confidence Score Distribution",
            color_discrete_sequence=["#667eea"]
        )
        fig.update_layout(
            height=400,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e8eaf0"),
            xaxis=dict(showgrid=True, gridcolor="rgba(102, 126, 234, 0.1)"),
            yaxis=dict(showgrid=True, gridcolor="rgba(102, 126, 234, 0.1)")
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        fig = px.box(
            ann,
            x='provisional_label',
            y='confidence',
            title="Confidence by Classification",
            color='provisional_label',
            color_discrete_map={
                "likely_intentional": "#34d399",
                "suspicious_review_needed": "#f87171",
                "ambiguous_review_needed": "#fbbf24",
                "version_pinning": "#a78bfa"
            }
        )
        fig.update_layout(
            height=400,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e8eaf0"),
            showlegend=False,
            yaxis=dict(showgrid=True, gridcolor="rgba(102, 126, 234, 0.1)")
        )
        st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Classification analysis
    st.markdown("### 🎯 Classification Breakdown")
    
    label_summary = ann.groupby('provisional_label').agg({
        'confidence': ['count', 'mean', 'std', 'min', 'max']
    }).round(3)
    label_summary.columns = ['Count', 'Mean Conf', 'Std Dev', 'Min Conf', 'Max Conf']
    label_summary = label_summary.reset_index()
    
    fig = go.Figure(data=[
        go.Table(
            header=dict(
                values=list(label_summary.columns),
                fill_color='rgba(102, 126, 234, 0.2)',
                align='left',
                font=dict(color='#e8eaf0', size=12)
            ),
            cells=dict(
                values=[label_summary[col] for col in label_summary.columns],
                fill_color='rgba(15, 20, 35, 0.6)',
                align='left',
                font=dict(color='#e8eaf0', size=11)
            )
        )
    ])
    fig.update_layout(
        height=300,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)"
    )
    st.plotly_chart(fig, use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════
# TAB 5: VISUAL GALLERY - Advanced visualizations
# ═══════════════════════════════════════════════════════════════════════════
with tab5:
    st.markdown("## 🎨 Advanced Visualization Gallery")
    
    # 3D scatter
    if 'env_pair' in ann.columns and 'resource_kind' in ann.columns:
        st.markdown("### 3D Data Space")
        
        # Create numeric encoding for categorical variables
        ann_viz = ann.copy()
        ann_viz['label_code'] = pd.Categorical(ann_viz['provisional_label']).codes
        ann_viz['env_code'] = pd.Categorical(ann_viz['env_pair']).codes
        
        fig = px.scatter_3d(
            ann_viz.head(100),
            x='label_code',
            y='confidence',
            z='env_code',
            color='provisional_label',
            title="3D Annotation Space (Label × Confidence × Environment)",
            color_discrete_map={
                "likely_intentional": "#34d399",
                "suspicious_review_needed": "#f87171",
                "ambiguous_review_needed": "#fbbf24",
                "version_pinning": "#a78bfa"
            }
        )
        fig.update_layout(
            height=600,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e8eaf0"),
            scene=dict(
                xaxis=dict(title="Classification", gridcolor="rgba(102, 126, 234, 0.1)"),
                yaxis=dict(title="Confidence", gridcolor="rgba(102, 126, 234, 0.1)"),
                zaxis=dict(title="Environment", gridcolor="rgba(102, 126, 234, 0.1)"),
                bgcolor="rgba(0,0,0,0)"
            )
        )
        st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Parallel coordinates
    st.markdown("### Parallel Coordinates Plot")
    
    ann_parallel = ann[['provisional_label', 'confidence', 'diff_type']].copy()
    ann_parallel['label_code'] = pd.Categorical(ann_parallel['provisional_label']).codes
    ann_parallel['diff_code'] = pd.Categorical(ann_parallel['diff_type']).codes
    
    fig = px.parallel_coordinates(
        ann_parallel.head(100),
        dimensions=['label_code', 'confidence', 'diff_code'],
        color='confidence',
        color_continuous_scale=["#f87171", "#fbbf24", "#34d399"],
        title="Multi-dimensional Analysis"
    )
    fig.update_layout(
        height=500,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e8eaf0")
    )
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Violin plots
    col1, col2 = st.columns(2)
    
    with col1:
        fig = px.violin(
            ann,
            y='confidence',
            x='provisional_label',
            color='provisional_label',
            title="Confidence Distribution by Label (Violin)",
            color_discrete_map={
                "likely_intentional": "#34d399",
                "suspicious_review_needed": "#f87171",
                "ambiguous_review_needed": "#fbbf24",
                "version_pinning": "#a78bfa"
            }
        )
        fig.update_layout(
            height=400,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e8eaf0"),
            showlegend=False
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        fig = px.pie(
            ann['diff_type'].value_counts(),
            values=ann['diff_type'].value_counts().values,
            names=ann['diff_type'].value_counts().index,
            title="Diff Type Distribution",
            color_discrete_sequence=["#667eea", "#764ba2", "#f093fb", "#34d399"]
        )
        fig.update_layout(
            height=400,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e8eaf0")
        )
        st.plotly_chart(fig, use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════
# TAB 6: TECHNICAL DETAILS - Deep dive
# ═══════════════════════════════════════════════════════════════════════════
with tab6:
    st.markdown("## 📋 Technical Deep Dive")
    
    # Dataset composition
    st.markdown("### 📊 Dataset Composition")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div class="card-glass">
            <h4>Divergences</h4>
            <ul style="color: #a5b4fc;">
                <li>Total: 14 empirical</li>
                <li>Repositories: 5</li>
                <li>Tools: 3 (Helm, Kustomize, YAML)</li>
                <li>Environments: Multiple</li>
                <li>Categories: Varied</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="card-glass">
            <h4>Annotations</h4>
            <ul style="color: #a5b4fc;">
                <li>Total: 164 records</li>
                <li>Type: AI-provisional</li>
                <li>Confidence: Numeric scores</li>
                <li>Diff types: 4 categories</li>
                <li>Resource kinds: Kubernetes</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="card-glass">
            <h4>Verification</h4>
            <ul style="color: #a5b4fc;">
                <li>Real divergences: 1 verified</li>
                <li>Quarantined: 12 simulated</li>
                <li>Consensus: 15 cases</li>
                <li>Reviewers: 3 independent</li>
                <li>Integrity: Maintained</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Repository details
    st.markdown("### 🏢 Repository Analysis")
    
    repo_detail = divs.groupby('repo_id').agg({
        'divergence_id': 'count',
        'config_tool': lambda x: ', '.join(x.unique()),
        'environment': lambda x: ', '.join(x.unique()),
        'category': lambda x: ', '.join(x.unique())
    }).reset_index()
    repo_detail.columns = ['Repository', 'Divergences', 'Tools', 'Environments', 'Categories']
    
    st.dataframe(repo_detail, use_container_width=True, hide_index=True)
    
    st.markdown("---")
    
    # Research integrity section
    st.markdown("### 🔒 Research Integrity")
    
    st.markdown("""
    <div class="card-glass">
        <h4>Transparency Checklist</h4>
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin-top: 1rem;">
            <div>
                <span class="badge badge-success">✓</span> Real data only<br>
                <span class="badge badge-success">✓</span> No fabrication<br>
                <span class="badge badge-success">✓</span> Simulated records quarantined<br>
                <span class="badge badge-success">✓</span> Verification audit complete
            </div>
            <div>
                <span class="badge badge-success">✓</span> Blockers documented<br>
                <span class="badge badge-success">✓</span> Full audit trail<br>
                <span class="badge badge-success">✓</span> Independent review<br>
                <span class="badge badge-success">✓</span> Transparent limitations
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; padding: 2rem; color: #a5b4fc;">
    <div style="font-size: 2rem; margin-bottom: 1rem;">🔍</div>
    <div style="font-size: 1.2rem; font-weight: 600; margin-bottom: 0.5rem;">ConfigDrift Research Platform</div>
    <div style="font-size: 0.9rem; opacity: 0.8;">
        14 Empirical Divergences • 164 Annotations • 5 Repositories • Full Transparency
    </div>
    <div style="font-size: 0.85rem; opacity: 0.6; margin-top: 1rem;">
        Phase 5 Complete | Research Integrity Maintained | Interactive Visualization Platform
    </div>
</div>
""", unsafe_allow_html=True)
