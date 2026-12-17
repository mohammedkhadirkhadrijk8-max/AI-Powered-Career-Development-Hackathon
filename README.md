# PathForge AI — AI-Powered Career Development Hackathon

For a code walkthrough, start with the [role definitions](roles_db.py), follow the [matching logic](engine.py), and see how the [Streamlit app](app.py) displays the results.

PathForge AI is an interactive career-intelligence application built with Streamlit. It compares a person's resume, manual skills, and public GitHub activity with weighted skills for a selected career role, then produces a personalized four-week learning plan and short skill quiz.

## Project status

- Application name: **PathForge AI — Career Intelligence & Gap Engine**
- Framework: Streamlit
- AI provider: Google Gemini
- Current target roles:
  - AI / ML Engineer
  - Full Stack Developer
  - Data Scientist
- The project is published at:
  - https://github.com/mohammedkhadirkhadrijk8-max/AI-Powered-Career-Development-Hackathon

## What this app does

### Simple explanation

Think of PathForge AI as a career coach that compares where you are with where you want to go.

1. You select a target job.
2. You upload a PDF resume, enter skills, or provide a GitHub username.
3. The app identifies skills you appear to have and skills you may still need.
4. It calculates a readiness percentage.
5. Gemini creates a four-week study and portfolio plan.
6. The app gives you small quiz questions to verify your knowledge.
7. You can download the learning plan as a Markdown file.

### Advanced explanation

The application combines deterministic profile analysis with generative planning:

- PDF resume text is extracted locally with `pypdf`.
- GitHub repository metadata is retrieved through the public GitHub REST API.
- Resume text, GitHub languages, and GitHub topics are combined into one searchable profile.
- `roles_db.py` provides the weighted role taxonomy and domain mappings.
- `engine.py` uses regular-expression, whole-word matching to calculate deterministic skill matches and domain scores.
- Google Gemini receives the verified matched skills, missing skills, GitHub signals, and resume excerpt.
- Pydantic models validate Gemini's generated career summary, adjacent roles, roadmap, and quiz.
- Streamlit stores the analysis in `st.session_state` so results remain visible while users interact with checkboxes and quiz controls.

The generated readiness plan is a projection. Completing roadmap weeks increases the displayed live score toward 100 percent, but this does not replace real assessments or interviews.

## Analysis pipeline

```text
User input
  -> PDF text extraction and/or manual skill entry
  -> Optional GitHub repository lookup
  -> Merge profile data into a single text corpus
  -> Match profile terms against target-role skills
  -> Calculate weighted readiness and domain scores
  -> Send evidence to Gemini
  -> Validate structured AI output with Pydantic
  -> Display metrics, radar chart, roadmap, quiz, and download
```

## Project files

### `app.py`

This is the Streamlit user interface and application orchestration layer.

- Loads environment variables.
- Configures the page title, icon, and wide layout.
- Creates the sidebar inputs:
  - Gemini API key
  - Target role
  - Weekly study commitment
  - GitHub username
  - PDF resume
  - Additional skills and projects
- Requires at least one profile signal before analysis.
- Calls the extraction, GitHub, gap-analysis, and Gemini functions.
- Stores the result in Streamlit session state.
- Displays readiness metrics, matched skills, missing skills, adjacent roles, and GitHub repository count.
- Creates a polar/radar chart for domain scores.
- Shows a week-by-week expandable learning roadmap.
- Lets the user mark roadmap weeks complete and adjusts the projected live readiness score.
- Provides a multiple-choice verification quiz.
- Builds and downloads a Markdown roadmap.

### `engine.py`

This is the core application logic.

- `extract_pdf_text()` reads pages from an uploaded PDF and joins extracted text.
- `fetch_github_signals()` retrieves up to 30 recently updated public repositories for a username.
- It extracts programming languages and repository topics.
- It returns an empty signal set when the username is missing or GitHub cannot be reached.
- `analyze_skill_gap()` compares profile evidence against a role's weighted core skills.
- Skills separated by `/` or `&` are matched using whole-word regular expressions.
- `earned_weight / total_weight` determines the readiness percentage.
- Missing skills are sorted by impact weight.
- Domain scores are calculated by the percentage of listed domain skills found.
- Pydantic classes define the validated output structure:
  - `RoadmapWeek`
  - `QuizQuestion`
  - `CareerPlan`
- `generate_ai_plan()` builds the Gemini prompt and requests structured JSON.
- The generated plan is parsed and validated as a `CareerPlan`.

### `roles_db.py`

