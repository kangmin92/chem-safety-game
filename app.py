import json
import os
import time
from datetime import datetime, timezone
import streamlit as st
from supabase import Client, create_client

try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None
    types = None

st.set_page_config(
    page_title="화공안전 퀴즈 게임",
    page_icon="⚗️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# 스마트폰 화면 및 터치 편의성 최적화 CSS
st.markdown(
    """
    <style>
    .block-container {
        max-width: 560px;
        padding-top: 1.1rem;
        padding-bottom: 3rem;
        padding-left: 1rem;
        padding-right: 1rem;
    }
    div.stButton > button {
        width: 100%;
        min-height: 3rem;
        font-size: 1rem;
        font-weight: 600;
        border-radius: 12px;
    }
    .card-box {
        background-color: rgba(128, 128, 128, 0.08);
        border: 1px solid rgba(128, 128, 128, 0.22);
        border-radius: 16px;
        padding: 1.15rem;
        margin: 0.75rem 0 1rem 0;
        line-height: 1.65;
        font-size: 1.05rem;
    }
    .deck-badge {
        display: inline-block;
        padding: 0.25rem 0.65rem;
        border-radius: 999px;
        font-size: 0.85rem;
        font-weight: 600;
        background-color: rgba(37, 99, 235, 0.14);
        margin-bottom: 0.5rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def get_secret(key: str, default: str = "") -> str:
    if key in st.secrets:
        return str(st.secrets[key])
    return os.environ.get(key, default)


def check_owner_login() -> bool:
    app_password = get_secret("APP_PASSWORD", "")
    if not app_password:
        st.error("`secrets.toml`에 `APP_PASSWORD`가 설정되지 않았습니다. 개인 비밀번호를 먼저 설정해 주세요.")
        st.stop()

    if st.session_state.get("authenticated") is True:
        return True

    st.title("🔒 개인 전용 접속")
    st.caption("산업안전지도사 화공분야 게임형 학습 시스템")

    with st.form("login_form"):
        pw = st.text_input("접속 비밀번호", type="password", placeholder="비밀번호를 입력하세요")
        submitted = st.form_submit_button("입장하기")

    if submitted:
        if pw == app_password:
            st.session_state["authenticated"] = True
            st.rerun()
        else:
            st.error("비밀번호가 일치하지 않습니다.")
    return False


@st.cache_resource
def init_supabase() -> Client:
    url = get_secret("SUPABASE_URL")
    key = get_secret("SUPABASE_KEY")
    if not url or not key:
        st.error("`secrets.toml`에 `SUPABASE_URL`과 `SUPABASE_KEY`를 입력해 주세요.")
        st.stop()
    return create_client(url, key)


@st.cache_resource
def init_gemini():
    api_key = get_secret("GEMINI_API_KEY")
    if not api_key or genai is None:
        return None
    return genai.Client(api_key=api_key)


def get_gemini_model() -> str:
    return get_secret("GEMINI_MODEL", "gemini-2.5-flash")


@st.cache_data(ttl=60)
def load_cards(_supabase: Client) -> list[dict]:
    res = (
        _supabase.table("flashcards")
        .select("id, deck_name, question, answer, correct_count, wrong_count, last_reviewed_at")
        .order("id")
        .execute()
    )
    return res.data or []


def call_gemini_study_aid(mode: str, question: str, answer: str, deck_name: str) -> dict:
    client = init_gemini()
    if client is None:
        return {"error": "GEMINI_API_KEY가 설정되지 않았거나 `google-genai` 패키지가 설치되지 않았습니다."}

    system_instruction = (
        "당신은 산업안전지도사(화공분야) 및 화공안전기술사 수험생을 돕는 엄격하고 정확한 학습 코치입니다. "
        "반드시 제공된 [문제]와 [정답] 원문 사실 범위 안에서만 답하세요. "
        "정답에 없는 법령 조항, 수치, 반응식, 설비 기준을 추측하거나 지어내지 마세요(할루시네이션 금지). "
        "출력은 반드시 유효한 JSON 객체로만 반환하세요."
    )

    if mode == "hints":
        prompt = (
            f"[덱]: {deck_name}\n"
            f"[문제]: {question}\n"
            f"[정답]: {answer}\n\n"
            "정답을 바로 노출하지 말고, 기억을 떠올리도록 3단계 힌트를 JSON으로 작성하세요.\n"
            '형식: {"hint1": "초성·글자 수·접근 관점(1~2문장)", '
            '"hint2": "관련 화공안전 개념·원리 연결(1~2문장)", '
            '"hint3": "정답 핵심 골자의 약 75%를 구조화해 보여주고 마지막 핵심 단어/수치만 남긴 힌트"}'
        )
    else:
        prompt = (
            f"[덱]: {deck_name}\n"
            f"[문제]: {question}\n"
            f"[정답]: {answer}\n\n"
            "수험생이 답안을 빠르고 정확하게 외울 수 있도록 암기 비법을 JSON으로 작성하세요. "
            "단, [정답] 원문의 핵심 내용을 왜곡하지 마세요.\n"
            '형식: {"mnemonic": "앞글자 두음법칙 또는 연상 문장", '
            '"key_points": ["암기해야 할 핵심 키워드/수치/항목 2~4개"], '
            '"recall_check": "스스로 떠올려 볼 짧은 확인 질문 1개"}'
        )

    config = None
    if types is not None:
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            temperature=0.2,
        )

    retry_delays = (1.5, 3.0)
    response = None
    last_error = None

    for attempt in range(len(retry_delays) + 1):
        try:
            response = client.models.generate_content(
                model=get_gemini_model(),
                contents=prompt,
                config=config,
            )
            break
        except Exception as exc:
            last_error = exc
            err_msg = str(exc)
            is_unavailable = (
                getattr(exc, "code", None) == 503
                or "503" in err_msg
                or "UNAVAILABLE" in err_msg.upper()
            )
            if is_unavailable and attempt < len(retry_delays):
                time.sleep(retry_delays[attempt])
                continue
            if is_unavailable:
                return {
                    "error": f"Gemini 서버가 일시적으로 혼잡합니다(503 UNAVAILABLE). 잠시 후 다시 시도해 주세요. ({err_msg})"
                }
            return {"error": f"Gemini 호출 중 오류가 발생했습니다: {err_msg}"}

    if response is None:
        return {"error": f"Gemini 응답을 받지 못했습니다: {last_error}"}

    raw_text = (response.text or "").strip()
    try:
        return json.loads(raw_text)
    except json.JSONDecodeError:
        cleaned = raw_text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as exc:
            return {"error": f"Gemini 응답 JSON 파싱에 실패했습니다: {exc}"}


def pick_next_card(cards: list[dict], mode: str, current_id: int | None) -> dict | None:
    if not cards:
        return None
    pool = [c for c in cards if c["id"] != current_id] if len(cards) > 1 else cards

    if mode == "오답/취약 우선":
        # 틀린 횟수가 많거나 정답률이 낮은 카드를 우선 선택
        scored = sorted(
            pool,
            key=lambda c: (
                -(c.get("wrong_count", 0) - c.get("correct_count", 0)),
                -c.get("wrong_count", 0),
                c.get("correct_count", 0),
            ),
        )
        top_slice = scored[: max(1, min(15, len(scored)))]
        import random

        return random.choice(top_slice)

    import random

    return random.choice(pool)


def update_card_result(supabase: Client, card: dict, is_correct: bool) -> None:
    now_iso = datetime.now(timezone.utc).isoformat()
    new_correct = int(card.get("correct_count", 0)) + (1 if is_correct else 0)
    new_wrong = int(card.get("wrong_count", 0)) + (0 if is_correct else 1)

    supabase.table("flashcards").update(
        {
            "correct_count": new_correct,
            "wrong_count": new_wrong,
            "last_reviewed_at": now_iso,
        }
    ).eq("id", card["id"]).execute()

    card["correct_count"] = new_correct
    card["wrong_count"] = new_wrong
    card["last_reviewed_at"] = now_iso
    load_cards.clear()


def main():
    if not check_owner_login():
        return

    st.session_state.setdefault("score", 0)
    st.session_state.setdefault("combo", 0)
    st.session_state.setdefault("solved_count", 0)
    st.session_state.setdefault("correct_session", 0)
    st.session_state.setdefault("show_answer", False)
    st.session_state.setdefault("hint_level", 0)
    st.session_state.setdefault("hints_data", None)
    st.session_state.setdefault("mnemonic_data", None)
    st.session_state.setdefault("current_card", None)
    st.session_state.setdefault("selected_deck", "전체 덱")
    st.session_state.setdefault("pick_mode", "랜덤 출제")

    supabase = init_supabase()
    all_cards = load_cards(supabase)

    if not all_cards:
        st.warning("Supabase `flashcards` 테이블에 문항이 없습니다. CSV 업로드를 먼저 확인해 주세요.")
        return

    # 상단 상태 바 (스마트폰 한 화면에 들어오도록 구성)
    top_c1, top_c2, top_c3 = st.columns(3)
    top_c1.metric("점수", f"{st.session_state['score']}점")
    top_c2.metric("콤보", f"{st.session_state['combo']}🔥")
    acc = (
        round((st.session_state["correct_session"] / st.session_state["solved_count"]) * 100)
        if st.session_state["solved_count"] > 0
        else 0
    )
    top_c3.metric("정답률", f"{acc}%")

    # 덱 및 출제 모드 선택
    deck_list = ["전체 덱"] + sorted({c["deck_name"] for c in all_cards if c.get("deck_name")})
    col_d, col_m = st.columns([1.3, 1])
    with col_d:
        selected_deck = st.selectbox("덱 선택", deck_list, index=deck_list.index(st.session_state["selected_deck"]) if st.session_state["selected_deck"] in deck_list else 0)
    with col_m:
        modes = ["랜덤 출제", "오답/취약 우선"]
        pick_mode = st.selectbox("출제 방식", modes, index=modes.index(st.session_state["pick_mode"]))

    filtered_cards = (
        all_cards if selected_deck == "전체 덱" else [c for c in all_cards if c["deck_name"] == selected_deck]
    )

    if (
        selected_deck != st.session_state["selected_deck"]
        or pick_mode != st.session_state["pick_mode"]
        or st.session_state["current_card"] is None
        or st.session_state["current_card"]["id"] not in {c["id"] for c in filtered_cards}
    ):
        st.session_state["selected_deck"] = selected_deck
        st.session_state["pick_mode"] = pick_mode
        st.session_state["current_card"] = pick_next_card(filtered_cards, pick_mode, None)
        st.session_state["show_answer"] = False
        st.session_state["hint_level"] = 0
        st.session_state["hints_data"] = None
        st.session_state["mnemonic_data"] = None

    card = st.session_state["current_card"]

    # 문제 카드 출력
    st.markdown(
        f"""
        <div class="card-box">
            <div class="deck-badge">{card['deck_name']} · 누적 정답 {card.get('correct_count', 0)} / 오답 {card.get('wrong_count', 0)}</div>
            <div><strong>[문제]</strong><br>{card['question'].replace(chr(10), '<br>')}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 3단계 힌트 버튼 및 표시
    if st.button(f"💡 3단계 힌트 보기 (현재 {st.session_state['hint_level']}/3단계)"):
        if st.session_state["hints_data"] is None:
            with st.spinner("3단계 힌트를 생성하는 중..."):
                st.session_state["hints_data"] = call_gemini_study_aid(
                    "hints", card["question"], card["answer"], card["deck_name"]
                )
        if st.session_state["hint_level"] < 3:
            st.session_state["hint_level"] += 1
        st.rerun()

    hints_data = st.session_state.get("hints_data")
    if hints_data and "error" in hints_data:
        st.error(hints_data["error"])
    elif hints_data and st.session_state["hint_level"] >= 1:
        for lvl in range(1, st.session_state["hint_level"] + 1):
            st.info(f"**힌트 {lvl}단계:** {hints_data.get(f'hint{lvl}', '')}")

    # 암기 비법 버튼 및 표시
    if st.button("🧠 암기 비법 보기"):
        if st.session_state["mnemonic_data"] is None:
            with st.spinner("암기 비법을 정리하는 중..."):
                st.session_state["mnemonic_data"] = call_gemini_study_aid(
                    "mnemonic", card["question"], card["answer"], card["deck_name"]
                )
        st.rerun()

    mnemonic_data = st.session_state.get("mnemonic_data")
    if mnemonic_data and "error" in mnemonic_data:
        st.error(mnemonic_data["error"])
    elif mnemonic_data:
        mnemonic_text = str(mnemonic_data.get("mnemonic", "")).strip()
        points = mnemonic_data.get("key_points", [])
        recall_check = str(mnemonic_data.get("recall_check", "")).strip()

        if isinstance(points, list):
            clean_points = [str(p).strip() for p in points if str(p).strip()]
        elif isinstance(points, str) and points.strip():
            clean_points = [points.strip()]
        else:
            clean_points = []

        points_md = "\n".join(f"- {p}" for p in clean_points) if clean_points else "- 없음"

        with st.container(border=True):
            st.markdown("#### 🧠 암기 비법")
            if mnemonic_text:
                st.markdown(mnemonic_text)
            st.markdown("**핵심 포인트**")
            st.markdown(points_md)
            if recall_check:
                st.markdown("**스스로 점검**")
                st.markdown(recall_check)

    # 정답 확인 및 채점 버튼
    if st.button("📖 정답 확인"):
        st.session_state["show_answer"] = not st.session_state["show_answer"]
        st.rerun()

    if st.session_state["show_answer"]:
        st.markdown(
            f"""
            <div class="card-box">
                <div><strong>[정답]</strong><br>{card['answer'].replace(chr(10), '<br>')}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    col_ok, col_no = st.columns(2)
    with col_ok:
        if st.button("✅ 맞았어요"):
            used_hints = st.session_state["hint_level"]
            base_pts = {0: 10, 1: 8, 2: 6, 3: 4}.get(used_hints, 4)
            new_combo = st.session_state["combo"] + 1
            bonus = 5 if (new_combo > 0 and new_combo % 3 == 0) else 0
            st.session_state["score"] += base_pts + bonus
            st.session_state["combo"] = new_combo
            st.session_state["solved_count"] += 1
            st.session_state["correct_session"] += 1
            update_card_result(supabase, card, True)

            st.session_state["current_card"] = pick_next_card(filtered_cards, pick_mode, card["id"])
            st.session_state["show_answer"] = False
            st.session_state["hint_level"] = 0
            st.session_state["hints_data"] = None
            st.session_state["mnemonic_data"] = None
            st.rerun()

    with col_no:
        if st.button("❌ 틀렸어요"):
            st.session_state["score"] = max(0, st.session_state["score"] - 2)
            st.session_state["combo"] = 0
            st.session_state["solved_count"] += 1
            update_card_result(supabase, card, False)

            st.session_state["current_card"] = pick_next_card(filtered_cards, pick_mode, card["id"])
            st.session_state["show_answer"] = False
            st.session_state["hint_level"] = 0
            st.session_state["hints_data"] = None
            st.session_state["mnemonic_data"] = None
            st.rerun()

    with st.expander("로그아웃 / 세션 초기화"):
        if st.button("잠금 화면으로 나가기"):
            st.session_state["authenticated"] = False
            st.rerun()


if __name__ == "__main__":
    main()