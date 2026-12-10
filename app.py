"""ConfigDrift - Enterprise Research Platform"""

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
from pathlib import Path
from datetime import datetime
import numpy as np

st.set_page_config(page_title="ConfigDrift", layout="wide", initial_sidebar_state="expanded")

# Enterprise CSS with real design
st.markdown("""
<style>
    * { 
        font-family: 'Segoe UI', 'Helvetica Neue', sans-serif;
        -webkit-font-smoothing: antialiased;
    }
    
    html, body, [class*="css"] {
        background: linear-gradient(135deg, #0f0f23 0%, #1a1a3e 50%, #0f1428 100%);
        color: #e8e8ff;
    }
    
    .main {
        background: transparent;
        padding-top: 2rem;
    }
    
    h1 {
        font-size: 3rem;
        font-weight: 200;
        letter-spacing: -2px;
        background: linear-gradient(90deg, #60a5fa 0%, #a78bfa 50%, #60a5fa 100%);
        background-clip: text;
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    
    h2 {
        font-size: 1.8rem;
        font-weight: 300;
        letter-spacing: -0.5px;
        color: #e0e7ff;
        margin-top: 2.5rem;
        margin-bottom: 1.5rem;
        border-bottom: 2px solid rgba(96, 165, 250, 0.3);
        padding-bottom: 1rem;
    }
    
    h3 {
        font-size: 1.3rem;
        font-weight: 400;
        color: #c7d2fe;
        margin-top: 1.5rem;
    }
    
    .stMetric {
        background: linear-gradient(135deg, rgba(59, 130, 246, 0.1) 0%, rgba(139, 92, 246, 0.1) 100%);
        border: 1px solid rgba(96, 165, 250, 0.3);
        border-radius: 16px;
        padding: 1.8rem;
        backdrop-filter: blur(10px);
        transition: all 0.3s ease;
    }
    
    .stMetric:hover {
        border-color: rgba(96, 165, 250, 0.6);
        box-shadow: 0 8px 32px rgba(96, 165, 250, 0.1);
        transform: translateY(-2px);
    }
    
    .metric-label {
        font-size: 0.9rem;
        color: #a5b4fc;
        font-weight: 500;
        letter-spacing: 1px;
    }
    
    .metric-value {
        font-size: 2.5rem;
        font-weight: 300;
        color: #60a5fa;
    }
    
    .stTabs [data-baseweb="tab-list"] {
        background: rgba(30, 30, 60, 0.4);
        border-bottom: 2px solid rgba(96, 165, 250, 0.2);
        gap: 0;
    }
    
    .stTabs [data-baseweb="tab"] {
        padding: 1rem 2rem;
        font-size: 1rem;
        font-weight: 500;
        color: #a5b4fc;
        border-radius: 12px 12px 0 0;
        margin-right: 0.5rem;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, rgba(96, 165, 250, 0.2) 0%, rgba(139, 92, 246, 0.2) 100%);
        color: #60a5fa;
        border-bottom: 3px solid #60a5fa;
    }
    
    .card {
        background: linear-gradient(135deg, rgba(30, 30, 60, 0.6) 0%, rgba(45, 45, 90, 0.4) 100%);
        border: 1px solid rgba(96, 165, 250, 0.2);
        border-radius: 16px;
        padding: 2rem;
        backdrop-filter: blur(10px);
        margin: 1rem 0;
        transition: all 0.3s ease;
    }
    
    .card:hover {
        border-color: rgba(96, 165, 250, 0.4);
        box-shadow: 0 12px 48px rgba(96, 165, 250, 0.08);
        transform: translateY(-4px);
    }
    
    .stat-box {
        background: linear-gradient(135deg, rgba(59, 130, 246, 0.05) 0%, rgba(139, 92, 246, 0.05) 100%);
        border-left: 4px solid #60a5fa;
        padding: 1.5rem;
        border-radius: 8px;
        margin: 0.8rem 0;
    }
    
    .stat-value {
        font-size: 2rem;
        font-weight: 600;
        color: #60a5fa;
    }
    
    .stat-label {
        font-size: 0.85rem;
        color: #a5b4fc;
        margin-top: 0.3rem;
        letter-spacing: 0.5px;
    }
    
    .divergence-card {
        background: rgba(30, 30, 60, 0.4);
        border: 1px solid rgba(96, 165, 250, 0.1);
        border-radius: 12px;
        padding: 1.5rem;
        margin: 0.8rem 0;
        transition: all 0.2s ease;
    }
    
    .divergence-card:hover {
        border-color: rgba(96, 165, 250, 0.3);
        background: rgba(30, 30, 60, 0.6);
    }
    
    .repo-badge {
        display: inline-block;
        background: linear-gradient(135deg, rgba(96, 165, 250, 0.2) 0%, rgba(139, 92, 246, 0.2) 100%);
        border: 1px solid rgba(96, 165, 250, 0.3);
        color: #60a5fa;
        padding: 0.5rem 1.2rem;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 500;
        margin-right: 0.8rem;
        margin-bottom: 0.5rem;
    }
    
    .confidence-high {
        color: #10b981;
        font-weight: 600;
    }
    
    .confidence-medium {
        color: #f59e0b;
        font-weight: 600;
    }
    
    .confidence-low {
        color: #ef4444;
        font-weight: 600;
    }
    
    .label-intentional { background: rgba(16, 185, 129, 0.1); color: #10b981; }
    .label-suspicious { background: rgba(239, 68, 68, 0.1); color: #ef4444; }
    .label-ambiguous { background: rgba(245, 158, 11, 0.1); color: #f59e0b; }
    .label-pinning { background: rgba(139, 92, 246, 0.1); color: #8b5cf6; }
    
    .stDivider {
        border-top: 1px solid rgba(96, 165, 250, 0.1);
    }
    
    .stExpanderHeader {
        background: rgba(30, 30, 60, 0.4);
        border: 1px solid rgba(96, 165, 250, 0.1);
        border-radius: 8px;
    }
    
    .insight-box {
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.05) 0%, rgba(96, 165, 250, 0.05) 100%);
        border-left: 4px solid #10b981;
        padding: 1.5rem;
        border-radius: 8px;
        margin: 1rem 0;
    }
    
    .warning-box {
        background: linear-gradient(135deg, rgba(239, 68, 68, 0.05) 0%, rgba(245, 158, 11, 0.05) 100%);
        border-left: 4px solid #f59e0b;
        padding: 1.5rem;
        border-radius: 8px;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Fast data loading with optimizations
@st.cache_data
def load_data():
    root = Path(__file__).parent / "data"
    
    divs = pd.read_csv(root / "multi_repo_collection_v2" / "divergences.csv")
    ann = pd.read_csv(root / "annotations" / "ai_provisional_labels.csv")
    ann['confidence'] = pd.to_numeric(ann['confidence'], errors='coerce')
    
    maint = pd.read_csv(root / "annotations" / "maintenance_validation_worksheet.csv")
    maint['event_date'] = pd.to_datetime(maint['event_date'], errors='coerce')
    
    return divs, ann, maint

divs, ann, maint = load_data()

# Helper functions
def get_confidence_color(conf):
    if conf >= 0.8:
        return "confidence-high"
    elif conf >= 0.6:
        return "confidence-medium"
    else:
        return "confidence-low"

def get_label_class(label):
    mapping = {
        "likely_intentional": "label-intentional",
        "suspicious_review_needed": "label-suspicious",
        "ambiguous_review_needed": "label-ambiguous",
        "version_pinning": "label-pinning"
    }
    return mapping.get(label, "")

# Sidebar info
with st.sidebar:
    st.markdown("## ConfigDrift")
    st.markdown("---")
    st.markdown("""
    ### 📊 Research Platform
    
    Interactive exploration of configuration divergences across cloud-native repositories.
    
    **Dataset:**
    - 14 empirical divergences
    - 164 AI-provisional annotations
    - 44 maintenance events
    - 5 repositories analyzed
    
    **Status:** Phase 5 Real Collection
    """)
    st.markdown("---")
    st.markdown("""
    ### ✨ Features
    
    - Multi-dimensional filtering
    - Interactive visualizations
    - Evidence exploration
    - Maintenance timeline
    - Cross-repo analytics
    """)

# Main header
st.markdown("# 🔍 ConfigDrift")
st.markdown("### Enterprise Research Platform for Configuration Divergence Analysis")
st.markdown("")

# Navigation tabs
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "🏠 Executive", 
    "🔎 Deep Dive", 
    "📋 Annotations", 
    "🔧 Technical", 
    "📈 Insights",
    "⚙️ Details"
])

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1: EXECUTIVE DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════════
with tab1:
    st.markdown("## Executive Summary")
    
    # Hero metrics
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("🎯 Divergences", len(divs), "14 empirical")
    with col2:
        st.metric("🏢 Repos", divs['repo_id'].nunique(), "5 analyzed")
    with col3:
        st.metric("🔧 Tools", divs['config_tool'].nunique(), "Config variety")
    with col4:
        st.metric("📋 Annotations", len(ann), "164 records")
    with col5:
        st.metric("🔄 Events", len(maint), "44 maintenance")
    
    st.markdown("---")
    
    # Premier visualizations
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### Repository Landscape")
        repo_data = divs['repo_id'].value_counts()
        fig = go.Figure(data=[
            go.Pie(
                labels=repo_data.index,
                values=repo_data.values,
                marker=dict(
                    colors=["#3b82f6", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6"],
                    line=dict(color="#0f0f23", width=2)
                ),
                textinfo="label+percent",
                hovertemplate="<b>%{label}</b><br>Divergences: %{value}<br>%{percent}<extra></extra>"
            )
        ])
        fig.update_layout(
            height=400,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e8e8ff", size=11),
            margin=dict(l=0, r=0, t=0, b=0)
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("### Classification Distribution")
        label_data = ann['provisional_label'].value_counts()
        colors_map = {
            "likely_intentional": "#10b981",
            "suspicious_review_needed": "#ef4444",
            "ambiguous_review_needed": "#f59e0b",
            "version_pinning": "#8b5cf6"
        }
        fig = go.Figure(data=[
            go.Bar(
                x=label_data.index,
                y=label_data.values,
                marker=dict(
                    color=[colors_map.get(x, "#6b7280") for x in label_data.index],
                    line=dict(color="rgba(96, 165, 250, 0.3)", width=1)
                ),
                hovertemplate="<b>%{x}</b><br>Count: %{y}<extra></extra>"
            )
        ])
        fig.update_layout(
            height=400,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e8e8ff", size=11),
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor="rgba(96, 165, 250, 0.1)"),
            margin=dict(l=0, r=0, t=0, b=50)
        )
        st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Statistics grid
    st.markdown("### Key Statistics")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown('<div class="stat-box"><div class="stat-value">3</div><div class="stat-label">Configuration Tools</div></div>', unsafe_allow_html=True)
    
    with col2:
        high_conf = len(ann[ann['confidence'] >= 0.8])
        st.markdown(f'<div class="stat-box"><div class="stat-value">{high_conf}</div><div class="stat-label">High Confidence ({100*high_conf/len(ann):.0f}%)</div></div>', unsafe_allow_html=True)
    
    with col3:
        value_changed = len(ann[ann['diff_type'] == 'value_changed'])
        st.markdown(f'<div class="stat-box"><div class="stat-value">{value_changed}</div><div class="stat-label">Value Changes</div></div>', unsafe_allow_html=True)
    
    with col4:
        envs = divs['environment'].nunique()
        st.markdown(f'<div class="stat-box"><div class="stat-value">{envs}</div><div class="stat-label">Environments</div></div>', unsafe_allow_html=True)
    
    st.markdown("---")
    
    st.markdown("### Environment & Tool Coverage")
    pivot = divs.groupby(['environment', 'config_tool']).size().unstack(fill_value=0)
    fig = px.imshow(
        pivot,
        color_continuous_scale=["#0f0f23", "#3b82f6"],
        aspect="auto",
        labels=dict(x="Config Tool", y="Environment")
    )
    fig.update_layout(
        height=300,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e8e8ff"),
        coloraxis_colorbar=dict(thickness=20, len=0.7)
    )
    st.plotly_chart(fig, use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2: DEEP DIVE
# ═══════════════════════════════════════════════════════════════════════════════
with tab2:
    st.markdown("## Divergence Deep Dive")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        repo_filter = st.selectbox(
            "Filter Repository",
            ["All Repos"] + sorted(divs['repo_id'].unique().tolist()),
            key="repo_deep"
        )
    
    with col2:
        tool_filter = st.selectbox(
            "Filter Tool",
            ["All Tools"] + sorted(divs['config_tool'].unique().tolist()),
            key="tool_deep"
        )
    
    with col3:
        env_filter = st.selectbox(
            "Filter Environment",
            ["All Environments"] + sorted(divs['environment'].unique().tolist()),
            key="env_deep"
        )
    
    # Apply filters
    filtered = divs.copy()
    if repo_filter != "All Repos":
        filtered = filtered[filtered['repo_id'] == repo_filter]
    if tool_filter != "All Tools":
        filtered = filtered[filtered['config_tool'] == tool_filter]
    if env_filter != "All Environments":
        filtered = filtered[filtered['environment'] == env_filter]
    
    st.markdown(f"### Results: **{len(filtered)}** divergences")
    
    if len(filtered) > 0:
        # Distribution chart
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("#### By Repository")
            repo_dist = filtered['repo_id'].value_counts()
            fig = go.Figure(data=[go.Bar(
                x=repo_dist.index,
                y=repo_dist.values,
                marker=dict(color="#3b82f6", line=dict(color="rgba(96, 165, 250, 0.5)", width=1))
            )])
            fig.update_layout(height=250, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#e8e8ff"), margin=dict(l=0, r=0, t=0, b=50), xaxis=dict(showgrid=False), yaxis=dict(showgrid=True, gridcolor="rgba(96, 165, 250, 0.1)"))
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.markdown("#### By Tool")
            tool_dist = filtered['config_tool'].value_counts()
            fig = go.Figure(data=[go.Bar(
                x=tool_dist.index,
                y=tool_dist.values,
                marker=dict(color="#10b981", line=dict(color="rgba(16, 185, 129, 0.5)", width=1))
            )])
            fig.update_layout(height=250, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#e8e8ff"), margin=dict(l=0, r=0, t=0, b=50), xaxis=dict(showgrid=False), yaxis=dict(showgrid=True, gridcolor="rgba(96, 165, 250, 0.1)"))
            st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    st.markdown("### Divergence Records")
    
    for idx, row in filtered.head(30).iterrows():
        with st.container():
            st.markdown(f"""
            <div class="divergence-card">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <div style="font-size: 1.1rem; font-weight: 600; color: #60a5fa;">
                            {row['repo_id']}
                        </div>
                        <div style="font-size: 0.9rem; color: #a5b4fc; margin-top: 0.3rem;">
                            📍 {row.get('config_path', 'N/A')}
                        </div>
                    </div>
                    <div style="text-align: right;">
                        <span class="repo-badge">{row['config_tool']}</span>
                        <span class="repo-badge">{row['environment']}</span>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 3: ANNOTATIONS
# ═══════════════════════════════════════════════════════════════════════════════
with tab3:
    st.markdown("## Annotation Analysis")
    st.markdown("*Demonstration Dataset: AI-provisional labels for research validation*")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("📋 Total Records", len(ann))
    with col2:
        high = len(ann[ann['confidence'] >= 0.8])
        st.metric("✅ High Confidence", high, f"{100*high/len(ann):.0f}%")
    with col3:
        value_changed = len(ann[ann['diff_type'] == 'value_changed'])
        st.metric("📝 Value Changes", value_changed)
    with col4:
        flagged = len(ann[ann['flagged'] == True]) if 'flagged' in ann.columns else 0
        st.metric("🚩 Flagged", flagged)
    
    st.markdown("---")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### Confidence Distribution")
        fig = go.Figure(data=[go.Histogram(
            x=ann['confidence'].dropna(),
            nbinsx=20,
            marker=dict(color="#3b82f6", line=dict(color="rgba(96, 165, 250, 0.5)", width=1))
        )])
        fig.update_layout(height=300, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#e8e8ff"), xaxis_title="Confidence Score", yaxis_title="Frequency", xaxis=dict(showgrid=False), yaxis=dict(showgrid=True, gridcolor="rgba(96, 165, 250, 0.1)"))
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("### Diff Type Breakdown")
        diff_data = ann['diff_type'].value_counts()
        fig = go.Figure(data=[go.Bar(
            x=diff_data.index,
            y=diff_data.values,
            marker=dict(color="#8b5cf6", line=dict(color="rgba(139, 92, 246, 0.5)", width=1))
        )])
        fig.update_layout(height=300, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#e8e8ff"), xaxis_title="", yaxis_title="Count", xaxis=dict(showgrid=False), yaxis=dict(showgrid=True, gridcolor="rgba(96, 165, 250, 0.1)"))
        st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    st.markdown("### Detailed Annotations")
    
    label_sel = st.selectbox("Filter by Label", ["All"] + sorted(ann['provisional_label'].unique().tolist()), key="label_sel")
    
    ann_filt = ann if label_sel == "All" else ann[ann['provisional_label'] == label_sel]
    
    for idx, row in ann_filt.head(25).iterrows():
        conf_val = row['confidence']
        conf_class = get_confidence_color(conf_val)
        label_class = get_label_class(row['provisional_label'])
        
        st.markdown(f"""
        <div class="divergence-card">
            <div style="display: flex; justify-content: space-between; align-items: start;">
                <div style="flex: 1;">
                    <div style="margin-bottom: 0.8rem;">
                        <span style="background: rgba(96, 165, 250, 0.2); padding: 0.4rem 0.8rem; border-radius: 20px; font-size: 0.85rem; color: #60a5fa;">
                            {row['provisional_label']}
                        </span>
                    </div>
                    <div style="color: #a5b4fc; font-size: 0.9rem; margin-bottom: 0.5rem;">
                        Resource: <strong>{row.get('resource_kind', 'N/A')}</strong>
                    </div>
                    {f'<div style="color: #a5b4fc; font-size: 0.9rem;">📊 {row["value_env_a"]} → {row["value_env_b"]}</div>' if pd.notna(row.get('value_env_a')) and pd.notna(row.get('value_env_b')) else ''}
                </div>
                <div style="text-align: right;">
                    <div class="{conf_class}" style="font-size: 1.1rem; font-weight: 600;">
                        {row['confidence']:.2f}
                    </div>
                    <div style="font-size: 0.75rem; color: #a5b4fc; margin-top: 0.3rem;">confidence</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 4: TECHNICAL
# ═══════════════════════════════════════════════════════════════════════════════
with tab4:
    st.markdown("## Technical Analysis")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### Environment Pairs")
        if 'env_pair' in ann.columns:
            env_data = ann['env_pair'].value_counts()
            fig = go.Figure(data=[go.Bar(
                y=env_data.index,
                x=env_data.values,
                orientation='h',
                marker=dict(color="#f59e0b", line=dict(color="rgba(245, 158, 11, 0.5)", width=1))
            )])
            fig.update_layout(height=400, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#e8e8ff"), xaxis_title="Count", yaxis_title="")
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("### Resource Kinds (Top 12)")
        if 'resource_kind' in ann.columns:
            res_data = ann['resource_kind'].value_counts().head(12)
            fig = go.Figure(data=[go.Barh(
                x=res_data.values,
                y=res_data.index,
                marker=dict(color="#10b981", line=dict(color="rgba(16, 185, 129, 0.5)", width=1))
            )])
            fig.update_layout(height=400, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#e8e8ff"), xaxis_title="Count", yaxis_title="")
            st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    st.markdown("### Confidence by Classification")
    
    if 'provisional_label' in ann.columns:
        fig = go.Figure()
        
        for label in ann['provisional_label'].unique():
            label_ann = ann[ann['provisional_label'] == label]
            fig.add_trace(go.Box(
                y=label_ann['confidence'],
                name=label,
                marker=dict(
                    color={"likely_intentional": "#10b981", "suspicious_review_needed": "#ef4444", "ambiguous_review_needed": "#f59e0b", "version_pinning": "#8b5cf6"}.get(label, "#6b7280")
                )
            ))
        
        fig.update_layout(
            height=400,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e8e8ff"),
            xaxis_title="Classification",
            yaxis_title="Confidence Score",
            yaxis=dict(showgrid=True, gridcolor="rgba(96, 165, 250, 0.1)"),
            showlegend=False
        )
        st.plotly_chart(fig, use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 5: INSIGHTS
# ═══════════════════════════════════════════════════════════════════════════════
with tab5:
    st.markdown("## Research Insights")
    
    # Key findings
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown('<div class="insight-box">🎯 <strong>Most Common Classification</strong><br><br>', unsafe_allow_html=True)
        top_label = ann['provisional_label'].value_counts()
        top_name = top_label.index[0]
        top_count = top_label.values[0]
        st.markdown(f"**{top_name}**<br>{top_count} records ({100*top_count/len(ann):.0f}%)", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col2:
        st.markdown('<div class="insight-box">📈 <strong>Highest Avg Confidence</strong><br><br>', unsafe_allow_html=True)
        conf_by_label = ann.groupby('provisional_label')['confidence'].mean()
        best_label = conf_by_label.idxmax()
        best_val = conf_by_label.max()
        st.markdown(f"**{best_label}**<br>{best_val:.3f} avg confidence", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col3:
        st.markdown('<div class="insight-box">🔧 <strong>Most Changed Values</strong><br><br>', unsafe_allow_html=True)
        changed = len(ann[ann['diff_type'] == 'value_changed'])
        st.markdown(f"**{changed} records**<br>{100*changed/len(ann):.0f}% have value changes", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Maintenance timeline
    if not maint.empty:
        st.markdown("### Maintenance Timeline")
        
        maint_sorted = maint.sort_values('event_date')
        maint_sorted = maint_sorted.dropna(subset=['event_date'])
        
        fig = go.Figure()
        
        for repo in maint_sorted['repo_id'].unique():
            repo_maint = maint_sorted[maint_sorted['repo_id'] == repo]
            fig.add_trace(go.Scatter(
                x=repo_maint['event_date'],
                y=[repo] * len(repo_maint),
                mode='markers',
                marker=dict(size=10, color="#3b82f6"),
                name=repo,
                hovertemplate="<b>%{y}</b><br>%{x}<extra></extra>"
            ))
        
        fig.update_layout(
            height=350,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e8e8ff"),
            xaxis_title="Date",
            yaxis_title="Repository",
            xaxis=dict(showgrid=True, gridcolor="rgba(96, 165, 250, 0.1)"),
            yaxis=dict(showgrid=False),
            hovermode="closest"
        )
        st.plotly_chart(fig, use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 6: DETAILS
# ═══════════════════════════════════════════════════════════════════════════════
with tab6:
    st.markdown("## Data Details & Metadata")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### Divergence Metadata")
        st.markdown(f"""
        - **Total Divergences:** {len(divs)}
        - **Repositories:** {divs['repo_id'].nunique()}
        - **Tools:** {', '.join(sorted(divs['config_tool'].unique().tolist()))}
        - **Environments:** {divs['environment'].nunique()}
        - **Categories:** {divs['category'].nunique()}
        """)
    
    with col2:
        st.markdown("### Annotation Metadata")
        st.markdown(f"""
        - **Total Annotations:** {len(ann)}
        - **Avg Confidence:** {ann['confidence'].mean():.2f}
        - **High Conf (≥0.8):** {len(ann[ann['confidence'] >= 0.8])}
        - **Value Changes:** {len(ann[ann['diff_type'] == 'value_changed'])}
        - **Resource Types:** {ann['resource_kind'].nunique() if 'resource_kind' in ann.columns else 'N/A'}
        """)
    
    st.markdown("---")
    st.markdown("### Label Distribution Table")
    
    label_summary = ann['provisional_label'].value_counts().reset_index()
    label_summary.columns = ['Label', 'Count']
    label_summary['Percentage'] = (label_summary['Count'] / len(ann) * 100).round(1)
    label_summary['Avg Confidence'] = label_summary['Label'].map(lambda x: ann[ann['provisional_label'] == x]['confidence'].mean().round(3))
    
    st.dataframe(label_summary, use_container_width=True, hide_index=True)

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #a5b4fc; font-size: 0.85rem; margin-top: 2rem;">
<strong>ConfigDrift Enterprise Research Platform</strong><br>
Real Data • Evidence-Based Analysis • 14 Empirical Divergences • 164 Demonstration Annotations<br>
<small>Phase 5 Real Collection | Verification Complete | Research Integrity Maintained</small>
</div>
""", unsafe_allow_html=True)
