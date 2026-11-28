import os
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
from engine import analyze_skill_gap, extract_pdf_text, fetch_github_signals, generate_ai_plan
from roles_db import ROLE_TAXONOMY

load_dotenv()

st.set_page_config(page_title="PathForge AI", page_icon="🧭", layout="wide")

st.title("PathForge AI — Career Intelligence & Gap Engine")
st.caption("Evidence-based skill assessment, deterministic gap scoring, and adaptive learning roadmaps.")

with st.sidebar:
    st.header("Configuration")
    api_key = st.text_input("Gemini API Key", value=os.getenv("GEMINI_API_KEY", ""), type="password")
    target_role = st.selectbox("Target Career Role", list(ROLE_TAXONOMY.keys()))
    hours_per_week = st.slider("Weekly Study Commitment (hrs)", 4, 30, 10)
    github_username = st.text_input("GitHub Username (Optional)")
    uploaded_resume = st.file_uploader("Upload Resume (PDF)", type=["pdf"])
    manual_skills = st.text_area("Additional Skills / Projects", placeholder="e.g. Python, OpenCV, Docker, FastAPI...")
    run_btn = st.button("Analyze Career Readiness", type="primary", use_container_width=True)

if run_btn:
    if not api_key:
        st.error("Please provide a Gemini API key in the sidebar.")
        st.stop()

    resume_text = extract_pdf_text(uploaded_resume) if uploaded_resume else ""
    full_profile = f"{resume_text}\n{manual_skills}".strip()

    if not full_profile and not github_username:
        st.warning("Upload a resume, enter skills, or provide a GitHub username.")
        st.stop()

    with st.spinner("Analyzing profile signals & building personalized roadmap..."):
        gh_data = fetch_github_signals(github_username)
        gap_result = analyze_skill_gap(full_profile, gh_data, target_role)
        plan = generate_ai_plan(api_key, target_role, full_profile, gh_data, gap_result, hours_per_week)

    st.session_state["gh_data"] = gh_data
    st.session_state["gap_result"] = gap_result
    st.session_state["plan"] = plan
    st.session_state["target_role"] = target_role

if "plan" in st.session_state:
    gap = st.session_state["gap_result"]
    plan = st.session_state["plan"]
    gh = st.session_state["gh_data"]

    completed_weeks = sum(
        1 for w in plan.roadmap if st.session_state.get(f"week_done_{w.week}", False)
    )
    projected_boost = round((100 - gap["readiness_score"]) * (completed_weeks / max(len(plan.roadmap), 1)), 1)
    live_score = min(100.0, round(gap["readiness_score"] + projected_boost, 1))

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Career Readiness", f"{live_score}%", delta=f"+{projected_boost}%" if projected_boost else None)
    c2.metric("Matched Core Skills", len(gap["matched"]))
    c3.metric("Critical Skill Gaps", len(gap["missing"]))
    c4.metric("GitHub Repos Scanned", gh["repo_count"])

    st.info(plan.career_summary)

    tab1, tab2, tab3 = st.tabs(["1. Skill Gap Analysis", "2. Actionable Roadmap", "3. Skill Verification Quiz"])

    with tab1:
        col_left, col_right = st.columns([1.2, 1])
        with col_left:
            categories = list(gap["domain_scores"].keys())
            values = list(gap["domain_scores"].values())
            fig = go.Figure(
                data=go.Scatterpolar(
                    r=values + [values[0]],
                    theta=categories + [categories[0]],
                    fill="toself",
                )
            )
            fig.update_layout(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#FAFAFA"),
    polar=dict(
        bgcolor="rgba(255,255,255,0.04)",
        radialaxis=dict(
            visible=True,
            range=[0, 100],
            gridcolor="rgba(255,255,255,0.15)",
            tickfont=dict(color="#A3A8B8"),
        ),
        angularaxis=dict(
            gridcolor="rgba(255,255,255,0.15)",
            linecolor="rgba(255,255,255,0.2)",
        ),
    ),
    showlegend=False,
    height=380,
    margin=dict(l=50, r=50, t=30, b=30),
)

            
            st.plotly_chart(fig, use_container_width=True)

        with col_right:
            st.subheader("Matched Skills")
            if gap["matched"]:
                st.success(", ".join(m["skill"] for m in gap["matched"]))
            else:
                st.write("None detected yet.")

            st.subheader("Priority Missing Skills")
            for m in gap["missing"]:
                st.error(f"**{m['skill']}** — Impact Weight: {m['weight']}%")

            st.subheader("Adjacent Roles to Explore")
            st.write(" • ".join(plan.recommended_roles))

    with tab2:
        st.subheader("4-Week Personalized Learning & Portfolio Plan")
        for week in plan.roadmap:
            with st.expander(f"Week {week.week}: {week.focus_skill} ({week.estimated_hours} hrs)", expanded=True):
                st.checkbox(
                    f"Mark Week {week.week} Complete (updates readiness score)",
                    key=f"week_done_{week.week}",
                )
                st.markdown(f"**Objective:** {week.objective}")
                st.markdown("**Action Steps:**")
                for item in week.action_items:
                    st.markdown(f"- {item}")
                st.markdown(f"**Portfolio Deliverable:** {week.portfolio_project}")

    with tab3:
        st.subheader("Micro-Assessment: Verify Your Skills")
        for idx, q in enumerate(plan.verification_quiz):
            st.markdown(f"**Q{idx + 1} [{q.skill}]:** {q.question}")
            choice = st.radio(
                f"Select answer for Q{idx + 1}",
                q.options,
                index=None,
                key=f"quiz_{idx}",
                label_visibility="collapsed",
            )
            if choice is not None:
                if q.options.index(choice) == q.correct_index:
                    st.success(f"Correct! {q.explanation}")
                else:
                    st.error(f"Incorrect. Correct answer: **{q.options[q.correct_index]}**. {q.explanation}")

st.markdown("---")
feature_col1, feature_col2, feature_col3 = st.columns(3)
with feature_col1:
    st.subheader("1. Multi-Signal Profile")
    st.write("Combines your PDF resume, manual skills, and live GitHub repositories.")
with feature_col2:
    st.subheader("2. Deterministic Gap Score")
    st.write("Benchmarks your profile against weighted role competencies without hallucination.")
with feature_col3:
    st.subheader("3. Adaptive Roadmap & Quiz")
    st.write("Generates a 4-week project plan and micro-assessment to verify readiness.")

if "plan" in st.session_state:
    plan = st.session_state["plan"]
    target_role = st.session_state["target_role"]
    roadmap_md = f"# {target_role} — 4-Week Roadmap\n\n"

    for w in plan.roadmap:
        roadmap_md += f"## Week {w.week}: {w.focus_skill} ({w.estimated_hours} hrs)\n"
        roadmap_md += f"**Objective:** {w.objective}\n\n"
        for item in w.action_items:
            roadmap_md += f"- {item}\n"
        roadmap_md += f"\n**Portfolio Project:** {w.portfolio_project}\n\n"

    st.download_button(
        "Download Roadmap (.md)",
        data=roadmap_md,
        file_name="career_roadmap.md",
        mime="text/markdown",
    )


