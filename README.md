<div align="center">

# CoviScope

**Global COVID-19 Analytics & Intelligence — an interactive web application for exploring, managing and analysing COVID-19 country-level data.**

[![Python](https://img.shields.io/badge/python-3.14-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/built%20with-Streamlit-ff4b4b.svg)](https://streamlit.io/)

[Live App](https://coviscope.streamlit.app/) · [GitHub Repository](https://github.com/vershaa163/M01125732_CST1510_CW2)

<!-- TODO: Add the demonstration video link and uncomment the screenshot after uploading it. -->
<!-- <img src="docs/screenshot-dashboard.png" alt="Dashboard screenshot" width="800"> -->

</div>

---

## About

CoviScope makes country-level COVID-19 statistics easier to explore through interactive visualisations, searchable records and natural-language questions. It is intended for students, researchers and users preparing reports or articles about COVID-19 data. The original dataset contains 231 records obtained from the [disease.sh countries API](https://disease.sh/v3/covid-19/countries), with six fields: country, continent, cases, deaths, population and active cases.

## Features

- **Secure login** – registration, sign-in, session-based access and bcrypt-hashed passwords.
- **Data Explorer** – search, sort and export filtered records as CSV.
- **Analytics Dashboard** – interactive filters, summary metrics and charts for comparing countries and continents.
- **Data Management** – create, read, update and delete SQLite records, with duplicate-country validation.
- **AI Assistant** – Groq-powered natural-language queries, rankings, comparisons, statistical calculations, ratios, percentages and correlations using the stored dataset.
- **My Profile** – edit personal details, username and password, upload a profile picture, view login activity and securely delete an account.
- **External data** – retrieve data from disease.sh and save it as CSV; automatically initialise the SQLite database from the included snapshot when required.
- **Custom interface** – dark theme, custom CSS and sidebar navigation.

## Tech Stack

| Area | Tools |
|---|---|
| Language | Python 3.14 (developed locally with 3.14.7) |
| Web app | Streamlit, HTML, CSS |
| Database | SQLite (sqlite3) |
| Security | bcrypt, Streamlit session state and secrets |
| Data | pandas, requests |
| Visualisation | Altair, Streamlit |
| Image processing | Pillow |
| AI | Groq API via the OpenAI Python SDK; validated pandas queries |
| Version control and hosting | Git, GitHub, Streamlit Community Cloud |
|Design|Canva|

## Getting Started

**Prerequisites:** Python 3.14 (recommended to match the development environment), Git and a Groq API key for the AI Assistant. Access to the GitHub repository is required if it is private.

```bash
git clone https://github.com/vershaa163/M01125732_CST1510_CW2.git
cd M01125732_CST1510_CW2
python -m venv .venv
```

Activate the virtual environment in Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Or on macOS/Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

### Configuration

Create `.streamlit/secrets.toml` using the example configuration file as a guide. Add your own Groq API key:

```toml
AI_API_KEY = "your-groq-key-here"
```

Never commit the real secrets file. The `AI_API_KEY` environment variable can also be used.

### Run the application

```bash
python -m streamlit run main.py
```

The application automatically creates missing database tables and imports the included `DATA/raw.csv` if the records table does not exist. Existing records and user accounts are preserved during normal initialisation. Register a new account on a fresh installation.

To retrieve a new CSV snapshot from the API, optionally run `python fetch_data.py`. This does not automatically replace an existing SQLite records table. To initialise missing tables manually, run `python load_data.py`.

## Usage

1. **Register and log in** to access protected pages.
2. Open **Data Explorer** to search, sort and export records.
3. Use **Analytics Dashboard** to filter and visualise statistics by country or continent.
4. Open **Data Management** to add, edit or delete records.
5. Open **AI Assistant** to ask questions such as “Which continent has the highest total cases?” or “What percentage of global cases comes from Africa?”
6. Open **My Profile** to manage account details, security and profile pictures.

The AI assistant translates questions into permitted structured queries. Python validates and executes the queries against the dataset; simple statistics and large results are returned directly, while other results may be explained by the AI. It does not retrieve live external information or provide medical advice.

<!-- TODO: Add screenshots to docs/ before uncommenting these image tags. -->
<!-- <img src="docs/screenshot-login.png" alt="Login page" width="400"> <img src="docs/screenshot-chat.png" alt="AI Assistant" width="400"> -->

## Project Structure

```text
CST1510_CW2/
├── main.py                  # Streamlit entry point, login and home
├── pages/
│   ├── 1_Data.py            # Data Explorer
│   ├── 2_Dashboard.py       # Analytics Dashboard
│   ├── 3_Manage.py          # Data Management (CRUD)
│   ├── 4_Ask_Ai.py          # AI Assistant interface
│   └── 5_profile.py         # Account and profile management
├── app_model/
│   ├── __init__.py
│   ├── db.py                # SQLite connection
│   ├── schema.py            # User table and profile migration
│   ├── users.py             # Authentication and profile operations
│   ├── records.py           # Record queries and CRUD
│   ├── session.py           # Session protection and sidebar
│   ├── ai.py                # Groq integration and response generation
│   └── data_query.py        # Validated analytical operations
├── Assets/                  # CSS stylesheets and globe SVG
├── DATA/
│   ├── raw.csv              # Original dataset snapshot
│   └── app.db               # Generated locally; not committed
├── auth.py                  # Earlier file-based authentication implementation
├── fetch_data.py            # API retrieval and CSV export
├── load_data.py             # Safe database initialisation
├── .streamlit/
│   ├── config.toml          # Streamlit theme configuration
│   ├── secrets.toml.example # Example secrets configuration
│   └── secrets.toml         # Local API key; not committed
├── requirements.txt
├── .gitignore
└── README.md
```

## Security

- Passwords are hashed and salted using bcrypt; plaintext passwords are not stored.
- SQL values are passed through parameterised queries, and dynamic record column names are validated against the table schema.
- Protected pages validate session state and account existence before granting access.
- API keys, local databases, database backups and legacy user files are excluded from Git.
- AI-generated queries are restricted to permitted analytical operations and dataset columns; arbitrary SQL or Python execution is not supported.
- Password changes and account deletion require password verification.

## Deployment

CoviScope is deployed on [Streamlit Community Cloud](https://share.streamlit.io/).

**Live application:** https://coviscope.streamlit.app/

To reproduce the deployment:

1. Push the project to GitHub and connect the repository to Streamlit Community Cloud.
2. Select the `master` branch and `main.py` as the entry point.
3. Select a compatible Python version and configure `AI_API_KEY` in the app's secrets settings.
4. Deploy the application. Missing database tables and the original dataset are initialised automatically.

### Limitations

The dataset is a stored snapshot, not a live feed or historical time series. AI interpretations may occasionally be inaccurate, and the Groq API is subject to rate limits. Cloud SQLite storage is not guaranteed to persist across restarts or redeployments; local accounts and data are separate from the deployed database. Registered users share the deployed records, so public access is intended for demonstration rather than production use with sensitive data.

## Author

Ouvarshi varsha Chuttur · M01125732 · [GitHub](https://github.com/vershaa163)

Built for **CST1510 CW2**, Middlesex University.

## Acknowledgements

- **Data:** [disease.sh – Open Disease Data API](https://disease.sh/).
- **Libraries:** [requests](https://docs.python-requests.org/en/latest/), [Streamlit](https://docs.streamlit.io/), [bcrypt](https://pypi.org/project/bcrypt/), [pandas](https://pandas.pydata.org/), [Altair](https://altair-viz.github.io/) and [Pillow](https://pillow.readthedocs.io/).
- **AI service:** [Groq](https://groq.com/) via the OpenAI Python SDK.
- **Generative AI:** ChatGPT was used to assist with understanding coursework requirements, planning, code development, debugging, interface improvements, testing guidance, deployment and documentation. The application was implemented and tested through iterative development.
