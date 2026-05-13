import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta

st.set_page_config(
    page_title="국내 주식 대시보드",
    page_icon="📈",
    layout="wide",
)

STOCKS = {
    "삼성전자": "005930.KS",
    "SK하이닉스": "000660.KS",
    "NAVER": "035420.KS",
    "카카오": "035720.KS",
    "LG전자": "066570.KS",
    "현대자동차": "005380.KS",
    "POSCO홀딩스": "005490.KS",
    "삼성바이오로직스": "207940.KS",
    "셀트리온": "068270.KS",
    "KB금융": "105560.KS",
}

PERIOD_OPTIONS = {
    "1개월": "1mo",
    "3개월": "3mo",
    "6개월": "6mo",
    "1년": "1y",
    "2년": "2y",
}

st.title("📈 국내 주식 대시보드")
st.caption("KOSPI 대표 종목 10개 실시간 데이터 (yfinance)")

# 사이드바 설정
with st.sidebar:
    st.header("설정")
    selected_period_label = st.selectbox("조회 기간", list(PERIOD_OPTIONS.keys()), index=2)
    selected_period = PERIOD_OPTIONS[selected_period_label]
    selected_stocks = st.multiselect(
        "종목 선택 (차트 비교용)",
        list(STOCKS.keys()),
        default=["삼성전자", "SK하이닉스", "NAVER"],
    )
    st.divider()
    detail_stock = st.selectbox("상세 분석 종목", list(STOCKS.keys()))
    if st.button("데이터 새로고침", use_container_width=True):
        st.cache_data.clear()

# 데이터 로드
@st.cache_data(ttl=300)
def load_ticker_info(ticker_symbol):
    ticker = yf.Ticker(ticker_symbol)
    info = ticker.info
    hist = ticker.history(period="5d")
    return info, hist

@st.cache_data(ttl=300)
def load_history(ticker_symbol, period):
    ticker = yf.Ticker(ticker_symbol)
    return ticker.history(period=period)

# 전체 종목 요약 카드
st.subheader("전체 종목 현황")

with st.spinner("데이터 로딩 중..."):
    summary_rows = []
    for name, symbol in STOCKS.items():
        try:
            info, hist = load_ticker_info(symbol)
            if hist.empty:
                continue
            current = hist["Close"].iloc[-1]
            prev = hist["Close"].iloc[-2] if len(hist) >= 2 else current
            change = current - prev
            change_pct = (change / prev) * 100
            volume = hist["Volume"].iloc[-1]
            summary_rows.append({
                "종목명": name,
                "현재가": current,
                "전일 대비": change,
                "등락률 (%)": change_pct,
                "거래량": volume,
                "52주 최고": info.get("fiftyTwoWeekHigh", None),
                "52주 최저": info.get("fiftyTwoWeekLow", None),
            })
        except Exception:
            continue

    if summary_rows:
        df_summary = pd.DataFrame(summary_rows).set_index("종목명")

        # 메트릭 카드 (5열 2행)
        cols = st.columns(5)
        for i, (name, row) in enumerate(df_summary.iterrows()):
            col = cols[i % 5]
            delta_str = f"{row['등락률 (%)']:+.2f}%"
            col.metric(
                label=name,
                value=f"{row['현재가']:,.0f}원",
                delta=delta_str,
            )

        st.divider()

        # 요약 테이블
        st.subheader("종목별 상세 데이터")
        df_display = df_summary.copy()
        df_display["현재가"] = df_display["현재가"].map("{:,.0f}".format)
        df_display["전일 대비"] = df_display["전일 대비"].map("{:+,.0f}".format)
        df_display["등락률 (%)"] = df_display["등락률 (%)"].map("{:+.2f}%".format)
        df_display["거래량"] = df_display["거래량"].map("{:,.0f}".format)
        df_display["52주 최고"] = df_display["52주 최고"].apply(
            lambda x: f"{x:,.0f}" if pd.notna(x) else "-"
        )
        df_display["52주 최저"] = df_display["52주 최저"].apply(
            lambda x: f"{x:,.0f}" if pd.notna(x) else "-"
        )
        st.dataframe(df_display, use_container_width=True)

st.divider()

# 등락률 막대 차트
st.subheader("등락률 비교")
if summary_rows:
    df_bar = pd.DataFrame(summary_rows)
    colors = ["#ef4444" if v > 0 else "#3b82f6" for v in df_bar["등락률 (%)"]]
    fig_bar = go.Figure(
        go.Bar(
            x=df_bar["종목명"],
            y=df_bar["등락률 (%)"],
            marker_color=colors,
            text=df_bar["등락률 (%)"].map("{:+.2f}%".format),
            textposition="outside",
        )
    )
    fig_bar.update_layout(
        yaxis_title="등락률 (%)",
        showlegend=False,
        height=350,
        plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(gridcolor="rgba(128,128,128,0.2)"),
    )
    fig_bar.add_hline(y=0, line_color="gray", line_width=1)
    st.plotly_chart(fig_bar, use_container_width=True)

