import streamlit as st
import yfinance as yf
import pandas as pd

st.set_page_config(page_title="Nifty 50 Screener", page_icon="📈", layout="wide")

# ── Styling ──────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;600&display=swap');

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; background: #0a0a0f; color: #e8e8e8; }

.header { font-family: 'Space Mono', monospace; font-size: 2.2rem; font-weight: 700;
  background: linear-gradient(90deg, #00ff88, #00ccff); -webkit-background-clip: text;
  -webkit-text-fill-color: transparent; margin-bottom: 0; }
.sub { color: #666; font-size: 0.85rem; margin-top: 0; letter-spacing: 2px; text-transform: uppercase; }

.metric-card { background: #12121a; border: 1px solid #1e1e2e; border-radius: 8px;
  padding: 16px 20px; margin: 4px 0; }

.tag-buy    { background:#00ff8822; color:#00ff88; border:1px solid #00ff8855;
  padding:3px 12px; border-radius:20px; font-size:0.78rem; font-weight:600; }
.tag-watch  { background:#ffcc0022; color:#ffcc00; border:1px solid #ffcc0055;
  padding:3px 12px; border-radius:20px; font-size:0.78rem; font-weight:600; }
.tag-avoid  { background:#ff444422; color:#ff4444; border:1px solid #ff444455;
  padding:3px 12px; border-radius:20px; font-size:0.78rem; font-weight:600; }

div[data-testid="stDataFrame"] { border: 1px solid #1e1e2e; border-radius: 8px; }
.stButton button { background: linear-gradient(90deg,#00ff88,#00ccff); color:#000;
  font-weight:700; border:none; border-radius:6px; padding:8px 24px; font-family:'Space Mono',monospace; }
section[data-testid="stSidebar"] { background:#0d0d14; border-right:1px solid #1e1e2e; }
</style>
""", unsafe_allow_html=True)

# ── Nifty 50 tickers ─────────────────────────────────────────────────────────
NIFTY50 = [
    "RELIANCE.NS","TCS.NS","HDFCBANK.NS","BHARTIARTL.NS","ICICIBANK.NS",
    "INFOSYS.NS","SBIN.NS","HINDUNILVR.NS","ITC.NS","LT.NS",
    "KOTAKBANK.NS","AXISBANK.NS","MARUTI.NS","SUNPHARMA.NS","TITAN.NS",
    "ULTRACEMCO.NS","BAJFINANCE.NS","WIPRO.NS","NTPC.NS","ONGC.NS",
    "POWERGRID.NS","M&M.NS","HCLTECH.NS","ADANIENT.NS","COALINDIA.NS",
    "TATAMOTORS.NS","TATASTEEL.NS","JSWSTEEL.NS","BAJAJFINSV.NS","NESTLEIND.NS",
    "TECHM.NS","DRREDDY.NS","CIPLA.NS","ASIANPAINT.NS","BRITANNIA.NS",
    "DIVISLAB.NS","EICHERMOT.NS","HEROMOTOCO.NS","HINDALCO.NS","INDUSINDBK.NS",
    "SBILIFE.NS","HDFCLIFE.NS","APOLLOHOSP.NS","GRASIM.NS","TATACONSUM.NS",
    "BPCL.NS","ADANIPORTS.NS","BAJAJ-AUTO.NS","UPL.NS","BEL.NS"
]

# ── Signal logic ──────────────────────────────────────────────────────────────
def get_signal(row):
    score = 0
    if row["Above 50D MA"]:  score += 1
    if row["Above 200D MA"]: score += 1
    if row["RSI"] and 40 < row["RSI"] < 65: score += 1
    if row["P/E"] and row["P/E"] < 30:      score += 1
    if score >= 3: return "BUY"
    if score == 2: return "WATCH"
    return "AVOID"

def signal_tag(s):
    cls = {"BUY":"tag-buy","WATCH":"tag-watch","AVOID":"tag-avoid"}.get(s,"tag-avoid")
    return f'<span class="{cls}">{s}</span>'

# ── Fetch data ────────────────────────────────────────────────────────────────
@st.cache_data(ttl=900)
def fetch_data(tickers):
    rows = []
    for t in tickers:
        try:
            tk = yf.Ticker(t)
            h  = tk.history(period="1y")
            if h.empty: continue
            info    = tk.fast_info
            price   = round(h["Close"].iloc[-1], 2)
            ma50    = round(h["Close"].tail(50).mean(), 2)
            ma200   = round(h["Close"].tail(200).mean(), 2)
            chg1d   = round((h["Close"].iloc[-1]/h["Close"].iloc[-2]-1)*100, 2) if len(h)>1 else None
            chg1w   = round((h["Close"].iloc[-1]/h["Close"].iloc[-5]-1)*100, 2) if len(h)>5 else None
            # RSI
            delta   = h["Close"].diff()
            gain    = delta.clip(lower=0).rolling(14).mean()
            loss    = (-delta.clip(upper=0)).rolling(14).mean()
            rs      = gain/loss
            rsi     = round(100 - 100/(1+rs.iloc[-1]), 1)
            pe      = getattr(info,"pe_ratio",None)
            rows.append({
                "Ticker":      t.replace(".NS",""),
                "Price (₹)":  price,
                "1D %":        chg1d,
                "1W %":        chg1w,
                "RSI":         rsi,
                "P/E":         round(pe,1) if pe else None,
                "Above 50D MA":  price > ma50,
                "Above 200D MA": price > ma200,
            })
        except: continue
    df = pd.DataFrame(rows)
    if not df.empty:
        df["Signal"] = df.apply(get_signal, axis=1)
    return df

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Filters")
    sig_filter = st.multiselect("Signal", ["BUY","WATCH","AVOID"],
                                default=["BUY","WATCH","AVOID"])
    rsi_range  = st.slider("RSI Range", 0, 100, (0, 100))
    show_ma    = st.checkbox("Only above 200D MA", value=False)
    st.markdown("---")
    st.markdown("##### About")
    st.markdown("Screens Nifty 50 stocks using RSI, moving averages & P/E. Refreshes every 15 min.")
    st.markdown("⚠️ *Not financial advice.*")

# ── Main ──────────────────────────────────────────────────────────────────────
st.markdown('<p class="header">NIFTY 50 SCREENER</p>', unsafe_allow_html=True)
st.markdown('<p class="sub">Real-time signal scanner · Built with Python + yfinance</p>', unsafe_allow_html=True)
st.markdown("")

if st.button("🔄 Scan Now"):
    st.cache_data.clear()

with st.spinner("Fetching live market data..."):
    df = fetch_data(NIFTY50)

if df.empty:
    st.error("Could not fetch data. Check your internet connection.")
    st.stop()

# Apply filters
fdf = df[df["Signal"].isin(sig_filter)]
fdf = fdf[fdf["RSI"].between(rsi_range[0], rsi_range[1], inclusive="both")]
if show_ma:
    fdf = fdf[fdf["Above 200D MA"] == True]

# ── Summary cards ─────────────────────────────────────────────────────────────
c1, c2, c3, c4 = st.columns(4)
for col, label, val, color in [
    (c1, "Total Stocks", len(df), "#e8e8e8"),
    (c2, "BUY Signals",  len(df[df["Signal"]=="BUY"]),   "#00ff88"),
    (c3, "WATCH Signals",len(df[df["Signal"]=="WATCH"]),  "#ffcc00"),
    (c4, "AVOID Signals",len(df[df["Signal"]=="AVOID"]),  "#ff4444"),
]:
    col.markdown(f"""
    <div class="metric-card">
        <div style="color:#666;font-size:0.75rem;text-transform:uppercase;letter-spacing:1px">{label}</div>
        <div style="color:{color};font-size:2rem;font-weight:700;font-family:'Space Mono',monospace">{val}</div>
    </div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Table ─────────────────────────────────────────────────────────────────────
display = fdf[["Ticker","Price (₹)","1D %","1W %","RSI","P/E","Signal"]].copy()
display = display.sort_values("Signal", key=lambda x: x.map({"BUY":0,"WATCH":1,"AVOID":2}))

# Color helpers
def color_pct(v):
    if pd.isna(v): return ""
    return f"color: {'#00ff88' if v>0 else '#ff4444'}"

def color_signal(v):
    return {"BUY":"color:#00ff88","WATCH":"color:#ffcc00","AVOID":"color:#ff4444"}.get(v,"")

styled = (display.style
    .map(color_pct, subset=["1D %","1W %"])
    .map(color_signal, subset=["Signal"])
    .format({"Price (₹)":"₹{:.2f}","1D %":"{:+.2f}%","1W %":"{:+.2f}%",
             "RSI":"{:.1f}","P/E":lambda x: f"{x:.1f}" if pd.notna(x) else "—"})
    .set_properties(**{"background-color":"#12121a","color":"#e8e8e8","border":"1px solid #1e1e2e"})
)

st.dataframe(styled, use_container_width=True, hide_index=True)

st.markdown(f"<br><div style='color:#333;font-size:0.75rem'>Showing {len(fdf)} of {len(df)} stocks · Data via Yahoo Finance · 15min cache</div>", unsafe_allow_html=True)
