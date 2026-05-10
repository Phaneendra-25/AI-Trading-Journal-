# app.py - STREAMLIT TRADING JOURNAL AUTOMATOR (Indian Markets Ready)
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import json
import time
import requests
from dataclasses import dataclass, asdict
import random
from typing import List, Dict, Any
import numpy as np
import io
import base64
import pytz
import os

# ========== CONFIGURATION ==========
st.set_page_config(
    page_title="Trading Journal",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ========== INDIAN MARKET CONSTANTS ==========
INDIAN_STOCKS = [
    "RELIANCE", "TCS", "HDFC", "INFY", "ICICIBANK", "ITC", "SBIN", 
    "BHARTIARTL", "KOTAKBANK", "HINDUNILVR", "AXISBANK", "WIPRO",
    "TATAMOTORS", "TITAN", "MARUTI", "SUNPHARMA", "ASIANPAINT", 
    "HCLTECH", "LT", "BAJFINANCE", "NTPC", "ONGC", "POWERGRID"
]

INDIAN_STRATEGIES = [
    "Momentum Breakout", "Gap Up/Down", "Intraday Scalping", 
    "Swing Trading", "Positional", "Delivery Based", 
    "F&O Hedging", "Option Selling", "Breakout (NSE)", "Mean Reversion"
]

INDIAN_MARKET_HOURS = {
    "open": "09:15",
    "close": "15:30",
    "timezone": "Asia/Kolkata"
}

# ========== GLOBAL STYLES ==========
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@300;400;500;600&display=swap');

html, body, [class*="css"] {
    font-family: 'IBM Plex Sans', sans-serif;
    color: #e2e8f0;
}

.stApp {
    background-color: #0d1117;
}

[data-testid="stSidebar"] {
    background-color: #161b22;
    border-right: 1px solid #21262d;
}

h1, h2, h3 {
    font-family: 'IBM Plex Mono', monospace;
    color: #e2e8f0 !important;
    font-weight: 500;
}
h1 { font-size: 1.4rem !important; }
h2 { font-size: 1.05rem !important; }
h3 { font-size: 0.9rem !important; }

[data-testid="metric-container"] {
    background: #161b22;
    border: 1px solid #21262d;
    border-radius: 6px;
    padding: 0.9rem 1.1rem !important;
}

.stButton > button {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.75rem;
    background: transparent;
    border: 1px solid #30363d;
    color: #c9d1d9;
    border-radius: 5px;
    padding: 0.4rem 1rem;
}
.stButton > button:hover {
    border-color: #58a6ff;
    color: #58a6ff;
}

.stButton > button[kind="primary"] {
    background: #238636;
    border-color: #2ea043;
    color: #fff;
}

.stTextInput > div > div > input,
.stNumberInput > div > div > input {
    background: #0d1117 !important;
    border: 1px solid #30363d !important;
    border-radius: 5px !important;
    color: #c9d1d9 !important;
}

label {
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 0.7rem !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
    color: #6e7681 !important;
}

.tj-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 1.2rem 1.6rem;
    background: #161b22;
    border: 1px solid #21262d;
    border-radius: 8px;
    margin-bottom: 1.5rem;
}

.agent-card {
    background: #161b22;
    border: 1px solid #21262d;
    border-radius: 6px;
    padding: 1.1rem 1.2rem;
    transition: border-color 0.15s;
    height: 100%;
}

