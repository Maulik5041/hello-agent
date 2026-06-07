# Hello Agent — CSV FAQ Agent

A lightweight internal support tool that lets anyone ask plain-English questions against CSV data files and get clear, data-grounded answers — no SQL, no spreadsheet skills needed.

---

## What problem does this solve?

Support agents and operations staff spend significant time manually scanning CSV files (FAQ sheets, policy documents, product specs) to answer customer questions. This tool eliminates that by placing a conversational AI layer on top of those files. You upload the CSVs, type your question, and the agent finds and returns the exact answer from the data.

The agent is deliberately constrained: it will **only** answer from the data you upload. If the answer is not in the files, it says so clearly instead of guessing.

---

## Architecture

![Architecture diagram](docs/architecture.svg)

See [docs/architecture.svg](docs/architecture.svg) for a detailed visual. The diagram is broken into five layers:

| Layer | What happens |
|---|---|
| **Input** | The user uploads CSV files and types a question in the Streamlit web UI |
| **Orchestration** | `app.py` reads the OpenAI API key from `.env` via `python-dotenv`, then kicks off the flow |
| **Processing** | Each CSV is loaded into a pandas DataFrame; the system prompt is prepared |
| **Agent** | LangChain creates a DataFrame agent that writes and runs Python code against the DataFrames, calling `gpt-4o-mini` via the OpenAI API to understand the question |
| **Output** | The plain-English answer is displayed back in the Streamlit UI |

---

## How it works, step by step

### 1. You upload CSV files
Streamlit's `st.file_uploader` accepts one or multiple `.csv` files. Each file is read by pandas into a DataFrame object held in memory. A preview of the first few rows is shown under each file so you can confirm it loaded correctly.

### 2. The agent is built
`create_pandas_dataframe_agent` from `langchain-experimental` wraps the DataFrame(s) in an agent that has one tool: a Python code executor. When you ask a question, the agent asks `gpt-4o-mini` to write a short pandas code snippet (e.g. `df[df['category'] == 'Returns']['answer'].values[0]`), runs it against the real data, and returns the result.

### 3. The system prompt enforces data-only answers
Before the agent calls the model, a **system prompt** is injected that instructs the model:
- Answer strictly from the CSV data
- Do not use any general world knowledge
- If the answer is not in the data, respond with: *"I could not find this information in the uploaded files."*

This is the most important behavioural guardrail. Without it, the model would freely hallucinate answers from its training data rather than from your files.

### 4. Temperature is set to 0
`temperature=0` makes the model deterministic and factual. It removes creative variation and keeps answers consistent and predictable — exactly what you want for a policy lookup tool.

### 5. The answer is displayed
The agent's final answer string is rendered in the Streamlit page under a bold **Answer** heading, ready to be copied into an email, chat, or phone call script.

---

## Project structure

```
hello-agent/
├── app.py                  # Main Streamlit app — all logic lives here
├── requirements.txt        # Python dependencies
├── .env                    # Your real secrets — never commit this
├── .env.example            # Template showing which variables are needed
├── .gitignore              # Excludes .env, __pycache__, .venv
├── data/                   # Drop your CSV files here
│   ├── ecommerce_faqs.csv
│   ├── credit_card_terms.csv
│   ├── hospital_policy.csv
│   └── saas_docs.csv
└── docs/
    └── architecture.svg    # Visual architecture diagram
```

---

## Setup

### Step 1 — Clone or download the project

Make sure you are inside the `hello-agent/` directory before running any commands.

### Step 2 — Create a virtual environment

The system Python on macOS Sequoia (and many Linux distros) is externally managed, so you must use a virtual environment.

```bash
python3 -m venv .venv
source .venv/bin/activate       # On Windows: .venv\Scripts\activate
```

You will see `(.venv)` at the start of your terminal prompt when the environment is active.

### Step 3 — Install dependencies

```bash
pip install -r requirements.txt
```

This installs: `langchain`, `langchain-openai`, `langchain-experimental`, `openai`, `pandas`, `python-dotenv`, `streamlit`, and `tabulate`.

### Step 4 — Configure your API key

Copy the example environment file:

```bash
cp .env.example .env
```

Open `.env` and replace the placeholder with your real OpenAI API key:

```
OPENAI_API_KEY=sk-...your-key-here...
```

The `.env` file is listed in `.gitignore` so it will never be committed to version control.

### Step 5 — Add your CSV files

Place your CSV files inside the `data/` folder. The app will pick up whichever files you upload through the UI — the `data/` folder is just a convenient place to store them locally before uploading.

---

## Running the app

```bash
streamlit run app.py
```

Streamlit will print a local URL (usually `http://localhost:8501`). Open it in your browser.

---

## Using the app

1. **Upload files** — Click the upload widget and select one or more CSV files from your machine. A preview of each file appears automatically.
2. **Ask a question** — Type your question in plain English in the text box.
3. **Click Ask** — The agent queries the data and displays the answer.

### Example questions to try

| CSV file | Example question |
|---|---|
| ecommerce_faqs.csv | What is the return policy for electronics? |
| ecommerce_faqs.csv | How long does express shipping take? |
| credit_card_terms.csv | What is the cash advance fee? |
| credit_card_terms.csv | Is there a foreign transaction fee? |
| hospital_policy.csv | What are the visiting hours for the ICU? |
| hospital_policy.csv | What insurance plans do you accept? |
| saas_docs.csv | What is the API rate limit for the free plan? |
| saas_docs.csv | What does the Enterprise plan include for support? |

### What happens when the answer is not in the data?

Try asking: *"What is the weather like today?"*

The agent will respond: **"I could not find this information in the uploaded files."**

This is intentional. The system prompt explicitly forbids the model from drawing on its general training knowledge.

---

## Key design decisions

### Why LangChain DataFrame Agent?
The DataFrame agent pattern lets the model "look up" information by generating and executing Python/pandas code rather than trying to memorise or embed the CSV rows. This means it works correctly even for numeric questions (averages, counts) and filtering questions (what are all the policies in category X).

### Why `gpt-4o-mini` and not `gpt-4o`?
This is a warm-up project on simple, structured CSV data. `gpt-4o-mini` is significantly cheaper and faster while being more than capable of reading a pandas DataFrame and returning a value from it. Reserve the more powerful model for tasks that actually need it.

### Why `temperature=0`?
Support tools need to be consistent. Two agents answering the same question should give the same answer. Temperature 0 makes the model greedy and deterministic, eliminating random variation in phrasing or — more importantly — in which row it selects.

### Why a system prompt instead of just asking the question?
Without a system prompt, `gpt-4o-mini` will happily answer questions from its training data even when the CSV contains something different. The system prompt is the contract between you and the model: it defines the rules of the game before the first question is asked.

---

## Extending this project

| Idea | How |
|---|---|
| Add chat history | Use `st.session_state` to store past Q&A pairs and display them above the input |
| Show which row was used | Enable `verbose=True` on the agent and display the intermediate steps |
| Support Excel files | Add `.xlsx` to the uploader's `type` list and use `pd.read_excel()` |
| Deploy to the web | Push to GitHub and connect to Streamlit Community Cloud (free) |
| Add multiple languages | Prepend a translation step before passing the question to the agent |
