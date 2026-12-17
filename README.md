# AI-IIS — AI-Powered Institutional Intelligence System

**An institutional analytics and decision-support platform for the Institute of Management and Technology (IMT), Enugu, Nigeria.**

AI-IIS is a web-based institutional intelligence prototype designed to transform academic and administrative data into actionable insights. It supports Excel-based data acquisition, academic performance analytics, institutional reporting, predictive analytics, AI-assisted management decision support, and role-based access.

## 1. Project Objectives

- Improve institutional access to reliable academic information.
- Support evidence-based academic and management decisions.
- Monitor student performance and identify students requiring academic attention.
- Analyse departmental, programme and course performance.
- Monitor result submissions, publication status and result coverage.
- Provide AI-assisted institutional reports and question answering.
- Strengthen access control and protection of institutional information.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Web application | Streamlit |
| Database | SQLite |
| Data processing | Pandas |
| Excel integration | OpenPyXL |
| Visualisation | Plotly |
| Machine learning | Scikit-learn |
| AI integration | OpenAI-compatible client via OpenRouter |
| Authentication | PBKDF2-HMAC-SHA256 |
| Configuration | Python dotenv |

## 3. Core Features

### Academic Data Management
- Excel workbook import.
- Institutional reference data management.
- Student, staff, department, programme and course records.
- Academic sessions, registrations, results and result submissions.

### Academic Analytics
- Student academic performance.
- Semester GPA and provisional CGPA.
- Course pass and failure analysis.
- Departmental performance comparisons.
- Academic attention screening.

### Institutional Intelligence
- Executive institutional overview.
- Result-status monitoring.
- Result coverage analysis.
- Missing-result identification.
- Downloadable operational reports.

### Predictive Analytics
- Experimental machine-learning models.
- Student academic-risk screening.
- Predictive analysis based on available academic records.

### AI Decision Support
- Institutional question answering.
- Management report generation.
- Context-aware follow-up questions.
- Optional AI enhancement through OpenRouter.
- Local report fallback when the external AI service is unavailable.

### Authentication and Access Control
- User authentication.
- Secure password hashing.
- Account activation and deactivation.
- Role-based permissions.
- Administrator, management, HOD, data officer and lecturer roles.
- Session-based login and logout.

## 4. User Roles

| Role | Intended access |
|---|---|
| Admin | System administration and all configured permissions |
| Management | Institution-wide management and academic intelligence |
| HOD | Department-oriented workspace |
| Data Officer | Result operations and authorised data management |
| Lecturer | Assigned-course workspace |

**Implementation note:** HOD and lecturer workspaces are currently foundational placeholders. Complete department-level and lecturer-course data isolation, backend permission enforcement and audit logging remain necessary before production deployment.

## 5. Project Structure

```text
ai_iis_phase1/
│
├── app.py
├── create_admin.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
│
├── src/
│   ├── analytics.py
│   ├── auth.py
│   ├── database.py
│   ├── decision_support.py
│   ├── importer.py
│   ├── institutional.py
│   ├── predictive.py
│   └── schema.sql
│
├── scripts/
│   ├── create_demo_workbook.py
│   └── create_template.py
│
├── templates/
│   ├── imt_data_template.xlsx
│   └── imt_demo_data.xlsx
│
└── tests/
    └── Project test scripts
```

The structure above describes the principal project components. Test scripts may remain in the project root in the current version.

## 6. Installation and Setup

### Requirements
- Python 3.11 or newer.
- Git.
- Windows, Linux or macOS.
- Internet connection for optional OpenRouter AI functionality.

### Step 1: Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd ai_iis_phase1
```

### Step 2: Create a virtual environment

```bash
python -m venv .venv
```

On Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Configure environment variables

Create a `.env` file in the project root using `.env.example` as a guide.

```env
OPENROUTER_API_KEY=
OPENROUTER_MODEL=openai/gpt-4o-mini
```

Add your own OpenRouter API key locally if you want AI-enhanced reports.

**Never commit your `.env` file or expose API credentials.**

### Step 5: Initialise the database

```bash
python -c "from src.database import initialize_database; initialize_database()"
```

### Step 6: Create the first administrator

```bash
python create_admin.py
```

Follow the prompts to create an administrator username and password. Use a strong, unique password.

### Step 7: Start the application

```bash
streamlit run app.py
```

Open the local address displayed by Streamlit, normally:

```text
http://localhost:8501
```

## 7. Running Tests

Run the project tests from the root directory:

```bash
python test_auth.py
python test_permissions.py
python tests_phase2.py
python tests_phase4.py
python tests_phase5.py
python test_intent_classifier.py
python test_sanitizer.py
python test_llm_payload.py
```

The OpenRouter connection test may make a live API request and should be run separately when required.

## 8. Data and Privacy

- Use synthetic or properly anonymised records during development and testing.
- Keep database files and institutional workbooks outside the public repository.
- Never publish student names, registration numbers, credentials or private institutional records.
- AI-enhanced reporting applies an evidence sanitisation process before sending information to the external AI provider.
- Aggregate information can still present disclosure risks, particularly for small groups.
- Apply appropriate institutional approval, access restrictions, backup procedures and privacy governance before production deployment.

## 9. Academic Calculation Assumptions

The prototype implements a provisional polytechnic grading model and academic-performance calculations.

The grading bands, GPA/CGPA calculations, repeat-course treatment, carryover handling, score weighting and progression rules must be validated against IMT's currently approved academic regulations before operational use.

Machine-learning outputs are experimental and should not be treated as definitive academic decisions.

## 10. Development Status

AI-IIS has undergone development and testing across the following areas:

1. Database design and Excel data acquisition.
2. Academic analytics.
3. Institutional intelligence dashboard.
4. Experimental predictive analytics.
5. AI-powered institutional decision support.
6. Authentication and foundational role-based access control.

The current implementation is a working institutional intelligence prototype. Further work is required for complete production-grade authorisation, departmental and course-level data isolation, audit trails, deployment hardening, backups and institutional integration.

## 11. Intended Impact

AI-IIS aims to support the transformation of institutional data management from routine record processing into a more intelligent, analytical and evidence-driven approach to institutional administration.

**Developed for the Institute of Management and Technology (IMT), Enugu, Nigeria.by Kenechukwu Onyedika Azubuko**