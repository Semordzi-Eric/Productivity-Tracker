"""
pages/4_Trading_Journal.py  (enhanced)
----------------------------------------
XAUUSD journal with MT4/MT5 CSV import, smart defaults, clone-last-trade.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import pandas as pd
from datetime import date, timedelta

from database.db import init_db, add_trade, get_all_trades, delete_trade
from utils.calculations import calculate_pnl, win_rate, equity_curve
from utils.charts import bar_chart, donut_chart, equity_curve_chart, line_chart
from utils.smart_defaults import get_common_strategies, get_last_trade
from utils.import_parser import parse_mt4_csv, parse_generic_csv_preview

st.set_page_config(page_title="Trading Journal", page_icon="📈", layout="wide")
init_db()

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }
.section-header { font-size:1.25rem; font-weight:700; color:#E2E8F0;
    padding-bottom:6px; border-bottom:2px solid rgba(124,58,237,0.35); margin-bottom:18px; }
.stButton > button {
    background: linear-gradient(135deg, #7C3AED, #06B6D4);
    color: white;
    border: none !important;
    border-radius: 10px;
    font-weight: 600;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.2);
}
.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 20px rgba(124,58,237,0.5);
}
.stButton > button:active {
    transform: translateY(1px);
}
[data-testid="stMetricValue"] { font-size:1.6rem !important; font-weight:700 !important; color:#7C3AED !important; }
#MainMenu, footer { visibility: hidden; }
</style>""", unsafe_allow_html=True)

ALL_STRATEGIES = ["Breakout","Trend Following","Mean Reversion","Support/Resistance","News/Fundamental","Price Action","Other"]

st.markdown('<div class="section-header">📈 Forex Trading Journal — XAUUSD (Gold)</div>', unsafe_allow_html=True)

df = get_all_trades()
if not df.empty:
    df["trade_date"] = pd.to_datetime(df["trade_date"])

today      = date.today()
week_start = today - timedelta(days=today.weekday())
df_week    = df[df["trade_date"] >= str(week_start)] if not df.empty else pd.DataFrame()

total_pnl    = round(df["pnl"].sum(), 2)     if not df.empty else 0.0
total_wr     = win_rate(df)                   if not df.empty else 0.0
week_pnl     = round(df_week["pnl"].sum(), 2) if not df_week.empty else 0.0
week_wr      = win_rate(df_week)              if not df_week.empty else 0.0
avg_rr       = round(df["rr_ratio"].mean(),2) if not df.empty else 0.0
pnl_sign     = "+" if total_pnl >= 0 else ""

k1,k2,k3,k4,k5 = st.columns(5)
k1.metric("💰 Total P&L",    f"{pnl_sign}${total_pnl}")
k2.metric("🎯 Win Rate",     f"{total_wr}%")
k3.metric("📋 Total Trades", str(len(df)))
k4.metric("📅 Week P&L",     f"{'+'if week_pnl>=0 else ''}${week_pnl}")
k5.metric("⚖️ Avg R:R",      str(avg_rr))
st.markdown("<br>", unsafe_allow_html=True)

tab_charts, tab_log, tab_add, tab_import = st.tabs(["📊 Analytics","📋 Trade Log","➕ Log Trade","📂 Import MT4/MT5"])

with tab_charts:
    if df.empty:
        st.info("No trades yet. Log or import your first trade.")
    else:
        sorted_df = df.sort_values("trade_date")
        cum_pnl   = sorted_df["pnl"].cumsum()
        st.plotly_chart(equity_curve_chart(cum_pnl, sorted_df["trade_date"]),
                        use_container_width=True, config={"displayModeBar":False})
        c1,c2 = st.columns(2)
        with c1:
            oc = df["outcome"].value_counts()
            st.plotly_chart(donut_chart(oc.index.tolist(), oc.values.tolist(), "🏆 Win/Loss/BE"),
                            use_container_width=True, config={"displayModeBar":False})
        with c2:
            sp = df.groupby("strategy")["pnl"].sum().reset_index()
            sp.columns=["Strategy","PnL"]
            st.plotly_chart(bar_chart(sp,"Strategy","PnL","🎯 P&L by Strategy"),
                            use_container_width=True, config={"displayModeBar":False})
        c3,c4 = st.columns(2)
        with c3:
            df["week"] = df["trade_date"].dt.strftime("W%W %Y")
            wc = df.groupby("week").size().reset_index(name="count")
            st.plotly_chart(bar_chart(wc,"week","count","📅 Trades/Week"),
                            use_container_width=True, config={"displayModeBar":False})
        with c4:
            dc = df["direction"].value_counts()
            st.plotly_chart(donut_chart(dc.index.tolist(), dc.values.tolist(),"⬆️⬇️ Buy vs Sell"),
                            use_container_width=True, config={"displayModeBar":False})

        st.markdown("##### 🎯 Strategy Breakdown")
        sg = df.groupby("strategy").agg(
            Trades=("outcome","count"),
            Wins=("outcome", lambda x:(x=="Win").sum()),
            PnL=("pnl","sum"),
            Avg_RR=("rr_ratio","mean"),
        ).reset_index()
        sg["Win Rate %"] = (sg["Wins"]/sg["Trades"]*100).round(1)
        sg["PnL"] = sg["PnL"].round(2); sg["Avg_RR"] = sg["Avg_RR"].round(2)
        st.dataframe(sg.rename(columns={"strategy":"Strategy","Avg_RR":"Avg R:R"})[
            ["Strategy","Trades","Wins","Win Rate %","PnL","Avg R:R"]],
            use_container_width=True, hide_index=True)

