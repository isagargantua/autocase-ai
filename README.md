# 🧪 AutoCase AI - Intelligent Test Case Generation Agent

> Convert any User Story into a complete, professional test suite in seconds — powered by 15+ AI models.

![Python](https://img.shields.io/badge/Python-3.11+-blue?style=flat&logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-1.32+-red?style=flat&logo=streamlit)
![Gemini](https://img.shields.io/badge/Google%20Gemini-Free-green?style=flat&logo=google)
![Groq](https://img.shields.io/badge/Groq-Free-orange?style=flat)
![License](https://img.shields.io/badge/License-MIT-purple?style=flat)

---

## 📌 What is AutoCase AI?

**AutoCase AI** is an AI-powered QA agent that takes a software feature description (User Story) as input and automatically generates a complete, structured test suite - including positive, negative, boundary, edge, and regression test cases.

It also analyzes your test cases for automation feasibility and generates ready-to-run **Selenium Java** code using **TestNG** and the **Page Object Model**.

---

## ✨ Features

### 🚀 Test Case Generation
- Generates **10–60 test cases** per story (configurable)
- Supports **5 TC types**: Positive, Negative, Boundary, Edge, Regression
- **Priority filtering**: Generate only High / Medium / Low priority TCs
- **BDD/Gherkin toggle**: Format all steps as Given / When / Then
- **Custom TC ID prefix**: `LOGIN_001`, `PAY_001`, `REG_001`

### 📥 4 Input Modes
| Mode             | Description                                                    |
|------------------|----------------------------------------------------------------|
| ✍️ Type / Paste  | Paste your User Story directly                                 |
| 📁 Upload .txt   | Upload a text file                                             |
| 💬 Plain English | Describe in plain English — AI converts to User Story          |
| 📚 Multi-Story   | Paste multiple stories separated by `---` for batch generation |

### 📊 Story Analysis
- Risk level detection (High / Medium / Low)
- Acceptance Criteria count and individual AC risk mapping
- Suggested TC count based on story complexity
- Key test areas and integration detection

### 📤 7 Export Formats
| Format            | Use Case                                        |
|-------------------|-------------------------------------------------|
| 📊 Excel (Styled) | Color-coded rows, summary sheet, freeze panes   |
| 📄 CSV            | Universal spreadsheet import                    |
| 🔣 JSON           | Developer/tool integration                      |
| 📝 Markdown       | Documentation, GitHub, Confluence               |
| 🟦 Jira CSV       | Direct import via Jira > Import Issues from CSV |
| 🟩 TestRail CSV   | Direct import via TestRail > Import Cases > CSV |
| ☕ Java Files      | Selenium TestNG automation code                 |

### 🤖 Automation Analysis Tab
- Classifies each TC: **Automate / Partial / Manual**
- Detects common pages and repeated actions
- Generates `AutoCaseTestSuite.java` with TestNG `@Test` methods
- Generates `BaseTest.java` with WebDriver lifecycle, helpers, auto-screenshot on failure
- Provides `pom.xml` dependencies and `testng.xml` runner config

### 🤖 15+ AI Models Supported
| Provider      | Models                                                | Cost       |
|---------------|-------------------------------------------------------|------------|
| Google Gemini | Gemini 2.0 Flash, 1.5 Pro, 1.5 Flash                  | Free       |
| Groq          | Llama 3.3 70B, Llama 3.1 8B, Mixtral 8x7B, Gemma 2 9B | Free       |
| OpenAI        | GPT-4o, GPT-4o Mini, GPT-3.5 Turbo                    | Paid       |
| Mistral       | Mistral Large, Mistral Small                          | Free tier  |
| Cohere        | Command R+, Command R                                 | Free trial |

---

## 🗂️ Project Structure

```
autocase-ai/
│
├── app.py              # Main Streamlit UI — orchestrates everything
├── ai_client.py        # Multi-provider AI client (Gemini, Groq, OpenAI, Mistral, Cohere)
├── prompt_engine.py    # All prompt templates and engineering logic
├── parser.py           # Converts raw AI output to pandas DataFrames
├── exporter.py         # Multi-format export (Excel, CSV, JSON, Jira, TestRail, Java)
├── requirements.txt    # Python dependencies
└── README.md           # This file
```

---

## ⚙️ Setup & Installation

### Prerequisites
- Python 3.11 or higher
- pip (Python package manager)
- At least one free API key (Gemini or Groq recommended)

---

### Step 1 - Clone or Download the Project

If using Git:
```bash
git clone https://github.com/yourusername/autocase-ai.git
cd autocase-ai
```

Or just download the ZIP and extract it.

---

### Step 2 - Create a Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate

# On Mac/Linux:
source venv/bin/activate
```

---

### Step 3 - Install Dependencies

```bash
pip install -r requirements.txt
```

---

### Step 4 - Get a Free API Key

**Recommended: Google Gemini (Free, no credit card)**
1. Go to [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)
2. Sign in with Google
3. Click **Create API Key**
4. Copy the key

**Alternative: Groq (Free, generous limits)**
1. Go to [console.groq.com/keys](https://console.groq.com/keys)
2. Sign up (free)
3. Create an API key
4. Copy the key

---

### Step 5 - Run the App

```bash
streamlit run app.py
```

The app will open automatically in your browser at `http://localhost:8501`

---

## 🚀 How to Use

### Basic Flow
```
1. Paste your API key in the sidebar → Click Validate
2. Paste your User Story in the input area
3. Click "🔍 Analyze Story First" (optional but recommended)
4. Configure settings (TC count, types, priority, Gherkin toggle)
5. Click "⚡ Generate Test Cases"
6. Review results → Export in your preferred format
```

### User Story Format (Best Results)
```
Background:
  [Context about the system and users]

User Story:
  As a [role], I want to [goal] so that [benefit]

Acceptance Criteria:
  AC1: [Specific, testable criterion]
  AC2: [Specific, testable criterion]
  AC3: [Specific, testable criterion]

Additional Notes:
  - [Any constraints, dependencies, or non-functional requirements]
```

### Tips for Best Results
- Add at least **4–6 Acceptance Criteria** for targeted TCs
- Use the **Analyze** button first to understand risk level before generating
- For **Jira/TestRail import**: use the dedicated CSV exports, not the generic CSV
- For **Automation**: switch to Gemini 1.5 Pro or GPT-4o for better Java code quality
- Hit quota limits? Switch to **Groq** - completely free with no hard daily limits

---

## 📋 Requirements

```
streamlit>=1.32.0
google-generativeai>=0.5.0
pandas>=2.0.0
openpyxl>=3.1.0
xlsxwriter>=3.1.0
plotly>=5.18.0
python-dotenv>=1.0.0
openai>=1.0.0
cohere>=4.0.0
```

---

## 🔑 API Key Quick Reference

| Provider      | Get Key                                                       | Cost       |
|---------------|---------------------------------------------------------------|------------|
| Google Gemini | [aistudio.google.com](https://aistudio.google.com/app/apikey) | Free       |
| Groq          | [console.groq.com](https://console.groq.com/keys)             | Free       |
| OpenAI        | [platform.openai.com](https://platform.openai.com/api-keys)   | Paid       |
| Mistral       | [console.mistral.ai](https://console.mistral.ai/api-keys)     | Free tier  |
| Cohere        | [dashboard.cohere.com](https://dashboard.cohere.com/api-keys) | Free trial |

---

## 🧠 Architecture

```
User Input (any format)
        ↓
prompt_engine.py  →  Builds structured AI instruction
        ↓
ai_client.py      →  Sends to selected provider, streams response
        ↓
parser.py         →  Converts raw AI output to pandas DataFrame
        ↓
exporter.py       →  Serializes to chosen format
        ↓
app.py            →  Renders UI, manages state, handles downloads
```

---

## ❓ Troubleshooting

| Problem                 | Solution                                                     |
|-------------------------|--------------------------------------------------------------|
| `API Key error`         | Make sure you're using the right key for the selected model  |
| `Quota exceeded`        | Switch to Groq (free, no hard limits) or Gemini 1.5 Flash    |
| `Empty table generated` | Switch output format to JSON and try again                   |
| `Slow generation`       | Normal  AI streams in real time. Flash models are fastest    |
| `Automation tab fails`  | Use Gemini 1.5 Pro or GPT-4o for better structured output    |
| `Missing test types`    | Add more detail / ACs to your User Story                     |
| `ModuleNotFoundError`   | Run `pip install -r requirements.txt` again inside your venv |

---

## 📄 License

This project is licensed under the MIT License.

---

## 👤 Author

**Sagar Prasad**
🔗 [LinkedIn](https://www.linkedin.com/in/sagar-pras/)
🔗 [GitHub](https://github.com/isagargantua)
📧 sagarprasad0098@gmail.com
---

*AutoCase AI - From User Story to Test Suite in seconds.*
