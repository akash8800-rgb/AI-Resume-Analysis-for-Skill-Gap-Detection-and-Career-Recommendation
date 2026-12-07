# SkillScope AI
## AI Resume Analysis for Skill Gap Detection & Career Recommendation

SkillScope AI is a local Streamlit application that reads PDF/DOCX resumes, extracts skills,
compares them with curated career-role profiles, identifies weighted skill gaps, ranks career
matches, checks resume completeness, and exports reports.

### Current implementation
- PDF and DOCX text extraction with file validation
- 161 canonical skills with aliases across 11 categories
- 15 curated career profiles
- Weighted skill-coverage role ranking; a complete set of required skills scores 100/100
- TF-IDF cosine similarity shown separately and used to break coverage ties
- Core / Important / Supporting skill-gap priorities
- Resume-readiness checks
- Curated role-specific learning roadmaps from the approved project abstract
- Markdown, JSON, and CSV report downloads

**Important:** Scores and rankings are generated locally using dictionary-based skill matching.
TF-IDF similarity is shown as a secondary signal. The application runs locally and does not require an external API key.
Scores are decision-support indicators, not hiring decisions.

## Project structure
```text
SkillScope_AI_Updated/
├── app.py
├── resume_analyzer/
│   ├── __init__.py
│   ├── analyzer.py
│   ├── extractor.py
│   ├── matcher.py
│   ├── models.py
│   ├── quality.py
│   ├── report.py
│   ├── skills.py
│   └── text_utils.py
├── data/
│   ├── roles.json
│   └── skills.json
├── samples/
│   ├── manifest.json
│   └── sample PDF/DOCX resumes
├── tests/
├── .streamlit/config.toml
├── requirements.txt
└── README.md
```

## Windows setup (PowerShell)

Open this folder in VS Code or Antigravity. In the terminal, make sure the current directory
contains `app.py`, `requirements.txt`, `data`, and `resume_analyzer`.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```

These commands deliberately call the virtual environment's Python directly. They avoid PowerShell
script activation and the standalone `pip.exe` launcher, so you do not need to change the machine's
execution policy. If Python 3.12 is not installed, use `py -m venv .venv` instead.

Open the local URL shown in the terminal, usually http://localhost:8501.

## Scoring method

```text
Weighted coverage = sum(weights of matched required skills) / sum(all required weights) × 100
Overall match     = weighted coverage
Role ranking      = overall match descending, then TF-IDF cosine similarity descending
```

Weights are 3 = Core, 2 = Important, and 1 = Supporting; they prioritize the skill-gap list.
TF-IDF similarity is a lexical comparison between detected resume skills and curated role profiles;
it is not a semantic hiring assessment. Scores are decision-support indicators, not hiring decisions.

## Run from VS Code with one click

- Open this folder in VS Code.
- Create the environment and install dependencies once using the Windows setup commands above.
- Open **Run and Debug** and choose **SkillScope AI – Streamlit**; press F5 to launch the app.
- Alternatively, double-click `run_app.bat` from File Explorer.

## Deploy on Streamlit Community Cloud

Community Cloud deploys the app from a GitHub repository; it cannot deploy directly from this
local folder. The app is ready to use `app.py` as its entry point and `requirements.txt` for
dependencies. The `.gitignore` excludes the local virtual environment and local secrets.

1. Push the project files to your GitHub repository. Include `app.py`,
   `requirements.txt`, `resume_analyzer/`, `data/`, and `samples/`. Do not upload `.venv/` or
   `.streamlit/secrets.toml`.
2. Open [share.streamlit.io](https://share.streamlit.io), choose **Create app**, then **Yup, I have
   an app**.
3. Select the repository and branch, set the app file path to `app.py`, and choose **Python 3.12**
   in **Advanced settings**.
4. No Streamlit secrets are required. Click **Deploy** and wait for the build to finish.

The app accepts resumes, which can contain personal information. Choose private app visibility
unless you intend to let anyone access it; a public app allows visitors to upload their own files.

## Sample resumes
Use the sample selector in the sidebar to test the available PDF/DOCX examples, or upload your own
text-based PDF/DOCX (maximum 10 MB). Image-only scanned PDFs are not OCR-processed.
