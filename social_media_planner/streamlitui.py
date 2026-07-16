import sys
import re
import os
import json
import uuid

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from dotenv import load_dotenv
import streamlit as st

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

load_dotenv()

AGENTCORE_RUNTIME_ARN = os.getenv("AGENTCORE_RUNTIME_ARN")
AWS_REGION_NAME = os.getenv("AWS_REGION_NAME", "us-west-2")

st.set_page_config(page_title="AI Social Media Content Planner", page_icon="📱", layout="centered")

# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@600;700&family=Inter:wght@400;500;600&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.hero-title {
    font-family: 'Poppins', sans-serif;
    background: linear-gradient(90deg, #6366f1, #a855f7, #ec4899);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-size: 2.6rem;
    font-weight: 700;
    text-align: center;
    margin-bottom: 0.2rem;
}
.hero-subtitle {
    text-align: center;
    opacity: 0.75;
    font-size: 1.05rem;
    margin-bottom: 1.75rem;
}
.step-row {
    display: flex;
    justify-content: center;
    gap: 2.5rem;
    margin-bottom: 2rem;
    flex-wrap: wrap;
}
.step-item {
    text-align: center;
    font-size: 0.85rem;
    opacity: 0.8;
    max-width: 140px;
}
.step-item .step-icon {
    font-size: 1.6rem;
    display: block;
    margin-bottom: 0.25rem;
}
.tag-pill {
    display: inline-block;
    background: rgba(99, 102, 241, 0.14);
    color: #818cf8;
    padding: 2px 11px;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    margin: 2px 5px 2px 0;
}
.day-badge {
    display: inline-block;
    background: linear-gradient(90deg, #6366f1, #ec4899);
    color: white;
    padding: 2px 12px;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
    margin-bottom: 0.5rem;
}
.week-heading {
    font-family: 'Poppins', sans-serif;
    font-weight: 700;
    font-size: 1.3rem;
    margin: 1.75rem 0 0.75rem 0;
    padding-bottom: 0.35rem;
    border-bottom: 2px solid rgba(99, 102, 241, 0.25);
}
.sidebar-card {
    padding: 0.85rem 1rem;
    border-radius: 12px;
    margin: 0.5rem 0;
    background: rgba(99, 102, 241, 0.08);
    border: 1px solid rgba(99, 102, 241, 0.18);
}
.sidebar-card .title {
    font-weight: 600;
    font-size: 0.92rem;
    margin: 0 0 0.15rem 0;
}
.sidebar-card .desc {
    font-size: 0.8rem;
    opacity: 0.75;
    margin: 0;
}
div.stButton > button[kind="primary"] {
    background: linear-gradient(90deg, #6366f1, #ec4899);
    border: none;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Hero
# ---------------------------------------------------------------------------
st.markdown('<div class="hero-title">📱 AI Social Media Content Planner</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-subtitle">Turn any niche into a ready-to-post content calendar — researched, written, and scheduled by AI.</div>', unsafe_allow_html=True)

st.markdown("""
<div class="step-row">
    <div class="step-item"><span class="step-icon">🔍</span>1. Research trends &amp; hashtags</div>
    <div class="step-item"><span class="step-icon">🗓️</span>2. Draft a content calendar</div>
    <div class="step-item"><span class="step-icon">🚀</span>3. Download &amp; post</div>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Input
# ---------------------------------------------------------------------------
NICHE_ICONS = {
    "Fashion": "👗",
    "Fitness": "💪",
    "Technology": "💻",
    "Food": "🍔",
    "Beauty": "💄",
    "Travel": "✈️",
}

def _apply_niche_pick():
    picked = st.session_state.get("niche_pills")
    if picked:
        st.session_state["topic_input"] = picked

st.pills(
    "Quick pick a niche",
    options=list(NICHE_ICONS.keys()),
    format_func=lambda opt: f"{NICHE_ICONS.get(opt, '')} {opt}",
    key="niche_pills",
    on_change=_apply_niche_pick,
)

topic = st.text_input(
    "Content niche / topic",
    key="topic_input",
    placeholder="e.g., Sustainable Fashion, Fitness, SaaS Marketing",
    help="Enter any niche, brand, or topic you'd like content ideas for!",
)

generate_clicked = st.button("🚀 Generate Content Calendar", type="primary", use_container_width=True)

# ---------------------------------------------------------------------------
# Parsing helper — turns the crew's markdown output into structured cards
# ---------------------------------------------------------------------------
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def parse_content_plan(md_text: str):
    weeks = []
    current_week = None
    current_day = None

    for raw_line in md_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        week_match = re.match(r"^#{1,4}\s*.*?(Week\s*\d+)", line, re.IGNORECASE)
        if week_match:
            current_week = {"title": week_match.group(1), "days": []}
            weeks.append(current_week)
            current_day = None
            continue

        day_name = next(
            (wd for wd in WEEKDAYS if re.match(rf"^#{{0,4}}\s*\**{wd}\**\s*$", line, re.IGNORECASE)),
            None,
        )
        if day_name:
            if current_week is None:
                current_week = {"title": "Content Plan", "days": []}
                weeks.append(current_week)
            current_day = {"day": day_name, "fields": {}}
            current_week["days"].append(current_day)
            continue

        field_match = re.match(r"^[-*]?\s*\*\*(.+?)\*\*:?\s*(.*)$", line)
        if field_match:
            key = field_match.group(1).strip().lower()
            value = field_match.group(2).strip()
            if not value:
                continue
            if current_week is None:
                current_week = {"title": "Content Plan", "days": []}
                weeks.append(current_week)
            # No explicit day header seen (e.g. plan uses "Date" instead of weekday
            # names) — start a new card whenever a field repeats, since that marks
            # the start of the next entry.
            if current_day is None or key in current_day["fields"]:
                current_day = {"day": f"Day {len(current_week['days']) + 1}", "fields": {}}
                current_week["days"].append(current_day)
            current_day["fields"][key] = value

    return weeks


def render_content_plan(md_text: str, topic_label: str):
    weeks = parse_content_plan(md_text)
    total_days = sum(len(w["days"]) for w in weeks)

    if total_days < 2:
        st.markdown(md_text)
        return

    for week in weeks:
        st.markdown(f'<div class="week-heading">🗓️ {week["title"]}</div>', unsafe_allow_html=True)
        cols = st.columns(min(3, len(week["days"])) or 1)
        for i, day in enumerate(week["days"]):
            with cols[i % len(cols)]:
                with st.container(border=True):
                    label = day["day"]
                    if label.startswith("Day ") and day["fields"].get("date"):
                        label = day["fields"]["date"]
                    st.markdown(f'<span class="day-badge">📅 {label}</span>', unsafe_allow_html=True)

                    idea = day["fields"].get("post idea")
                    if idea:
                        st.markdown(f"**{idea}**")

                    caption = day["fields"].get("caption")
                    if caption:
                        st.code(caption, language=None, wrap_lines=True)

                    hashtags = day["fields"].get("hashtags")
                    if hashtags:
                        tags = [t.strip() for t in re.split(r"[,\s]+", hashtags) if t.strip().startswith("#")]
                        if tags:
                            st.markdown(" ".join(f'<span class="tag-pill">{t}</span>' for t in tags), unsafe_allow_html=True)

                    posting_time = day["fields"].get("posting time") or day["fields"].get("suggested posting time")
                    if posting_time:
                        st.caption(f"⏰ {posting_time}")

    with st.expander("View raw markdown"):
        st.markdown(md_text)


# ---------------------------------------------------------------------------
# Call the deployed AgentCore Runtime directly (bypasses API Gateway's fixed
# ~29s integration timeout, which a multi-minute crew run always exceeds).
# ---------------------------------------------------------------------------
def extract_report(response_data):
    """Unwrap invoke_agent_runtime's response down to the plain markdown plan.

    agent_invocation() in crew.py returns {"result": result.raw} on success
    or {"error": "..."} on failure - no extra wrapping layer here since this
    calls the Runtime directly rather than through the old Lambda/API Gateway
    proxy, which used to add its own {statusCode, headers, body} envelope.
    """
    if isinstance(response_data, dict):
        if "error" in response_data:
            raise RuntimeError(response_data["error"])
        if "result" in response_data:
            return response_data["result"]
    return json.dumps(response_data, indent=2)


if generate_clicked and topic:
    if not AGENTCORE_RUNTIME_ARN:
        st.error("❌ AGENTCORE_RUNTIME_ARN is not set in .env")
    else:
        progress_bar = st.progress(20)
        status_placeholder = st.empty()
        status_placeholder.markdown("**🚀 Calling the deployed AgentCore Runtime...**")

        try:
            client = boto3.client(
                "bedrock-agentcore",
                region_name=AWS_REGION_NAME,
                config=Config(read_timeout=600, connect_timeout=10),
            )
            response = client.invoke_agent_runtime(
                agentRuntimeArn=AGENTCORE_RUNTIME_ARN,
                runtimeSessionId=str(uuid.uuid4()),
                payload=json.dumps({"topic": topic}),
            )
            response_data = json.loads(response["response"].read())

            progress_bar.progress(100)
            status_placeholder.markdown("**✅ Complete!**")

            report_content = extract_report(response_data)

            st.success(f"🎉 Your {topic} content plan is ready!")
            st.markdown(f"## 🗺️ Your {topic} Content Calendar")
            render_content_plan(report_content, topic)

            st.download_button(
                label="💾 Download Your Plan",
                data=report_content,
                file_name=f"{topic}_content_plan.md",
                mime="text/markdown",
                use_container_width=True,
            )

        except ClientError as e:
            st.error(f"❌ Could not reach the AgentCore Runtime: {str(e)}")
        except Exception as e:
            st.error(f"❌ An error occurred: {str(e)}")

elif generate_clicked:
    st.warning("⚠️ Please enter a topic to start planning!")

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🌟 What This App Does")

    features = [
        ("🔍", "Research trends", "Finds trending topics and hidden content angles"),
        ("🗓️", "Build content calendars", "Plans your posts and schedule"),
        ("✍️", "Draft captions", "Suggests ready-to-use captions and hooks"),
        ("#️⃣", "Recommend hashtags", "Surfaces relevant, high-reach hashtags"),
    ]

    for icon, title, desc in features:
        st.markdown(f"""
        <div class="sidebar-card">
            <p class="title">{icon} {title}</p>
            <p class="desc">{desc}</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 📊 Stats")
    c1, c2 = st.columns(2)
    c1.metric("Content Plans", "1000+")
    c2.metric("Creators", "500+")