with tab_log:
    if df.empty:
        st.info("No trades yet.")
    else:
        display = df.copy()
        display["trade_date"] = display["trade_date"].dt.strftime("%Y-%m-%d")
        display["pnl"] = display["pnl"].apply(lambda x: f"{'+'if x>=0 else ''}${x:.2f}")
        st.dataframe(display[["trade_date","direction","entry_price","exit_price",
                               "lot_size","strategy","outcome","pnl","rr_ratio","notes"]].rename(
            columns={"trade_date":"Date","direction":"Dir","entry_price":"Entry","exit_price":"Exit",
                     "lot_size":"Lots","strategy":"Strategy","outcome":"Outcome","pnl":"P&L",
                     "rr_ratio":"R:R","notes":"Notes"}),
            use_container_width=True, hide_index=True)
        st.markdown("---")
        d1,_ = st.columns([2,6])
        with d1:
            del_id = st.number_input("Delete trade by ID", min_value=1, step=1, value=1)
            if st.button("🗑️ Delete Trade"):
                delete_trade(int(del_id)); st.success("Deleted."); st.rerun()

with tab_add:
    last = get_last_trade(df)
    # Smart strategy suggestions
    common_strats = get_common_strategies(df)
    strat_list = list(dict.fromkeys(common_strats + ALL_STRATEGIES))

    if last:
        st.markdown(f"**🔁 Clone Last Trade** — *{last.get('direction','?')} "
                    f"@ {last.get('entry_price','?')} | {last.get('strategy','?')}*")
        if st.button("🔁 Clone Today"):
            lt = last
            pnl = calculate_pnl(lt["direction"], float(lt["entry_price"]),
                                  float(lt["exit_price"]), float(lt["lot_size"]))
            add_trade(date.today(), lt["direction"], float(lt["entry_price"]),
                      float(lt["exit_price"]), float(lt["lot_size"]),
                      lt["strategy"], lt["outcome"], pnl, float(lt["rr_ratio"]),
                      "Cloned from last trade")
            st.success("✅ Last trade cloned!"); st.rerun()
        st.markdown("---")

    with st.form("add_trade_form", clear_on_submit=True):
        r1c1,r1c2,r1c3 = st.columns(3)
        with r1c1:
            t_date    = st.date_input("📆 Date", value=date.today())
            direction = st.selectbox("⬆️⬇️ Direction",["Buy","Sell"])
        with r1c2:
            entry_price = st.number_input("🎯 Entry", value=2000.0, step=0.1, format="%.2f")
            exit_price  = st.number_input("🏁 Exit",  value=2010.0, step=0.1, format="%.2f")
        with r1c3:
            lot_size = st.number_input("📦 Lot Size", min_value=0.01, max_value=100.0, value=0.10, step=0.01, format="%.2f")
            strategy = st.selectbox("🎯 Strategy", strat_list)

        r2c1,r2c2,r2c3 = st.columns(3)
        with r2c1:
            outcome  = st.selectbox("🏆 Outcome",["Win","Loss","BE"])
        with r2c2:
            rr_ratio = st.number_input("⚖️ R:R", min_value=0.0, max_value=20.0, value=2.0, step=0.1, format="%.1f")
        with r2c3:
            auto_pnl = calculate_pnl(direction, entry_price, exit_price, lot_size)
            st.metric("💰 Auto P&L", f"{'+'if auto_pnl>=0 else ''}${auto_pnl}")

        notes = st.text_area("📝 Notes", placeholder="Setup, market context, lessons…", height=80)
        if st.form_submit_button("💾 Save Trade", use_container_width=True):
            add_trade(t_date, direction, entry_price, exit_price, lot_size,
                      strategy, outcome, auto_pnl, rr_ratio, notes.strip())
            st.success(f"✅ Trade saved — P&L: {'+'if auto_pnl>=0 else ''}${auto_pnl}"); st.rerun()