st.divider()

# 선택 종목 주가 비교 차트 (정규화)
st.subheader(f"종목 주가 비교 ({selected_period_label}, 첫 날 기준 정규화)")
if selected_stocks:
    with st.spinner("차트 데이터 로딩 중..."):
        fig_compare = go.Figure()
        for name in selected_stocks:
            symbol = STOCKS[name]
            try:
                hist = load_history(symbol, selected_period)
                if hist.empty:
                    continue
                normalized = hist["Close"] / hist["Close"].iloc[0] * 100
                fig_compare.add_trace(
                    go.Scatter(
                        x=hist.index,
                        y=normalized,
                        name=name,
                        mode="lines",
                    )
                )
            except Exception:
                continue

        fig_compare.update_layout(
            yaxis_title="상대 수익률 (시작 = 100)",
            height=450,
            plot_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(gridcolor="rgba(128,128,128,0.2)"),
            xaxis=dict(gridcolor="rgba(128,128,128,0.2)"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        )
        fig_compare.add_hline(y=100, line_dash="dash", line_color="gray", line_width=1)
        st.plotly_chart(fig_compare, use_container_width=True)
else:
    st.info("사이드바에서 비교할 종목을 1개 이상 선택하세요.")

st.divider()

# 상세 종목 캔들스틱 차트
st.subheader(f"{detail_stock} 상세 분석")
with st.spinner(f"{detail_stock} 데이터 로딩 중..."):
    detail_symbol = STOCKS[detail_stock]
    try:
        detail_hist = load_history(detail_symbol, selected_period)
        if not detail_hist.empty:
            col1, col2 = st.columns([2, 1])
            with col1:
                fig_candle = go.Figure(
                    data=[
                        go.Candlestick(
                            x=detail_hist.index,
                            open=detail_hist["Open"],
                            high=detail_hist["High"],
                            low=detail_hist["Low"],
                            close=detail_hist["Close"],
                            name=detail_stock,
                            increasing_line_color="#ef4444",
                            decreasing_line_color="#3b82f6",
                        )
                    ]
                )
                fig_candle.update_layout(
                    title=f"{detail_stock} 캔들스틱",
                    yaxis_title="가격 (원)",
                    xaxis_rangeslider_visible=False,
                    height=400,
                    plot_bgcolor="rgba(0,0,0,0)",
                    yaxis=dict(gridcolor="rgba(128,128,128,0.2)"),
                )
                st.plotly_chart(fig_candle, use_container_width=True)

            with col2:
                st.subheader("거래량")
                fig_vol = px.bar(
                    x=detail_hist.index,
                    y=detail_hist["Volume"],
                    labels={"x": "날짜", "y": "거래량"},
                    color_discrete_sequence=["#6366f1"],
                )
                fig_vol.update_layout(
                    height=400,
                    showlegend=False,
                    plot_bgcolor="rgba(0,0,0,0)",
                    yaxis=dict(gridcolor="rgba(128,128,128,0.2)"),
                )
                st.plotly_chart(fig_vol, use_container_width=True)

            # 이동평균선 차트
            st.subheader(f"{detail_stock} 이동평균선")
            detail_hist["MA5"] = detail_hist["Close"].rolling(5).mean()
            detail_hist["MA20"] = detail_hist["Close"].rolling(20).mean()
            detail_hist["MA60"] = detail_hist["Close"].rolling(60).mean()

            fig_ma = go.Figure()
            fig_ma.add_trace(go.Scatter(x=detail_hist.index, y=detail_hist["Close"], name="종가", line=dict(color="#94a3b8", width=1)))
            fig_ma.add_trace(go.Scatter(x=detail_hist.index, y=detail_hist["MA5"], name="5일 MA", line=dict(color="#f59e0b", width=1.5)))
            fig_ma.add_trace(go.Scatter(x=detail_hist.index, y=detail_hist["MA20"], name="20일 MA", line=dict(color="#10b981", width=1.5)))
            fig_ma.add_trace(go.Scatter(x=detail_hist.index, y=detail_hist["MA60"], name="60일 MA", line=dict(color="#ef4444", width=1.5)))
            fig_ma.update_layout(
                yaxis_title="가격 (원)",
                height=380,
                plot_bgcolor="rgba(0,0,0,0)",
                yaxis=dict(gridcolor="rgba(128,128,128,0.2)"),
                xaxis=dict(gridcolor="rgba(128,128,128,0.2)"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
            )
            st.plotly_chart(fig_ma, use_container_width=True)

            # 원시 데이터
            with st.expander("원시 데이터 보기"):
                st.dataframe(
                    detail_hist[["Open", "High", "Low", "Close", "Volume"]].sort_index(ascending=False),
                    use_container_width=True,
                )
    except Exception as e:
        st.error(f"데이터 로딩 실패: {e}")

st.divider()
st.caption(f"마지막 업데이트: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 데이터 출처: Yahoo Finance (yfinance)")
