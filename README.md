# ScaleX: AI Test Design Assistant 🤖

ScaleX is an intelligent, context-aware test case generator that bridges the gap between static requirements and dynamic web applications. By leveraging the **Model Context Protocol (MCP)** philosophy, ScaleX grounds LLM-generated test cases in the actual UI metadata of your application.

## 🚀 Key Features

- **Multi-Format Requirement Parsing**: Extract requirements directly from **PDF**, **Word (.docx)**, and **TXT** files.
- **Deep UI Discovery**: A Playwright-powered explorer that crawls your app (including authenticated areas) to harvest DOM elements, page titles, and URL structures.
- **Contextual Grounding**: Generates test cases that use *actual* element IDs and placeholders, drastically reducing AI hallucinations.
- **Granular Control**: Select specific modules and approve individual scenarios before generating full test cases.
- **Professional Export**: Download your final test suite as a structured **Excel (.xlsx)** file ready for your QA management tool.
- **Headed/Debug Mode**: Watch the AI explore your application in a visible browser window in real-time.

---

## 🏗️ Project Architecture

```text
ScaleX/
├── app.py                # Streamlit Orchestrator (Frontend & State)
├── requirements.txt      # Python Dependencies
├── .env                  # API Configurations (HF_API_TOKEN)
├── assets/               # Branding and UI Assets
└── src/
    ├── exploration/      # Playwright browser automation & UI mapping
    ├── llm/              # Prompt templates & test generation logic
    ├── requirements/     # PDF/Docx text extraction utilities
    ├── traceability/     # Heuristic requirement-to-test mapping
    └── utils/            # Excel export and helper functions
```

---

## 🛠️ Setup Instructions

### 1. Prerequisites
- Python 3.10+
- [Conda](https://docs.conda.io/en/latest/) or `venv` (recommended)

### 2. Installation
Clone the repository and install dependencies:
```bash
pip install -r requirements.txt
playwright install chromium
```

### 3. Environment Variables
Create a `.env` file in the root directory and add your Hugging Face API token:
```text
HF_API_TOKEN=your_huggingface_token_here
```

### 4. Run the Application
```bash
streamlit run app.py
```

---

## 📖 How to Use

1. **Upload Requirements**: Use the sidebar to upload your functional specification or requirement document.
2. **Explore UI**: 
   - Enter your application URL.
   - (Optional) Provide credentials if the app is behind a login.
   - Click **Explore UI** (Toggle "Headed Mode" to watch the process).
3. **Select Module**: Choose the specific module (e.g., Dashboard, Login) you wish to design tests for.
4. **Generate & Refine**: 
   - Ask the assistant to "Generate scenarios".
   - Use the **Checkboxes** to select the scenarios you approve of.
5. **Export**: Generate the final test cases and click **Export to Excel**.

---

## 🛡️ Privacy & Safety
ScaleX extracts UI metadata (button names, input IDs) to provide context. It does **not** store sensitive data or credentials beyond the local session. Headed mode is provided for transparency so you can monitor exactly what the system is "seeing".
