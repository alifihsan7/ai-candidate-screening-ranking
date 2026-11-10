# AI Candidate Screening & Ranking

> **Enterprise-grade candidate evaluation & scoring platform** implementing structured form-first screening, 4-dimensional weighted assessment, semantic campus tiering, and ethical AI guardrails with Human-in-the-Loop decision governance.

---

## 🏛️ System Architecture & Workflow

The platform transitions away from brittle raw-PDF parsing to an **applicant-verified structured form pipeline**, ensuring deterministic, fair, and high-fidelity candidate evaluations:

```
[Candidate CV Upload (PDF/Word)]
               │
               ▼
   [Data Extraction Parser] 
   (Personal Data, Education, Experience, Skills, Languages)
               │
               ▼
 [Candidate Review & Correction] ──► (Candidate edits/confirms data before submission)
               │
               ▼
[Structured Candidate Form Submission]
               │
               ▼
 [Anti-Bias & Privacy Sanitizer] ──► (Strips Age, Gender, Religion, Contacts, Socials)
               │
               ▼
 [AI Evaluation Engine (TypeSafe)]
   ├── Keahlian & Kompetensi (40%)
   ├── Pengalaman Kerja (35%)
   ├── Pendidikan, IPK & Campus Tier (15%)
   └── Preferensi & Kondisi Kerja (10%)
               │
               ▼
     [Structured Score Dossier]
   ├── Final Score (0–100)
   ├── 4 Sub-Scores
   ├── Executive Summary
   ├── Kelebihan (Key Strengths)
   └── Kekurangan (Key Weaknesses)
               │
               ▼
     [Recruiter Workbench] ───────► (HR filters by score band & drives manual stage progression)
```

---

## ⚖️ Evaluation Rubric & Default Weights

The scoring engine evaluates candidates against position requirements using a 4-dimensional criteria matrix totaling 100%:

| Dimension | Default Weight | Assessment Scope |
| :--- | :---: | :--- |
| **Keahlian & Kompetensi** | **40%** | Alignment of technical skills, soft skills, and language proficiencies (including TOEFL/IELTS/TOEIC certifications) against position key qualifications. |
| **Pengalaman Kerja** | **35%** | Relevance, scope, duration, and depth of work experience. For fresh graduates applying to junior roles, evaluated based on demonstrated potential and relevant project portfolios. |
| **Pendidikan & IPK** | **15%** | Degree level, GPA relative to minimum requirement, major relevance, and semantic matching against Tier 1–3 target universities. |
| **Preferensi & Kondisi Kerja** | **10%** | Expected salary match against budget bracket, candidate domicile vs. work model (WFO/Hybrid/Remote), and relocation readiness. |

*Weights are fully configurable per job vacancy by HR administrators while maintaining a strict 100% total sum constraint.*

---

## 🎓 Campus Tiering & Semantic Matching

1. **Semantic University Resolution:** The system normalizes and maps candidate institution names and common acronyms (e.g., `"UI"` ➔ `"Universitas Indonesia"`, `"ITB"` ➔ `"Institut Teknologi Bandung"`) against master institutional registries.
2. **Tier-Based Scoring (Tiers 1–3):** Tier 1 institutions receive maximum weight for the campus component, followed by Tier 2 and Tier 3. Unlisted accredited institutions receive a fair baseline score, ensuring candidates are evaluated objectively on degree level and GPA.
3. **Graceful Zero-Weight Fallback:** If HR leaves the university tier configuration blank, the campus factor is automatically neutralized (0% influence) to prevent geographical bias.

---

## 🛡️ Ethical AI & Bias Mitigation Guardrails

- **Zero Demographic Bias:** Personal demographic attributes (date of birth, age, gender, marital status, religion) and personal identifiers (phone, email, social media URLs) are strictly quarantined and never fed into AI evaluation prompts.
- **Zero Automated Knockout:** The AI engine **never** rejects a candidate automatically. Score thresholds are strictly visual aids for HR prioritization:
  - 🟢 **Tinggi (High Fit):** Score $\ge 80$
  - 🟡 **Sedang (Moderate Fit):** Score $50 - 79$
  - 🔴 **Rendah (Low Fit):** Score $< 50$
- **Recruiter Governance:** Final stage progression (*Seleksi ➔ Asesmen ➔ Interview ➔ SPK / Ditolak*) is 100% governed by human recruiters.

---

## 🔀 Multi-Position Program Evaluation

For multi-role application programs (e.g., Management Trainee, Multi-Track Openings):
- Candidates can be evaluated across multiple positions concurrently.
- If candidate priority preferences are set, the primary score reflects Option 1 while Option 2 retains an audit score.
- If a position option is not explicitly processed by the AI evaluator, an automatic mathematical fallback of **85% of the primary score** (rounded) is applied according to policy.

---

## 🚀 Technology Stack

- **Backend:** FastAPI, Python 3.12, Pydantic v2
- **Frontend:** React 19, TypeScript, Tailwind CSS, Vite (Clean tactile surfaces, WCAG AAA contrast, zero AI gradients)
- **Testing & Verification:** Pytest (Unit & Integration, 29 tests), Playwright (E2E Headless Browser Automation, 4 suites)
- **Document & Ingestion:** Multi-format parser (`pypdf`, `pymupdf`, `python-docx`) with draft form extraction mapping
- **Architecture:** Decoupled, modular, form-first, and privacy-preserving PII quarantine

---

## 🧪 Testing & Execution

### 1. Run Unit & Integration Tests (Backend & Domain)
```bash
pytest -v tests/
```

### 2. Run End-to-End Browser Tests (Playwright)
```bash
# In frontend directory
npx playwright test
```

### 3. Run Application Server (Single-Port Production Parity)
```bash
python scripts/run_server.py
# Server active at http://127.0.0.1:8000
# - Applicant Portal & HR Dashboard: http://127.0.0.1:8000/
# - Interactive Swagger API Docs: http://127.0.0.1:8000/docs
# - Health Endpoint: http://127.0.0.1:8000/health
```