This file is the role knowledge base.

Each role contains:

- `core_skills`: skills used to calculate readiness, including percentage weights.
- `domains`: domain categories and representative skills used for radar-chart scores.

The role database makes the scoring deterministic and consistent. Gemini can personalize the explanation and action plan, but it does not invent the initial score or skill-gap weights.

### `requirements.txt`

Lists the Python packages required by the app:

- `streamlit`
- `google-genai`
- `pypdf`
- `plotly`
- `requests`
- `pydantic`
- `python-dotenv`

### `.gitignore`

Prevents local and temporary files from being committed, including:

- `.env`
- `__pycache__/`
- `.py[cod]`

The `.env` file is intentionally not pushed because it can contain a private Gemini API key.

## How to run locally

### 1. Clone the repository

```bash
git clone https://github.com/mohammedkhadirkhadrijk8-max/AI-Powered-Career-Development-Hackathon.git
cd AI-Powered-Career-Development-Hackathon
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python3 -m pip install -r requirements.txt
```

### 4. Configure your Gemini API key

Create a local `.env` file:

```text
GEMINI_API_KEY=your_api_key_here
```

Never commit `.env` or publish the API key in source code or screenshots.

### 5. Start the app

```bash
python3 -m streamlit run app.py
```

Open the local URL printed by Streamlit, usually `http://localhost:8501`.

## How to use the app

1. Enter a Gemini API key in the sidebar or use `GEMINI_API_KEY` from `.env`.
2. Select an intended career role.
3. Choose weekly study availability.
4. Optionally enter a GitHub username.
5. Upload a PDF resume and/or enter relevant skills and projects.
6. Select **Analyze Career Readiness**.
7. Review:
   - Career readiness
   - Matched and missing skills
   - Domain radar chart
   - Adjacent roles
   - Personalized four-week plan
   - Verification quiz
8. Mark completed weeks to update the projected readiness score.
9. Download the roadmap as `career_roadmap.md`.

## Work completed on 28 November 2026

### 1. Project source was prepared

The main application source and supporting Python files were inspected:

- `app.py`
- `engine.py`
- `roles_db.py`
- `requirements.txt`

The root of the project was initialized as a Git repository because no `.git` repository previously existed in that folder.

### 2. A syntax fix was applied

The roadmap Markdown and download button in `app.py` were moved inside a state check.

Before the fix, the code could try to build or read `plan` and `target_role` immediately after page startup, before an analysis had been completed. This could create undefined-variable or missing-session-state errors.

After the fix:

- `plan` and `target_role` are read only when an analysis exists in `st.session_state`.
- The initial Streamlit page can load without forcing a prior analysis.
- The download button appears only when roadmap data is available.

### 3. Git and repository safety were configured

The repository received:

- A `.gitignore` file
- Removal of the local environment file from Git staging
- Python cache-file exclusions
- A normalized `requirements.txt` filename
- A clean initial application commit

The private environment data was kept local and not committed.

### 4. Git repository initialization and publishing

The project was initialized on branch `main`, and these commits were created:

1. `559cbac` — initial application commit
2. `d58269e` — merge of the existing GitHub README with the application history

The remote was configured as:

```text
https://github.com/mohammedkhadirkhadrijk8-max/AI-Powered-Career-Development-Hackathon.git
```

The project was pushed successfully to the `main` branch.

### 5. Runtime validation

Python syntax validation was run with:

```bash
python3 -m py_compile app.py engine.py roles_db.py
```

This produced no syntax errors.

The application was also started with Streamlit on a local validation port, and its health endpoint responded with `ok`.

## Git workflow

For normal project updates:

```bash
git add -A
git commit -m "Short description of the change"
git push origin main
```

Before pushing, verify:

```bash
git status
git diff --stat
git diff
```

Do not commit:

- API keys
- `.env`
- Passwords
- Personal credentials
- Generated cache folders
- Local virtual environments

## Documentation rule for every future push

Every push must update this README or equivalent project documentation with a detailed explanation of exactly what changed.

The update must include:

1. A simple explanation that a non-technical reader can understand.
2. An advanced/technical explanation of implementation details.
3. Every changed file and why it changed.
4. The problem that was encountered.
5. The fix or implementation added.
6. Tests or validation performed.
7. Potential behavior changes.
8. The Git commit hash or commit summary after pushing.
9. The branch and repository destination.
10. Any remaining limitations or follow-up work.

This rule ensures that anyone reviewing the repository can understand the purpose and technical result of every update without relying only on commit names.