.grade-badge {
    display: inline-block;
    font-family: 'IBM Plex Mono', monospace;
    font-weight: 600;
    padding: 4px 12px;
    border-radius: 4px;
}
</style>
""", unsafe_allow_html=True)

# Gemini API Key
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent"

# Currency symbol (configurable)
CURRENCY = st.session_state.get("currency", "₹")

# ========== DATA MODELS ==========
@dataclass
class Trade:
    symbol: str
    entry_price: float
    exit_price: float
    quantity: int
    side: str
    pnl: float
    strategy: str
    notes: str
    emotions: str = "Neutral"
    entry_time: str = None
    exit_time: str = None
    exchange: str = "NSE"

    def __post_init__(self):
        if not self.entry_time:
            ist = pytz.timezone('Asia/Kolkata')
            self.entry_time = datetime.now(ist).strftime("%Y-%m-%d %H:%M:%S")
        if not self.exit_time:
            ist = pytz.timezone('Asia/Kolkata')
            self.exit_time = datetime.now(ist).strftime("%Y-%m-%d %H:%M:%S")

# ========== SESSION STATE ==========
if 'trades' not in st.session_state:
    st.session_state.trades = []
if 'agent_logs' not in st.session_state:
    st.session_state.agent_logs = []
if 'analysis_results' not in st.session_state:
    st.session_state.analysis_results = {}
if 'currency' not in st.session_state:
    st.session_state.currency = "₹"
if 'exchange' not in st.session_state:
    st.session_state.exchange = "NSE"

# ========== AI AGENTS ==========
class TradingAgent:
    def __init__(self, name, description, icon, color):
        self.name = name
        self.description = description
        self.icon = icon
        self.color = color

    def add_log(self, message, input_data="", output_data=""):
        log_entry = {
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "agent": self.name,
            "icon": self.icon,
            "message": message,
            "input": input_data[:100] if input_data else "",
            "output": output_data[:100] if output_data else "",
            "status": "success"
        }
        st.session_state.agent_logs.append(log_entry)
        return log_entry


class TradeAnalyzerAgent(TradingAgent):
    def __init__(self):
        super().__init__("Trade Analyzer", "Analyzes trade execution, psychology, and risk management", "🔍", "#58a6ff")

    def analyze(self, trade):
        self.add_log(f"Analyzing {trade['symbol']} trade", input_data=f"Symbol: {trade['symbol']}, P&L: {CURRENCY}{trade['pnl']}")
        grade = self._assign_grade(trade)
        score = self._calculate_score(trade)
        ai_insight = self._get_ai_analysis(trade)
        result = {
            "symbol": trade['symbol'], "grade": grade, "score": score,
            "ai_insight": ai_insight,
            "strengths": self._identify_strengths(trade),
            "improvements": self._identify_improvements(trade),
            "timestamp": datetime.now().strftime("%H:%M:%S")
        }
        self.add_log(f"Completed analysis for {trade['symbol']}", output_data=f"Grade: {grade}, Score: {score}/100")
        return result

    def _assign_grade(self, trade):
        pct = (trade['pnl'] / (trade['entry_price'] * trade['quantity'])) * 100
        if pct > 2: return "A"
        elif pct > 0: return "B"
        elif pct > -1: return "C"
        elif pct > -2: return "D"
        else: return "F"

    def _calculate_score(self, trade):
        base = 50
        pct = (trade['pnl'] / (trade['entry_price'] * trade['quantity'])) * 100
        base += min(30, pct * 10) if pct > 0 else -min(30, abs(pct) * 5)
        if trade['quantity'] <= 100: base += 10
        if trade['strategy'] and len(trade['strategy']) > 0: base += 10
        return min(100, max(0, int(base)))

    def _identify_strengths(self, trade):
        s = []
        if trade['pnl'] > 0: s.append("Profitable execution")
        if abs(trade['entry_price'] - trade['exit_price']) / trade['entry_price'] < 0.03: s.append("Good risk management")
        if 'notes' in trade and len(trade['notes']) > 10: s.append("Detailed journaling")
        return s or ["Trade executed as planned"]

    def _identify_improvements(self, trade):
        i = []
        if trade['pnl'] < 0: i.append("Review entry timing")
        if trade['quantity'] > 200: i.append("Consider smaller position size")
        if trade.get('emotions') in ['Anxious', 'Fearful', 'Greedy']: i.append("Work on emotional control")
        return i or ["No major improvements needed"]

    def _get_ai_analysis(self, trade):
        try:
            prompt = f"""As an expert trading analyst, analyze this trade for Indian market context:
Symbol: {trade['symbol']} (NSE/BSE), Action: {trade['side']}, Entry: {CURRENCY}{trade['entry_price']},
Exit: {CURRENCY}{trade['exit_price']}, Qty: {trade['quantity']}, P&L: {CURRENCY}{trade['pnl']},
Strategy: {trade['strategy']}, Emotions: {trade.get('emotions','Neutral')}, Notes: {trade['notes']}
Provide one concise insight (max 2 sentences) relevant to Indian trading conditions."""
            payload = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.7, "maxOutputTokens": 150}}
            r = requests.post(f"{GEMINI_API_URL}?key={GEMINI_API_KEY}", headers={"Content-Type": "application/json"}, json=payload, timeout=10)
            if r.status_code == 200:
                return r.json()["candidates"][0]["content"]["parts"][0]["text"]
            return "Good trade execution. Consider checking support/resistance levels."
        except:
            return "Systematic approach observed. Consider backtesting this setup on historical NSE data."


class PerformanceAnalystAgent(TradingAgent):
    def __init__(self):
        super().__init__("Performance Analyst", "Analyzes portfolio metrics, win rates, and consistency", "📊", "#3fb950")

    def analyze(self, trades):
        self.add_log("Analyzing portfolio performance", input_data=f"Analyzing {len(trades)} trades")
        if not trades: return {}
        df = pd.DataFrame(trades)
        metrics = self._calculate_metrics(df)
        result = {
            "metrics": metrics,
            "ai_insights": self._get_performance_insights(df),
            "recommendations": self._generate_recommendations(df),
            "timestamp": datetime.now().strftime("%H:%M:%S")
        }
        self.add_log("Portfolio analysis complete", output_data=f"Win Rate: {metrics['win_rate']:.1f}%, P&L: {CURRENCY}{metrics['total_pnl']:.2f}")
        return result

    def _calculate_metrics(self, df):
        total = len(df)
        wins = len(df[df['pnl'] > 0])
        losses = len(df[df['pnl'] < 0])
        return {
            "total_trades": total, "winning_trades": wins, "losing_trades": losses,
            "win_rate": wins / total * 100 if total > 0 else 0,
            "total_pnl": float(df['pnl'].sum()),
            "avg_pnl": float(df['pnl'].mean()),
            "largest_win": float(df['pnl'].max()),
            "largest_loss": float(df['pnl'].min()),
            "avg_win": float(df[df['pnl'] > 0]['pnl'].mean()) if wins > 0 else 0,
            "avg_loss": float(df[df['pnl'] < 0]['pnl'].mean()) if losses > 0 else 0,
            "expectancy": (wins/total * df[df['pnl'] > 0]['pnl'].mean() + losses/total * df[df['pnl'] < 0]['pnl'].mean()) if total > 0 else 0
        }

    def _get_performance_insights(self, df):
        try:
            prompt = f"""As a trading performance coach for Indian markets, analyze:
Total: {len(df)}, Win Rate: {len(df[df['pnl']>0])/len(df)*100:.1f}%, P&L: {CURRENCY}{df['pnl'].sum():.2f},
Avg: {CURRENCY}{df['pnl'].mean():.2f}, Best: {CURRENCY}{df['pnl'].max():.2f}, Worst: {CURRENCY}{df['pnl'].min():.2f}
Provide 3 concise insights (bullet points) for an Indian trader."""
            payload = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.7, "maxOutputTokens": 200}}
            r = requests.post(f"{GEMINI_API_URL}?key={GEMINI_API_KEY}", headers={"Content-Type": "application/json"}, json=payload, timeout=10)
            if r.status_code == 200:
                text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                return [l.strip() for l in text.split('\n') if l.strip()]
            return ["Win rate shows consistency", "Focus on highest performing strategies", "Risk management appears appropriate"]
        except:
            return ["Monitor FII/DII activity for market direction", "Set strict stop losses in volatile conditions", "Review pre-market trends"]

    def _generate_recommendations(self, df):
        recs = []
        if len(df) > 0:
            wr = len(df[df['pnl'] > 0]) / len(df)
            if wr < 0.4: recs.append("Improve win rate through better entry timing (use 5-min/15-min charts)")
            elif wr > 0.6: recs.append("Strong win rate — consider scaling position sizes gradually")
            if df['pnl'].std() > abs(df['pnl'].mean()) * 2: recs.append("High volatility detected — use wider stop losses or reduce size")
            if 'strategy' in df.columns and len(df['strategy'].unique()) > 1:
                best = df.groupby('strategy')['pnl'].mean().idxmax()
                recs.append(f"Focus on '{best}' strategy for best results")
        return recs or ["Continue current approach with minor refinements"]


class StrategyOptimizerAgent(TradingAgent):
    def __init__(self):
        super().__init__("Strategy Optimizer", "Optimizes strategies and suggests improvements", "⚡", "#d29922")

    def analyze(self, trades):
        self.add_log("Optimizing trading strategies", input_data=f"Analyzing {len(trades)} trades")
        if not trades: return {}
        df = pd.DataFrame(trades)
        rankings = self._analyze_strategies(df)
        result = {
            "strategy_rankings": rankings,
            "optimizations": self._suggest_optimizations(df),
            "new_strategies": self._suggest_new_strategies(df),
            "ai_recommendations": self._get_strategy_insights(df),
            "timestamp": datetime.now().strftime("%H:%M:%S")
        }
        self.add_log("Strategy optimization complete", output_data=f"Ranked {len(rankings)} strategies")
        return result

    def _analyze_strategies(self, df):
        if 'strategy' not in df.columns: return []
        strategies = []
        for s in df['strategy'].unique():
            sdf = df[df['strategy'] == s]
            wr = len(sdf[sdf['pnl'] > 0]) / len(sdf) * 100
            strategies.append({"strategy": s, "trades": len(sdf), "win_rate": round(wr, 1),
                "total_pnl": round(sdf['pnl'].sum(), 2), "avg_pnl": round(sdf['pnl'].mean(), 2),
                "score": round(wr * 0.6 + sdf['pnl'].mean() / 100 * 0.4, 1)})
        return sorted(strategies, key=lambda x: x['score'], reverse=True)

    def _suggest_optimizations(self, df):
        opts = []
        if len(df) > 0:
            if 'entry_time' in df.columns:
                try:
                    df['hour'] = pd.to_datetime(df['entry_time']).dt.hour
                    best = df.groupby('hour')['pnl'].mean().idxmax()
                    if best < 12:
                        opts.append(f"Best trading window: {best}:00 to 12:00 (morning session)")
                    else:
                        opts.append(f"Best trading window: {best}:00 onwards (post-lunch session)")
                except: pass
            if 'strategy' in df.columns:
                for s in df['strategy'].unique():
                    sdf = df[df['strategy'] == s]
                    if len(sdf) >= 3 and sdf['pnl'].mean() < 0:
                        opts.append(f"Review and adjust '{s}' parameters (check stop loss and target)")
        return opts

    def _suggest_new_strategies(self, df):
        suggestions = [
            "Opening Range Breakout (9:15-9:30)",
            "VWAP Pullback Strategy",
            "Gap Filling Strategy (NSE gap opens)",
            "2nd Leg Pullback in Trending Stocks",
            "Option Selling on High IV days"
        ]
        if len(df) > 0:
            best_sym = df[df['pnl'] > 0]['symbol'].value_counts()
            if len(best_sym) > 0:
                suggestions.append(f"Focus on {best_sym.index[0]} — strong momentum stock")
        return suggestions

    def _get_strategy_insights(self, df):
        try:
            prompt = f"""As a quantitative strategist for Indian markets, analyze these strategies:
{df.groupby('strategy')['pnl'].agg(['count','mean','sum']).to_string()}
Provide 2-3 optimization recommendations for NSE/BSE trading."""
            payload = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.8, "maxOutputTokens": 150}}
            r = requests.post(f"{GEMINI_API_URL}?key={GEMINI_API_KEY}", headers={"Content-Type": "application/json"}, json=payload, timeout=10)
            if r.status_code == 200:
                text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                return [l.strip() for l in text.split('\n') if l.strip()]
            return ["Focus on highest win-rate strategies", "Adjust position size based on India VIX", "Keep strategy-specific journals"]
        except:
            return ["Use 5-ema and 13-ema crossovers for intraday", "Check F&O ban list before trading", "Monitor global market correlation"]


# ========== UI HELPERS ==========
def _pnl_color(val):
    return "#3fb950" if val >= 0 else "#f85149"

def _grade_style(grade):
    colors = {"A": ("#3fb950", "#0d2114"), "B": ("#58a6ff", "#0c1e3a"),
               "C": ("#d29922", "#2a1f00"), "D": ("#f0883e", "#2a1200"), "F": ("#f85149", "#2a0e0e")}
    return colors.get(grade, ("#8b949e", "#161b22"))

def format_currency(amount):
    return f"{st.session_state.currency}{amount:+,.2f}"


# ========== UI SECTIONS ==========
def show_header():
    total_pnl = sum(t['pnl'] for t in st.session_state.trades) if st.session_state.trades else 0
    pnl_color = _pnl_color(total_pnl)
    st.markdown(f"""
    <div class="tj-header">
        <div class="tj-header-left">
            <div class="tj-header-title">📈 Trading Journal · Indian Markets</div>
            <div class="tj-header-sub">Multi-agent AI analysis system · NSE/BSE Ready · Gemini AI</div>
        </div>
        <div style="display:flex;align-items:center;gap:12px;">
            <div style="text-align:right;">
                <div style="font-family:'IBM Plex Mono',monospace;font-size:0.65rem;letter-spacing:0.1em;text-transform:uppercase;color:#6e7681;">Total P&L</div>
                <div style="font-family:'IBM Plex Mono',monospace;font-size:1.2rem;font-weight:600;color:{pnl_color};">{format_currency(total_pnl)}</div>
            </div>
            <div class="tj-header-badge">● Live</div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def show_agent_dashboard():
    agents = [TradeAnalyzerAgent(), PerformanceAnalystAgent(), StrategyOptimizerAgent()]
    cols = st.columns(3)
    for idx, agent in enumerate(agents):
        with cols[idx]:
            st.markdown(f"""
            <div class="agent-card">
                <div class="agent-card-icon">{agent.icon}</div>
                <div class="agent-card-name" style="color:{agent.color};">{agent.name}</div>
                <div class="agent-card-desc">{agent.description}</div>
            </div>
            """, unsafe_allow_html=True)