with tab_import:
    st.markdown("##### 📂 Import Trades from MT4/MT5 CSV")
    st.markdown("""Upload your broker's trade history export. The parser auto-maps common MT4/MT5 column names.
    Filters XAUUSD/GOLD trades automatically if a symbol column is present.""")

    mode = st.radio("Import mode", ["🤖 Auto-parse (MT4/MT5)", "🔍 Preview & map manually"], horizontal=True)
    uploaded = st.file_uploader("Choose CSV", type=["csv"], key="trade_csv_up")

    if uploaded:
        if "Auto" in mode:
            parsed_df, err = parse_mt4_csv(uploaded)
            if err:
                st.error(f"❌ {err}")
                st.markdown("💡 Try 'Preview & map manually' mode instead.")
            elif parsed_df is not None and not parsed_df.empty:
                st.success(f"✅ Detected {len(parsed_df)} trades. Preview:")
                st.dataframe(parsed_df, use_container_width=True, hide_index=True)
                c1,c2 = st.columns(2)
                with c1:
                    st.metric("Total P&L", f"${parsed_df['pnl'].sum():.2f}")
                with c2:
                    wins = (parsed_df['outcome']=='Win').sum()
                    st.metric("Win Rate", f"{round(wins/len(parsed_df)*100,1)}%")

                if st.button("📥 Import All Trades", use_container_width=True):
                    count = 0
                    for _, row in parsed_df.iterrows():
                        try:
                            add_trade(row["trade_date"], row["direction"],
                                      float(row["entry_price"]), float(row["exit_price"]),
                                      float(row["lot_size"]), str(row["strategy"]),
                                      str(row["outcome"]), float(row["pnl"]),
                                      float(row.get("rr_ratio", 0.0)), str(row.get("notes","")))
                            count += 1
                        except Exception as e:
                            st.warning(f"Skipped row: {e}")
                    st.success(f"✅ Imported {count} trades!"); st.rerun()
        else:
            raw_df, err = parse_generic_csv_preview(uploaded)
            if err:
                st.error(str(err))
            elif raw_df is not None:
                st.info(f"Detected {len(raw_df)} rows and columns: `{', '.join(raw_df.columns.tolist())}`")
                st.dataframe(raw_df.head(5), use_container_width=True, hide_index=True)
                st.markdown("**Map your columns:**")
                cols = ["— skip —"] + raw_df.columns.tolist()
                mc1,mc2 = st.columns(2)
                with mc1:
                    m_date  = st.selectbox("trade_date column",  cols)
                    m_entry = st.selectbox("entry_price column", cols)
                    m_exit  = st.selectbox("exit_price column",  cols)
                    m_lots  = st.selectbox("lot_size column",    cols)
                with mc2:
                    m_dir   = st.selectbox("direction column",   cols)
                    m_pnl   = st.selectbox("pnl column",         cols)
                    m_strat = st.selectbox("strategy column",    cols)
                    m_notes = st.selectbox("notes column",       cols)

                if st.button("📥 Import with Mapping", use_container_width=True):
                    mapping = {m_date:"trade_date", m_entry:"entry_price", m_exit:"exit_price",
                               m_lots:"lot_size",  m_dir:"direction",     m_pnl:"pnl",
                               m_strat:"strategy", m_notes:"notes"}
                    mapping = {k:v for k,v in mapping.items() if k != "— skip —"}
                    mapped = raw_df.rename(columns=mapping)
                    count = 0
                    for _, row in mapped.iterrows():
                        try:
                            pnl      = float(row.get("pnl", 0))
                            outcome  = "Win" if pnl > 0 else ("Loss" if pnl < 0 else "BE")
                            add_trade(
                                str(row.get("trade_date", date.today())),
                                str(row.get("direction", "Buy")),
                                float(row.get("entry_price", 0)),
                                float(row.get("exit_price",  0)),
                                float(row.get("lot_size",    0.01)),
                                str(row.get("strategy", "Imported")),
                                outcome, pnl, 0.0,
                                str(row.get("notes", "Mapped import"))
                            )
                            count += 1
                        except Exception as e:
                            st.warning(f"Skipped: {e}")
                    st.success(f"✅ Imported {count} trades!"); st.rerun()

    st.markdown("---")
    st.markdown("**📝 MT4/MT5 History Export Format Example:**")
    st.code("Open Time,Type,Lots,Symbol,Open Price,Close Price,Profit,Comment\n2026-03-28 19:00,Buy,0.10,XAUUSD,2000.00,2015.00,150.00,", language="csv")
