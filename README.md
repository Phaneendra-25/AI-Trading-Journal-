#  AI Trading Journal Automator

A multi-agent AI-powered trading journal built with Streamlit and Google Gemini. Log your trades, run automated analysis, and get AI-generated insights on your performance, strategy, and psychology.

---

## How It Works

This app uses a **multi-agent architecture** where three specialized AI agents work together to analyze your trading data:

| Agent | Role |
|---|---|
| 🔍 Trade Analyzer | Grades each trade (A–F), calculates risk/reward, identifies strengths and weaknesses |
| 📊 Performance Analyzer | Computes win rate, P&L metrics, expectancy, and overall performance trends |
| ⚡ Strategy Optimizer | Ranks your strategies by performance and suggests optimizations |

Each agent logs its activity in real time so you can follow exactly what's being analyzed.

---

##  Features

- Add trades manually or generate random sample trades
- AI-powered analysis via Google Gemini API
- Interactive Plotly charts — P&L distribution, win/loss ratio
- Per-trade grading with strengths and improvement suggestions
- Strategy performance ranking
- Live agent activity log

---

##  Tech Stack

`Python` `Streamlit` `Pandas` `NumPy` `Plotly` `Google Gemini API`

---

##  Setup & Run

**1. Clone the repo**
```bash
git clone https://github.com/Phaneendra-25/ai-trading-journal
cd ai-trading-journal
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Set your Gemini API key**

Create a `.streamlit/secrets.toml` file:
```toml
GEMINI_API_KEY = "your-gemini-api-key-here"
```

Or set it as an environment variable:
```bash
export GEMINI_API_KEY="your-gemini-api-key-here"
```

**4. Run the app**
```bash
streamlit run app.py
```

---

##  Project Structure

```
ai-trading-journal/
├── app.py              # Main application — agents, UI, logic
├── requirements.txt    # Python dependencies
├── .gitignore
└── README.md
```

---

## 👤 Author

**Phaneendra Naidu** — [GitHub](https://github.com/Phaneendra-25) · [LinkedIn](https://www.linkedin.com/in/phaneendhra-naidu-66669b36b/)
