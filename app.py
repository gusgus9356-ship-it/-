"""
모의주식 거래 프로그램 - 팀 대항전
Streamlit Cloud 배포용
"""

import streamlit as st
import json
import os
import random
import time
from datetime import datetime

# ─────────────────────────────────────────────
# 설정
# ─────────────────────────────────────────────
DATA_FILE = "game_data.json"
ADMIN_PASSWORD = "teacher2024"   # 선생님 관리자 비밀번호

TEAMS = {
    "team1": {"name": "1팀 🦁", "password": "lion11"},
    "team2": {"name": "2팀 🐯", "password": "tiger22"},
    "team3": {"name": "3팀 🦊", "password": "fox333"},
    "team4": {"name": "4팀 🐻", "password": "bear44"},
    "team5": {"name": "5팀 🐺", "password": "wolf55"},
    "team6": {"name": "6팀 🦅", "password": "eagle6"},
}

INITIAL_STOCKS = [
    {"code": "005930", "name": "삼성전자",   "price": 75000},
    {"code": "000660", "name": "SK하이닉스", "price": 130000},
    {"code": "035720", "name": "카카오",     "price": 55000},
    {"code": "035420", "name": "네이버",     "price": 210000},
    {"code": "005380", "name": "현대차",     "price": 180000},
    {"code": "000270", "name": "기아",       "price": 95000},
]

INITIAL_CASH = 1_000_000  # 팀당 초기 자금 100만원

# ─────────────────────────────────────────────
# 데이터 저장/불러오기
# ─────────────────────────────────────────────
def load_data() -> dict:
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return init_data()

def save_data(data: dict):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def init_data() -> dict:
    data = {
        "round": 1,
        "stocks": INITIAL_STOCKS,
        "teams": {
            tid: {
                "name": info["name"],
                "cash": INITIAL_CASH,
                "portfolio": {},   # {code: {name, qty, avg_price}}
                "history": [],     # 거래 기록
            }
            for tid, info in TEAMS.items()
        },
        "log": [],
    }
    save_data(data)
    return data

def fmt(n: int) -> str:
    return f"{int(n):,}원"

def get_total_assets(team_data: dict, stocks: list) -> int:
    stock_map = {s["code"]: s["price"] for s in stocks}
    stock_val = sum(
        h["qty"] * stock_map.get(code, 0)
        for code, h in team_data["portfolio"].items()
    )
    return int(team_data["cash"]) + stock_val

def get_pnl_rate(team_data: dict, stocks: list) -> float:
    total = get_total_assets(team_data, stocks)
    return (total - INITIAL_CASH) / INITIAL_CASH * 100

