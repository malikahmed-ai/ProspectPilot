# ProspectPilot 🚀
### AI-Powered Business Research & Prospect Intelligence

[![Live Demo](https://img.shields.io/badge/Live-Demo-2563eb?style=for-the-badge)](https://prospectpilot-ef3w.netlify.app/)
[![Python](https://img.shields.io/badge/Python-FastAPI-009688?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![React](https://img.shields.io/badge/Frontend-React-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)

**ProspectPilot** is an AI-powered business research application designed to help users analyze business websites, identify potential strengths and opportunities, evaluate prospects, and generate personalized outreach drafts.

The application combines website data extraction, AI-powered analysis, and a modern web interface to turn business website information into structured research insights.

**Live Application:** https://prospectpilot-ef3w.netlify.app/

---

## ✨ Key Features

- **Website Analysis:** Analyze user-submitted business websites.
- **AI-Powered Insights:** Generate structured business research and observations.
- **Opportunity Identification:** Highlight potential business strengths and improvement opportunities.
- **Lead Scoring:** Produce an indicative prospect score based on available website information.
- **Outreach Draft Generation:** Generate personalized outreach message drafts.
- **User Authentication:** Account registration and login.
- **Credit Management:** Track research credits and usage transactions.
- **Research History:** Access previous research records.
- **PDF Reports:** Export research results.
- **Billing Foundation:** Plan management, payment records, and subscription-related functionality.

## 🛠️ Technology Stack

| Area | Technologies |
|---|---|
| Backend | Python, FastAPI |
| Frontend | React, JavaScript, Vite |
| Database | PostgreSQL, SQLAlchemy |
| AI Integration | OpenAI API |
| Authentication | Password hashing, JWT-based authentication |
| Data Validation | Pydantic |
| Testing | Pytest |
| Deployment | Render, Netlify |
| Version Control | Git, GitHub |

## 🏗️ Architecture

```text
                 User
                  |
                  v
          React Frontend
                  |
             REST API
                  |
                  v
            FastAPI Backend
                  |
          +-------+-------+
          |               |
          v               v
     PostgreSQL       OpenAI API
          |               |
          +-------+-------+
                  |
                  v
          Research Results
                  |
                  v
          Frontend Dashboard
```

## ⚙️ Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/malikahmed-ai/ProspectPilot.git
cd ProspectPilot
```

### 2. Set up the Python environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file in the project root.

```env
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=your_model_name
SECRET_KEY=your_secret_key
DATABASE_URL=your_database_url

SAFEPAY_API_KEY=
SAFEPAY_SECRET_KEY=
SAFEPAY_ENV=sandbox
SAFEPAY_WEBHOOK_SECRET=
```

Never commit your `.env` file or expose private credentials.

### 4. Start the backend

```bash
uvicorn app.api:app --reload
```

Backend API:

`http://127.0.0.1:8000`

API documentation (available in local development):

`http://127.0.0.1:8000/docs`

### 5. Start the frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the local frontend URL displayed by Vite.

## 🔐 Security Considerations

The project includes security-focused implementation such as:

- Input validation and request limits.
- Password hashing.
- Authentication-protected endpoints.
- Website URL and network access validation.
- Protection against unsafe redirects and private-network fetching.
- Credit transaction idempotency.
- Sanitized API error responses.
- Production security headers.

Security hardening is ongoing. The project has not undergone an independent penetration test or security certification.

## 💳 Billing Status

The application includes a billing foundation with plans, credit tracking, payment records, and subscription data structures.

**Important:** Live payment processing is not yet enabled. Payment provider production approval and verified webhook integration are pending.

## 🚧 Current Limitations

- AI research quality depends on the information available on the submitted website.
- Lead scores are indicative, not guaranteed predictions of business performance.
- Outreach messages are drafts and require human review.
- Live payment processing is not currently available.

## 🔮 Future Improvements

- Complete payment gateway integration.
- Advanced prospect scoring.
- More comprehensive business intelligence.
- Improved research evaluation and evidence tracking.
- Additional AI-powered research capabilities.
- Enhanced analytics and reporting.

## 👨‍💻 Developer

**Saad Mahboob Ahmed**

Aspiring AI / Machine Learning Engineer

GitHub: [malikahmed-ai](https://github.com/malikahmed-ai)

---

## 📄 License

This project is currently a portfolio project. Licensing terms can be added when a license is selected.
