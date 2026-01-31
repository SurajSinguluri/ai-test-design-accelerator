import streamlit as st
from pathlib import Path
import os
import requests
from dotenv import load_dotenv
import subprocess
import json

from src.exploration.schema import normalize_ui_exploration
from src.exploration.ui_context_filter import filter_ui_context, detect_available_modules
from src.requirements.requirement_parser import parse_requirements, extract_text_from_file
from src.llm.scenario_generator import generate_scenarios
from src.llm.testcase_generator import generate_test_cases
from src.utils.exporter import export_to_excel
import pandas as pd


# -------------------------------------------------
# Page Config
# -------------------------------------------------
st.set_page_config(page_title="ScaleX - AI Test Design v2.1", page_icon="🤖")
st.title("ScaleX - AI Test Design Assistant")
st.caption("v2.1 - Enhanced Discovery & SPA Support")


# -------------------------------------------------
# Session State Init (Step 5–9)
# -------------------------------------------------
if "app_context" not in st.session_state:
    st.session_state.app_context = {}

if "app_explored" not in st.session_state:
    st.session_state.app_explored = False

if "requirements_uploaded" not in st.session_state:
    st.session_state.requirements_uploaded = False

if "requirements_text" not in st.session_state:
    st.session_state.requirements_text = None

if "parsed_requirements" not in st.session_state:
    st.session_state.parsed_requirements = None

if "scenarios" not in st.session_state:
    st.session_state.scenarios = None

if "scenarios_approved" not in st.session_state:
    st.session_state.scenarios_approved = False

if "test_cases" not in st.session_state:
    st.session_state.test_cases = None

if "detected_modules" not in st.session_state:
    st.session_state.detected_modules = []

if "selected_module" not in st.session_state:
    st.session_state.selected_module = None

if "selected_scenarios" not in st.session_state:
    st.session_state.selected_scenarios = []

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "system",
            "content": (
                "You are an AI Test Design Assistant.\n"
                "Generate outputs strictly based on:\n"
                "- Provided requirements\n"
                "- Explored UI context\n"
                "Never assume functionality."
            ),
        },
        {
            "role": "assistant",
            "content": (
                "Hi! 👋\n\n"
                "• **Upload** requirement document (PDF/Docx)\n"
                "• **Explore** application UI with Playwright\n"
                "• **Generate** modular test scenarios and cases"
            ),
        },
    ]


# -------------------------------------------------
# Env Config
# -------------------------------------------------
load_dotenv()
HF_API_TOKEN = os.getenv("HF_API_TOKEN")
HF_MODEL_ID = os.getenv("HF_MODEL_ID")
HF_API_URL = "https://router.huggingface.co/v1/chat/completions"


# -------------------------------------------------
# Sidebar
# -------------------------------------------------
with st.sidebar:
    logo_path = Path("assets/logo.png")
    if logo_path.exists():
        st.image(str(logo_path), width=120)

    st.header("📄 Requirement Document")
    uploaded_file = st.file_uploader(
        "Upload requirement (PDF / DOCX / TXT)",
        type=["pdf", "docx", "txt"],
    )

    if uploaded_file:
        text = extract_text_from_file(uploaded_file, uploaded_file.name)
        st.session_state.requirements_uploaded = True
        st.session_state.requirements_text = text

        # 🔹 STEP 9 — parse requirements
        parsed = parse_requirements(text)
        st.session_state.parsed_requirements = parsed
        st.session_state.app_context["requirements"] = parsed

        st.success(f"✅ {len(parsed)} requirements extracted")

    st.divider()

    st.header("🌐 Application URL")
    app_url = st.text_input("Paste your web app URL here")
    
    with st.expander("🔑 Credentials & Settings (Optional)"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        st.divider()
        headed_mode = st.checkbox("Show Browser (Headed Mode)", help="Watch the AI explore the app in real-time.")

    if st.button("Explore UI"):
        if not app_url:
            st.error("❌ Please enter a URL before exploring.")
        else:
            st.info("🔍 Exploring application UI (this may take a moment)...")
            try:
                cmd = ["python", "src/exploration/mcp_explorer.py", "--url", app_url]
                if username and password:
                    cmd.extend(["--username", username, "--password", password])
                if headed_mode:
                    cmd.append("--debug")
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    check=True
                )

                raw_ui_data = json.loads(result.stdout)
                ui_data = normalize_ui_exploration(raw_ui_data)

                st.session_state.app_context["ui_exploration"] = ui_data
                st.session_state.app_explored = True
                
                # Detect modules
                st.session_state.detected_modules = detect_available_modules(ui_data)

                st.success("✅ Application exploration completed")
                
                # Show element stats
                elements = ui_data.get("ui_elements", {})
                cols = st.columns(3)
                cols[0].metric("Inputs", len(elements.get("inputs", [])))
                cols[1].metric("Buttons", len(elements.get("buttons", [])))
                cols[2].metric("Links", len(elements.get("links", [])))

                st.write(f"Detected **{len(st.session_state.detected_modules)}** modules: {', '.join(st.session_state.detected_modules)}")

            except Exception as e:
                st.error(f"❌ UI exploration failed: {str(e)}")