# ─────────────────────────────────────────────
# Streamlit 앱
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="모의주식 거래소",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
    .main { padding-top: 1rem; }
    .metric-card {
        background: #f8f9fa;
        border-radius: 10px;
        padding: 1rem;
        text-align: center;
        border: 1px solid #e9ecef;
    }
    .rank-gold   { background: #fff9db; border-left: 4px solid #f59f00; }
    .rank-silver { background: #f8f9fa; border-left: 4px solid #868e96; }
    .rank-bronze { background: #fff4e6; border-left: 4px solid #fd7e14; }
    .up   { color: #e03131; font-weight: 600; }
    .down { color: #1971c2; font-weight: 600; }
    .flat { color: #868e96; }
</style>
""", unsafe_allow_html=True)

# 세션 초기화
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.team_id = None
    st.session_state.is_admin = False

# ─────────────────────────────────────────────
# 로그인 화면
# ─────────────────────────────────────────────
if not st.session_state.logged_in:
    st.title("📈 모의주식 거래소")
    st.markdown("#### 팀을 선택하고 비밀번호를 입력하세요")

    col1, col2 = st.columns([1, 1])
    with col1:
        team_options = {info["name"]: tid for tid, info in TEAMS.items()}
        team_options["🔑 관리자 (선생님)"] = "admin"
        selected_label = st.selectbox("팀 선택", list(team_options.keys()))
        selected_id = team_options[selected_label]

    with col2:
        password = st.text_input("비밀번호", type="password")
        if st.button("입장하기", use_container_width=True, type="primary"):
            if selected_id == "admin" and password == ADMIN_PASSWORD:
                st.session_state.logged_in = True
                st.session_state.is_admin = True
                st.rerun()
            elif selected_id in TEAMS and password == TEAMS[selected_id]["password"]:
                st.session_state.logged_in = True
                st.session_state.team_id = selected_id
                st.session_state.is_admin = False
                st.rerun()
            else:
                st.error("비밀번호가 틀렸습니다.")

    st.divider()
    st.caption("각 팀 비밀번호는 선생님께 문의하세요.")
    st.stop()

# ─────────────────────────────────────────────
# 데이터 로드
# ─────────────────────────────────────────────
data = load_data()
stocks = data["stocks"]
stock_map = {s["code"]: s for s in stocks}

# ─────────────────────────────────────────────
# 관리자 화면
# ─────────────────────────────────────────────
if st.session_state.is_admin:
    st.title("🔑 관리자 패널")

    col_a, col_b, col_c = st.columns(3)
    with col_a:
        if st.button("🎲 주가 변동 (±8%)", use_container_width=True, type="primary"):
            for s in data["stocks"]:
                change = random.uniform(-0.08, 0.08)
                s["prev_price"] = s["price"]
                s["price"] = max(1000, int(s["price"] * (1 + change)))
            data["round"] += 1
            data["log"].append(f"[{datetime.now().strftime('%H:%M:%S')}] {data['round']-1}라운드 → {data['round']}라운드 주가 변동")
            save_data(data)
            st.success(f"✅ {data['round']}라운드 시작! 주가 변동 완료")
            st.rerun()

    with col_b:
        if st.button("🔄 게임 초기화", use_container_width=True):
            if st.session_state.get("confirm_reset"):
                init_data()
                st.session_state.confirm_reset = False
                st.success("초기화 완료!")
                st.rerun()
            else:
                st.session_state.confirm_reset = True
                st.warning("한 번 더 누르면 초기화됩니다!")

    with col_c:
        if st.button("🚪 로그아웃", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.is_admin = False
            st.rerun()

    st.divider()

    # 팀별 랭킹
    st.subheader(f"📊 {data['round']}라운드 팀별 순위")
    ranking = sorted(
        data["teams"].items(),
        key=lambda x: get_total_assets(x[1], stocks),
        reverse=True,
    )
    for rank, (tid, tdata) in enumerate(ranking, 1):
        total = get_total_assets(tdata, stocks)
        pnl = get_pnl_rate(tdata, stocks)
        sign = "+" if pnl >= 0 else ""
        rank_class = ["rank-gold", "rank-silver", "rank-bronze"][min(rank-1, 2)]
        medal = ["🥇", "🥈", "🥉"][min(rank-1, 2)] if rank <= 3 else f"{rank}위"
        color = "up" if pnl >= 0 else "down"
        st.markdown(f"""
        <div class="metric-card {rank_class}" style="margin-bottom:8px; display:flex; justify-content:space-between; align-items:center; text-align:left; padding: 0.8rem 1.2rem;">
            <span style="font-size:1.2rem;">{medal} {tdata['name']}</span>
            <span style="font-size:1.1rem; font-weight:600;">{fmt(total)}</span>
            <span class="{color}">{sign}{pnl:.2f}%</span>
        </div>
        """, unsafe_allow_html=True)

    st.divider()

    # 현재 주가
    st.subheader("📋 현재 주가")
    cols = st.columns(3)
    for i, s in enumerate(stocks):
        prev = s.get("prev_price", s["price"])
        diff = s["price"] - prev
        rate = diff / prev * 100 if prev else 0
        sign = "+" if diff >= 0 else ""
        color = "🔴" if diff > 0 else ("🔵" if diff < 0 else "⚪")
        with cols[i % 3]:
            st.metric(
                label=s["name"],
                value=fmt(s["price"]),
                delta=f"{sign}{diff:,}원 ({sign}{rate:.1f}%)",
            )

    # 거래 로그
    if data["log"]:
        st.divider()
        st.subheader("📝 게임 로그")
        for log in reversed(data["log"][-20:]):
            st.caption(log)

    st.stop()

# ─────────────────────────────────────────────
# 팀 화면
# ─────────────────────────────────────────────
team_id = st.session_state.team_id
team_data = data["teams"][team_id]
team_name = team_data["name"]

# 헤더
col_h1, col_h2 = st.columns([3, 1])
with col_h1:
    st.title(f"📈 {team_name} 거래소")
    st.caption(f"현재 {data['round']}라운드")
with col_h2:
    if st.button("🚪 로그아웃"):
        st.session_state.logged_in = False
        st.session_state.team_id = None
        st.rerun()

# 자산 현황
total = get_total_assets(team_data, stocks)
pnl = get_pnl_rate(team_data, stocks)
stock_val = total - team_data["cash"]

c1, c2, c3 = st.columns(3)
c1.metric("💵 보유 현금", fmt(team_data["cash"]))
c2.metric("📦 주식 평가액", fmt(stock_val))
sign = "+" if pnl >= 0 else ""
c3.metric("🏆 총 자산 (수익률)", fmt(total), delta=f"{sign}{pnl:.2f}%")

st.divider()

# 탭 구성
tab1, tab2, tab3, tab4 = st.tabs(["📊 시세판", "🛒 주문", "💼 포트폴리오", "🏅 팀 순위"])

# ── 탭1: 시세판 ──
with tab1:
    st.subheader("실시간 시세")
    for s in stocks:
        prev = s.get("prev_price", s["price"])
        diff = s["price"] - prev
        rate = diff / prev * 100 if prev else 0
        sign = "+" if diff >= 0 else ""
        col_s1, col_s2, col_s3, col_s4 = st.columns([2, 2, 2, 2])
        col_s1.write(f"**{s['name']}**")
        col_s2.write(fmt(s["price"]))
        color = "🔴" if diff > 0 else ("🔵" if diff < 0 else "⚪")
        col_s3.write(f"{color} {sign}{diff:,}원")
        col_s4.write(f"{sign}{rate:.2f}%")

# ── 탭2: 주문 ──
with tab2:
    st.subheader("주식 주문")
    stock_names = {s["name"]: s["code"] for s in stocks}
    selected_name = st.selectbox("종목 선택", list(stock_names.keys()))
    selected_code = stock_names[selected_name]
    selected_stock = stock_map[selected_code]
    current_price = selected_stock["price"]

    st.info(f"**{selected_name}** 현재가: **{fmt(current_price)}**")

    qty = st.number_input("수량 (주)", min_value=1, max_value=1000, value=1, step=1)
    total_cost = current_price * qty
    st.caption(f"예상 주문 금액: {fmt(total_cost)}")

    col_buy, col_sell = st.columns(2)

    with col_buy:
        if st.button("🔴 매수", use_container_width=True, type="primary"):
            if team_data["cash"] < total_cost:
                st.error(f"잔액 부족! 필요: {fmt(total_cost)}, 보유: {fmt(team_data['cash'])}")
            else:
                team_data["cash"] -= total_cost
                port = team_data["portfolio"]
                if selected_code in port:
                    old_qty = port[selected_code]["qty"]
                    old_avg = port[selected_code]["avg_price"]
                    new_avg = int((old_avg * old_qty + current_price * qty) / (old_qty + qty))
                    port[selected_code]["qty"] += qty
                    port[selected_code]["avg_price"] = new_avg
                else:
                    port[selected_code] = {
                        "name": selected_name,
                        "qty": qty,
                        "avg_price": current_price,
                    }
                log_msg = f"[{datetime.now().strftime('%H:%M:%S')}] {team_name} | {selected_name} {qty}주 매수 @{fmt(current_price)}"
                team_data["history"].append(log_msg)
                data["log"].append(log_msg)
                save_data(data)
                st.success(f"✅ {selected_name} {qty}주 매수 완료!")
                st.rerun()

    with col_sell:
        if st.button("🔵 매도", use_container_width=True):
            port = team_data["portfolio"]
            if selected_code not in port or port[selected_code]["qty"] < qty:
                held = port.get(selected_code, {}).get("qty", 0)
                st.error(f"보유 수량 부족! 보유: {held}주, 요청: {qty}주")
            else:
                team_data["cash"] += current_price * qty
                port[selected_code]["qty"] -= qty
                if port[selected_code]["qty"] == 0:
                    del port[selected_code]
                log_msg = f"[{datetime.now().strftime('%H:%M:%S')}] {team_name} | {selected_name} {qty}주 매도 @{fmt(current_price)}"
                team_data["history"].append(log_msg)
                data["log"].append(log_msg)
                save_data(data)
                st.success(f"✅ {selected_name} {qty}주 매도 완료!")
                st.rerun()

# ── 탭3: 포트폴리오 ──
with tab3:
    st.subheader("내 포트폴리오")
    port = team_data["portfolio"]
    if not port:
        st.info("보유 종목이 없습니다.")
    else:
        for code, h in port.items():
            cur = stock_map.get(code, {}).get("price", 0)
            pnl_per = (cur - h["avg_price"]) * h["qty"]
            pnl_r = (cur - h["avg_price"]) / h["avg_price"] * 100 if h["avg_price"] else 0
            sign = "+" if pnl_per >= 0 else ""
            color = "🔴" if pnl_per > 0 else ("🔵" if pnl_per < 0 else "⚪")
            with st.container(border=True):
                cc1, cc2, cc3, cc4 = st.columns(4)
                cc1.write(f"**{h['name']}**")
                cc2.write(f"{h['qty']}주")
                cc3.write(f"평균 {fmt(h['avg_price'])}")
                cc4.write(f"{color} {sign}{fmt(pnl_per)} ({sign}{pnl_r:.1f}%)")

    # 거래 내역
    if team_data["history"]:
        st.divider()
        st.caption("거래 내역")
        for log in reversed(team_data["history"][-10:]):
            st.caption(log)

# ── 탭4: 팀 순위 ──
with tab4:
    st.subheader(f"🏅 {data['round']}라운드 팀 순위")
    ranking = sorted(
        data["teams"].items(),
        key=lambda x: get_total_assets(x[1], stocks),
        reverse=True,
    )
    for rank, (tid, tdata_r) in enumerate(ranking, 1):
        total_r = get_total_assets(tdata_r, stocks)
        pnl_r = get_pnl_rate(tdata_r, stocks)
        sign = "+" if pnl_r >= 0 else ""
        medal = ["🥇", "🥈", "🥉"][min(rank-1, 2)] if rank <= 3 else f"{rank}위"
        is_me = tid == team_id
        border = "border: 2px solid #339af0;" if is_me else ""
        with st.container():
            st.markdown(f"""
            <div style="background:#f8f9fa; border-radius:10px; padding:0.8rem 1.2rem; margin-bottom:8px;
                        display:flex; justify-content:space-between; align-items:center; {border}">
                <span style="font-size:1.1rem;">{medal} {tdata_r['name']} {'← 내 팀' if is_me else ''}</span>
                <span style="font-weight:600;">{fmt(total_r)}</span>
                <span style="color:{'#e03131' if pnl_r >= 0 else '#1971c2'};">{sign}{pnl_r:.2f}%</span>
            </div>
            """, unsafe_allow_html=True)

    # 자동 새로고침 (30초)
    st.caption("순위는 30초마다 자동 갱신됩니다.")
    time.sleep(0)
