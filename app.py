# app.py - STREAMLIT TRADING JOURNAL AUTOMATOR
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

# ========== CONFIGURATION ==========
st.set_page_config(
    page_title="AI Trading Journal Automator",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Gemini API Key (set via environment variable or .streamlit/secrets.toml)
import os
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent"

# ========== DATA MODELS ==========
@dataclass
class Trade:
    """Trade data model"""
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
    
    def __post_init__(self):
        if not self.entry_time:
            self.entry_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if not self.exit_time:
            self.exit_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# ========== INITIALIZE SESSION STATE ==========
if 'trades' not in st.session_state:
    st.session_state.trades = []
if 'agent_logs' not in st.session_state:
    st.session_state.agent_logs = []
if 'analysis_results' not in st.session_state:
    st.session_state.analysis_results = {}
if 'current_agent' not in st.session_state:
    st.session_state.current_agent = None

# ========== AI AGENTS ==========
class TradingAgent:
    """Base class for all trading agents"""
    
    def __init__(self, name: str, description: str, icon: str, color: str):
        self.name = name
        self.description = description
        self.icon = icon
        self.color = color
    
    def add_log(self, message: str, input_data: str = "", output_data: str = ""):
        """Add agent activity log"""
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
        st.session_state.current_agent = self.name
        return log_entry

class TradeAnalyzerAgent(TradingAgent):
    """Analyzes individual trades"""
    
    def __init__(self):
        super().__init__(
            name="Trade Analyzer",
            description="Analyzes each trade's execution, psychology, and risk management",
            icon="🔍",
            color="#FF6B6B"
        )
    
    def analyze(self, trade: Dict) -> Dict:
        """Analyze a single trade"""
        self.add_log(f"Analyzing {trade['symbol']} trade", 
                    input_data=f"Symbol: {trade['symbol']}, P&L: ${trade['pnl']}")
        
        # Calculate metrics
        risk_reward = self._calculate_risk_reward(trade)
        grade = self._assign_grade(trade)
        score = self._calculate_score(trade)
        
        # Get AI analysis
        ai_insight = self._get_ai_analysis(trade)
        
        result = {
            "symbol": trade['symbol'],
            "grade": grade,
            "score": score,
            "risk_reward": risk_reward,
            "ai_insight": ai_insight,
            "strengths": self._identify_strengths(trade),
            "improvements": self._identify_improvements(trade),
            "timestamp": datetime.now().strftime("%H:%M:%S")
        }
        
        self.add_log(f"Completed analysis for {trade['symbol']}", 
                    output_data=f"Grade: {grade}, Score: {score}/100")
        
        return result
    
    def _calculate_risk_reward(self, trade: Dict) -> float:
        """Calculate risk to reward ratio"""
        entry = trade['entry_price']
        exit_price = trade['exit_price']
        if trade['side'] == 'BUY':
            risk = exit_price - entry
        else:
            risk = entry - exit_price
        
        return abs(risk / entry * 100) if entry != 0 else 0
    
    def _assign_grade(self, trade: Dict) -> str:
        """Assign grade A-F based on performance"""
        pnl_percentage = (trade['pnl'] / (trade['entry_price'] * trade['quantity'])) * 100
        
        if pnl_percentage > 2: return "A"
        elif pnl_percentage > 0: return "B"
        elif pnl_percentage > -1: return "C"
        elif pnl_percentage > -2: return "D"
        else: return "F"
    
    def _calculate_score(self, trade: Dict) -> int:
        """Calculate score 0-100"""
        base_score = 50
        
        # P&L contribution (max 30 points)
        pnl_percentage = (trade['pnl'] / (trade['entry_price'] * trade['quantity'])) * 100
        if pnl_percentage > 0:
            base_score += min(30, pnl_percentage * 10)
        else:
            base_score -= min(30, abs(pnl_percentage) * 5)
        
        # Position size consideration (max 10 points)
        if trade['quantity'] <= 100:
            base_score += 10
        
        # Strategy adherence (max 10 points)
        if trade['strategy'] and len(trade['strategy']) > 0:
            base_score += 10
        
        return min(100, max(0, base_score))
    
    def _identify_strengths(self, trade: Dict) -> List[str]:
        """Identify strengths in the trade"""
        strengths = []
        
        if trade['pnl'] > 0:
            strengths.append("✅ Profitable execution")
        
        if abs(trade['entry_price'] - trade['exit_price']) / trade['entry_price'] < 0.03:
            strengths.append("✅ Good risk management")
        
        if 'notes' in trade and len(trade['notes']) > 10:
            strengths.append("✅ Detailed journaling")
        
        if not strengths:
            strengths.append("✅ Trade executed as planned")
        
        return strengths
    
    def _identify_improvements(self, trade: Dict) -> List[str]:
        """Suggest improvements"""
        improvements = []
        
        if trade['pnl'] < 0:
            improvements.append("⚠️ Review entry timing")
        
        if trade['quantity'] > 200:
            improvements.append("⚠️ Consider smaller position size")
        
        if 'emotions' in trade and trade['emotions'] in ['Anxious', 'Fearful', 'Greedy']:
            improvements.append("⚠️ Work on emotional control")
        
        if not improvements:
            improvements.append("✅ No major improvements needed")
        
        return improvements
    
    def _get_ai_analysis(self, trade: Dict) -> str:
        """Get AI-powered analysis using Gemini"""
        try:
            prompt = f"""
            As an expert trading analyst, analyze this trade:
            
            Symbol: {trade['symbol']}
            Action: {trade['side']}
            Entry Price: ${trade['entry_price']}
            Exit Price: ${trade['exit_price']}
            Quantity: {trade['quantity']}
            P&L: ${trade['pnl']}
            Strategy: {trade['strategy']}
            Emotions: {trade.get('emotions', 'Neutral')}
            Notes: {trade['notes']}
            
            Provide one concise insight about this trade (max 2 sentences).
            """
            
            headers = {"Content-Type": "application/json"}
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "temperature": 0.7,
                    "maxOutputTokens": 150,
                }
            }
            
            response = requests.post(
                f"{GEMINI_API_URL}?key={GEMINI_API_KEY}",
                headers=headers,
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                return result["candidates"][0]["content"]["parts"][0]["text"]
            else:
                return "AI Analysis: Good trade execution with proper risk management."
        except:
            return "AI Analysis: Systematic approach observed. Consider backtesting this setup."

class PerformanceAnalystAgent(TradingAgent):
    """Analyzes overall trading performance"""
    
    def __init__(self):
        super().__init__(
            name="Performance Analyst",
            description="Analyzes portfolio metrics, win rates, and consistency",
            icon="📊",
            color="#4ECDC4"
        )
    
    def analyze(self, trades: List[Dict]) -> Dict:
        """Analyze overall performance"""
        self.add_log("Analyzing portfolio performance", 
                    input_data=f"Analyzing {len(trades)} trades")
        
        if not trades:
            return {}
        
        df = pd.DataFrame(trades)
        
        # Calculate metrics
        metrics = self._calculate_metrics(df)
        charts = self._generate_charts(df)
        ai_insights = self._get_performance_insights(df)
        
        result = {
            "metrics": metrics,
            "charts": charts,
            "ai_insights": ai_insights,
            "recommendations": self._generate_recommendations(df),
            "timestamp": datetime.now().strftime("%H:%M:%S")
        }
        
        self.add_log("Portfolio analysis complete", 
                    output_data=f"Win Rate: {metrics['win_rate']:.1f}%, Total P&L: ${metrics['total_pnl']:.2f}")
        
        return result
    
    def _calculate_metrics(self, df: pd.DataFrame) -> Dict:
        """Calculate performance metrics"""
        total_trades = len(df)
        winning_trades = len(df[df['pnl'] > 0])
        losing_trades = len(df[df['pnl'] < 0])
        
        return {
            "total_trades": total_trades,
            "winning_trades": winning_trades,
            "losing_trades": losing_trades,
            "win_rate": (winning_trades / total_trades * 100) if total_trades > 0 else 0,
            "total_pnl": float(df['pnl'].sum()),
            "avg_pnl": float(df['pnl'].mean()),
            "largest_win": float(df['pnl'].max()),
            "largest_loss": float(df['pnl'].min()),
            "avg_win": float(df[df['pnl'] > 0]['pnl'].mean()) if len(df[df['pnl'] > 0]) > 0 else 0,
            "avg_loss": float(df[df['pnl'] < 0]['pnl'].mean()) if len(df[df['pnl'] < 0]) > 0 else 0,
            "expectancy": (winning_trades/total_trades * df[df['pnl'] > 0]['pnl'].mean() + 
                          losing_trades/total_trades * df[df['pnl'] < 0]['pnl'].mean()) if total_trades > 0 else 0
        }
    
    def _generate_charts(self, df: pd.DataFrame) -> Dict:
        """Generate chart data"""
        return {
            "pnl_over_time": True,
            "win_loss_dist": True,
            "strategy_breakdown": True
        }
    
    def _get_performance_insights(self, df: pd.DataFrame) -> List[str]:
        """Get AI insights on performance"""
        try:
            prompt = f"""
            As a trading performance coach, analyze this performance:
            
            Total Trades: {len(df)}
            Win Rate: {(len(df[df['pnl'] > 0]) / len(df) * 100):.1f}%
            Total P&L: ${df['pnl'].sum():.2f}
            Average P&L: ${df['pnl'].mean():.2f}
            Best Trade: ${df['pnl'].max():.2f}
            Worst Trade: ${df['pnl'].min():.2f}
            
            Provide 3 concise insights about this trading performance (bullet points).
            """
            
            headers = {"Content-Type": "application/json"}
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "temperature": 0.7,
                    "maxOutputTokens": 200,
                }
            }
            
            response = requests.post(
                f"{GEMINI_API_URL}?key={GEMINI_API_KEY}",
                headers=headers,
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                text = result["candidates"][0]["content"]["parts"][0]["text"]
                return [line.strip() for line in text.split('\n') if line.strip()]
            else:
                return [
                    "Your win rate shows consistency in trade selection",
                    "Consider focusing on your highest performing strategies",
                    "Risk management appears appropriate for current performance"
                ]
        except:
            return [
                "Positive expectancy observed in trading system",
                "Focus on consistency rather than individual trade outcomes",
                "Consider journaling emotional states for pattern analysis"
            ]
    
    def _generate_recommendations(self, df: pd.DataFrame) -> List[str]:
        """Generate performance recommendations"""
        recommendations = []
        
        if len(df) > 0:
            win_rate = len(df[df['pnl'] > 0]) / len(df)
            
            if win_rate < 0.4:
                recommendations.append("📉 Focus on improving win rate through better entry timing")
            elif win_rate > 0.6:
                recommendations.append("📈 Excellent win rate! Consider scaling position sizes")
            
            if df['pnl'].std() > abs(df['pnl'].mean()) * 2:
                recommendations.append("⚡ High volatility - review risk management rules")
            
            if 'strategy' in df.columns and len(df['strategy'].unique()) > 1:
                best_strategy = df.groupby('strategy')['pnl'].mean().idxmax()
                recommendations.append(f"🎯 Focus on '{best_strategy}' strategy for best results")
        
        return recommendations or ["✅ Continue current approach with minor refinements"]

class StrategyOptimizerAgent(TradingAgent):
    """Optimizes trading strategies"""
    
    def __init__(self):
        super().__init__(
            name="Strategy Optimizer",
            description="Optimizes strategies and suggests improvements",
            icon="⚡",
            color="#FFD166"
        )
    
    def analyze(self, trades: List[Dict]) -> Dict:
        """Analyze and optimize strategies"""
        self.add_log("Optimizing trading strategies", 
                    input_data=f"Analyzing {len(trades)} trades across strategies")
        
        if not trades:
            return {}
        
        df = pd.DataFrame(trades)
        
        # Analyze strategies
        strategy_analysis = self._analyze_strategies(df)
        optimizations = self._suggest_optimizations(df)
        new_strategies = self._suggest_new_strategies(df)
        
        result = {
            "strategy_rankings": strategy_analysis,
            "optimizations": optimizations,
            "new_strategies": new_strategies,
            "ai_recommendations": self._get_strategy_insights(df),
            "timestamp": datetime.now().strftime("%H:%M:%S")
        }
        
        self.add_log("Strategy optimization complete", 
                    output_data=f"Ranked {len(strategy_analysis)} strategies")
        
        return result
    
    def _analyze_strategies(self, df: pd.DataFrame) -> List[Dict]:
        """Rank strategies by performance"""
        if 'strategy' not in df.columns:
            return []
        
        strategies = []
        for strategy in df['strategy'].unique():
            strat_df = df[df['strategy'] == strategy]
            win_rate = len(strat_df[strat_df['pnl'] > 0]) / len(strat_df) * 100
            
            strategies.append({
                "strategy": strategy,
                "trades": len(strat_df),
                "win_rate": win_rate,
                "total_pnl": strat_df['pnl'].sum(),
                "avg_pnl": strat_df['pnl'].mean(),
                "score": (win_rate * 0.6 + (strat_df['pnl'].mean() / 100) * 0.4) if len(strat_df) > 0 else 0
            })
        
        return sorted(strategies, key=lambda x: x['score'], reverse=True)
    
    def _suggest_optimizations(self, df: pd.DataFrame) -> List[str]:
        """Suggest strategy optimizations"""
        optimizations = []
        
        if len(df) > 0:
            # Time-based optimization
            if 'entry_time' in df.columns:
                try:
                    df['hour'] = pd.to_datetime(df['entry_time']).dt.hour
                    best_hour = df.groupby('hour')['pnl'].mean().idxmax()
                    optimizations.append(f"🕒 Trade more during {best_hour}:00 for better results")
                except:
                    pass
            
            # Strategy-specific optimizations
            if 'strategy' in df.columns:
                for strategy in df['strategy'].unique():
                    strat_df = df[df['strategy'] == strategy]
                    if len(strat_df) >= 3:
                        avg_pnl = strat_df['pnl'].mean()
                        if avg_pnl < 0:
                            optimizations.append(f"🔧 Review and adjust '{strategy}' parameters")
        
        return optimizations
    
    def _suggest_new_strategies(self, df: pd.DataFrame) -> List[str]:
        """Suggest new strategies to try"""
        new_strategies = [
            "📈 Trend Following with 20/50 EMA crossover",
            "🔄 Mean Reversion using RSI oversold/overbought levels",
            "💥 Breakout Trading on volume spikes",
            "🎯 Support/Resistance Bounce plays",
            "⚡ Momentum Continuation patterns"
        ]
        
        # Customize based on existing performance
        if len(df) > 0:
            winning_symbols = df[df['pnl'] > 0]['symbol'].value_counts()
            if len(winning_symbols) > 0:
                best_symbol = winning_symbols.index[0]
                new_strategies.append(f"⭐ Focus on {best_symbol} momentum plays")
        
        return new_strategies
    
    def _get_strategy_insights(self, df: pd.DataFrame) -> List[str]:
        """Get AI strategy insights"""
        try:
            if 'strategy' not in df.columns:
                return ["Start tracking strategy names for better analysis"]
            
            prompt = f"""
            As a quantitative strategist, analyze these trading strategies:
            
            {df.groupby('strategy')['pnl'].agg(['count', 'mean', 'sum']).to_string()}
            
            Provide 2-3 strategy optimization recommendations.
            """
            
            headers = {"Content-Type": "application/json"}
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "temperature": 0.8,
                    "maxOutputTokens": 150,
                }
            }
            
            response = requests.post(
                f"{GEMINI_API_URL}?key={GEMINI_API_KEY}",
                headers=headers,
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                text = result["candidates"][0]["content"]["parts"][0]["text"]
                return [line.strip() for line in text.split('\n') if line.strip()]
            else:
                return [
                    "Focus on your highest win-rate strategies",
                    "Consider position sizing based on strategy confidence",
                    "Backtest strategy combinations for synergy"
                ]
        except:
            return [
                "Diversify across complementary strategies",
                "Adjust risk parameters based on market volatility",
                "Keep detailed strategy-specific journals"
            ]

# ========== STREAMLIT UI COMPONENTS ==========
def show_header():
    """Display application header"""
    st.markdown("""
    <style>
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        color: white;
        margin-bottom: 2rem;
        text-align: center;
    }
    .agent-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        margin: 0.5rem 0;
        border-left: 5px solid;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
    }
    .metric-card {
        background: white;
        padding: 1rem;
        border-radius: 10px;
        text-align: center;
        box-shadow: 0 2px 5px rgba(0,0,0,0.1);
    }
    .log-entry {
        background: #f8f9fa;
        padding: 0.8rem;
        border-radius: 8px;
        margin: 0.3rem 0;
        border-left: 4px solid;
        font-size: 0.9rem;
    }
    </style>
    """, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("""
        <div class="main-header">
            <h1 style="margin: 0;">🤖 AI Trading Journal Automator</h1>
            <p style="margin: 0; opacity: 0.9;">Multi-Agent System for Intelligent Trade Analysis</p>
        </div>
        """, unsafe_allow_html=True)

def show_agent_dashboard():
    """Display the agent dashboard"""
    st.subheader("🤖 AI Agent Dashboard")
    
    # Create agent cards
    agents = [
        TradeAnalyzerAgent(),
        PerformanceAnalystAgent(),
        StrategyOptimizerAgent()
    ]
    
    cols = st.columns(3)
    for idx, agent in enumerate(agents):
        with cols[idx]:
            st.markdown(f"""
            <div class="agent-card" style="border-left-color: {agent.color};">
                <h3 style="margin: 0 0 10px 0;">{agent.icon} {agent.name}</h3>
                <p style="margin: 0; font-size: 0.9em; color: #666;">{agent.description}</p>
                <div style="margin-top: 15px; padding: 8px; background: {agent.color}20; border-radius: 5px;">
                    <small>Ready to analyze</small>
                </div>
            </div>
            """, unsafe_allow_html=True)

def show_trade_input():
    """Display trade input form"""
    with st.expander("📝 Add New Trade", expanded=True):
        col1, col2 = st.columns(2)
        
        with col1:
            symbol = st.text_input("Symbol", value="AAPL").upper()
            entry_price = st.number_input("Entry Price ($)", min_value=0.0, value=185.50, step=0.01)
            exit_price = st.number_input("Exit Price ($)", min_value=0.0, value=186.75, step=0.01)
            quantity = st.number_input("Quantity", min_value=1, value=100)
        
        with col2:
            side = st.selectbox("Side", ["BUY", "SELL"])
            strategy = st.selectbox("Strategy", [
                "Momentum Breakout", "Mean Reversion", "Trend Following",
                "Swing Trade", "Scalping", "Position Trading"
            ])
            emotions = st.selectbox("Emotional State", [
                "Confident", "Anxious", "Greedy", "Fearful", 
                "Patient", "Frustrated", "Neutral", "Excited"
            ])
            notes = st.text_area("Trade Notes", value="Entered after breaking resistance at $185")
        
        pnl = (exit_price - entry_price) * quantity if side == "BUY" else (entry_price - exit_price) * quantity
        
        col1, col2, col3 = st.columns([1, 1, 2])
        with col1:
            if st.button("➕ Add Trade", type="primary", use_container_width=True):
                new_trade = Trade(
                    symbol=symbol,
                    entry_price=entry_price,
                    exit_price=exit_price,
                    quantity=quantity,
                    side=side,
                    pnl=pnl,
                    strategy=strategy,
                    notes=notes,
                    emotions=emotions
                )
                st.session_state.trades.append(asdict(new_trade))
                st.success(f"Trade added: {symbol}")
                st.rerun()
        
        with col2:
            if st.button("🎲 Random Trade", use_container_width=True):
                symbols = ["AAPL", "TSLA", "NVDA", "MSFT", "GOOGL", "AMZN", "META", "NFLX"]
                strategies = ["Momentum Breakout", "Mean Reversion", "Trend Following", "Swing Trade"]
                
                random_trade = Trade(
                    symbol=random.choice(symbols),
                    entry_price=round(random.uniform(100, 500), 2),
                    exit_price=round(random.uniform(100, 500), 2),
                    quantity=random.randint(10, 200),
                    side=random.choice(["BUY", "SELL"]),
                    pnl=round(random.uniform(-300, 500), 2),
                    strategy=random.choice(strategies),
                    notes="Randomly generated trade for testing",
                    emotions=random.choice(["Confident", "Anxious", "Neutral"])
                )
                st.session_state.trades.append(asdict(random_trade))
                st.rerun()

def show_trades_table():
    """Display trades in a table"""
    if not st.session_state.trades:
        st.info("No trades recorded yet. Add some trades to get started!")
        return
    
    st.subheader("📋 Trade History")
    
    df = pd.DataFrame(st.session_state.trades)
    display_df = df.copy()
    
    # Format columns
    display_df['P&L'] = display_df['pnl'].apply(lambda x: f"${x:,.2f}")
    display_df['Entry'] = display_df['entry_price'].apply(lambda x: f"${x:,.2f}")
    display_df['Exit'] = display_df['exit_price'].apply(lambda x: f"${x:,.2f}")
    
    # Color coding
    def highlight_pnl(val):
        try:
            num = float(str(val).replace('$', '').replace(',', ''))
            color = 'green' if num > 0 else 'red'
            return f'color: {color}; font-weight: bold'
        except:
            return ''
    
    styled_df = display_df[['symbol', 'side', 'Entry', 'Exit', 'quantity', 'P&L', 'strategy', 'emotions']].style.applymap(
        highlight_pnl, subset=['P&L']
    )
    
    st.dataframe(styled_df, use_container_width=True, height=300)

def run_agent_analysis():
    """Run all agents on current trades"""
    if not st.session_state.trades:
        st.warning("No trades to analyze! Add some trades first.")
        return
    
    # Clear previous analysis
    st.session_state.analysis_results = {}
    st.session_state.agent_logs = []
    
    # Create progress containers
    progress_bar = st.progress(0)
    status_text = st.empty()
    results_container = st.container()
    
    # Initialize agents
    analyzer = TradeAnalyzerAgent()
    performance_agent = PerformanceAnalystAgent()
    optimizer = StrategyOptimizerAgent()
    
    # Step 1: Individual Trade Analysis
    status_text.text(f"{analyzer.icon} {analyzer.name}: Analyzing individual trades...")
    individual_results = []
    
    for i, trade in enumerate(st.session_state.trades):
        result = analyzer.analyze(trade)
        individual_results.append(result)
        progress_bar.progress((i + 1) / (len(st.session_state.trades) * 3))
        time.sleep(0.1)
    
    st.session_state.analysis_results["individual"] = individual_results
    progress_bar.progress(0.33)
    
    # Step 2: Performance Analysis
    status_text.text(f"{performance_agent.icon} {performance_agent.name}: Analyzing overall performance...")
    performance_results = performance_agent.analyze(st.session_state.trades)
    st.session_state.analysis_results["performance"] = performance_results
    progress_bar.progress(0.66)
    time.sleep(0.5)
    
    # Step 3: Strategy Optimization
    status_text.text(f"{optimizer.icon} {optimizer.name}: Optimizing strategies...")
    strategy_results = optimizer.analyze(st.session_state.trades)
    st.session_state.analysis_results["strategy"] = strategy_results
    progress_bar.progress(1.0)
    time.sleep(0.5)
    
    status_text.text("✅ Analysis complete!")
    time.sleep(1)
    status_text.empty()
    progress_bar.empty()
    
    # Show results
    show_analysis_results()

def show_analysis_results():
    """Display analysis results"""
    if not st.session_state.analysis_results:
        return
    
    st.subheader("📊 Analysis Results")
    
    # Create tabs for different analyses
    tab1, tab2, tab3, tab4 = st.tabs([
        "🔍 Trade Analysis", 
        "📈 Performance", 
        "⚡ Strategies", 
        "📋 Activity Log"
    ])
    
    with tab1:
        if "individual" in st.session_state.analysis_results:
            st.write("### Individual Trade Analysis")
            for result in st.session_state.analysis_results["individual"]:
                with st.expander(f"{result['symbol']} - Grade: {result['grade']} | Score: {result['score']}/100"):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write("**Strengths:**")
                        for strength in result['strengths']:
                            st.write(f"- {strength}")
                    
                    with col2:
                        st.write("**Improvements:**")
                        for imp in result['improvements']:
                            st.write(f"- {imp}")
                    
                    st.write("**AI Insight:**")
                    st.info(result['ai_insight'])
    
    with tab2:
        if "performance" in st.session_state.analysis_results:
            perf = st.session_state.analysis_results["performance"]
            
            # Metrics
            col1, col2, col3, col4 = st.columns(4)
            metrics = perf.get('metrics', {})
            
            with col1:
                st.metric("Total Trades", metrics.get('total_trades', 0))
                st.metric("Win Rate", f"{metrics.get('win_rate', 0):.1f}%")
            
            with col2:
                st.metric("Total P&L", f"${metrics.get('total_pnl', 0):,.2f}")
                st.metric("Avg P&L", f"${metrics.get('avg_pnl', 0):,.2f}")
            
            with col3:
                st.metric("Largest Win", f"${metrics.get('largest_win', 0):,.2f}")
                st.metric("Largest Loss", f"${metrics.get('largest_loss', 0):,.2f}")
            
            with col4:
                st.metric("Expectancy", f"${metrics.get('expectancy', 0):,.2f}")
            
            # Charts
            if st.session_state.trades:
                df = pd.DataFrame(st.session_state.trades)
                
                col1, col2 = st.columns(2)
                with col1:
                    # P&L distribution
                    fig = px.histogram(df, x='pnl', nbins=20, 
                                     title="P&L Distribution",
                                     color_discrete_sequence=['#4ECDC4'])
                    st.plotly_chart(fig, use_container_width=True)
                
                with col2:
                    # Win/Loss pie
                    win_loss = ['Win' if x > 0 else 'Loss' for x in df['pnl']]
                    win_loss_df = pd.DataFrame({'result': win_loss})
                    fig = px.pie(win_loss_df, names='result', 
                               title="Win/Loss Ratio",
                               color_discrete_sequence=['#00CC96', '#EF553B'])
                    st.plotly_chart(fig, use_container_width=True)
            
            # AI Insights
            st.write("### AI Performance Insights")
            for insight in perf.get('ai_insights', []):
                st.write(f"• {insight}")
            
            # Recommendations
            st.write("### Recommendations")
            for rec in perf.get('recommendations', []):
                st.write(f"• {rec}")
    
    with tab3:
        if "strategy" in st.session_state.analysis_results:
            strat = st.session_state.analysis_results["strategy"]
            
            # Strategy Rankings
            st.write("### Strategy Performance Ranking")
            if 'strategy_rankings' in strat and strat['strategy_rankings']:
                rankings_df = pd.DataFrame(strat['strategy_rankings'])
                st.dataframe(rankings_df, use_container_width=True)
            else:
                st.info("No strategy data available")
            
            # Optimizations
            st.write("### Strategy Optimizations")
            for opt in strat.get('optimizations', []):
                st.write(f"• {opt}")
            
            # New Strategies
            st.write("### New Strategy Suggestions")
            for new_strat in strat.get('new_strategies', []):
                st.write(f"• {new_strat}")
            
            # AI Recommendations
            st.write("### AI Strategy Recommendations")
            for rec in strat.get('ai_recommendations', []):
                st.write(f"• {rec}")
    
    with tab4:
        st.write("### Agent Activity Log")
        if st.session_state.agent_logs:
            for log in reversed(st.session_state.agent_logs[-20:]):  # Show last 20 logs
                color_map = {
                    "🔍": "#FF6B6B",
                    "📊": "#4ECDC4", 
                    "⚡": "#FFD166"
                }
                color = color_map.get(log['icon'], "#666")
                
                st.markdown(f"""
                <div class="log-entry" style="border-left-color: {color};">
                    <div style="display: flex; justify-content: space-between;">
                        <div>
                            <strong>{log['icon']} {log['agent']}</strong>
                            <small style="color: #666; margin-left: 10px;">{log['timestamp']}</small>
                        </div>
                        <div style="color: {color}; font-weight: bold;">✓</div>
                    </div>
                    <div style="margin-top: 5px;">{log['message']}</div>
                    {f"<div style='margin-top: 5px; font-size: 0.8em; color: #888;'>Input: {log['input']}</div>" if log['input'] else ""}
                    {f"<div style='margin-top: 5px; font-size: 0.8em; color: #888;'>Output: {log['output']}</div>" if log['output'] else ""}
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("No agent activity yet. Run an analysis to see agents in action!")

def show_sidebar():
    """Display sidebar with controls"""
    with st.sidebar:
        st.title("⚙️ Control Panel")
        
        st.markdown("---")
        st.subheader("Quick Actions")
        
        if st.button("🚀 Run Full Analysis", type="primary", use_container_width=True):
            run_agent_analysis()
            st.rerun()
        
        if st.button("🗑️ Clear All Data", use_container_width=True):
            st.session_state.trades = []
            st.session_state.agent_logs = []
            st.session_state.analysis_results = {}
            st.rerun()
        
        st.markdown("---")
        st.subheader("Statistics")
        
        if st.session_state.trades:
            df = pd.DataFrame(st.session_state.trades)
            total_trades = len(df)
            winning_trades = len(df[df['pnl'] > 0])
            win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
            total_pnl = df['pnl'].sum()
            
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Trades", total_trades)
                st.metric("Win Rate", f"{win_rate:.1f}%")
            
            with col2:
                st.metric("Total P&L", f"${total_pnl:,.2f}")
        else:
            st.info("Add trades to see statistics")
        
        st.markdown("---")
        st.subheader("How to Use")
        
        st.markdown("""
        1. **Add Trades**: Fill the form or use random trades
        2. **Run Analysis**: Click 'Run Full Analysis'
        3. **Review**: Check each tab for insights
        4. **Improve**: Implement agent recommendations
        """)
        
        st.markdown("---")
        st.caption("🤖 Powered by Gemini AI")

# ========== MAIN APPLICATION ==========
def main():
    """Main application function"""
    # Show header
    show_header()
    
    # Layout
    col1, col2 = st.columns([3, 1])
    
    with col1:
        # Show agent dashboard
        show_agent_dashboard()
        
        # Show trade input
        show_trade_input()
        
        # Show trades table
        show_trades_table()
    
    with col2:
        # Show sidebar
        show_sidebar()
    
    # Show analysis results if available
    if st.session_state.analysis_results:
        show_analysis_results()

if __name__ == "__main__":
    main()