# -------------------------------------------------
# Render Chat History
# -------------------------------------------------
for msg in st.session_state.messages:
    if msg["role"] == "system":
        continue
    with st.chat_message("assistant" if msg["role"] == "assistant" else "user"):
        st.markdown(msg["content"])


# -------------------------------------------------
# Hugging Face Chat Call
# -------------------------------------------------
def call_hf_chat(messages):
    headers = {
        "Authorization": f"Bearer {HF_API_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": HF_MODEL_ID,
        "messages": messages,
        "temperature": 0.3,
        "max_tokens": 700,
    }
    response = requests.post(HF_API_URL, headers=headers, json=payload, timeout=90)
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]


# -------------------------------------------------
# Chat Input (STRICT GATING)
# -------------------------------------------------
user_input = st.chat_input("Generate test scenarios for Login module")

if user_input:

    if not st.session_state.requirements_uploaded:
        st.warning("⚠️ Upload requirement document first.")
        st.stop()

    if not st.session_state.app_explored:
        st.warning("⚠️ Explore application UI first.")
        st.stop()

    st.session_state.messages.append({"role": "user", "content": user_input})

    if "scenario" in user_input.lower():

        # 🔹 STEP 8 — Filter UI context
        filtered_ui_context = filter_ui_context(
            st.session_state.app_context["ui_exploration"],
            user_input
        )

        scenarios = generate_scenarios(
            call_llm=call_hf_chat,
            ui_context=filtered_ui_context,
            module_name=user_input
        )

        st.session_state.scenarios = scenarios
        st.session_state.scenarios_approved = False
        st.session_state.selected_scenarios = []

        with st.chat_message("assistant"):
            st.markdown("### 📋 Generated Test Scenarios")
            st.markdown(scenarios)

    else:
        st.warning("Ask explicitly for test scenarios.")


# -------------------------------------------------
# Module & Scenario Selection (NEW)
# -------------------------------------------------
if st.session_state.app_explored:
    st.divider()
    st.subheader("🛠️ Module Selection")
    st.session_state.selected_module = st.selectbox(
        "Select the module to test:",
        st.session_state.detected_modules,
        index=0 if st.session_state.detected_modules else None
    )

if st.session_state.scenarios:
    st.divider()
    st.subheader("✅ Select Scenarios for Generation")
    
    # Parse scenarios into a list (assuming numbered list from LLM)
    scenario_list = [s.strip() for s in st.session_state.scenarios.split('\n') if s.strip() and (s.strip()[0].isdigit() or s.strip().startswith('-'))]
    
    if not scenario_list: # Fallback if parsing fails
        scenario_list = [st.session_state.scenarios]

    selected = []
    for i, s in enumerate(scenario_list):
        if st.checkbox(s, key=f"check_{i}_{s[:30]}"):
            selected.append(s)
    
    st.session_state.selected_scenarios = selected

    if st.button("👍 Confirm Selections"):
        if not selected:
            st.warning("Please select at least one scenario.")
        else:
            st.session_state.scenarios_approved = True
            st.success(f"Approved {len(selected)} scenarios.")


# -------------------------------------------------
# Test Case Generation
# -------------------------------------------------
if st.session_state.scenarios_approved:

    st.divider()
    st.subheader("🧪 Test Case Generation")

    if st.button("🚀 Generate Test Cases"):

        filtered_ui_context = filter_ui_context(
            st.session_state.app_context["ui_exploration"],
            st.session_state.selected_module or user_input or "general"
        )

        test_cases = generate_test_cases(
            call_llm=call_hf_chat,
            ui_context=filtered_ui_context,
            scenarios=st.session_state.selected_scenarios
        )

        st.session_state.test_cases = test_cases

        with st.chat_message("assistant"):
            st.markdown("## 🧪 Generated Test Cases")
            st.markdown(test_cases)
            
            # Export to Excel
            excel_data = export_to_excel(test_cases)
            st.download_button(
                label="📥 Export to Excel",
                data=excel_data,
                file_name=f"test_cases_{st.session_state.selected_module or 'export'}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

st.write("---")
# End of Application