def show_trade_input():
    with st.expander("＋ Add New Trade", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            # Indian stocks + custom option
            symbol_option = st.selectbox("Symbol", INDIAN_STOCKS + ["Other (type below)"])
            if symbol_option == "Other (type below)":
                symbol = st.text_input("Enter Symbol", value="RELIANCE").upper()
            else:
                symbol = symbol_option
            
            exchange = st.selectbox("Exchange", ["NSE", "BSE", "NFO (F&O)", "MCX"])
            entry_price = st.number_input(f"Entry Price ({st.session_state.currency})", min_value=0.0, value=2450.50, step=1.0)
            exit_price = st.number_input(f"Exit Price ({st.session_state.currency})", min_value=0.0, value=2475.75, step=1.0)
            quantity = st.number_input("Quantity", min_value=1, value=25)
        with col2:
            side = st.selectbox("Side", ["BUY", "SELL"])
            strategy = st.selectbox("Strategy", INDIAN_STRATEGIES)
            emotions = st.selectbox("Emotional State", ["Confident", "Anxious", "Greedy", "Fearful", "Patient", "Frustrated", "Neutral", "Excited"])
            notes = st.text_area("Trade Notes", value="Entered after breakout above resistance")

        pnl = (exit_price - entry_price) * quantity if side == "BUY" else (entry_price - exit_price) * quantity
        pnl_color = _pnl_color(pnl)

        st.markdown(f"""
        <div style="background:#0d1117;border:1px solid #21262d;border-radius:5px;padding:0.6rem 1rem;margin:0.5rem 0 1rem;display:flex;align-items:center;gap:16px;">
            <span style="font-family:'IBM Plex Mono',monospace;font-size:0.65rem;letter-spacing:0.1em;text-transform:uppercase;color:#6e7681;">Estimated P&L</span>
            <span style="font-family:'IBM Plex Mono',monospace;font-size:1.05rem;font-weight:600;color:{pnl_color};">{format_currency(pnl)}</span>
        </div>
        """, unsafe_allow_html=True)

        col1, col2, col3 = st.columns([2, 2, 5])
        with col1:
            if st.button("Add Trade", type="primary", width='stretch'):
                new_trade = Trade(symbol=symbol, entry_price=entry_price, exit_price=exit_price,
                                  quantity=quantity, side=side, pnl=pnl, strategy=strategy,
                                  notes=notes, emotions=emotions, exchange=exchange)
                st.session_state.trades.append(asdict(new_trade))
                st.success(f"Trade added: {symbol} on {exchange}")
                st.rerun()
        with col2:
            if st.button("🎲 Random Trade", width='stretch'):
                rt = Trade(
                    symbol=random.choice(INDIAN_STOCKS),
                    entry_price=round(random.uniform(500, 5000), 2),
                    exit_price=round(random.uniform(500, 5000), 2),
                    quantity=random.randint(10, 100),
                    side=random.choice(["BUY", "SELL"]),
                    pnl=round(random.uniform(-5000, 7500), 2),
                    strategy=random.choice(INDIAN_STRATEGIES),
                    notes="Random trade for testing",
                    emotions=random.choice(["Confident", "Anxious", "Neutral"]),
                    exchange=random.choice(["NSE", "BSE"])
                )
                st.session_state.trades.append(asdict(rt))
                st.rerun()


def show_trades_table():
    if not st.session_state.trades:
        st.markdown("""
        <div style="background:#161b22;border:1px dashed #30363d;border-radius:6px;padding:2rem;text-align:center;color:#6e7681;font-size:0.82rem;">
            No trades recorded. Add your first trade above.
        </div>
        """, unsafe_allow_html=True)
        return

    df = pd.DataFrame(st.session_state.trades)
    display_df = df[['symbol', 'exchange', 'side', 'entry_price', 'exit_price', 'quantity', 'pnl', 'strategy', 'emotions']].copy()
    display_df.columns = ['Symbol', 'Exch', 'Side', f'Entry ({st.session_state.currency})', f'Exit ({st.session_state.currency})', 'Qty', f'P&L ({st.session_state.currency})', 'Strategy', 'Emotion']
    display_df[f'P&L ({st.session_state.currency})'] = display_df[f'P&L ({st.session_state.currency})'].round(2)

    def color_pnl(val):
        return 'color: #3fb950; font-weight: 600' if val >= 0 else 'color: #f85149; font-weight: 600'

    styled = display_df.style.map(color_pnl, subset=[f'P&L ({st.session_state.currency})'])
    st.dataframe(styled, width='stretch', height=300)


def run_agent_analysis():
    if not st.session_state.trades:
        st.warning("No trades to analyze. Add some trades first.")
        return

    st.session_state.analysis_results = {}
    st.session_state.agent_logs = []

    progress_bar = st.progress(0)
    status = st.empty()

    analyzer = TradeAnalyzerAgent()
    perf_agent = PerformanceAnalystAgent()
    optimizer = StrategyOptimizerAgent()

    status.markdown(f"🔍 Trade Analyzer · Analyzing {len(st.session_state.trades)} trades...", unsafe_allow_html=True)
    individual = []
    for i, trade in enumerate(st.session_state.trades):
        individual.append(analyzer.analyze(trade))
        progress_bar.progress((i + 1) / (len(st.session_state.trades) * 3))
        time.sleep(0.05)
    st.session_state.analysis_results["individual"] = individual
    progress_bar.progress(0.33)

    status.markdown("📊 Performance Analyst · Calculating portfolio metrics...", unsafe_allow_html=True)
    st.session_state.analysis_results["performance"] = perf_agent.analyze(st.session_state.trades)
    progress_bar.progress(0.66)
    time.sleep(0.3)

    status.markdown("⚡ Strategy Optimizer · Ranking strategies...", unsafe_allow_html=True)
    st.session_state.analysis_results["strategy"] = optimizer.analyze(st.session_state.trades)
    progress_bar.progress(1.0)
    time.sleep(0.3)

    status.empty()
    progress_bar.empty()
    show_analysis_results()


def show_analysis_results():
    if not st.session_state.analysis_results:
        return

    tab1, tab2, tab3, tab4 = st.tabs(["📋 Trade Analysis", "📊 Performance", "⚡ Strategies", "📝 Activity Log"])

    with tab1:
        if "individual" in st.session_state.analysis_results:
            for result in st.session_state.analysis_results["individual"]:
                grade = result['grade']
                fg, bg = _grade_style(grade)
                with st.expander(f"{result['symbol']}  ·  Score {result['score']}/100  ·  Grade {grade}"):
                    col1, col2, col3 = st.columns([1, 3, 3])
                    with col1:
                        st.markdown(f"**Grade: {grade}**")
                    with col2:
                        st.markdown("**Strengths**")
                        for s in result['strengths']:
                            st.markdown(f"✓ {s}")
                    with col3:
                        st.markdown("**To Improve**")
                        for i in result['improvements']:
                            st.markdown(f"→ {i}")
                    st.info(f"**AI Insight:** {result['ai_insight']}")

    with tab2:
        if "performance" in st.session_state.analysis_results:
            perf = st.session_state.analysis_results["performance"]
            m = perf.get('metrics', {})

            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Trades", m.get('total_trades', 0))
                st.metric("Win Rate", f"{m.get('win_rate', 0):.1f}%")
            with col2:
                st.metric("Total P&L", format_currency(m.get('total_pnl', 0)))
                st.metric("Avg P&L", format_currency(m.get('avg_pnl', 0)))
            with col3:
                st.metric("Largest Win", format_currency(m.get('largest_win', 0)))
                st.metric("Largest Loss", format_currency(m.get('largest_loss', 0)))
            with col4:
                st.metric("Expectancy", format_currency(m.get('expectancy', 0)))
                st.metric("Losing Trades", m.get('losing_trades', 0))

            if st.session_state.trades:
                df = pd.DataFrame(st.session_state.trades)
                fig = px.histogram(df, x='pnl', nbins=20, title="P&L Distribution",
                                   color_discrete_sequence=['#58a6ff'])
                fig.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
                st.plotly_chart(fig, width='stretch')

            st.subheader("AI Insights")
            for insight in perf.get('ai_insights', []):
                st.markdown(f"• {insight}")

            st.subheader("Recommendations")
            for rec in perf.get('recommendations', []):
                st.markdown(f"→ {rec}")

    with tab3:
        if "strategy" in st.session_state.analysis_results:
            strat = st.session_state.analysis_results["strategy"]
            rankings = strat.get('strategy_rankings', [])

            if rankings:
                st.subheader("Strategy Rankings")
                st.dataframe(pd.DataFrame(rankings), width='stretch')

            col1, col2 = st.columns(2)
            with col1:
                st.subheader("Optimizations")
                for opt in strat.get('optimizations', []):
                    st.markdown(f"→ {opt}")
                st.subheader("New Strategy Ideas")
                for ns in strat.get('new_strategies', [])[:4]:
                    st.markdown(f"• {ns}")
            with col2:
                st.subheader("AI Recommendations")
                for rec in strat.get('ai_recommendations', []):
                    st.markdown(f"• {rec}")

    with tab4:
        if st.session_state.agent_logs:
            for log in reversed(st.session_state.agent_logs[-20:]):
                st.markdown(f"**{log['icon']} {log['agent']}** · {log['timestamp']} → {log['message']}")
        else:
            st.info("No agent activity yet. Run an analysis to see agents in action.")


def show_sidebar():
    with st.sidebar:
        st.markdown("### ⚙ Control Panel")
        
        # Currency selector for Indian users
        currency_option = st.selectbox("Currency", ["₹", "$", "€", "£"], index=0)
        if currency_option != st.session_state.currency:
            st.session_state.currency = currency_option
            st.rerun()
        
        st.markdown("---")
        
        if st.button("▶ Run Full Analysis", type="primary", width='stretch'):
            run_agent_analysis()
            st.rerun()

        if st.button("✕ Clear All Data", width='stretch'):
            st.session_state.trades = []
            st.session_state.agent_logs = []
            st.session_state.analysis_results = {}
            st.rerun()

        st.markdown("---")
        st.markdown("### 📊 Quick Stats")

        if st.session_state.trades:
            df = pd.DataFrame(st.session_state.trades)
            total = len(df)
            wins = len(df[df['pnl'] > 0])
            wr = wins / total * 100 if total > 0 else 0
            total_pnl = df['pnl'].sum()

            col1, col2 = st.columns(2)
            with col1:
                st.metric("Trades", total)
                st.metric("Win Rate", f"{wr:.1f}%")
            with col2:
                st.metric("P&L", format_currency(total_pnl))
                st.metric("Wins", wins)
        else:
            st.caption("Add trades to see stats")

        st.markdown("---")
        st.markdown("### ℹ️ Market Info")
        st.caption(f"🇮🇳 Indian Markets: {INDIAN_MARKET_HOURS['open']} - {INDIAN_MARKET_HOURS['close']} IST")
        st.caption("NSE · BSE · NFO · MCX")


# ========== MAIN ==========
def main():
    show_sidebar()
    show_header()
    
    st.markdown("### 🤖 AI Agents")
    show_agent_dashboard()
    
    show_trade_input()
    show_trades_table()
    
    if st.session_state.analysis_results:
        st.markdown("---")
        st.markdown("### 📈 Analysis Results")
        show_analysis_results()

if __name__ == "__main__":
    main()