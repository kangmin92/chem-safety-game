import hashlib
import html
import json
import os
import random
import re
import time
from datetime import datetime, timezone
import streamlit as st
import streamlit.components.v1 as components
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

# 장시간 학습 집중도 & 모바일(갤럭시 S25+) 최적화 UI/CSS
st.markdown(
    """
    <style>
    @import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600;700&display=swap');

    :root {
        color-scheme: light;
        --bg-app: #F8FAFC;
        --text-primary: #1E293B;
        --text-muted: #64748B;
        --btn-radius: 12px;
        --btn-height: 46px;
        --btn-transition: all 0.16s cubic-bezier(0.2, 0.8, 0.2, 1);

        /* Answer Typography Baseline (정답란 본문 기준 — 접이식 패널 내부 글자 크기 통일) */
        --answer-font-size: 1.01rem;
        --answer-line-height: 1.72;
        --answer-letter-spacing: normal;

        /* Tier 1: Primary (Stripe / Linear) */
        --btn-primary-blue-bg: linear-gradient(180deg, #3B82F6 0%, #2563EB 100%);
        --btn-primary-blue-hover: linear-gradient(180deg, #2563EB 0%, #1D4ED8 100%);
        --btn-primary-blue-border: #1D4ED8;
        --btn-primary-blue-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.28), 0 4px 12px rgba(37, 99, 235, 0.24);
        --btn-primary-blue-shadow-hover: inset 0 1px 0 rgba(255, 255, 255, 0.32), 0 6px 16px rgba(37, 99, 235, 0.34);

        --btn-primary-emerald-bg: linear-gradient(180deg, #10B981 0%, #059669 100%);
        --btn-primary-emerald-hover: linear-gradient(180deg, #059669 0%, #047857 100%);
        --btn-primary-emerald-border: #047857;
        --btn-primary-emerald-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.28), 0 4px 12px rgba(5, 150, 105, 0.24);
        --btn-primary-emerald-shadow-hover: inset 0 1px 0 rgba(255, 255, 255, 0.32), 0 6px 16px rgba(5, 150, 105, 0.34);

        /* Flat Nav Forsythia Yellow (← 이전 / 다음 →) */
        --btn-nav-forsythia-bg: #F7C600;
        --btn-nav-forsythia-hover: #EAB308;
        --btn-nav-forsythia-active: #CA8A04;
        --btn-nav-forsythia-border: #C89600;
        --btn-nav-forsythia-border-hover: #B47D00;
        --btn-nav-forsythia-text: #FFFFFF;
        --btn-nav-forsythia-stroke: #111827;
        --btn-nav-forsythia-shadow: 0 2px 6px rgba(15, 23, 42, 0.12);
        --btn-nav-forsythia-shadow-hover: 0 4px 10px rgba(15, 23, 42, 0.16);
        --btn-nav-forsythia-shadow-active: 0 1px 2px rgba(15, 23, 42, 0.18);

        /* Tier 2: Secondary Audio (Raycast / Vercel) */
        --btn-audio-violet-bg: linear-gradient(180deg, #F5F3FF 0%, #EDE9FE 100%);
        --btn-audio-violet-hover: linear-gradient(180deg, #EDE9FE 0%, #DDD6FE 100%);
        --btn-audio-violet-border: #A78BFA;
        --btn-audio-violet-text: #5B21B6;

        --btn-audio-teal-bg: linear-gradient(180deg, #F0FDFA 0%, #CCFBF1 100%);
        --btn-audio-teal-hover: linear-gradient(180deg, #CCFBF1 0%, #99F6E4 100%);
        --btn-audio-teal-border: #2DD4BF;
        --btn-audio-teal-text: #0F766E;

        --btn-audio-indigo-bg: linear-gradient(180deg, #EEF2FF 0%, #E0E7FF 100%);
        --btn-audio-indigo-hover: linear-gradient(180deg, #E0E7FF 0%, #C7D2FE 100%);
        --btn-audio-indigo-border: #818CF8;
        --btn-audio-indigo-text: #3730A3;

        /* Tier 3: Stop / Danger (Linear Destructive) */
        --btn-stop-idle-bg: linear-gradient(180deg, #FFFBEB 0%, #FEF3C7 100%);
        --btn-stop-idle-hover: linear-gradient(180deg, #FEF3C7 0%, #FDE68A 100%);
        --btn-stop-idle-border: #F59E0B;
        --btn-stop-idle-text: #B45309;

        --btn-stop-active-bg: linear-gradient(180deg, #F97316 0%, #EA580C 100%);
        --btn-stop-active-hover: linear-gradient(180deg, #EA580C 0%, #C2410C 100%);
        --btn-stop-active-border: #C2410C;
        --btn-stop-active-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.28), 0 4px 12px rgba(234, 88, 12, 0.28);

        --btn-danger-bg: #FFF1F2;
        --btn-danger-hover: #FFE4E6;
        --btn-danger-border: #FDA4AF;
        --btn-danger-border-hover: #FB7185;
        --btn-danger-text: #BE123C;

        /* Tier 4: Ghost / Nav / Edit Surface */
        --btn-ghost-bg: #F8FAFC;
        --btn-ghost-hover: #EEF2FF;
        --btn-ghost-border: #CBD5E1;
        --btn-ghost-border-hover: #94A3B8;
        --btn-ghost-text: #1E293B;
        --btn-ghost-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.9), 0 1px 3px rgba(15, 23, 42, 0.06);
        --btn-ghost-shadow-hover: 0 4px 10px rgba(15, 23, 42, 0.08);
    }

    html, body, .stApp, [data-testid="stAppViewContainer"] {
        background-color: var(--bg-app) !important;
        color: var(--text-primary) !important;
        font-family: 'Pretendard', 'Noto Sans KR', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
    }
    [data-testid="stHeader"] {
        background-color: rgba(248, 250, 252, 0.88) !important;
        backdrop-filter: blur(8px);
    }
    .block-container {
        max-width: 560px;
        padding-top: 0.75rem;
        padding-bottom: 3rem;
        padding-left: 1rem;
        padding-right: 1rem;
    }
    /* 보조 텍스트(캡션 등) 슬레이트 회색 톤 통일 */
    [data-testid="stCaptionContainer"],
    .stCaption,
    small {
        color: #64748B !important;
    }
    /* Expander 카드화 (설정/새 문제/로그아웃 패널) */
    [data-testid="stExpander"] {
        background-color: #FFFFFF !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 14px !important;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.03);
        margin-bottom: 10px !important;
        overflow: hidden;
    }
    [data-testid="stExpander"] summary {
        color: #1E293B !important;
        font-weight: 600 !important;
        font-size: 0.92rem !important;
        padding-top: 0.55rem !important;
        padding-bottom: 0.55rem !important;
    }
    /* 접이식 패널(st.expander) 본문 글자 크기를 정답란(.answer-body) 기준으로 통일
       — 헤더(summary·접기 아이콘), 버튼 계층 스타일, 상태 배너 뱃지는 스코프 분리로 보호 */
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-testid="stMarkdownContainer"] li,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-testid="stMarkdownContainer"] span,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-testid="stCaptionContainer"],
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-testid="stCaptionContainer"] p,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-testid="stWidgetLabel"],
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-testid="stWidgetLabel"] p,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-testid="stWidgetLabel"] label,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-testid="stWidgetLabel"] span,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-testid="stRadio"] label,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-testid="stRadio"] label p,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-testid="stRadio"] label div,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-testid="stCheckbox"] label,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-testid="stCheckbox"] label p,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-testid="stCheckbox"] label span,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-testid="stAlert"] p,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-testid="stAlert"] li,
    [data-testid="stExpander"] details > div [data-testid="stMarkdownContainer"] p,
    [data-testid="stExpander"] details > div [data-testid="stMarkdownContainer"] li,
    [data-testid="stExpander"] details > div [data-testid="stWidgetLabel"] p {
        font-size: var(--answer-font-size) !important;
        line-height: var(--answer-line-height) !important;
        letter-spacing: var(--answer-letter-spacing) !important;
    }
    /* 접이식 패널 내부 입력창(textarea/input) 및 셀렉트 텍스트도 정답란 기준 크기로 통일 */
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] textarea {
        font-size: var(--answer-font-size) !important;
        line-height: var(--answer-line-height) !important;
        letter-spacing: var(--answer-letter-spacing) !important;
    }
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] input,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-baseweb="select"] input,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-baseweb="select"] span,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] [data-baseweb="tag"] span {
        font-size: var(--answer-font-size) !important;
        line-height: 1.45 !important;
        letter-spacing: var(--answer-letter-spacing) !important;
    }
    /* 접이식 패널 내부 버튼 및 상태 배너 뱃지는 기존 전용 스타일 보호 */
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] div[data-testid="stButton"] > button,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] div[data-testid="stFormSubmitButton"] > button,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] div[data-testid="stDownloadButton"] > button,
    [data-testid="stExpander"] details > div div[data-testid="stButton"] > button,
    [data-testid="stExpander"] details > div div[data-testid="stFormSubmitButton"] > button {
        font-size: 0.9rem !important;
        line-height: 1.2 !important;
        letter-spacing: -0.01em !important;
    }
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] div[data-testid="stButton"] > button [data-testid="stMarkdownContainer"] p,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] div[data-testid="stButton"] > button p,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] div[data-testid="stButton"] > button span,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] div[data-testid="stFormSubmitButton"] > button [data-testid="stMarkdownContainer"] p,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] div[data-testid="stFormSubmitButton"] > button p,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] div[data-testid="stFormSubmitButton"] > button span,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] div[data-testid="stDownloadButton"] > button [data-testid="stMarkdownContainer"] p,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] div[data-testid="stDownloadButton"] > button p,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] div[data-testid="stDownloadButton"] > button span,
    [data-testid="stExpander"] details > div div[data-testid="stButton"] > button [data-testid="stMarkdownContainer"] p,
    [data-testid="stExpander"] details > div div[data-testid="stFormSubmitButton"] > button [data-testid="stMarkdownContainer"] p {
        font-size: inherit !important;
        line-height: 1.2 !important;
        letter-spacing: inherit !important;
    }
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] .playlist-status-banner .pl-state-text {
        font-size: 0.84rem !important;
        line-height: 1.25 !important;
    }
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] .playlist-status-banner .pl-counter,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] .playlist-status-banner .pl-segment {
        font-size: 0.78rem !important;
        line-height: 1.25 !important;
    }
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] .playlist-status-banner .pl-meta {
        font-size: 0.77rem !important;
        line-height: 1.25 !important;
    }
    /* 상단 지표(점수 · 콤보 · 정답률) 모바일 가로 1줄 3열 고정 바 */
    .metric-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 8px;
        margin: 0.15rem 0 0.75rem 0;
        width: 100%;
        box-sizing: border-box;
    }
    .metric-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 999px;
        padding: 0.48rem 0.5rem;
        text-align: center;
        box-sizing: border-box;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
    }
    .metric-label {
        font-size: 0.72rem;
        font-weight: 600;
        color: #64748B;
        line-height: 1.15;
        margin-bottom: 2px;
        white-space: nowrap;
    }
    .metric-value {
        font-size: 1.1rem;
        font-weight: 700;
        color: #1E293B;
        line-height: 1.2;
        white-space: nowrap;
    }
    /* 학습 카드 공통 & 영역별 포인트 스타일 */
    .study-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        padding: 18px 20px;
        margin: 12px 0;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
        box-sizing: border-box;
    }
    .card-question {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #2563EB;
    }
    .card-answer {
        background-color: #F0FDF4;
        border: 1px solid #BBF7D0;
        border-left: 4px solid #16A34A;
    }
    .card-hint {
        background-color: #FFFBEB;
        border: 1px solid #FDE68A;
        border-left: 4px solid #D97706;
        padding: 16px 18px;
        margin: 10px 0;
    }
    /* 암기 비법 카드 (Streamlit 컨테이너 내부 순수 마크다운 유지 + 바이올렛 틴트) */
    .st-key-mnemonic_card {
        background-color: #F5F3FF !important;
        border: 1px solid #DDD6FE !important;
        border-left: 4px solid #7C3AED !important;
        border-radius: 16px !important;
        padding: 18px 20px !important;
        margin: 12px 0 !important;
        box-shadow: 0 2px 10px rgba(124, 58, 237, 0.05) !important;
    }
    .st-key-mnemonic_card [data-testid="stMarkdownContainer"] p,
    .st-key-mnemonic_card [data-testid="stMarkdownContainer"] li {
        color: #1E293B !important;
        font-size: 0.99rem !important;
        line-height: 1.72 !important;
    }
    .card-meta-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 6px;
        margin-bottom: 10px;
    }
    .deck-badge {
        display: inline-block;
        padding: 0.22rem 0.65rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        background-color: #EFF6FF;
        color: #1D4ED8;
        border: 1px solid #BFDBFE;
    }
    .card-stats {
        font-size: 0.78rem;
        font-weight: 500;
        color: #64748B;
    }
    .card-section-tag {
        font-size: 0.8rem;
        font-weight: 700;
        letter-spacing: 0.02em;
        margin-bottom: 6px;
    }
    .tag-question { color: #2563EB; }
    .tag-answer { color: #15803D; }
    .tag-hint { color: #B45309; }
    .question-body {
        font-size: 1.13rem;
        font-weight: 600;
        line-height: 1.65;
        color: #1E293B;
        word-break: keep-all;
    }
    .answer-body {
        font-size: var(--answer-font-size);
        font-weight: 400;
        line-height: var(--answer-line-height);
        letter-spacing: var(--answer-letter-spacing);
        color: #1E293B;
        word-break: keep-all;
    }
    .hint-body {
        font-size: 0.99rem;
        font-weight: 400;
        line-height: 1.68;
        color: #1E293B;
        word-break: keep-all;
    }
    .btn-group-sep {
        display: flex;
        align-items: center;
        gap: 10px;
        margin: 14px 0 6px 0;
        color: #64748B;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .btn-group-sep::before,
    .btn-group-sep::after {
        content: "";
        flex: 1;
        height: 1px;
        background: #E2E8F0;
    }
    /* 모바일에서도 2열 버튼 그룹이 세로로 무너지지 않고 넉넉한 10px 간격으로 균일 유지 */
    div[data-testid="stHorizontalBlock"] {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        gap: 10px !important;
        align-items: stretch !important;
        width: 100% !important;
        box-sizing: border-box !important;
    }
    div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"],
    div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {
        flex: 1 1 0% !important;
        min-width: 0 !important;
        width: auto !important;
        display: flex !important;
        flex-direction: column !important;
    }
    /* Streamlit 기본 버튼 래퍼 전면 오버라이드 (Tier 4 Ghost / Nav / Edit 기본 서페이스) */
    div[data-testid="stButton"] > button,
    div[data-testid="stFormSubmitButton"] > button,
    div[data-testid="stDownloadButton"] > button,
    .stDownloadButton > button,
    div.stButton > button,
    div.stFormSubmitButton > button {
        width: 100% !important;
        min-width: 0 !important;
        max-width: 100% !important;
        min-height: var(--btn-height) !important;
        height: var(--btn-height) !important;
        padding: 0 12px !important;
        font-family: inherit !important;
        font-size: 0.9rem !important;
        font-weight: 600 !important;
        letter-spacing: -0.01em !important;
        line-height: 1.2 !important;
        border-radius: var(--btn-radius) !important;
        background: var(--btn-ghost-bg) !important;
        background-color: var(--btn-ghost-bg) !important;
        color: var(--btn-ghost-text) !important;
        border: 1px solid var(--btn-ghost-border) !important;
        box-shadow: var(--btn-ghost-shadow) !important;
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 8px !important;
        box-sizing: border-box !important;
        cursor: pointer !important;
        -webkit-tap-highlight-color: transparent !important;
        transition: var(--btn-transition) !important;
    }
    /* Streamlit 내부 <div/p/span> 컬러 상속 강제 및 아이콘·라벨 여백 균일화 */
    div[data-testid="stButton"] > button > div,
    div[data-testid="stFormSubmitButton"] > button > div,
    div[data-testid="stDownloadButton"] > button > div,
    .stDownloadButton > button > div,
    div[data-testid="stButton"] > button p,
    div[data-testid="stFormSubmitButton"] > button p,
    div[data-testid="stDownloadButton"] > button p,
    .stDownloadButton > button p {
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 8px !important;
        margin: 0 !important;
        padding: 0 !important;
        color: inherit !important;
        font-size: inherit !important;
        font-weight: inherit !important;
        letter-spacing: inherit !important;
        line-height: 1.2 !important;
        white-space: nowrap !important;
    }
    div[data-testid="stButton"] > button:hover:not(:disabled),
    div[data-testid="stFormSubmitButton"] > button:hover:not(:disabled),
    div[data-testid="stDownloadButton"] > button:hover:not(:disabled),
    .stDownloadButton > button:hover:not(:disabled) {
        background: var(--btn-ghost-hover) !important;
        background-color: var(--btn-ghost-hover) !important;
        border-color: var(--btn-ghost-border-hover) !important;
        color: #0F172A !important;
        transform: translateY(-1px) !important;
        box-shadow: var(--btn-ghost-shadow-hover) !important;
    }
    div[data-testid="stButton"] > button:active:not(:disabled),
    div[data-testid="stFormSubmitButton"] > button:active:not(:disabled),
    div[data-testid="stDownloadButton"] > button:active:not(:disabled),
    .stDownloadButton > button:active:not(:disabled) {
        transform: translateY(0) !important;
        box-shadow: inset 0 2px 4px rgba(15, 23, 42, 0.14) !important;
    }
    div[data-testid="stButton"] > button:focus-visible,
    div[data-testid="stFormSubmitButton"] > button:focus-visible,
    div[data-testid="stDownloadButton"] > button:focus-visible {
        outline: 2px solid rgba(59, 130, 246, 0.45) !important;
        outline-offset: 2px !important;
    }
    div[data-testid="stButton"] > button:disabled,
    div[data-testid="stFormSubmitButton"] > button:disabled,
    div[data-testid="stDownloadButton"] > button:disabled,
    .stDownloadButton > button:disabled {
        opacity: 0.48 !important;
        background: #F1F5F9 !important;
        background-color: #F1F5F9 !important;
        color: #94A3B8 !important;
        border-color: #E2E8F0 !important;
        box-shadow: none !important;
        transform: none !important;
        cursor: not-allowed !important;
    }
    /* 덱 전체 듣기 실시간 상태 배너 (모바일 2줄 이내 간결 구성) */
    @keyframes plPulse {
        0%, 100% { opacity: 1; transform: scale(1); }
        50% { opacity: 0.4; transform: scale(0.82); }
    }
    .playlist-status-banner {
        display: flex;
        flex-direction: column;
        gap: 5px;
        border-radius: 12px;
        padding: 9px 12px;
        margin: 4px 0 8px 0;
        box-sizing: border-box;
        transition: background-color 0.18s ease, border-color 0.18s ease;
    }
    .playlist-status-banner.is-playing {
        background-color: #EFF6FF;
        border: 1px solid #93C5FD;
        border-left: 4px solid #2563EB;
    }
    .playlist-status-banner.is-waiting {
        background-color: #FFFBEB;
        border: 1px solid #FCD34D;
        border-left: 4px solid #D97706;
    }
    .playlist-status-banner.is-stopped,
    .playlist-status-banner.is-idle {
        background-color: #F8FAFC;
        border: 1px solid #CBD5E1;
        border-left: 4px solid #94A3B8;
    }
    .playlist-status-banner.is-done {
        background-color: #F0FDF4;
        border: 1px solid #86EFAC;
        border-left: 4px solid #16A34A;
    }
    .pl-row-top,
    .pl-row-bottom {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
        min-width: 0;
    }
    .pl-state-wrap {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        min-width: 0;
        overflow: hidden;
    }
    .pl-dot {
        width: 8px;
        height: 8px;
        border-radius: 999px;
        flex: 0 0 auto;
        background-color: #94A3B8;
    }
    .playlist-status-banner.is-playing .pl-dot {
        background-color: #2563EB;
        animation: plPulse 1.3s ease-in-out infinite;
    }
    .playlist-status-banner.is-waiting .pl-dot {
        background-color: #D97706;
        animation: plPulse 1s ease-in-out infinite;
    }
    .playlist-status-banner.is-done .pl-dot {
        background-color: #16A34A;
    }
    .pl-state-text {
        font-size: 0.84rem;
        font-weight: 700;
        color: #1E293B;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .playlist-status-banner.is-playing .pl-state-text { color: #1D4ED8; }
    .playlist-status-banner.is-waiting .pl-state-text { color: #B45309; }
    .playlist-status-banner.is-done .pl-state-text { color: #15803D; }
    .playlist-status-banner.is-stopped .pl-state-text,
    .playlist-status-banner.is-idle .pl-state-text { color: #475569; }
    .pl-counter {
        flex: 0 0 auto;
        font-size: 0.78rem;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 999px;
        background-color: rgba(255, 255, 255, 0.85);
        border: 1px solid #CBD5E1;
        color: #1E293B;
        white-space: nowrap;
    }
    .playlist-status-banner.is-playing .pl-counter {
        border-color: #BFDBFE;
        color: #1D4ED8;
    }
    .pl-segment {
        flex: 0 0 auto;
        font-size: 0.78rem;
        font-weight: 600;
        color: #1E40AF;
        background-color: rgba(37, 99, 235, 0.1);
        padding: 2px 8px;
        border-radius: 6px;
        white-space: nowrap;
    }
    .playlist-status-banner.is-waiting .pl-segment {
        color: #92400E;
        background-color: rgba(217, 119, 6, 0.14);
    }
    .playlist-status-banner.is-stopped .pl-segment,
    .playlist-status-banner.is-idle .pl-segment {
        color: #475569;
        background-color: #E2E8F0;
    }
    .playlist-status-banner.is-done .pl-segment {
        color: #166534;
        background-color: rgba(22, 163, 74, 0.14);
    }
    .pl-meta {
        font-size: 0.77rem;
        font-weight: 500;
        color: #64748B;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        min-width: 0;
        text-align: right;
    }
    /* 퀴즈 액션 및 편집·관리 버튼 영역 전용: 좌/우 열 동일 너비(width: 100%), 왼쪽 열 유지, 오른쪽 열 우측 정렬 */
    .st-key-quiz_action_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"],
    .st-key-quiz_action_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="column"],
    .st-key-quiz_manage_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"],
    .st-key-quiz_manage_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {
        flex: 1 1 0% !important;
        min-width: 0 !important;
        width: 100% !important;
    }
    .st-key-quiz_action_buttons div[data-testid="stVerticalBlock"],
    .st-key-quiz_action_buttons div[data-testid="stElementContainer"],
    .st-key-quiz_action_buttons div[data-testid="element-container"],
    .st-key-quiz_action_buttons div[data-testid="stButton"],
    .st-key-quiz_action_buttons div.stButton,
    .st-key-quiz_manage_buttons div[data-testid="stVerticalBlock"],
    .st-key-quiz_manage_buttons div[data-testid="stElementContainer"],
    .st-key-quiz_manage_buttons div[data-testid="element-container"],
    .st-key-quiz_manage_buttons div[data-testid="stButton"],
    .st-key-quiz_manage_buttons div.stButton {
        width: 100% !important;
        max-width: 100% !important;
        min-width: 0 !important;
        display: flex !important;
        box-sizing: border-box !important;
    }
    .st-key-quiz_action_buttons div[data-testid="stVerticalBlock"],
    .st-key-quiz_manage_buttons div[data-testid="stVerticalBlock"] {
        flex-direction: column !important;
    }
    .st-key-quiz_action_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(2),
    .st-key-quiz_action_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="column"]:nth-child(2),
    .st-key-quiz_action_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(2) div[data-testid="stVerticalBlock"],
    .st-key-quiz_action_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="column"]:nth-child(2) div[data-testid="stVerticalBlock"],
    .st-key-quiz_manage_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(2),
    .st-key-quiz_manage_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="column"]:nth-child(2),
    .st-key-quiz_manage_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(2) div[data-testid="stVerticalBlock"],
    .st-key-quiz_manage_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="column"]:nth-child(2) div[data-testid="stVerticalBlock"] {
        align-items: flex-end !important;
    }
    .st-key-quiz_action_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(2) div[data-testid="stElementContainer"],
    .st-key-quiz_action_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="column"]:nth-child(2) div[data-testid="stElementContainer"],
    .st-key-quiz_action_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(2) div[data-testid="element-container"],
    .st-key-quiz_action_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="column"]:nth-child(2) div[data-testid="element-container"],
    .st-key-quiz_action_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(2) div[data-testid="stButton"],
    .st-key-quiz_action_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="column"]:nth-child(2) div[data-testid="stButton"],
    .st-key-quiz_action_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(2) div.stButton,
    .st-key-quiz_action_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="column"]:nth-child(2) div.stButton,
    .st-key-quiz_manage_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(2) div[data-testid="stElementContainer"],
    .st-key-quiz_manage_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="column"]:nth-child(2) div[data-testid="stElementContainer"],
    .st-key-quiz_manage_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(2) div[data-testid="element-container"],
    .st-key-quiz_manage_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="column"]:nth-child(2) div[data-testid="element-container"],
    .st-key-quiz_manage_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(2) div[data-testid="stButton"],
    .st-key-quiz_manage_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="column"]:nth-child(2) div[data-testid="stButton"],
    .st-key-quiz_manage_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(2) div.stButton,
    .st-key-quiz_manage_buttons div[data-testid="stHorizontalBlock"] > div[data-testid="column"]:nth-child(2) div.stButton {
        justify-content: flex-end !important;
    }
    /* ==============================================================
       모던 4단계 버튼 위계 (Linear · Stripe · Vercel · Raycast)
       ============================================================== */
    @keyframes btnAudioGlow {
        0%, 100% {
            box-shadow: 0 0 0 0 rgba(59, 130, 246, 0.32), inset 0 1px 0 rgba(255, 255, 255, 0.7);
            border-color: #3B82F6;
        }
        50% {
            box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.14), inset 0 1px 0 rgba(255, 255, 255, 0.7);
            border-color: #6366F1;
        }
    }

    /* Tier 1 — Primary (Stripe / Linear 그라데이션 + 상단 인셋 하이라이트) */
    .st-key-btn_toggle_answer div[data-testid="stButton"] > button,
    .st-key-apply_deck_filter div[data-testid="stButton"] > button,
    div[data-testid="stFormSubmitButton"] > button {
        background: var(--btn-primary-blue-bg) !important;
        color: #FFFFFF !important;
        border: 1px solid var(--btn-primary-blue-border) !important;
        box-shadow: var(--btn-primary-blue-shadow) !important;
    }
    .st-key-btn_toggle_answer div[data-testid="stButton"] > button:hover:not(:disabled),
    .st-key-apply_deck_filter div[data-testid="stButton"] > button:hover:not(:disabled),
    div[data-testid="stFormSubmitButton"] > button:hover:not(:disabled) {
        background: var(--btn-primary-blue-hover) !important;
        color: #FFFFFF !important;
        border-color: #1E40AF !important;
        box-shadow: var(--btn-primary-blue-shadow-hover) !important;
    }
    .st-key-btn_toggle_answer div[data-testid="stButton"] > button:active:not(:disabled),
    .st-key-apply_deck_filter div[data-testid="stButton"] > button:active:not(:disabled),
    div[data-testid="stFormSubmitButton"] > button:active:not(:disabled) {
        transform: translateY(0) !important;
        box-shadow: inset 0 2px 5px rgba(15, 23, 42, 0.28) !important;
    }

    /* Primary Emerald: ✓ 정답 */
    .st-key-btn_mark_correct div[data-testid="stButton"] > button {
        background: var(--btn-primary-emerald-bg) !important;
        color: #FFFFFF !important;
        border: 1px solid var(--btn-primary-emerald-border) !important;
        box-shadow: var(--btn-primary-emerald-shadow) !important;
    }
    .st-key-btn_mark_correct div[data-testid="stButton"] > button:hover:not(:disabled) {
        background: var(--btn-primary-emerald-hover) !important;
        color: #FFFFFF !important;
        border-color: #065F46 !important;
        box-shadow: var(--btn-primary-emerald-shadow-hover) !important;
    }
    .st-key-btn_mark_correct div[data-testid="stButton"] > button:active:not(:disabled) {
        transform: translateY(0) !important;
        box-shadow: inset 0 2px 5px rgba(6, 78, 59, 0.3) !important;
    }

    /* Flat Nav Forsythia Yellow (v4-flat-forsythia-arrow-right): ← 이전 / 다음 → 전용 키 스코핑 */
    .st-key-btn_prev_card div[data-testid="stButton"] > button,
    .st-key-btn_next_card div[data-testid="stButton"] > button {
        width: 100% !important;
        min-height: var(--btn-height) !important;
        height: var(--btn-height) !important;
        border-radius: var(--btn-radius) !important;
        font-weight: 700 !important;
        letter-spacing: 0.01em !important;
        white-space: nowrap !important;
        display: inline-flex !important;
        flex-direction: row !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 6px !important;
        background: var(--btn-nav-forsythia-bg) !important;
        background-color: #F7C600 !important;
        background-image: none !important;
        color: var(--btn-nav-forsythia-text) !important;
        border: 1px solid var(--btn-nav-forsythia-border) !important;
        box-shadow: var(--btn-nav-forsythia-shadow) !important;
        -webkit-text-stroke: 0.9px var(--btn-nav-forsythia-stroke) !important;
        paint-order: stroke fill !important;
        text-shadow:
            -1px -1px 0 #111827,
             1px -1px 0 #111827,
            -1px  1px 0 #111827,
             1px  1px 0 #111827,
             0    0   2px rgba(0, 0, 0, 0.85) !important;
    }
    .st-key-btn_prev_card div[data-testid="stButton"] > button > div,
    .st-key-btn_next_card div[data-testid="stButton"] > button > div,
    .st-key-btn_prev_card div[data-testid="stButton"] > button p,
    .st-key-btn_next_card div[data-testid="stButton"] > button p,
    .st-key-btn_prev_card div[data-testid="stButton"] > button span,
    .st-key-btn_next_card div[data-testid="stButton"] > button span {
        display: inline-flex !important;
        flex-direction: row !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 6px !important;
        color: #FFFFFF !important;
        font-weight: 700 !important;
        letter-spacing: 0.01em !important;
        white-space: nowrap !important;
        -webkit-text-stroke: 0.9px #111827 !important;
        paint-order: stroke fill !important;
        text-shadow:
            -1px -1px 0 #111827,
             1px -1px 0 #111827,
            -1px  1px 0 #111827,
             1px  1px 0 #111827,
             0    0   2px rgba(0, 0, 0, 0.85) !important;
    }
    .st-key-btn_prev_card div[data-testid="stButton"] > button svg,
    .st-key-btn_next_card div[data-testid="stButton"] > button svg,
    .st-key-btn_prev_card div[data-testid="stButton"] > button svg path,
    .st-key-btn_next_card div[data-testid="stButton"] > button svg path {
        stroke: #111827 !important;
        stroke-width: 1.5 !important;
        fill: #FFFFFF !important;
    }
    .st-key-btn_prev_card div[data-testid="stButton"] > button:hover:not(:disabled),
    .st-key-btn_next_card div[data-testid="stButton"] > button:hover:not(:disabled) {
        background: var(--btn-nav-forsythia-hover) !important;
        background-color: #EAB308 !important;
        background-image: none !important;
        color: #FFFFFF !important;
        border-color: var(--btn-nav-forsythia-border-hover) !important;
        transform: translateY(-1px) !important;
        box-shadow: var(--btn-nav-forsythia-shadow-hover) !important;
    }
    .st-key-btn_prev_card div[data-testid="stButton"] > button:active:not(:disabled),
    .st-key-btn_next_card div[data-testid="stButton"] > button:active:not(:disabled) {
        background: var(--btn-nav-forsythia-active) !important;
        background-color: #CA8A04 !important;
        background-image: none !important;
        color: #FFFFFF !important;
        transform: translateY(0) !important;
        box-shadow: var(--btn-nav-forsythia-shadow-active) !important;
    }
    .st-key-btn_prev_card div[data-testid="stButton"] > button:disabled,
    .st-key-btn_next_card div[data-testid="stButton"] > button:disabled {
        opacity: 0.52 !important;
        background: #FDE047 !important;
        background-color: #FDE047 !important;
        background-image: none !important;
        color: #FFFFFF !important;
        border: 1px solid #D4A900 !important;
        box-shadow: none !important;
        transform: none !important;
        cursor: not-allowed !important;
    }

    /* Tier 2 — Secondary Audio (Raycast / Vercel 틴트 + 선명한 보더) */
    [class*="st-key-btn_qm_tts_"] div[data-testid="stButton"] > button {
        background: var(--btn-audio-violet-bg) !important;
        color: var(--btn-audio-violet-text) !important;
        border: 1.5px solid var(--btn-audio-violet-border) !important;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.8), 0 2px 8px rgba(124, 58, 237, 0.12) !important;
    }
    [class*="st-key-btn_qm_tts_"] div[data-testid="stButton"] > button:hover:not(:disabled) {
        background: var(--btn-audio-violet-hover) !important;
        color: #4C1D95 !important;
        border-color: #7C3AED !important;
        box-shadow: 0 5px 14px rgba(124, 58, 237, 0.2) !important;
    }

    [class*="st-key-btn_qa_tts_"] div[data-testid="stButton"] > button {
        background: var(--btn-audio-teal-bg) !important;
        color: var(--btn-audio-teal-text) !important;
        border: 1.5px solid var(--btn-audio-teal-border) !important;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.8), 0 2px 8px rgba(13, 148, 136, 0.12) !important;
    }
    [class*="st-key-btn_qa_tts_"] div[data-testid="stButton"] > button:hover:not(:disabled) {
        background: var(--btn-audio-teal-hover) !important;
        color: #115E59 !important;
        border-color: #0D9488 !important;
        box-shadow: 0 5px 14px rgba(13, 148, 136, 0.2) !important;
    }

    .st-key-btn_deck_play_start div[data-testid="stButton"] > button,
    .st-key-btn_playlist_next div[data-testid="stButton"] > button {
        background: var(--btn-audio-indigo-bg) !important;
        color: var(--btn-audio-indigo-text) !important;
        border: 1.5px solid var(--btn-audio-indigo-border) !important;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.8), 0 2px 8px rgba(79, 70, 229, 0.12) !important;
    }
    .st-key-btn_deck_play_start div[data-testid="stButton"] > button:hover:not(:disabled),
    .st-key-btn_playlist_next div[data-testid="stButton"] > button:hover:not(:disabled) {
        background: var(--btn-audio-indigo-hover) !important;
        color: #312E81 !important;
        border-color: #4F46E5 !important;
        box-shadow: 0 5px 14px rgba(79, 70, 229, 0.2) !important;
    }

    /* 재생 중(playlist_active) 활성 글로우 뱃지 스타일 */
    .st-key-btn_deck_play_start_active div[data-testid="stButton"] > button,
    .st-key-btn_deck_play_start_active div[data-testid="stButton"] > button:disabled {
        opacity: 1 !important;
        background: linear-gradient(180deg, #DBEAFE 0%, #E0E7FF 100%) !important;
        color: #1D4ED8 !important;
        border: 1.5px solid #3B82F6 !important;
        animation: btnAudioGlow 1.8s ease-in-out infinite !important;
        cursor: default !important;
    }

    /* Tier 3 — Stop (앰버/코랄 강조) & Danger (Linear Destructive 로즈/레드) */
    .st-key-btn_deck_play_stop div[data-testid="stButton"] > button {
        background: var(--btn-stop-idle-bg) !important;
        color: var(--btn-stop-idle-text) !important;
        border: 1.5px solid var(--btn-stop-idle-border) !important;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.75), 0 2px 6px rgba(245, 158, 11, 0.14) !important;
    }
    .st-key-btn_deck_play_stop div[data-testid="stButton"] > button:hover:not(:disabled) {
        background: var(--btn-stop-idle-hover) !important;
        color: #92400E !important;
        border-color: #D97706 !important;
        box-shadow: 0 4px 12px rgba(217, 119, 6, 0.22) !important;
    }

    .st-key-btn_deck_play_stop_active div[data-testid="stButton"] > button,
    .st-key-btn_playlist_stop div[data-testid="stButton"] > button {
        background: var(--btn-stop-active-bg) !important;
        color: #FFFFFF !important;
        border: 1px solid var(--btn-stop-active-border) !important;
        box-shadow: var(--btn-stop-active-shadow) !important;
    }
    .st-key-btn_deck_play_stop_active div[data-testid="stButton"] > button:hover:not(:disabled),
    .st-key-btn_playlist_stop div[data-testid="stButton"] > button:hover:not(:disabled) {
        background: var(--btn-stop-active-hover) !important;
        color: #FFFFFF !important;
        border-color: #9A3412 !important;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.28), 0 6px 16px rgba(234, 88, 12, 0.35) !important;
    }
    .st-key-btn_deck_play_stop_active div[data-testid="stButton"] > button:active:not(:disabled),
    .st-key-btn_playlist_stop div[data-testid="stButton"] > button:active:not(:disabled) {
        transform: translateY(0) !important;
        box-shadow: inset 0 2px 5px rgba(124, 45, 18, 0.34) !important;
    }

    [class*="st-key-del_"] div[data-testid="stButton"] > button,
    [class*="st-key-toggle_del_card_"] div[data-testid="stButton"] > button,
    [class*="st-key-exec_del_card_"] div[data-testid="stButton"] > button {
        background: var(--btn-danger-bg) !important;
        background-color: var(--btn-danger-bg) !important;
        color: var(--btn-danger-text) !important;
        border: 1px solid var(--btn-danger-border) !important;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.75), 0 1px 3px rgba(190, 18, 60, 0.08) !important;
    }
    [class*="st-key-del_"] div[data-testid="stButton"] > button:hover:not(:disabled),
    [class*="st-key-toggle_del_card_"] div[data-testid="stButton"] > button:hover:not(:disabled),
    [class*="st-key-exec_del_card_"] div[data-testid="stButton"] > button:hover:not(:disabled) {
        background: var(--btn-danger-hover) !important;
        background-color: var(--btn-danger-hover) !important;
        color: #9F1239 !important;
        border-color: var(--btn-danger-border-hover) !important;
        box-shadow: 0 4px 12px rgba(225, 29, 72, 0.16) !important;
    }
    [class*="st-key-del_"] div[data-testid="stButton"] > button:disabled {
        opacity: 0.45 !important;
        background: #F8FAFC !important;
        color: #94A3B8 !important;
        border-color: #E2E8F0 !important;
        box-shadow: none !important;
    }

    /* Tier 4 — Ghost / Nav / Edit (쿨그레이 서페이스 #F8FAFC -> hover #EEF2FF, ✕ 오답 포함) */
    .st-key-btn_mark_wrong div[data-testid="stButton"] > button {
        background: var(--btn-ghost-bg) !important;
        color: #334155 !important;
        border: 1px solid var(--btn-ghost-border) !important;
        box-shadow: var(--btn-ghost-shadow) !important;
    }
    .st-key-btn_mark_wrong div[data-testid="stButton"] > button:hover:not(:disabled) {
        background: #FFF1F2 !important;
        color: #BE123C !important;
        border-color: #FDA4AF !important;
        box-shadow: 0 4px 10px rgba(190, 18, 60, 0.12) !important;
    }
    [class*="st-key-toggle_edit_"] div[data-testid="stButton"] > button {
        background: var(--btn-ghost-bg) !important;
        color: #334155 !important;
        border: 1px solid var(--btn-ghost-border) !important;
        box-shadow: var(--btn-ghost-shadow) !important;
    }
    [class*="st-key-toggle_edit_"] div[data-testid="stButton"] > button:hover:not(:disabled) {
        background: var(--btn-ghost-hover) !important;
        color: #1E293B !important;
        border-color: var(--btn-ghost-border-hover) !important;
        box-shadow: var(--btn-ghost-shadow-hover) !important;
    }

    /* 태블릿(구형 iPad 포함) 정답란·접이식 패널 글자 크기 기준 동기화 */
    @media (min-width: 768px) and (max-width: 1024px) {
        :root {
            --answer-font-size: 1.01rem;
            --answer-line-height: 1.72;
            --answer-letter-spacing: normal;
        }
    }

    /* 모바일(갤럭시 S25+ 등 좁은 화면) 터치 영역(46px)·여백·2열 간격(10px) 마감 */
    @media (max-width: 440px) {
        :root {
            --answer-font-size: 1.01rem;
            --answer-line-height: 1.72;
            --answer-letter-spacing: normal;
        }
        .block-container {
            padding-left: 0.78rem;
            padding-right: 0.78rem;
        }
        .study-card {
            padding: 16px 16px;
        }
        .question-body {
            font-size: 1.1rem;
        }
        div[data-testid="stHorizontalBlock"] {
            gap: 10px !important;
        }
        div[data-testid="stButton"] > button,
        div[data-testid="stFormSubmitButton"] > button,
        div[data-testid="stDownloadButton"] > button,
        .stDownloadButton > button,
        [data-testid="stExpander"] [data-testid="stExpanderDetails"] div[data-testid="stButton"] > button,
        [data-testid="stExpander"] [data-testid="stExpanderDetails"] div[data-testid="stFormSubmitButton"] > button,
        [data-testid="stExpander"] [data-testid="stExpanderDetails"] div[data-testid="stDownloadButton"] > button,
        [data-testid="stExpander"] details > div div[data-testid="stButton"] > button,
        [data-testid="stExpander"] details > div div[data-testid="stFormSubmitButton"] > button {
            min-height: 46px !important;
            height: 46px !important;
            padding: 0 8px !important;
            font-size: 0.84rem !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def get_secret(key: str, default: str = "") -> str:
    if key in st.secrets:
        return str(st.secrets[key])
    return os.environ.get(key, default)


def get_study_session_key() -> str:
    explicit_key = get_secret("STUDY_SESSION_KEY", "").strip()
    if explicit_key:
        return explicit_key
    app_password = get_secret("APP_PASSWORD", "default-owner")
    digest = hashlib.sha256(f"chem-safety-game:{app_password}".encode("utf-8")).hexdigest()[:24]
    return f"owner_{digest}"


def check_owner_login() -> bool:
    app_password = get_secret("APP_PASSWORD", "")
    if not app_password:
        st.error("`secrets.toml`에 `APP_PASSWORD`가 설정되지 않았습니다. 개인 비밀번호를 먼저 설정해 주세요.")
        st.stop()

    if st.session_state.get("authenticated") is True:
        st.session_state.setdefault("session_key", get_study_session_key())
        return True

    st.title("🔒 개인 전용 접속")
    st.caption("산업안전지도사 화공분야 게임형 학습 시스템")

    if st.session_state.get("session_sync_warning"):
        st.warning(st.session_state.pop("session_sync_warning"))

    with st.form("login_form"):
        pw = st.text_input("접속 비밀번호", type="password", placeholder="비밀번호를 입력하세요")
        submitted = st.form_submit_button("입장하기")

    if submitted:
        if pw == app_password:
            st.session_state["authenticated"] = True
            st.session_state["session_key"] = get_study_session_key()
            st.session_state["study_session_restored"] = False
            st.session_state["deck_tts_mode"] = DEFAULT_PLAYLIST_MODE
            st.session_state["playlist_mode"] = DEFAULT_PLAYLIST_MODE
            st.session_state["tts_mode_user_selected"] = False
            st.session_state["tts_rate"] = TTS_DEFAULT_RATE
            st.session_state["tts_rate_user_selected"] = False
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
        .select(
            "id, deck_name, question, answer, correct_count, wrong_count, "
            "last_reviewed_at, hints_json, mnemonic_json"
        )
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


def reset_random_queue() -> None:
    st.session_state["random_queue"] = []
    st.session_state["random_queue_scope"] = None
    st.session_state["random_queue_round_notice"] = False


def build_shuffled_queue(
    cards: list[dict],
    exclude_ids: set[int] | None = None,
    avoid_first_id: int | None = None,
) -> list[int]:
    all_ids = [c["id"] for c in cards]
    if not all_ids:
        return []

    if exclude_ids:
        queue = [cid for cid in all_ids if cid not in exclude_ids]
        if not queue:
            queue = list(all_ids)
    else:
        queue = list(all_ids)

    random.shuffle(queue)
    if len(queue) > 1 and avoid_first_id is not None and queue[0] == avoid_first_id:
        swap_idx = random.randrange(1, len(queue))
        queue[0], queue[swap_idx] = queue[swap_idx], queue[0]
    return queue


def collect_solved_card_ids(
    scoped_ids: set[int],
    card_history: list | None = None,
    current_card_id: int | None = None,
    extra_solved_ids: set[int] | None = None,
) -> set[int]:
    """
    현재 적용 덱(scoped_ids) 내에서 '이미 푼 문제' ID 집합을 확정한다.
    기준: card_history + 채점/풀이 이력(extra_solved_ids) + 현재 열려 있는 current_card_id.
    """
    solved: set[int] = set()
    for cid in (card_history or []):
        coerced = _coerce_int_id(cid)
        if coerced is not None and coerced in scoped_ids:
            solved.add(coerced)
    for cid in (extra_solved_ids or set()):
        coerced = _coerce_int_id(cid)
        if coerced is not None and coerced in scoped_ids:
            solved.add(coerced)
    if current_card_id is not None:
        coerced_cur = _coerce_int_id(current_card_id)
        if coerced_cur is not None and coerced_cur in scoped_ids:
            solved.add(coerced_cur)
    return solved


def build_unplayed_random_queue(
    cards: list[dict],
    solved_ids: set[int],
    avoid_first_id: int | None = None,
) -> tuple[list[int], bool]:
    """
    적용 덱 전체 문항에서 '이미 푼 문제(solved_ids)'를 제외한 '안 푼 문제'만 무작위 셔플한다.
    안 푼 문제가 0개(선택 덱 전 문항 완료)인 경우에만 전체 덱을 재셔플해 새 라운드를 시작한다.
    반환값: (셔플된 random_queue, 새 라운드 시작 여부)
    """
    all_ids = [c["id"] for c in cards]
    if not all_ids:
        return [], False

    unplayed = [cid for cid in all_ids if cid not in solved_ids]
    if unplayed:
        random.shuffle(unplayed)
        return unplayed, False

    # 선택 덱의 모든 문항을 완료한 경우에만 전체 덱을 재셔플하여 새 라운드 시작
    return build_shuffled_queue(cards, avoid_first_id=avoid_first_id), True


def pick_next_card(
    cards: list[dict],
    mode: str,
    current_id: int | None,
    is_initial: bool = False,
) -> dict | None:
    if not cards:
        return None

    if mode == "오답/취약 우선":
        pool = [c for c in cards if c["id"] != current_id] if len(cards) > 1 else cards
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
        return random.choice(top_slice)

    # 랜덤 출제: 이미 푼 문제는 제외하고 안 푼 문제만 출제, 전 문항 완료 시에만 새 라운드 재셔플
    cards_by_id = {c["id"]: c for c in cards}
    valid_ids = set(cards_by_id.keys())
    current_scope = tuple(sorted(st.session_state.get("active_decks", [])))
    saved_scope = st.session_state.get("random_queue_scope")

    extra_solved = set(st.session_state.get("scored_card_ids", set())) | set(
        st.session_state.get("all_seen_card_ids", set())
    )
    solved_ids = collect_solved_card_ids(
        valid_ids,
        card_history=st.session_state.get("card_history"),
        current_card_id=current_id,
        extra_solved_ids=extra_solved,
    )

    raw_queue = st.session_state.get("random_queue")
    queue = [cid for cid in raw_queue if cid in valid_ids] if isinstance(raw_queue, list) else []

    if is_initial or saved_scope != current_scope or not queue:
        queue, started_new_round = build_unplayed_random_queue(
            cards,
            solved_ids=solved_ids,
            avoid_first_id=current_id,
        )
        st.session_state["random_queue_round_notice"] = started_new_round
        if started_new_round:
            st.session_state["scored_card_ids"] = (
                set(st.session_state.get("scored_card_ids", set())) - valid_ids
            )
            st.session_state["all_seen_card_ids"] = (
                set(st.session_state.get("all_seen_card_ids", set())) - valid_ids
            )

    next_id = queue.pop(0)
    st.session_state.setdefault("all_seen_card_ids", set()).add(next_id)
    st.session_state["random_queue"] = queue
    st.session_state["random_queue_scope"] = current_scope
    return cards_by_id[next_id]


def update_card_result(supabase: Client, card: dict, is_correct: bool) -> None:
    st.session_state.setdefault("scored_card_ids", set()).add(card["id"])
    st.session_state.setdefault("all_seen_card_ids", set()).add(card["id"])

    now_iso = datetime.now(timezone.utc).isoformat()
    new_correct = int(card.get("correct_count", 0)) + (1 if is_correct else 0)
    new_wrong = int(card.get("wrong_count", 0)) + (0 if is_correct else 1)

    try:
        supabase.table("flashcards").update(
            {
                "correct_count": new_correct,
                "wrong_count": new_wrong,
                "last_reviewed_at": now_iso,
            }
        ).eq("id", card["id"]).execute()
    except Exception as exc:
        st.session_state["db_save_warning"] = f"채점 기록 저장에 실패했습니다: {exc}"
        return

    card["correct_count"] = new_correct
    card["wrong_count"] = new_wrong
    card["last_reviewed_at"] = now_iso
    load_cards.clear()


def parse_saved_json(raw_value) -> dict | None:
    if isinstance(raw_value, dict):
        return raw_value if raw_value and "error" not in raw_value else None
    if isinstance(raw_value, str) and raw_value.strip():
        try:
            parsed = json.loads(raw_value)
            if isinstance(parsed, dict) and parsed and "error" not in parsed:
                return parsed
        except json.JSONDecodeError:
            return None
    return None


def get_saved_study_aid(card: dict, kind: str) -> dict | None:
    cache_key = f"{kind}_cache"
    col_name = f"{kind}_json"
    cache = st.session_state.setdefault(cache_key, {})

    cached = cache.get(card["id"])
    if isinstance(cached, dict) and cached and "error" not in cached:
        return cached

    saved = parse_saved_json(card.get(col_name))
    if saved is not None:
        cache[card["id"]] = saved
        return saved
    return None


def save_study_aid_to_db(supabase: Client, card: dict, kind: str, payload: dict) -> str | None:
    col_name = f"{kind}_json"
    cache_key = f"{kind}_cache"
    st.session_state.setdefault(cache_key, {})[card["id"]] = payload
    card[col_name] = payload

    try:
        supabase.table("flashcards").update({col_name: payload}).eq("id", card["id"]).execute()
    except Exception:
        try:
            supabase.table("flashcards").update(
                {col_name: json.dumps(payload, ensure_ascii=False)}
            ).eq("id", card["id"]).execute()
        except Exception as exc:
            return f"Supabase `{col_name}` 저장에 실패했습니다: {exc}"

    load_cards.clear()
    return None


def delete_study_aid_from_db(supabase: Client, card: dict, kind: str) -> str | None:
    col_name = f"{kind}_json"
    cache_key = f"{kind}_cache"
    st.session_state.setdefault(cache_key, {}).pop(card["id"], None)
    card[col_name] = None

    try:
        supabase.table("flashcards").update({col_name: None}).eq("id", card["id"]).execute()
    except Exception as exc:
        return f"Supabase `{col_name}` 삭제에 실패했습니다: {exc}"

    load_cards.clear()
    return None


def update_flashcard_in_db(
    supabase: Client,
    card: dict,
    deck_name: str,
    question: str,
    answer: str,
) -> str | None:
    try:
        supabase.table("flashcards").update(
            {
                "deck_name": deck_name,
                "question": question,
                "answer": answer,
            }
        ).eq("id", card["id"]).execute()
    except Exception as exc:
        return f"문제 수정 저장에 실패했습니다: {exc}"

    card["deck_name"] = deck_name
    card["question"] = question
    card["answer"] = answer
    load_cards.clear()
    return None


def insert_flashcard_in_db(
    supabase: Client,
    deck_name: str,
    question: str,
    answer: str,
) -> tuple[dict | None, str | None]:
    try:
        res = (
            supabase.table("flashcards")
            .insert(
                {
                    "deck_name": deck_name,
                    "question": question,
                    "answer": answer,
                }
            )
            .execute()
        )
    except Exception as exc:
        return None, f"새 문제 추가에 실패했습니다: {exc}"

    load_cards.clear()
    inserted = res.data[0] if (res and res.data) else None

    # 현재 활성 덱 범위에 속하면 랜덤 대기열에도 새 문항 ID를 반영
    if inserted and "id" in inserted:
        active_decks = st.session_state.get("active_decks", [])
        in_active_scope = (not active_decks) or (deck_name in active_decks)
        if in_active_scope and isinstance(st.session_state.get("random_queue"), list):
            new_id = inserted["id"]
            queue = st.session_state["random_queue"]
            if new_id not in queue:
                insert_pos = random.randint(0, len(queue))
                queue.insert(insert_pos, new_id)
                st.session_state["random_queue"] = queue

    return inserted, None


def delete_flashcard_from_db(supabase: Client, card_id: int) -> str | None:
    try:
        supabase.table("flashcards").delete().eq("id", card_id).execute()
    except Exception as exc:
        return f"문제 삭제에 실패했습니다: {exc}"

    st.session_state.setdefault("hints_cache", {}).pop(card_id, None)
    st.session_state.setdefault("mnemonic_cache", {}).pop(card_id, None)
    if isinstance(st.session_state.get("scored_card_ids"), set):
        st.session_state["scored_card_ids"].discard(card_id)
    if isinstance(st.session_state.get("all_seen_card_ids"), set):
        st.session_state["all_seen_card_ids"].discard(card_id)
    if isinstance(st.session_state.get("random_queue"), list):
        st.session_state["random_queue"] = [
            cid for cid in st.session_state["random_queue"] if cid != card_id
        ]
    if isinstance(st.session_state.get("playlist_ids"), list):
        st.session_state["playlist_ids"] = [
            cid for cid in st.session_state["playlist_ids"] if cid != card_id
        ]
    stop_playlist_autoplay()
    load_cards.clear()
    return None


def parse_json_list(raw_value) -> list:
    if isinstance(raw_value, list):
        return list(raw_value)
    if isinstance(raw_value, str) and raw_value.strip():
        try:
            parsed = json.loads(raw_value)
            if isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            return []
    return []


def _coerce_int_id(val) -> int | None:
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, int):
        return val
    try:
        return int(str(val).strip())
    except (ValueError, TypeError):
        return None


def build_study_session_payload() -> dict:
    history = [cid for cid in (st.session_state.get("card_history") or []) if _coerce_int_id(cid) is not None]
    history_idx = int(st.session_state.get("history_index", 0) or 0)
    if history:
        history_idx = min(max(0, history_idx), len(history) - 1)
    else:
        history_idx = 0

    current_card_id = history[history_idx] if history else None
    active_decks = list(st.session_state.get("active_decks", []))
    selected_decks = list(st.session_state.get("deck_multiselect", active_decks))
    quiz_mode = str(st.session_state.get("pick_mode", "랜덤 출제"))
    random_queue = [
        cid for cid in (st.session_state.get("random_queue") or []) if _coerce_int_id(cid) is not None
    ]

    return {
        "session_key": st.session_state.get("session_key") or get_study_session_key(),
        "selected_decks": selected_decks,
        "active_decks": active_decks,
        "quiz_mode": quiz_mode,
        "current_card_id": current_card_id,
        "card_history": history,
        "history_index": history_idx,
        "random_queue": random_queue,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


def save_study_session_to_db(supabase: Client) -> str | None:
    payload = build_study_session_payload()
    try:
        supabase.table("study_sessions").upsert(
            payload,
            on_conflict="session_key",
        ).execute()
        st.session_state["session_sync_warning"] = None
        return None
    except Exception as exc:
        msg = f"학습 세션 저장(`public.study_sessions`) 중 오류가 발생했습니다: {exc}"
        st.session_state["session_sync_warning"] = msg
        return msg


def delete_study_session_from_db(supabase: Client, session_key: str) -> str | None:
    try:
        supabase.table("study_sessions").delete().eq("session_key", session_key).execute()
        return None
    except Exception as exc:
        return f"DB 학습 세션 초기화(`public.study_sessions`) 중 오류가 발생했습니다: {exc}"


def restore_study_session_from_db(
    supabase: Client,
    all_cards: list[dict],
    deck_options: list[str],
) -> bool:
    """로그인 직후 public.study_sessions에서 저장된 학습 진행 상태를 복원한다."""
    session_key = st.session_state.get("session_key") or get_study_session_key()
    st.session_state["session_key"] = session_key

    try:
        res = (
            supabase.table("study_sessions")
            .select(
                "session_key, selected_decks, active_decks, quiz_mode, "
                "current_card_id, card_history, history_index, random_queue, updated_at"
            )
            .eq("session_key", session_key)
            .limit(1)
            .execute()
        )
    except Exception as exc:
        st.session_state["session_sync_warning"] = (
            f"이전 학습 세션 조회(`public.study_sessions`)에 실패했습니다: {exc}"
        )
        st.session_state["study_session_restored"] = True
        return False

    rows = res.data or []
    if not rows:
        st.session_state["study_session_restored"] = True
        return False

    row = rows[0]
    valid_decks = set(deck_options)
    restored_active = [d for d in parse_json_list(row.get("active_decks")) if d in valid_decks]
    restored_selected = [d for d in parse_json_list(row.get("selected_decks")) if d in valid_decks]

    raw_mode = str(row.get("quiz_mode") or "랜덤 출제")
    restored_mode = raw_mode if raw_mode in ("랜덤 출제", "오답/취약 우선") else "랜덤 출제"

    all_cards_by_id = {c["id"]: c for c in all_cards}
    scoped_cards = (
        all_cards
        if not restored_active
        else [c for c in all_cards if c.get("deck_name") in restored_active]
    )
    scoped_ids = {c["id"] for c in scoped_cards}

    # DB에서 삭제되었거나 현재 활성 덱 범위를 벗어난 ID는 안전하게 걸러냄 (단, 전체 풀이 이력은 all_seen_card_ids에 보존)
    raw_history = [_coerce_int_id(x) for x in parse_json_list(row.get("card_history"))]
    all_valid_raw_history = {cid for cid in raw_history if cid is not None and cid in all_cards_by_id}
    restored_history = [cid for cid in raw_history if cid is not None and cid in scoped_ids]

    saved_current_id = _coerce_int_id(row.get("current_card_id"))
    saved_idx = _coerce_int_id(row.get("history_index"))
    if saved_idx is None:
        saved_idx = 0

    if saved_current_id is not None and saved_current_id in scoped_ids:
        if 0 <= saved_idx < len(restored_history) and restored_history[saved_idx] == saved_current_id:
            restored_idx = saved_idx
        elif saved_current_id in restored_history:
            matches = [i for i, cid in enumerate(restored_history) if cid == saved_current_id]
            restored_idx = min(matches, key=lambda i: abs(i - saved_idx))
        else:
            restored_history.append(saved_current_id)
            restored_idx = len(restored_history) - 1
    elif restored_history:
        restored_idx = min(max(0, saved_idx), len(restored_history) - 1)
    else:
        restored_idx = 0

    restored_current_id = (
        restored_history[restored_idx]
        if restored_history and 0 <= restored_idx < len(restored_history)
        else None
    )

    seen_ids = set(st.session_state.get("all_seen_card_ids", set())) | all_valid_raw_history
    if saved_current_id is not None and saved_current_id in all_cards_by_id:
        seen_ids.add(saved_current_id)
    if restored_current_id is not None:
        seen_ids.add(restored_current_id)
    st.session_state["all_seen_card_ids"] = seen_ids

    extra_solved = set(st.session_state.get("scored_card_ids", set())) | seen_ids
    solved_ids = collect_solved_card_ids(
        scoped_ids,
        card_history=restored_history,
        current_card_id=restored_current_id,
        extra_solved_ids=extra_solved,
    )

    raw_saved_queue = [_coerce_int_id(x) for x in parse_json_list(row.get("random_queue"))]
    valid_saved_queue = [
        cid for cid in raw_saved_queue
        if cid is not None and cid in scoped_ids and cid != restored_current_id
    ]
    # 중복 제거 유지
    dedup_saved_queue = list(dict.fromkeys(valid_saved_queue))

    started_new_round = False
    solved_display_count = len(solved_ids)
    if restored_mode == "랜덤 출제" and scoped_cards:
        # 로그인 시 '이미 푼 문제 유지 + 안 푼 문제만 재셔플' 규칙 적용
        unplayed_from_history = [c["id"] for c in scoped_cards if c["id"] not in solved_ids]
        if unplayed_from_history:
            random.shuffle(unplayed_from_history)
            restored_queue = unplayed_from_history
            started_new_round = False
        elif dedup_saved_queue:
            # 2회차 이상 라운드 진행 중 재로그인: 이전 라운드 기록(card_history)을 보존하면서 현재 라운드 남은 미출제만 재셔플
            restored_queue = list(dedup_saved_queue)
            random.shuffle(restored_queue)
            started_new_round = False
            solved_display_count = max(0, len(scoped_ids) - len(restored_queue))
        else:
            # 선택 덱의 모든 문항을 완료(안 푼 문제 0개)한 경우에만 전체 덱을 새 라운드로 재셔플
            restored_queue, started_new_round = build_unplayed_random_queue(
                scoped_cards,
                solved_ids=solved_ids,
                avoid_first_id=restored_current_id,
            )
            if started_new_round:
                keep_cur = {restored_current_id} if restored_current_id is not None else set()
                st.session_state["all_seen_card_ids"] = (seen_ids - scoped_ids) | keep_cur
                st.session_state["scored_card_ids"] = (
                    set(st.session_state.get("scored_card_ids", set())) - scoped_ids
                )
        if restored_current_id is None and restored_queue:
            first_id = restored_queue.pop(0)
            restored_history = [first_id]
            restored_idx = 0
            restored_current_id = first_id
            st.session_state.setdefault("all_seen_card_ids", set()).add(first_id)
    else:
        restored_queue = [cid for cid in raw_saved_queue if cid is not None and cid in scoped_ids]

    st.session_state["active_decks"] = restored_active
    st.session_state["deck_multiselect"] = restored_selected
    st.session_state["pick_mode"] = restored_mode
    st.session_state["card_history"] = restored_history
    st.session_state["history_index"] = restored_idx
    st.session_state["current_card_id"] = restored_current_id
    st.session_state["random_queue"] = restored_queue
    st.session_state["random_queue_scope"] = tuple(sorted(restored_active))
    st.session_state["random_queue_round_notice"] = False
    if not st.session_state.get("tts_mode_user_selected", False):
        st.session_state["deck_tts_mode"] = DEFAULT_PLAYLIST_MODE
        st.session_state["playlist_mode"] = DEFAULT_PLAYLIST_MODE
    else:
        st.session_state["deck_tts_mode"] = normalize_playlist_mode(st.session_state.get("deck_tts_mode"))
        st.session_state["playlist_mode"] = normalize_playlist_mode(st.session_state.get("playlist_mode"))
    if not st.session_state.get("tts_rate_user_selected", False):
        st.session_state["tts_rate"] = TTS_DEFAULT_RATE
    reset_card_view_state()
    st.session_state["study_session_restored"] = True

    if restored_mode == "랜덤 출제" and scoped_cards:
        # 재셔플된 random_queue와 갱신된 updated_at을 public.study_sessions에 즉시 upsert
        save_study_session_to_db(supabase)
        if started_new_round:
            st.session_state["session_restore_banner"] = (
                f"이전 풀이 {solved_display_count}문항 완료 · 선택 덱 전 문항 완료 → 새 라운드로 재셔플됨"
            )
        else:
            st.session_state["session_restore_banner"] = (
                f"이전 풀이 {solved_display_count}문항 유지 · 남은 미출제 {len(restored_queue)}문항 재셔플"
            )
        st.session_state["session_restored_notice"] = False
    else:
        st.session_state["session_restore_banner"] = None
        st.session_state["session_restored_notice"] = bool(restored_history)
    return True


def clear_browser_study_session() -> None:
    """브라우저 st.session_state만 초기화한다(DB study_sessions는 유지)."""
    keys_to_clear = [
        "authenticated",
        "study_session_restored",
        "session_restored_notice",
        "session_restore_banner",
        "session_sync_warning",
        "scored_card_ids",
        "all_seen_card_ids",
        "score",
        "combo",
        "solved_count",
        "correct_session",
        "show_answer",
        "hint_level",
        "hints_data",
        "hints_source",
        "edit_hints_open",
        "hints_save_success",
        "hints_delete_success",
        "show_mnemonic",
        "mnemonic_data",
        "mnemonic_source",
        "edit_mnemonic_open",
        "mnemonic_save_success",
        "mnemonic_delete_success",
        "edit_card_open",
        "delete_card_confirm_open",
        "card_crud_success",
        "card_crud_error",
        "auto_speak_payload",
        "auto_speak_seq",
        "force_stop_tts_seq",
        "playlist_active",
        "playlist_ids",
        "playlist_index",
        "playlist_mode",
        "playlist_segment",
        "playlist_status",
        "current_card_id",
        "deck_tts_mode",
        "tts_mode_user_selected",
        "tts_rate",
        "tts_rate_user_selected",
        "advance_after_sec",
        "hints_cache",
        "mnemonic_cache",
        "db_save_warning",
        "active_decks",
        "deck_multiselect",
        "pick_mode",
        "card_history",
        "history_index",
        "random_queue",
        "random_queue_scope",
        "random_queue_round_notice",
        "logout_reset_db_session",
    ]
    for key in keys_to_clear:
        st.session_state.pop(key, None)


def reset_card_view_state() -> None:
    st.session_state["show_answer"] = False
    st.session_state["hint_level"] = 0
    st.session_state["hints_data"] = None
    st.session_state["hints_source"] = None
    st.session_state["edit_hints_open"] = False
    st.session_state["hints_save_success"] = False
    st.session_state["hints_delete_success"] = False
    st.session_state["show_mnemonic"] = False
    st.session_state["mnemonic_data"] = None
    st.session_state["mnemonic_source"] = None
    st.session_state["edit_mnemonic_open"] = False
    st.session_state["mnemonic_save_success"] = False
    st.session_state["mnemonic_delete_success"] = False
    st.session_state["edit_card_open"] = False
    st.session_state["delete_card_confirm_open"] = False
    st.session_state["auto_speak_payload"] = None
    st.session_state["db_save_warning"] = None


PLAYLIST_MODE_ANSWER_ONLY = "정답만"
PLAYLIST_MODE_ANSWER_HINTS = "정답 + 힌트"
PLAYLIST_MODE_MNEMONIC_ONLY = "암기비법만"
PLAYLIST_MODE_ANSWER_MNEMONIC = "정답 + 암기비법"
DEFAULT_PLAYLIST_MODE = PLAYLIST_MODE_ANSWER_ONLY
PLAYLIST_MODES = [
    PLAYLIST_MODE_ANSWER_ONLY,
    PLAYLIST_MODE_ANSWER_HINTS,
    PLAYLIST_MODE_MNEMONIC_ONLY,
    PLAYLIST_MODE_ANSWER_MNEMONIC,
]
TTS_DEFAULT_ADVANCE_SEC = 3


def normalize_playlist_mode(raw_mode: str | None) -> str:
    """유효한 듣기 모드가 아니면 기본값('정답만')으로 안전하게 폴백."""
    if raw_mode in PLAYLIST_MODES:
        return str(raw_mode)
    return DEFAULT_PLAYLIST_MODE


def get_advance_after_sec() -> int:
    try:
        val = int(round(float(st.session_state.get("advance_after_sec", TTS_DEFAULT_ADVANCE_SEC))))
    except (TypeError, ValueError):
        val = TTS_DEFAULT_ADVANCE_SEC
    return max(1, min(10, val))


def _on_deck_tts_mode_change() -> None:
    st.session_state["tts_mode_user_selected"] = True


def _on_tts_rate_change() -> None:
    st.session_state["tts_rate_user_selected"] = True


def stop_playlist_autoplay(reason_segment: str = "정지됨") -> None:
    was_active = bool(
        st.session_state.get("playlist_active") or st.session_state.get("auto_speak_payload")
    )
    st.session_state["playlist_active"] = False
    st.session_state["playlist_status"] = "stopped" if was_active else st.session_state.get("playlist_status", "idle")
    st.session_state["playlist_segment"] = reason_segment if was_active else st.session_state.get("playlist_segment", "대기 중")
    st.session_state["auto_speak_payload"] = None
    st.session_state["force_stop_tts_seq"] = st.session_state.get("force_stop_tts_seq", 0) + 1


def queue_auto_speak(
    segments: list[dict],
    on_complete_button: str | None = None,
    on_complete_button_key: str | None = None,
    playlist_meta: dict | None = None,
) -> None:
    next_seq = st.session_state.get("auto_speak_seq", 0) + 1
    st.session_state["auto_speak_seq"] = next_seq
    st.session_state["auto_speak_payload"] = {
        "id": next_seq,
        "segments": segments,
        "on_complete_button": on_complete_button,
        "on_complete_button_key": on_complete_button_key,
        "playlist_meta": playlist_meta,
    }


def get_playable_deck_cards(
    cards: list[dict],
    mode: str,
    only_with_mnemonic: bool = False,
) -> tuple[list[dict], int]:
    """선택 덱 전체 듣기 대상 카드 목록과 암기 비법 저장 문항 수를 반환."""
    playable: list[dict] = []
    mnemonic_saved_count = 0
    for card in cards:
        saved_m = get_saved_study_aid(card, "mnemonic")
        has_m = bool(saved_m and build_mnemonic_tts_text(saved_m))
        if has_m:
            mnemonic_saved_count += 1
        if mode in (PLAYLIST_MODE_MNEMONIC_ONLY, PLAYLIST_MODE_ANSWER_MNEMONIC) and only_with_mnemonic:
            if has_m:
                playable.append(card)
        elif mode == PLAYLIST_MODE_ANSWER_ONLY:
            if clean_text_for_tts(card.get("answer", "")) or clean_text_for_tts(card.get("question", "")):
                playable.append(card)
        elif mode == PLAYLIST_MODE_MNEMONIC_ONLY:
            # 비법 미저장 문항도 큐에 포함해 안전하게 안내 후 다음 문항으로 스킵 (체크박스 켜면 저장 문항만)
            playable.append(card)
        else:
            if clean_text_for_tts(card.get("question", "")) or clean_text_for_tts(card.get("answer", "")):
                playable.append(card)
    return playable, mnemonic_saved_count


def build_deck_playlist_ids(
    filtered_cards: list[dict],
    playable_cards: list[dict],
    current_card_id: int | None,
) -> list[int]:
    """현재 화면에 열려 있는 문제(current_card_id)를 시작점으로 해당 덱의 재생 큐를 생성."""
    playable_ids = [c["id"] for c in playable_cards]
    if not playable_ids or current_card_id is None:
        return playable_ids

    if current_card_id in playable_ids:
        start_idx = playable_ids.index(current_card_id)
        return playable_ids[start_idx:] + playable_ids[:start_idx]

    # 현재 문제가 필터(예: 비법 저장 문항만 듣기)에 제외된 경우, 현재 문제 직후의 재생 가능 문항부터 시작
    filtered_ids = [c["id"] for c in filtered_cards]
    if current_card_id in filtered_ids:
        cur_pos = filtered_ids.index(current_card_id)
        playable_set = set(playable_ids)
        rotated = filtered_ids[cur_pos:] + filtered_ids[:cur_pos]
        return [cid for cid in rotated if cid in playable_set]

    return playable_ids


TTS_SENTENCE_PAUSE_MS = 300
TTS_SECTION_PAUSE_MS = 700
TTS_DECK_CARD_PAUSE_MS = 1600
TTS_DEFAULT_RATE = 1.0

TTS_ALPHABET_KO: dict[str, str] = {
    "A": "에이",
    "B": "비",
    "C": "씨",
    "D": "디",
    "E": "이",
    "F": "에프",
    "G": "지",
    "H": "에이치",
    "I": "아이",
    "J": "제이",
    "K": "케이",
    "L": "엘",
    "M": "엠",
    "N": "엔",
    "O": "오",
    "P": "피",
    "Q": "큐",
    "R": "알",
    "S": "에스",
    "T": "티",
    "U": "유",
    "V": "브이",
    "W": "더블유",
    "X": "엑스",
    "Y": "와이",
    "Z": "제트",
}


def spell_acronym_ko(token: str) -> str:
    """영문 약어를 공백으로 분리된 알파벳 한국어 발음으로 변환."""
    return " ".join(TTS_ALPHABET_KO[ch] for ch in token.upper() if ch in TTS_ALPHABET_KO)


# 명시적 화공안전·법령 영문 약어 알파벳 매핑 (기존 단어형 해즈업/로파/스텔/코샤를 알파벳 발음으로 덮어씀)
TTS_KNOWN_ACRONYMS: tuple[str, ...] = (
    "PSM", "HAZOP", "LOPA", "FTA", "ETA", "MSDS", "SDS",
    "KOSHA", "OSHA", "TLV", "TWA", "STEL", "IDLH",
    "LEL", "UEL", "LFL", "UFL", "BLEVE", "VCE", "PFD",
    "SIL", "MOC", "PSSR", "RAGAGEP", "PPE", "SCBA", "CPR", "AED", "OX",
)
TTS_ACRONYM_MAP: dict[str, str] = {
    acr: spell_acronym_ko(acr) for acr in TTS_KNOWN_ACRONYMS
}
TTS_KNOWN_ACRONYM_RE = re.compile(
    r"(?<![A-Za-z0-9_])("
    + "|".join(sorted(TTS_ACRONYM_MAP.keys(), key=len, reverse=True))
    + r")(?![A-Za-z0-9_])"
)
# 매핑 테이블에 없는 2~6자 대문자 영문 약어 폴백 (단어 경계 기준)
TTS_GENERIC_ACRONYM_RE = re.compile(r"(?<![A-Za-z0-9_])([A-Z]{2,6})(?![A-Za-z0-9_])")

# 화학식·단위 보호 규칙 (약어 알파벳 변환 및 슬래시·괄호 제거보다 먼저 보호)
TTS_PROTECTED_CHEMICALS: tuple[str, ...] = (
    "HCHO", "HCN", "KOH", "COS", "CO", "NO", "HF", "HI",
)
TTS_PROTECTED_PATTERNS: tuple[re.Pattern, ...] = (
    # 숫자가 포함된 화학식 (예: CO2, H2SO4, H2S, NH3, CH4, Ca(OH)2, O2, N2, Cl2, H₂SO₄ 등)
    re.compile(
        r"(?<![A-Za-z0-9_])"
        r"(?=[A-Za-z0-9()₀-₉]*[A-Z])"
        r"(?=[A-Za-z0-9()₀-₉]*[0-9₀-₉])"
        r"(?:[A-Z][a-z]?[0-9₀-₉]*|\((?:[A-Z][a-z]?[0-9₀-₉]*)+\)[0-9₀-₉]*)+"
        r"(?![A-Za-z0-9_])"
    ),
    # 숫자 없는 대문자 전용 화학식 (예: CO, NO, HF, HCN, KOH, HCHO, COS)
    re.compile(
        r"(?<![A-Za-z0-9_])(?:" + "|".join(TTS_PROTECTED_CHEMICALS) + r")(?![A-Za-z0-9_])"
    ),
    # 복합 단위 (예: m/s, km/h, kg/cm2, kgf/cm2, kg/m3, g/mol, kJ/mol, L/min, m3/h 등)
    re.compile(
        r"(?<![A-Za-z_])"
        r"(?:m|cm|mm|km|kg|kgf|g|mg|ug|μg|µg|L|mL|m3|m³|cm3|cm³|kJ|J|kcal|cal|W|kW|MW|N|mol|Nm3|Nm³)"
        r"\s*/\s*"
        r"(?:s|sec|min|h|hr|day|m|m2|m²|m3|m³|cm2|cm²|cm3|cm³|mm2|mm²|L|kg|g|mol)"
        r"(?![A-Za-z0-9_])"
    ),
    # 숫자 뒤에 붙는 대문자 전력 단위 (예: 10 MW, 5 GW)
    re.compile(r"(?<=\d)\s*(?:MW|GW)(?![A-Za-z0-9_])"),
)

# 단위·기호 우선 한국어 발음 치환 (약어 변환 전 처리)
TTS_TERM_REPLACEMENTS: list[tuple[str, str]] = [
    (r"(?<![A-Za-z])O\s*/\s*X(?![A-Za-z])", " 오 엑스 "),
    (r"(?<![A-Za-z])vs\.?(?![A-Za-z])", " 대 "),
    (r"mg\s*/\s*m(?:3|³)", " 세제곱미터당 미리그램 "),
    (r"㎎\s*/\s*㎥", " 세제곱미터당 미리그램 "),
    (r"(?:°\s*C|℃)", " 도씨 "),
    (r"(?:°\s*F|℉)", " 화씨 "),
    (r"(?<![A-Za-z])ppm(?![A-Za-z])", " 피피엠 "),
    (r"(?<![A-Za-z])ppb(?![A-Za-z])", " 피피비 "),
]

# '설정' 계열 어절 발음 보정 ('공정', '안전정검', '정량', '정상' 등 무관한 단어 제외)
TTS_SEOLJEONG_RE = re.compile(r"(?<![가-힣])설정")


def _clean_tts_preserve_breaks(text: str) -> str:
    """화면 원본은 건드리지 않고 TTS 발음 전용으로 HTML·기호·화공안전 약어·발음을 정제(줄바꿈 유지)."""
    if not text:
        return ""
    cleaned = str(text)
    # 1) HTML 줄바꿈·블록 태그를 줄바꿈으로 변환 후 모든 HTML 태그 제거
    cleaned = re.sub(r"<br\s*/?>", "\n", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"</?(div|p|li|ul|ol|tr|td|th|h[1-6])\b[^>]*>", "\n", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"<[^>]+>", "", cleaned)
    cleaned = html.unescape(cleaned).replace("\xa0", " ")

    # 2) 마크다운 링크 [텍스트](URL) -> 텍스트, 수평선(---, ***) 제거
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
    cleaned = re.sub(r"(?m)^\s*[-*_]{3,}\s*$", "", cleaned)

    # 3) 숫자 범위 물결표(~, ～) 및 화살표(→, ->) 자연어 치환
    cleaned = re.sub(
        r"(\d+(?:\.\d+)?\s*(?:%|°\s*C|℃)?)\s*[~～]\s*(\d+(?:\.\d+)?)",
        r"\1 내지 \2",
        cleaned,
    )
    cleaned = re.sub(r"(?:→|⇒|->)", " 에서 ", cleaned)

    # 4) 단위 및 특수 기호 우선 발음 치환 (O/X, vs, mg/m3, °C, ℃, ppm, ppb 등)
    for pattern, repl in TTS_TERM_REPLACEMENTS:
        cleaned = re.sub(pattern, repl, cleaned, flags=re.IGNORECASE)

    # 5) 화학식·단위 보호 (CO2, H2SO4, Ca(OH)2, CO, NO, m/s 등 오변환 및 슬래시·괄호 분리 방지)
    protected_tokens: list[str] = []

    def _protect_match(match: re.Match) -> str:
        token = match.group(0)
        idx = len(protected_tokens)
        protected_tokens.append(token)
        return f"\x00p{idx}\x00"

    for prot_re in TTS_PROTECTED_PATTERNS:
        cleaned = prot_re.sub(_protect_match, cleaned)

    # 6) 대문자 영문 약어 알파벳 발음 치환 (명시적 테이블 우선 -> 미등록 2~6자 대문자 폴백)
    cleaned = TTS_KNOWN_ACRONYM_RE.sub(
        lambda m: f" {TTS_ACRONYM_MAP[m.group(1)]} ",
        cleaned,
    )
    cleaned = TTS_GENERIC_ACRONYM_RE.sub(
        lambda m: f" {spell_acronym_ko(m.group(1))} ",
        cleaned,
    )

    # 7) 초성 힌트 자음 연타(예: ㅇㅊ·ㄴㅊ, ㄱㅈㅅ)를 자연스러운 안내어로 정리
    cleaned = re.sub(
        r"(?<![가-힣])[ㄱ-ㅎ](?:[\s·•,./-]*[ㄱ-ㅎ])+(?![가-힣])",
        " 초성 힌트 ",
        cleaned,
    )
    cleaned = re.sub(r"초성\s*힌트(?:\s*[,·]?\s*초성\s*힌트)+", "초성 힌트", cleaned)
    cleaned = re.sub(r"초성\s*[:：]?\s*초성\s*힌트", "초성 힌트", cleaned)

    # 8) 원문자·이모지·중첩 괄호·슬래시 자연스럽게 풀기 및 마크다운/장식 기호 제거
    for c_idx, circled in enumerate("①②③④⑤⑥⑦⑧⑨⑩", start=1):
        cleaned = cleaned.replace(circled, f" {c_idx}. ")
    cleaned = re.sub(r"[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]", " ", cleaned)
    cleaned = re.sub(r"\(\s*\)", " ", cleaned)
    for _ in range(3):
        next_cleaned = re.sub(r"\(([^()]*)\)", r", \1, ", cleaned)
        if next_cleaned == cleaned:
            break
        cleaned = next_cleaned
    cleaned = cleaned.replace("(", " ").replace(")", " ")
    cleaned = re.sub(r"\s*/\s*", ", ", cleaned)
    cleaned = re.sub(r"[#*_~～`>|•·▪▫▶▷◆◇■□○●◎△▲▽▼★☆※☞←↑↓⇔\[\]{}]", " ", cleaned)
    cleaned = re.sub(r"[—–-]+", " ", cleaned)

    # 9) 보호해 둔 화학식·단위 원형 복원
    if protected_tokens:
        cleaned = re.sub(
            r"\x00p(\d+)\x00",
            lambda m: protected_tokens[int(m.group(1))],
            cleaned,
        )

    # 10) '설정' 계열 어절 된발음 보정 ('설정', '설정값', '설정법', '초기 설정', '환경 설정' 등)
    cleaned = TTS_SEOLJEONG_RE.sub("설쩡", cleaned)

    # 11) 줄 단위로 공백·중복 쉼표·중복 초성 안내 정리 (줄바꿈과 세미콜론·문장부호는 분할용으로 보존)
    normalized_lines = []
    for line in cleaned.splitlines():
        line = re.sub(r"[ \t]+", " ", line).strip()
        line = re.sub(r"\s+,", ",", line)
        line = re.sub(r"\s+([.!?;])", r"\1", line)
        line = re.sub(r",\s*,+", ", ", line)
        line = re.sub(r"초성\s*힌트(?:\s*[,·]?\s*초성\s*힌트)+", "초성 힌트", line)
        line = re.sub(r"^[,.\s]+", "", line)
        line = re.sub(r",\s*([.!?;])", r"\1", line)
        line = line.rstrip(",").strip()
        if line:
            normalized_lines.append(line)
    return "\n".join(normalized_lines)


def clean_text_for_tts(text: str) -> str:
    """정제된 단일 문자열 반환(존재 여부 확인 및 요약용)."""
    lines = [ln for ln in _clean_tts_preserve_breaks(text).splitlines() if ln]
    joined = ". ".join(lines)
    joined = re.sub(r"([.!?])\s*\.", r"\1", joined)
    return re.sub(r"\s+", " ", joined).strip()


def _split_long_tts_clause(text: str, max_len: int) -> list[str]:
    """쉼표가 없는 긴 문장도 공백/길이 기준으로 max_len 이내 짧은 청크로 분할."""
    text = text.strip(" ,")
    if not text:
        return []
    if len(text) <= max_len:
        return [text]
    words = text.split()
    out: list[str] = []
    buf = ""
    for w in words:
        if len(w) > max_len:
            if buf:
                out.append(buf)
                buf = ""
            for i in range(0, len(w), max_len):
                piece = w[i : i + max_len].strip()
                if piece:
                    out.append(piece)
        elif buf and len(buf) + 1 + len(w) > max_len:
            out.append(buf)
            buf = w
        else:
            buf = f"{buf} {w}" if buf else w
    if buf:
        out.append(buf)
    return out


def split_tts_sentences(text: str, max_len: int = 120) -> list[str]:
    """TTS 정제 후 마침표·느낌표·물음표·줄바꿈·세미콜론·쉼표 기준으로 짧은 문장 청크 분할."""
    prepared = _clean_tts_preserve_breaks(text)
    if not prepared:
        return []

    sentences: list[str] = []
    for raw_line in prepared.splitlines():
        # 세미콜론(;) 및 문장 종결 부호(. ! ?) 뒤 공백 기준으로 분리 (소수점 0.3 등은 유지)
        for semi_part in re.split(r"\s*;\s*", raw_line):
            semi_part = semi_part.strip()
            if not semi_part:
                continue
            for sent in re.split(r"(?<=[.!?])\s+", semi_part):
                sent = re.sub(r"\s+", " ", sent).strip(" ,")
                if not sent:
                    continue
                if len(sent) <= max_len:
                    sentences.append(sent)
                else:
                    # 지나치게 긴 절은 쉼표 기준으로 호흡 분할 후, 여전히 길면 공백 기준 추가 분할
                    buf = ""
                    for clause in re.split(r",\s+", sent):
                        clause = clause.strip()
                        if not clause:
                            continue
                        if len(clause) > max_len:
                            if buf:
                                sentences.append(buf)
                                buf = ""
                            sentences.extend(_split_long_tts_clause(clause, max_len))
                        elif buf and len(buf) + 2 + len(clause) > max_len:
                            sentences.append(buf)
                            buf = clause
                        else:
                            buf = f"{buf}, {clause}" if buf else clause
                    if buf:
                        sentences.append(buf)
    return sentences


def build_section_tts_segments(
    raw_text: str,
    prefix_label: str = "",
    status: str = "",
    segment: str = "",
    end_pause_ms: int = 0,
    sentence_pause_ms: int = TTS_SENTENCE_PAUSE_MS,
) -> list[dict]:
    """단일 섹션 텍스트를 문장 단위 TTS 세그먼트 리스트로 변환."""
    sentences = split_tts_sentences(raw_text)
    if not sentences:
        return []

    segments: list[dict] = []
    if prefix_label:
        segments.append(
            {
                "text": prefix_label,
                "pause_after_ms": sentence_pause_ms,
                "status": status,
                "segment": segment,
            }
        )

    for idx, sent in enumerate(sentences):
        is_last = idx == len(sentences) - 1
        segments.append(
            {
                "text": sent,
                "pause_after_ms": end_pause_ms if is_last else sentence_pause_ms,
                "status": status,
                "segment": segment,
            }
        )
    return segments


def build_hints_tts_text(hints_data: dict | None, max_level: int | None = None) -> str:
    if not hints_data or "error" in hints_data:
        return ""
    limit = 3 if max_level is None else min(3, max(0, int(max_level)))
    parts = []
    for lvl in range(1, limit + 1):
        val = clean_text_for_tts(hints_data.get(f"hint{lvl}", ""))
        if val:
            parts.append(f"힌트 {lvl}단계. {val}")
    return ". ".join(parts)


def build_mnemonic_tts_segments(
    mnemonic_data: dict | None,
    status: str = "",
    segment: str = "암기비법 읽는 중",
    end_pause_ms: int = 0,
) -> list[dict]:
    """암기 비법을 '암기 비법.' -> 본문 -> '핵심 포인트.' -> 항목들 -> '스스로 점검.' -> 질문 순으로 구성."""
    if not mnemonic_data or "error" in mnemonic_data:
        return []

    sections: list[tuple[str, list[str]]] = []

    mnemonic_sents = split_tts_sentences(mnemonic_data.get("mnemonic", ""))
    if mnemonic_sents:
        sections.append(("암기 비법.", mnemonic_sents))

    points = mnemonic_data.get("key_points", [])
    point_sents: list[str] = []
    if isinstance(points, list):
        for p in points:
            point_sents.extend(split_tts_sentences(str(p)))
    elif isinstance(points, str):
        point_sents.extend(split_tts_sentences(points))
    if point_sents:
        sections.append(("핵심 포인트.", point_sents))

    recall_sents = split_tts_sentences(mnemonic_data.get("recall_check", ""))
    if recall_sents:
        sections.append(("스스로 점검.", recall_sents))

    segments: list[dict] = []
    for sec_idx, (label, sents) in enumerate(sections):
        is_last_sec = sec_idx == len(sections) - 1
        segments.append(
            {
                "text": label,
                "pause_after_ms": TTS_SENTENCE_PAUSE_MS,
                "status": status,
                "segment": segment,
            }
        )
        for s_idx, sent in enumerate(sents):
            is_last_sent = s_idx == len(sents) - 1
            if is_last_sent:
                pause_ms = end_pause_ms if is_last_sec else TTS_SECTION_PAUSE_MS
            else:
                pause_ms = TTS_SENTENCE_PAUSE_MS
            segments.append(
                {
                    "text": sent,
                    "pause_after_ms": pause_ms,
                    "status": status,
                    "segment": segment,
                }
            )
    return segments


def build_mnemonic_tts_text(mnemonic_data: dict | None) -> str:
    segs = build_mnemonic_tts_segments(mnemonic_data)
    return " ".join(s["text"] for s in segs).strip()


def build_hints_tts_segments(
    hints_data: dict | None,
    status: str = "",
    segment: str = "힌트 읽는 중",
    end_pause_ms: int = 0,
) -> list[dict]:
    """저장된 3단계 힌트(hints_json)를 문장 단위 TTS 세그먼트로 변환(API 미호출)."""
    if not hints_data or "error" in hints_data:
        return []

    hint_steps: list[tuple[int, list[str]]] = []
    for lvl in (1, 2, 3):
        sents = split_tts_sentences(str(hints_data.get(f"hint{lvl}", "")))
        if sents:
            hint_steps.append((lvl, sents))
    if not hint_steps:
        return []

    segments: list[dict] = []
    for step_idx, (lvl, sents) in enumerate(hint_steps):
        is_last_step = step_idx == len(hint_steps) - 1
        segments.append(
            {
                "text": f"힌트 {lvl}단계.",
                "pause_after_ms": TTS_SENTENCE_PAUSE_MS,
                "status": status,
                "segment": segment,
            }
        )
        for s_idx, sent in enumerate(sents):
            is_last_sent = s_idx == len(sents) - 1
            if is_last_sent:
                pause_ms = end_pause_ms if is_last_step else TTS_SECTION_PAUSE_MS
            else:
                pause_ms = TTS_SENTENCE_PAUSE_MS
            segments.append(
                {
                    "text": sent,
                    "pause_after_ms": pause_ms,
                    "status": status,
                    "segment": segment,
                }
            )
    return segments


def build_combo_tts_segments(
    card: dict,
    mode: str,
    mnemonic_data: dict | None = None,
    hints_data: dict | None = None,
    include_question: bool = True,
    question_prefix: str = "문제.",
    status_prefix: str = "▶ 재생 중",
    final_pause_ms: int = 0,
) -> list[dict]:
    """선택한 듣기 모드(정답+힌트 / 정답만 / 암기비법만 / 정답+암기비법)별 통합 TTS 세그먼트 생성(항상 문제 먼저)."""
    mode = normalize_playlist_mode(mode)
    segments: list[dict] = []

    if mode == PLAYLIST_MODE_ANSWER_ONLY:
        ans_segs = build_section_tts_segments(
            card.get("answer", ""),
            prefix_label="정답.",
            status=f"{status_prefix} · 정답 읽는 중",
            segment="정답 읽는 중",
            end_pause_ms=final_pause_ms,
        )
        if include_question:
            q_end_pause = TTS_SECTION_PAUSE_MS if ans_segs else final_pause_ms
            segments.extend(
                build_section_tts_segments(
                    card.get("question", ""),
                    prefix_label=question_prefix,
                    status=f"{status_prefix} · 문제 읽는 중",
                    segment="문제 읽는 중",
                    end_pause_ms=q_end_pause,
                )
            )
        segments.extend(ans_segs)
        return segments

    if mode == PLAYLIST_MODE_MNEMONIC_ONLY:
        m_segs = (
            build_mnemonic_tts_segments(
                mnemonic_data,
                status=f"{status_prefix} · 암기비법 읽는 중",
                segment="암기비법 읽는 중",
                end_pause_ms=final_pause_ms,
            )
            if (mnemonic_data and "error" not in mnemonic_data)
            else []
        )
        if include_question:
            q_end_pause = TTS_SECTION_PAUSE_MS if m_segs else final_pause_ms
            q_status = (
                f"{status_prefix} · 문제 읽는 중"
                if m_segs
                else f"{status_prefix} · 문제 읽는 중 (저장된 암기비법 없음)"
            )
            q_segment = "문제 읽는 중" if m_segs else "문제 읽는 중 (저장된 암기비법 없음)"
            segments.extend(
                build_section_tts_segments(
                    card.get("question", ""),
                    prefix_label=question_prefix,
                    status=q_status,
                    segment=q_segment,
                    end_pause_ms=q_end_pause,
                )
            )
        segments.extend(m_segs)
        return segments

    if mode == PLAYLIST_MODE_ANSWER_MNEMONIC:
        m_segs = (
            build_mnemonic_tts_segments(
                mnemonic_data,
                status=f"{status_prefix} · 암기비법 읽는 중",
                segment="암기비법 읽는 중",
                end_pause_ms=final_pause_ms,
            )
            if (mnemonic_data and "error" not in mnemonic_data)
            else []
        )
        ans_end_pause = TTS_SECTION_PAUSE_MS if m_segs else final_pause_ms
        ans_status = (
            f"{status_prefix} · 정답 읽는 중"
            if m_segs
            else f"{status_prefix} · 정답 읽는 중 (저장된 암기비법 없음)"
        )
        ans_segment = "정답 읽는 중" if m_segs else "정답 읽는 중 (저장된 암기비법 없음)"
        ans_segs = build_section_tts_segments(
            card.get("answer", ""),
            prefix_label="정답.",
            status=ans_status,
            segment=ans_segment,
            end_pause_ms=ans_end_pause,
        )
        if include_question:
            q_end_pause = TTS_SECTION_PAUSE_MS if (ans_segs or m_segs) else final_pause_ms
            segments.extend(
                build_section_tts_segments(
                    card.get("question", ""),
                    prefix_label=question_prefix,
                    status=f"{status_prefix} · 문제 읽는 중",
                    segment="문제 읽는 중",
                    end_pause_ms=q_end_pause,
                )
            )
        segments.extend(ans_segs)
        segments.extend(m_segs)
        return segments

    # PLAYLIST_MODE_ANSWER_HINTS: 문제 -> 정답 -> 저장된 3단계 힌트(hints_json) 순차 재생
    hint_segs = build_hints_tts_segments(
        hints_data,
        status=f"{status_prefix} · 힌트 읽는 중",
        segment="힌트 읽는 중",
        end_pause_ms=final_pause_ms,
    )
    ans_end_pause = TTS_SECTION_PAUSE_MS if hint_segs else final_pause_ms
    if hint_segs:
        ans_status = f"{status_prefix} · 정답 읽는 중"
        ans_segment = "정답 읽는 중"
    else:
        ans_status = f"{status_prefix} · 정답 읽는 중 (저장된 힌트 없음)"
        ans_segment = "정답 읽는 중 (저장된 힌트 없음)"
    ans_segs = build_section_tts_segments(
        card.get("answer", ""),
        prefix_label="정답.",
        status=ans_status,
        segment=ans_segment,
        end_pause_ms=ans_end_pause,
    )
    if include_question:
        q_end_pause = TTS_SECTION_PAUSE_MS if (ans_segs or hint_segs) else final_pause_ms
        segments.extend(
            build_section_tts_segments(
                card.get("question", ""),
                prefix_label=question_prefix,
                status=f"{status_prefix} · 문제 읽는 중",
                segment="문제 읽는 중",
                end_pause_ms=q_end_pause,
            )
        )
    segments.extend(ans_segs)
    segments.extend(hint_segs)
    return segments


def render_playlist_status_banner(
    mode: str,
    status_kind: str,
    segment_text: str,
    pos: int,
    total: int,
    card: dict | None = None,
) -> None:
    """덱 전체 듣기 실시간 진행 상태 배너(2줄 이내 · 모바일 최적화)."""
    kind_class = {
        "playing": "is-playing",
        "waiting": "is-waiting",
        "done": "is-done",
        "stopped": "is-stopped",
        "idle": "is-idle",
    }.get(status_kind, "is-idle")

    compact_mode = mode.replace(" + ", "+")
    if status_kind == "playing":
        state_label = f"재생 중 · {compact_mode}"
    elif status_kind == "waiting":
        state_label = f"준비·대기 · {compact_mode}"
    elif status_kind == "done":
        state_label = f"재생 완료 · {compact_mode}"
    elif status_kind == "stopped":
        state_label = "정지됨"
    else:
        state_label = "대기 중"

    counter_label = f"{pos} / {total}문항" if total > 0 and pos > 0 else f"총 {total}문항"
    meta_label = ""
    if card:
        cid = card.get("id", "")
        deck = str(card.get("deck_name", "")).strip()
        meta_label = f"#{cid} · {deck}" if deck else f"#{cid}"

    st.markdown(
        f"""
        <div class="playlist-status-banner {kind_class}" data-playlist-banner="true" data-pl-mode="{html.escape(compact_mode)}">
            <div class="pl-row-top">
                <span class="pl-state-wrap">
                    <span class="pl-dot"></span>
                    <span class="pl-state-text" data-pl-state>{html.escape(state_label)}</span>
                </span>
                <span class="pl-counter" data-pl-counter>{html.escape(counter_label)}</span>
            </div>
            <div class="pl-row-bottom">
                <span class="pl-segment" data-pl-segment>{html.escape(segment_text)}</span>
                <span class="pl-meta">{html.escape(meta_label)}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def sync_card_for_playlist(
    card: dict,
    mode: str,
    pos: int,
    total: int,
    supabase: Client | None = None,
    reset_history: bool = False,
) -> None:
    """선택 덱 전체 듣기 중 현재 재생 문항에 맞춰 화면 상태·히스토리·DB 세션·문장 단위 TTS를 동기화."""
    if reset_history or not st.session_state.get("card_history"):
        st.session_state["card_history"] = [card["id"]]
        st.session_state["history_index"] = 0
    else:
        history = st.session_state["card_history"]
        idx = st.session_state["history_index"]
        if not (0 <= idx < len(history) and history[idx] == card["id"]):
            history.append(card["id"])
            st.session_state["history_index"] = len(history) - 1

    st.session_state["current_card_id"] = card["id"]
    st.session_state.setdefault("all_seen_card_ids", set()).add(card["id"])
    if isinstance(st.session_state.get("random_queue"), list):
        st.session_state["random_queue"] = [
            cid for cid in st.session_state["random_queue"] if cid != card["id"]
        ]
    st.session_state["playlist_status"] = "waiting"
    st.session_state["playlist_segment"] = "음성 준비 중"
    reset_card_view_state()

    mode = normalize_playlist_mode(mode)
    saved_m = get_saved_study_aid(card, "mnemonic")
    saved_h = get_saved_study_aid(card, "hints")
    has_saved_mnemonic = bool(saved_m and build_mnemonic_tts_text(saved_m))

    # 선택한 듣기 모드에 맞게 화면 카드 동기화 (정답+힌트 / 정답만 / 암기비법만 / 정답+암기비법)
    if mode == PLAYLIST_MODE_ANSWER_ONLY:
        st.session_state["show_answer"] = True
        st.session_state["show_mnemonic"] = False
    elif mode == PLAYLIST_MODE_MNEMONIC_ONLY:
        st.session_state["show_answer"] = False
        if has_saved_mnemonic:
            st.session_state["mnemonic_data"] = saved_m
            st.session_state["mnemonic_source"] = "saved"
            st.session_state["show_mnemonic"] = True
    elif mode == PLAYLIST_MODE_ANSWER_MNEMONIC:
        st.session_state["show_answer"] = True
        if has_saved_mnemonic:
            st.session_state["mnemonic_data"] = saved_m
            st.session_state["mnemonic_source"] = "saved"
            st.session_state["show_mnemonic"] = True
    else:
        st.session_state["show_answer"] = True
        if saved_h:
            max_filled = max(
                (lvl for lvl in (1, 2, 3) if str(saved_h.get(f"hint{lvl}", "")).strip()),
                default=0,
            )
            if max_filled > 0:
                st.session_state["hints_data"] = saved_h
                st.session_state["hints_source"] = "saved"
                st.session_state["hint_level"] = max_filled

    advance_sec = get_advance_after_sec()
    final_pause = (advance_sec * 1000) if pos < total else 0
    segments = build_combo_tts_segments(
        card=card,
        mode=mode,
        mnemonic_data=saved_m if mode in (PLAYLIST_MODE_MNEMONIC_ONLY, PLAYLIST_MODE_ANSWER_MNEMONIC) else None,
        hints_data=saved_h if mode == PLAYLIST_MODE_ANSWER_HINTS else None,
        include_question=True,
        question_prefix=f"{pos}번 문제.",
        status_prefix=f"⟳ {pos}/{total}문항",
        final_pause_ms=final_pause,
    )

    empty_reason = ""
    if not segments:
        if mode == PLAYLIST_MODE_MNEMONIC_ONLY:
            empty_reason = f"다음 문제 스킵: 저장된 암기비법 없음 (ID: {card['id']})"
        elif mode == PLAYLIST_MODE_ANSWER_ONLY:
            empty_reason = f"다음 문제 스킵: 정답 내용 없음 (ID: {card['id']})"
        else:
            empty_reason = f"다음 문제 스킵: 문제/정답 내용 없음 (ID: {card['id']})"

    on_complete_btn = "⏭ 다음 문항" if pos < total else None
    on_complete_key = "btn_playlist_next" if pos < total else None
    queue_auto_speak(
        segments,
        on_complete_button=on_complete_btn,
        on_complete_button_key=on_complete_key,
        playlist_meta={
            "is_playlist": True,
            "mode": mode.replace(" + ", "+"),
            "pos": pos,
            "total": total,
            "card_id": card["id"],
            "deck_name": str(card.get("deck_name", "")),
            "advance_after_sec": advance_sec,
            "empty_reason": empty_reason,
        },
    )

    if supabase is not None:
        save_study_session_to_db(supabase)


def advance_to_next_card(
    filtered_cards: list[dict],
    pick_mode: str,
    current_card_id: int | None,
    supabase: Client | None = None,
) -> None:
    stop_playlist_autoplay()
    history = st.session_state["card_history"]
    idx = st.session_state["history_index"]

    if idx < len(history) - 1:
        st.session_state["history_index"] = idx + 1
    else:
        next_card = pick_next_card(filtered_cards, pick_mode, current_card_id)
        if next_card is not None:
            history.append(next_card["id"])
            st.session_state["history_index"] = len(history) - 1

    if history and 0 <= st.session_state["history_index"] < len(history):
        cur_id = history[st.session_state["history_index"]]
        st.session_state["current_card_id"] = cur_id
        st.session_state.setdefault("all_seen_card_ids", set()).add(cur_id)

    reset_card_view_state()
    if supabase is not None:
        save_study_session_to_db(supabase)


def get_tts_rate() -> float:
    try:
        val = float(st.session_state.get("tts_rate", TTS_DEFAULT_RATE))
    except (TypeError, ValueError):
        val = TTS_DEFAULT_RATE
    return max(0.85, min(1.35, val))


def build_deck_playlist(
    cards: list[dict],
    mode: str,
    only_with_mnemonic: bool = False,
) -> tuple[list[dict], int, int]:
    """선택된 덱의 문항들을 문장 단위 순차 TTS 재생 세그먼트 리스트로 구성."""
    mode = normalize_playlist_mode(mode)
    playable_cards, mnemonic_saved_count = get_playable_deck_cards(
        cards, mode, only_with_mnemonic=only_with_mnemonic
    )
    segments: list[dict] = []
    total = len(playable_cards)
    for idx, card in enumerate(playable_cards, start=1):
        saved_m = get_saved_study_aid(card, "mnemonic")
        saved_h = get_saved_study_aid(card, "hints")
        card_segs = build_combo_tts_segments(
            card=card,
            mode=mode,
            mnemonic_data=saved_m if mode in (PLAYLIST_MODE_MNEMONIC_ONLY, PLAYLIST_MODE_ANSWER_MNEMONIC) else None,
            hints_data=saved_h if mode == PLAYLIST_MODE_ANSWER_HINTS else None,
            include_question=True,
            question_prefix=f"{idx}번 문제.",
            status_prefix=f"⟳ 재생 중 ({idx}/{total})",
            final_pause_ms=TTS_DECK_CARD_PAUSE_MS if idx < total else 0,
        )
        segments.extend(card_segs)

    return segments, total, mnemonic_saved_count


def render_tts_bar(
    buttons: list[dict],
    control_id: str,
    layout: str = "play_stop",
    status_idle: str = "",
    auto_play_segments: list[dict] | None = None,
    rate: float | None = None,
) -> None:
    if not buttons:
        return

    tts_rate = get_tts_rate() if rate is None else max(0.85, min(1.35, float(rate)))
    safe_id = html.escape(control_id)
    btn_html_parts = []
    for idx, btn in enumerate(buttons):
        variant = btn.get("variant", "play")
        label = html.escape(btn.get("label", "🔊 듣기"))
        disabled_attr = " disabled" if btn.get("disabled") else ""
        btn_html_parts.append(
            f'<button type="button" class="tts-btn tts-btn-{variant}" data-idx="{idx}"{disabled_attr}>{label}</button>'
        )

    buttons_json = json.dumps(buttons, ensure_ascii=False).replace("</", "<\\/")
    auto_json = json.dumps(auto_play_segments or [], ensure_ascii=False).replace("</", "<\\/")
    status_idle_safe = html.escape(status_idle)
    has_status = bool(status_idle)

    if layout == "equal_2":
        grid_cols = "repeat(2, minmax(0, 1fr))"
    elif layout == "single":
        grid_cols = "minmax(0, 1fr)"
    else:
        grid_cols = "minmax(0, 1fr) 90px"

    height = 80 if has_status else 58
    status_html = f'<div class="tts-status" id="tts-status-{safe_id}">{status_idle_safe}</div>' if has_status else ""

    component_html = f"""
    <!DOCTYPE html>
    <html lang="ko">
    <head>
      <meta charset="utf-8" />
      <meta name="viewport" content="width=device-width, initial-scale=1.0" />
      <style>
        html, body {{
          margin: 0;
          padding: 0;
          background: transparent;
          font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans KR", sans-serif;
        }}
        .tts-wrap {{
          width: 100%;
          box-sizing: border-box;
          padding: 3px 0;
        }}
        .tts-grid {{
          display: grid;
          grid-template-columns: {grid_cols};
          gap: 10px;
          width: 100%;
          box-sizing: border-box;
        }}
        .tts-btn {{
          width: 100%;
          height: 46px;
          min-height: 46px;
          padding: 0 12px;
          font-size: 14px;
          font-weight: 600;
          letter-spacing: -0.01em;
          line-height: 1.2;
          border-radius: 12px;
          border: 1.5px solid #cbd5e1;
          background: #f8fafc;
          color: #1e293b;
          cursor: pointer;
          box-sizing: border-box;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 8px;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
          -webkit-tap-highlight-color: transparent;
          touch-action: manipulation;
          transition: all 0.16s cubic-bezier(0.2, 0.8, 0.2, 1);
        }}
        .tts-btn:hover:not(:disabled) {{
          transform: translateY(-1px);
          box-shadow: 0 4px 10px rgba(15, 23, 42, 0.1);
        }}
        .tts-btn:active:not(:disabled) {{
          transform: translateY(0);
          box-shadow: inset 0 2px 4px rgba(15, 23, 42, 0.14);
        }}
        .tts-btn:disabled {{
          opacity: 0.48;
          cursor: not-allowed;
        }}
        .tts-btn-play {{
          background: linear-gradient(180deg, #eef2ff 0%, #e0e7ff 100%);
          border-color: #818cf8;
          color: #3730a3;
          box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.8), 0 2px 8px rgba(79, 70, 229, 0.12);
        }}
        .tts-btn-accent {{
          background: linear-gradient(180deg, #f0fdfa 0%, #ccfbf1 100%);
          border-color: #2dd4bf;
          color: #0f766e;
          box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.8), 0 2px 8px rgba(13, 148, 136, 0.12);
        }}
        .tts-btn-stop {{
          background: linear-gradient(180deg, #fffbeb 0%, #fef3c7 100%);
          border-color: #f59e0b;
          color: #b45309;
          box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.75), 0 2px 6px rgba(245, 158, 11, 0.14);
        }}
        .tts-status {{
          margin-top: 5px;
          font-size: 12.5px;
          font-weight: 500;
          color: #475569;
          text-align: center;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }}
      </style>
    </head>
    <body>
      <div class="tts-wrap">
        <div class="tts-grid" id="tts-{safe_id}">
          {"".join(btn_html_parts)}
        </div>
        {status_html}
      </div>
      <script>
        (function() {{
          const BUTTONS = {buttons_json};
          const AUTO_SEGMENTS = {auto_json};
          const STATUS_EL = document.getElementById("tts-status-{safe_id}");

          function setStatus(msg) {{
            if (STATUS_EL) STATUS_EL.textContent = msg;
          }}

          function getHost() {{
            try {{
              void window.parent.__chemTtsState;
              return window.parent;
            }} catch (e) {{
              return window;
            }}
          }}

          function getSynth() {{
            const host = getHost();
            try {{
              if (host && host.speechSynthesis) return host.speechSynthesis;
            }} catch (e) {{}}
            return window.speechSynthesis || null;
          }}

          function getUtteranceCtor() {{
            const host = getHost();
            try {{
              if (host && host.SpeechSynthesisUtterance) return host.SpeechSynthesisUtterance;
            }} catch (e) {{}}
            return window.SpeechSynthesisUtterance;
          }}

          function getState() {{
            const host = getHost();
            if (!host.__chemTtsState) {{
              host.__chemTtsState = {{
                generation: 0,
                token: 0,
                timers: new (host.Set || Set)(),
                utterances: [],
                statusListeners: [],
                lastPayloadId: 0,
                lastStopSeq: 0,
                isPlaying: false,
                lastStatus: "",
                currentBannerKind: "idle",
                currentSegment: "대기 중",
              }};
            }}
            if (!host.__chemTtsState.timers || typeof host.__chemTtsState.timers.add !== "function") {{
              host.__chemTtsState.timers = new (host.Set || Set)();
            }}
            if (!Array.isArray(host.__chemTtsState.statusListeners)) {{
              host.__chemTtsState.statusListeners = [];
            }}
            return host.__chemTtsState;
          }}

          function clearAllTimers(state) {{
            const host = getHost();
            if (state && state.timers && typeof state.timers.forEach === "function") {{
              state.timers.forEach((tid) => {{
                try {{ (host.clearTimeout || clearTimeout)(tid); }} catch (e) {{}}
                try {{ clearTimeout(tid); }} catch (e) {{}}
              }});
              state.timers.clear();
            }}
          }}

          function stopSpeech(showStoppedLabel) {{
            const state = getState();
            state.generation = (state.generation || 0) + 1;
            state.token = state.generation;
            state.isPlaying = false;
            clearAllTimers(state);
            state.utterances = [];
            try {{
              const host = getHost();
              if (host && host.speechSynthesis) host.speechSynthesis.cancel();
            }} catch (e) {{}}
            try {{
              if (window.speechSynthesis) window.speechSynthesis.cancel();
            }} catch (e) {{}}
            if (showStoppedLabel) {{
              state.lastStatus = "■ 정지됨";
              state.currentBannerKind = "stopped";
              state.currentSegment = "정지됨";
              const alive = [];
              for (const fn of state.statusListeners) {{
                try {{ fn("■ 정지됨"); alive.push(fn); }} catch (e) {{}}
              }}
              state.statusListeners = alive;
            }}
            return state.generation;
          }}

          function splitIntoChunks(text, maxLen) {{
            const cleaned = (text || "").trim();
            if (!cleaned) return [];
            if (cleaned.length <= maxLen) return [cleaned];
            const sentences = cleaned.split(/(?<=[.!?])\\s+/);
            const chunks = [];
            let buf = "";
            for (const s of sentences) {{
              if (!s) continue;
              if (buf && (buf.length + 1 + s.length) > maxLen) {{
                chunks.push(buf);
                buf = s;
              }} else {{
                buf = buf ? (buf + " " + s) : s;
              }}
            }}
            if (buf) chunks.push(buf);
            return chunks;
          }}

          function pickKoreanVoice(synth) {{
            try {{
              const voices = synth.getVoices ? synth.getVoices() : [];
              const koKr = voices.filter(v => v.lang && v.lang.toLowerCase() === "ko-kr");
              const preferredNames = ["natural", "google", "samsung", "sunhi", "injoon", "yuna", "heami", "sora"];
              const best = koKr.find(v => {{
                const name = (v.name || "").toLowerCase();
                return preferredNames.some(k => name.includes(k));
              }});
              if (best) return best;
              if (koKr.length > 0) return koKr[0];
              return voices.find(v => v.lang && v.lang.toLowerCase().startsWith("ko")) || null;
            }} catch (e) {{
              return null;
            }}
          }}

          const TTS_RATE = {tts_rate:.2f};
          const IS_IPAD = (() => {{
            try {{
              const host = getHost();
              const nav = (host && host.navigator) || navigator;
              const ua = (nav && nav.userAgent) || "";
              const platform = (nav && nav.platform) || "";
              const maxTouch = Number((nav && nav.maxTouchPoints) || 0);
              const hasTouch =
                ("ontouchstart" in (host || window)) ||
                ("ontouchstart" in window) ||
                maxTouch > 1;
              return (
                /iPad/i.test(ua) ||
                ((/Macintosh/i.test(ua) || /MacIntel/i.test(platform)) && hasTouch && maxTouch > 1)
              );
            }} catch (e) {{
              return false;
            }}
          }})();
          const EFFECTIVE_RATE = IS_IPAD ? Math.max(0.95, Math.min(1.05, TTS_RATE)) : TTS_RATE;

          function speakSegments(segments) {{
            const synth = getSynth();
            const UtterCtor = getUtteranceCtor();
            if (!synth || !UtterCtor) {{
              alert("이 브라우저에서는 음성 읽기(TTS)를 지원하지 않습니다.");
              return;
            }}

            const myToken = stopSpeech(false);
            const state = getState();
            const host = getHost();
            const queue = [];
            const maxChunk = IS_IPAD ? 145 : 150;

            for (const seg of (segments || [])) {{
              const chunks = splitIntoChunks(seg.text || "", maxChunk);
              chunks.forEach((chunk, idx) => {{
                const isLastChunk = idx === chunks.length - 1;
                queue.push({{
                  text: chunk,
                  pauseAfter: isLastChunk ? (seg.pause_after_ms || 0) : 280,
                  status: seg.status || "",
                }});
              }});
            }}

            if (queue.length === 0) return;

            if (IS_IPAD) {{
              try {{
                const AudioCtx = (host && (host.AudioContext || host.webkitAudioContext)) || window.AudioContext || window.webkitAudioContext;
                if (AudioCtx) {{
                  const target = host || window;
                  if (!target.__chemIPadAudioCtx) target.__chemIPadAudioCtx = new AudioCtx();
                  if (target.__chemIPadAudioCtx.state === "suspended") target.__chemIPadAudioCtx.resume();
                }}
              }} catch (e) {{}}
            }}
            try {{ synth.cancel(); synth.resume(); }} catch (e) {{}}
            let voice = pickKoreanVoice(synth);

            function playIndex(idx) {{
              if (state.generation !== myToken) return;
              if (idx >= queue.length) {{
                setStatus("✓ 재생 완료");
                return;
              }}
              const item = queue[idx];
              if (item.status) setStatus(item.status);

              const utter = new UtterCtor(item.text);
              utter.lang = (voice && voice.lang) ? voice.lang : "ko-KR";
              utter.rate = EFFECTIVE_RATE;
              utter.pitch = 1.0;
              if (!voice) voice = pickKoreanVoice(synth);
              if (voice) utter.voice = voice;

              state.utterances.push(utter);
              if (IS_IPAD) {{
                try {{
                  if (!Array.isArray(window.__chemIPadUtterances)) window.__chemIPadUtterances = [];
                  window.__chemIPadUtterances.push(utter);
                  if (host) {{
                    if (!Array.isArray(host.__chemIPadUtterances)) host.__chemIPadUtterances = [];
                    host.__chemIPadUtterances.push(utter);
                  }}
                }} catch (e) {{}}
              }}

              const nextStep = () => {{
                if (state.generation !== myToken) return;
                if (idx + 1 >= queue.length) {{
                  setStatus("✓ 재생 완료");
                  return;
                }}
                if (item.pauseAfter > 0) {{
                  const tid = (host.setTimeout || setTimeout)(() => {{
                    state.timers.delete(tid);
                    if (state.generation !== myToken) return;
                    playIndex(idx + 1);
                  }}, item.pauseAfter);
                  state.timers.add(tid);
                }} else {{
                  playIndex(idx + 1);
                }}
              }};

              utter.onend = nextStep;
              utter.onerror = (ev) => {{
                if (ev && (ev.error === "canceled" || ev.error === "interrupted")) return;
                nextStep();
              }};

              try {{
                if (synth.paused) synth.resume();
                synth.speak(utter);
              }} catch (e) {{}}
            }}

            const bootTid = (host.setTimeout || setTimeout)(() => {{
              state.timers.delete(bootTid);
              if (state.generation !== myToken) return;
              playIndex(0);
            }}, 60);
            state.timers.add(bootTid);
          }}

          if (STATUS_EL) {{
            try {{
              const st = getState();
              st.statusListeners.push(setStatus);
            }} catch (e) {{}}
          }}

          try {{
            const s = getSynth();
            if (s && s.getVoices) {{
              s.getVoices();
              if ("onvoiceschanged" in s) {{
                s.onvoiceschanged = () => s.getVoices();
              }}
            }}
          }} catch (e) {{}}

          const root = document.getElementById("tts-{safe_id}");
          if (root) {{
            root.querySelectorAll("button[data-idx]").forEach((el) => {{
              el.addEventListener("click", () => {{
                const cfg = BUTTONS[Number(el.getAttribute("data-idx"))];
                if (!cfg || cfg.disabled) return;
                if (cfg.action === "stop") {{
                  stopSpeech(true);
                }} else {{
                  speakSegments(cfg.segments || []);
                }}
              }});
            }});
          }}

          if (AUTO_SEGMENTS && AUTO_SEGMENTS.length > 0) {{
            setTimeout(() => speakSegments(AUTO_SEGMENTS), 120);
          }}
        }})();
      </script>
    </body>
    </html>
    """
    components.html(component_html, height=height, scrolling=False)


def render_tts_button(
    label: str,
    text: str = "",
    control_id: str = "",
    prefix_label: str = "",
    segments: list[dict] | None = None,
) -> None:
    segs = (
        segments
        if segments is not None
        else build_section_tts_segments(text, prefix_label=prefix_label, end_pause_ms=0)
    )
    if not segs:
        return
    render_tts_bar(
        buttons=[
            {
                "label": label,
                "action": "speak",
                "variant": "play",
                "segments": segs,
            },
            {
                "label": "■ 정지",
                "action": "stop",
                "variant": "stop",
            },
        ],
        control_id=control_id,
        layout="play_stop",
    )


def render_tts_runner(payload: dict | None, stop_seq: int, rate: float | None = None) -> None:
    """화면 상태와 동기화된 TTS 상태 머신 실행기(무음 워치독·재시도·이중 자동 전환 가드·클릭 wake-up)."""
    tts_rate = get_tts_rate() if rate is None else max(0.85, min(1.35, float(rate)))
    payload_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    has_payload = payload is not None
    height = 48 if has_payload else 0

    body_html = (
        """
        <div class="runner-bar">
          <span class="runner-status" id="runner-status">▶ 음성 준비 중...</span>
          <div class="runner-actions">
            <button type="button" class="runner-retry" id="runner-retry" style="display:none;">▶ 다시 시도</button>
            <button type="button" class="runner-stop" id="runner-stop">■ 정지</button>
          </div>
        </div>
        """
        if has_payload
        else ""
    )

    component_html = f"""
    <!DOCTYPE html>
    <html lang="ko">
    <head>
      <meta charset="utf-8" />
      <meta name="viewport" content="width=device-width, initial-scale=1.0" />
      <style>
        html, body {{
          margin: 0;
          padding: 0;
          background: transparent;
          font-family: 'Pretendard', 'Noto Sans KR', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        }}
        .runner-bar {{
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 8px;
          min-height: 40px;
          padding: 4px 10px 4px 12px;
          border-radius: 12px;
          background: #EFF6FF;
          border: 1px solid #BFDBFE;
          box-sizing: border-box;
        }}
        .runner-status {{
          font-size: 13px;
          font-weight: 600;
          color: #1D4ED8;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
          flex: 1 1 auto;
        }}
        .runner-actions {{
          display: inline-flex;
          align-items: center;
          gap: 6px;
          flex: 0 0 auto;
        }}
        .runner-retry,
        .runner-stop {{
          height: 30px;
          padding: 0 10px;
          border-radius: 8px;
          font-size: 12.5px;
          font-weight: 600;
          cursor: pointer;
          white-space: nowrap;
          display: inline-flex;
          align-items: center;
          justify-content: center;
        }}
        .runner-retry {{
          border: 1px solid #2563EB;
          background: linear-gradient(180deg, #3B82F6 0%, #2563EB 100%);
          color: #FFFFFF;
        }}
        .runner-stop {{
          border: 1px solid #F59E0B;
          background: #FFFBEB;
          color: #B45309;
        }}
        .runner-stop:hover {{
          border-color: #EA580C;
          background: #EA580C;
          color: #FFFFFF;
        }}
      </style>
    </head>
    <body>
      {body_html}
      <script>
        (function() {{
          const PAYLOAD = {payload_json};
          const STOP_SEQ = {int(stop_seq)};
          const TTS_RATE = {tts_rate:.2f};
          const STATUS_EL = document.getElementById("runner-status");
          const RETRY_EL = document.getElementById("runner-retry");
          const STOP_EL = document.getElementById("runner-stop");

          function getHost() {{
            try {{
              void window.parent.__chemTtsState;
              return window.parent;
            }} catch (e) {{
              return window;
            }}
          }}

          function getSynth() {{
            const host = getHost();
            try {{
              if (host && host.speechSynthesis) return host.speechSynthesis;
            }} catch (e) {{}}
            return window.speechSynthesis || null;
          }}

          function getUtteranceCtor() {{
            const host = getHost();
            try {{
              if (host && host.SpeechSynthesisUtterance) return host.SpeechSynthesisUtterance;
            }} catch (e) {{}}
            return window.SpeechSynthesisUtterance || null;
          }}

          function getState() {{
            const host = getHost();
            if (!host.__chemTtsState) {{
              host.__chemTtsState = {{
                generation: 0,
                token: 0,
                timers: new (host.Set || Set)(),
                utterances: [],
                statusListeners: [],
                lastPayloadId: 0,
                lastStopSeq: 0,
                isPlaying: false,
                lastStatus: "",
                currentBannerKind: "idle",
                currentSegment: "대기 중",
                activePlaylistMeta: null,
              }};
            }}
            if (!host.__chemTtsState.timers || typeof host.__chemTtsState.timers.add !== "function") {{
              host.__chemTtsState.timers = new (host.Set || Set)();
            }}
            if (!Array.isArray(host.__chemTtsState.statusListeners)) {{
              host.__chemTtsState.statusListeners = [];
            }}
            return host.__chemTtsState;
          }}

          function clearAllTimers(state) {{
            const host = getHost();
            if (state && state.timers && typeof state.timers.forEach === "function") {{
              state.timers.forEach((tid) => {{
                try {{ (host.clearTimeout || clearTimeout)(tid); }} catch (e) {{}}
                try {{ clearTimeout(tid); }} catch (e) {{}}
              }});
              state.timers.clear();
            }}
          }}

          function scheduleTimer(fn, ms, expectedGen) {{
            const state = getState();
            const host = getHost();
            const tid = (host.setTimeout || setTimeout)(() => {{
              state.timers.delete(tid);
              if (expectedGen !== null && expectedGen !== undefined && state.generation !== expectedGen) {{
                return;
              }}
              fn();
            }}, ms);
            state.timers.add(tid);
            return tid;
          }}

          function cancelTimer(tid) {{
            if (tid === null || tid === undefined) return;
            const state = getState();
            const host = getHost();
            try {{ (host.clearTimeout || clearTimeout)(tid); }} catch (e) {{}}
            try {{ clearTimeout(tid); }} catch (e) {{}}
            state.timers.delete(tid);
          }}

          function setStatus(msg) {{
            const st = getState();
            st.lastStatus = msg;
            if (STATUS_EL) STATUS_EL.textContent = msg;
          }}

          function updateParentBanners(kind, segmentText, metaOverride) {{
            const state = getState();
            state.currentBannerKind = kind;
            if (segmentText) state.currentSegment = segmentText;
            const meta = metaOverride || state.activePlaylistMeta || (PAYLOAD && PAYLOAD.playlist_meta) || null;
            try {{
              const doc = window.parent.document;
              const banners = doc.querySelectorAll('[data-playlist-banner="true"]');
              banners.forEach((el) => {{
                el.classList.remove("is-playing", "is-waiting", "is-stopped", "is-idle", "is-done");
                const clsMap = {{
                  playing: "is-playing",
                  waiting: "is-waiting",
                  done: "is-done",
                  stopped: "is-stopped",
                  idle: "is-idle",
                }};
                el.classList.add(clsMap[kind] || "is-idle");

                const modeText = (meta && meta.mode) || el.getAttribute("data-pl-mode") || "";
                const stateEl = el.querySelector("[data-pl-state]");
                if (stateEl) {{
                  if (kind === "playing") stateEl.textContent = modeText ? ("재생 중 · " + modeText) : "재생 중";
                  else if (kind === "waiting") stateEl.textContent = modeText ? ("준비·대기 · " + modeText) : "준비·대기";
                  else if (kind === "done") stateEl.textContent = modeText ? ("재생 완료 · " + modeText) : "재생 완료";
                  else if (kind === "stopped") stateEl.textContent = "정지됨";
                  else stateEl.textContent = "대기 중";
                }}
                const segEl = el.querySelector("[data-pl-segment]");
                if (segEl && segmentText) {{
                  segEl.textContent = segmentText;
                }}
                const cntEl = el.querySelector("[data-pl-counter]");
                if (cntEl && meta && meta.pos && meta.total) {{
                  cntEl.textContent = meta.pos + " / " + meta.total + "문항";
                }}
              }});
            }} catch (e) {{}}
          }}

          function detectIPadOS() {{
            try {{
              const host = getHost();
              const nav = (host && host.navigator) || navigator;
              const ua = (nav && nav.userAgent) || "";
              const platform = (nav && nav.platform) || "";
              const maxTouch = Number((nav && nav.maxTouchPoints) || 0);
              const hasTouch =
                ("ontouchstart" in (host || window)) ||
                ("ontouchstart" in window) ||
                maxTouch > 1;
              return (
                /iPad/i.test(ua) ||
                ((/Macintosh/i.test(ua) || /MacIntel/i.test(platform)) && hasTouch && maxTouch > 1)
              );
            }} catch (e) {{
              return false;
            }}
          }}

          const IS_IPAD = detectIPadOS();
          const EFFECTIVE_RATE = IS_IPAD ? Math.max(0.95, Math.min(1.05, TTS_RATE)) : TTS_RATE;

          function retainIPadUtterance(utter) {{
            if (!IS_IPAD || !utter) return;
            try {{
              if (!Array.isArray(window.__chemIPadUtterances)) {{
                window.__chemIPadUtterances = [];
              }}
              window.__chemIPadUtterances.push(utter);
              if (window.__chemIPadUtterances.length > 40) {{
                window.__chemIPadUtterances.splice(0, window.__chemIPadUtterances.length - 40);
              }}
            }} catch (e) {{}}
            try {{
              const host = getHost();
              if (host) {{
                if (!Array.isArray(host.__chemIPadUtterances)) {{
                  host.__chemIPadUtterances = [];
                }}
                host.__chemIPadUtterances.push(utter);
                if (host.__chemIPadUtterances.length > 40) {{
                  host.__chemIPadUtterances.splice(0, host.__chemIPadUtterances.length - 40);
                }}
              }}
            }} catch (e) {{}}
          }}

          function unlockIPadAudioContext() {{
            if (!IS_IPAD) return;
            try {{
              const host = getHost();
              const AudioCtx =
                (host && (host.AudioContext || host.webkitAudioContext)) ||
                window.AudioContext ||
                window.webkitAudioContext;
              if (!AudioCtx) return;
              const target = host || window;
              if (!target.__chemIPadAudioCtx) {{
                target.__chemIPadAudioCtx = new AudioCtx();
              }}
              const ctx = target.__chemIPadAudioCtx;
              if (ctx && ctx.state === "suspended" && typeof ctx.resume === "function") {{
                ctx.resume();
              }}
            }} catch (e) {{}}
          }}

          function wakeUpSynth(synth, silentUnlock) {{
            if (!synth) return;
            if (IS_IPAD) {{
              unlockIPadAudioContext();
            }}
            try {{ synth.cancel(); }} catch (e) {{}}
            try {{ synth.resume(); }} catch (e) {{}}
            if (silentUnlock) {{
              try {{
                const UtterCtor = getUtteranceCtor();
                if (UtterCtor) {{
                  const u = new UtterCtor(" ");
                  u.volume = 0;
                  u.rate = IS_IPAD ? 1.0 : 10;
                  u.pitch = 1.0;
                  if (IS_IPAD) {{
                    u.lang = "ko-KR";
                    retainIPadUtterance(u);
                  }}
                  synth.speak(u);
                }}
              }} catch (e) {{}}
            }}
          }}

          function stopSpeech(showStoppedLabel, reasonText) {{
            const state = getState();
            state.generation = (state.generation || 0) + 1;
            state.token = state.generation;
            state.isPlaying = false;
            clearAllTimers(state);
            state.utterances = [];
            if (IS_IPAD) {{
              try {{ window.__chemIPadUtterances = []; }} catch (e) {{}}
              try {{
                const h = getHost();
                if (h) h.__chemIPadUtterances = [];
              }} catch (e) {{}}
            }}
            try {{
              const host = getHost();
              if (host && host.speechSynthesis) host.speechSynthesis.cancel();
            }} catch (e) {{}}
            try {{
              if (window.speechSynthesis) window.speechSynthesis.cancel();
            }} catch (e) {{}}
            if (showStoppedLabel) {{
              const label = reasonText || "정지됨";
              state.lastStatus = "■ " + label;
              updateParentBanners("stopped", label);
              const alive = [];
              for (const fn of state.statusListeners) {{
                try {{ fn("■ " + label); alive.push(fn); }} catch (e) {{}}
              }}
              state.statusListeners = alive;
            }}
            return state.generation;
          }}

          function isSpeakableText(text) {{
            const stripped = (text || "").replace(/[\\s.,!?;:·•\\-_\\/()\\[\\]{{}}<>~`"'*#]+/g, "");
            return stripped.length > 0;
          }}

          function splitByWords(text, maxLen) {{
            const words = (text || "").trim().split(/\\s+/);
            const out = [];
            let buf = "";
            for (const w of words) {{
              if (!w) continue;
              if (w.length > maxLen) {{
                if (buf) {{ out.push(buf); buf = ""; }}
                for (let i = 0; i < w.length; i += maxLen) {{
                  const piece = w.slice(i, i + maxLen).trim();
                  if (isSpeakableText(piece)) out.push(piece);
                }}
              }} else if (buf && (buf.length + 1 + w.length) > maxLen) {{
                out.push(buf);
                buf = w;
              }} else {{
                buf = buf ? (buf + " " + w) : w;
              }}
            }}
            if (buf && isSpeakableText(buf)) out.push(buf);
            return out;
          }}

          function splitIntoChunks(text, maxLen) {{
            const cleaned = (text || "").trim();
            if (!isSpeakableText(cleaned)) return [];
            if (cleaned.length <= maxLen) return [cleaned];
            // 마침표·느낌표·물음표·줄바꿈·쉼표 기준으로 세밀 분할 (iPadOS 장문 묵음 및 암기비법 멈춤 방지)
            const splitRegex = IS_IPAD ? /(?<=[.!?,])\\s+|\\n+/ : /(?<=[.!?])\\s+|\\n+/;
            const sentences = cleaned.split(splitRegex);
            const chunks = [];
            let buf = "";
            for (const s of sentences) {{
              const part = (s || "").trim();
              if (!isSpeakableText(part)) continue;
              if (part.length > maxLen) {{
                if (buf) {{ chunks.push(buf); buf = ""; }}
                const subParts = part.split(/,\\s*/);
                for (const sub of subParts) {{
                  const sp = (sub || "").trim();
                  if (!isSpeakableText(sp)) continue;
                  if (sp.length > maxLen) {{
                    splitByWords(sp, maxLen).forEach((wChunk) => chunks.push(wChunk));
                  }} else if (buf && (buf.length + 2 + sp.length) > maxLen) {{
                    chunks.push(buf);
                    buf = sp;
                  }} else {{
                    buf = buf ? (buf + ", " + sp) : sp;
                  }}
                }}
              }} else if (buf && (buf.length + 1 + part.length) > maxLen) {{
                chunks.push(buf);
                buf = part;
              }} else {{
                buf = buf ? (buf + " " + part) : part;
              }}
            }}
            if (buf && isSpeakableText(buf)) chunks.push(buf);
            return chunks;
          }}

          function pickKoreanVoice(synth) {{
            try {{
              const voices = synth.getVoices ? synth.getVoices() : [];
              if (!voices || voices.length === 0) return null;
              const koKr = voices.filter(v => v.lang && v.lang.toLowerCase() === "ko-kr");
              const preferredNames = IS_IPAD
                ? ["yuna", "sora", "korean", "natural", "google", "samsung"]
                : ["natural", "google", "samsung", "sunhi", "injoon", "yuna", "heami", "sora"];
              const best = koKr.find(v => {{
                const name = (v.name || "").toLowerCase();
                return preferredNames.some(k => name.includes(k));
              }});
              if (best) return best;
              if (koKr.length > 0) return koKr[0];
              return voices.find(v => v.lang && v.lang.toLowerCase().startsWith("ko")) || null;
            }} catch (e) {{
              return null;
            }}
          }}

          function waitForVoices(synth, expectedGen, doneCb) {{
            const state = getState();
            let resolved = false;
            const finish = () => {{
              if (resolved || state.generation !== expectedGen) return;
              resolved = true;
              doneCb();
            }};
            try {{
              const current = synth.getVoices ? synth.getVoices() : [];
              if (current && current.length > 0) {{
                finish();
                return;
              }}
              if ("onvoiceschanged" in synth) {{
                const prev = synth.onvoiceschanged;
                synth.onvoiceschanged = () => {{
                  try {{ if (typeof prev === "function") prev(); }} catch (e) {{}}
                  const loaded = synth.getVoices ? synth.getVoices() : [];
                  if (loaded && loaded.length > 0) finish();
                }};
              }}
            }} catch (e) {{}}
            // 구형 iPad는 최대 1.2초, 일반 기기는 최대 1.0초 대기 후 ko-KR -> ko -> 기본 폴백
            scheduleTimer(finish, IS_IPAD ? 1200 : 1000, expectedGen);
          }}

          function clickParentButton(keyName, labelText) {{
            try {{
              const doc = window.parent.document;
              if (keyName) {{
                const byKey = doc.querySelector(".st-key-" + keyName + " button");
                if (byKey && !byKey.disabled) {{
                  byKey.click();
                  return true;
                }}
              }}
              if (labelText) {{
                const btns = Array.from(doc.querySelectorAll("button"));
                const target = btns.find(
                  (b) => !b.disabled && b.innerText && b.innerText.includes(labelText)
                );
                if (target) {{
                  target.click();
                  return true;
                }}
              }}
            }} catch (e) {{}}
            return false;
          }}

          function estimateChunkMs(text) {{
            const len = Math.max(1, (text || "").length);
            const rawMs = Math.round((len * 165) / Math.max(0.7, EFFECTIVE_RATE));
            return Math.min(40000, Math.max(2200, rawMs));
          }}

          function runPayload(payload, fromUserClick) {{
            const synth = getSynth();
            const UtterCtor = getUtteranceCtor();
            const state = getState();
            const meta = (payload && payload.playlist_meta) || null;
            const isPlaylist = Boolean(meta && meta.is_playlist);
            const hasNextCard = Boolean(payload && (payload.on_complete_button_key || payload.on_complete_button));
            const cardIdLabel = meta && meta.card_id !== undefined && meta.card_id !== null ? String(meta.card_id) : "?";
            const advanceAfterSec = Math.max(
              1,
              Math.min(10, Number((meta && meta.advance_after_sec) || 3))
            );

            if (!synth || !UtterCtor) {{
              const msg = "다음 문제 음성 미재생: TTS 무음·차단 감지 (재시도 실패)";
              setStatus(msg);
              updateParentBanners("stopped", msg, meta);
              if (RETRY_EL) RETRY_EL.style.display = "inline-flex";
              return;
            }}

            if (RETRY_EL) RETRY_EL.style.display = "none";
            const myGen = stopSpeech(false);
            state.activePlaylistMeta = meta;
            wakeUpSynth(synth, Boolean(fromUserClick));

            const queue = [];
            let totalEstimatedMs = 0;
            const maxChunkLen = IS_IPAD ? 145 : 150;
            for (const seg of (payload.segments || [])) {{
              const chunks = splitIntoChunks(seg.text || "", maxChunkLen);
              chunks.forEach((chunk, idx) => {{
                const isLastChunk = idx === chunks.length - 1;
                const pauseAfter = isLastChunk ? (seg.pause_after_ms || 0) : 280;
                queue.push({{
                  text: chunk,
                  pauseAfter: pauseAfter,
                  status: seg.status || "",
                  segment: seg.segment || "읽는 중",
                }});
                totalEstimatedMs += estimateChunkMs(chunk) + pauseAfter;
              }});
            }}

            let cardFinished = false;
            let cardBackupTimer = null;
            let spokenCount = 0;
            let consecutiveSilentFails = 0;

            function clickNextWithRetry(attemptsLeft) {{
              if (state.generation !== myGen) return;
              const clicked = clickParentButton(
                payload.on_complete_button_key,
                payload.on_complete_button
              );
              if (clicked) return;
              if (attemptsLeft > 1) {{
                scheduleTimer(() => clickNextWithRetry(attemptsLeft - 1), 400, myGen);
              }} else {{
                setStatus("⏭ '다음 문항'을 눌러 계속하세요.");
                updateParentBanners("idle", "대기 중 (다음 문항 클릭)", meta);
                if (RETRY_EL) RETRY_EL.style.display = "inline-flex";
              }}
            }}

            function startAdvanceCountdown(secTotal, prefixReason) {{
              let rem = Math.max(1, Math.round(secTotal));
              const tick = () => {{
                if (state.generation !== myGen) return;
                if (rem <= 0) {{
                  state.isPlaying = false;
                  clickNextWithRetry(3);
                  return;
                }}
                const cdMsg = prefixReason
                  ? (prefixReason + " (" + rem + "초 후 이동)")
                  : ("다음 문제로 " + rem + "초 후 이동");
                setStatus("⏱ " + cdMsg);
                updateParentBanners("waiting", cdMsg, meta);
                rem -= 1;
                scheduleTimer(tick, 1000, myGen);
              }};
              tick();
            }}

            function finishCardOnce(reasonMsg, overrideSec) {{
              if (cardFinished || state.generation !== myGen) return;
              cardFinished = true;
              cancelTimer(cardBackupTimer);
              cardBackupTimer = null;

              if (hasNextCard) {{
                const waitSec = overrideSec !== undefined ? overrideSec : advanceAfterSec;
                startAdvanceCountdown(waitSec, reasonMsg || "");
              }} else {{
                state.isPlaying = false;
                const endMsg = reasonMsg || (
                  isPlaylist
                    ? "재생 종료: 선택한 덱의 마지막 문항 완료"
                    : "전체 재생 완료"
                );
                setStatus("✓ " + endMsg);
                updateParentBanners(spokenCount > 0 || isPlaylist ? "done" : "stopped", endMsg, meta);
                if (RETRY_EL) {{
                  RETRY_EL.style.display = "inline-flex";
                }}
              }}
            }}

            // 유효 텍스트가 0자면 사유 표시 후 카운트다운 자동 스킵
            if (queue.length === 0) {{
              const skipMsg =
                (meta && meta.empty_reason) ||
                ("다음 문제 스킵: 문제/정답 내용 없음 (ID: " + cardIdLabel + ")");
              finishCardOnce(skipMsg, Math.min(2, advanceAfterSec));
              return;
            }}

            // 발화 시작 전까지는 '준비 중' 상태 유지 (실제 onstart/speaking 확인 후 '재생 중' 전환)
            setStatus("▶ 음성 준비 중...");
            if (isPlaylist) {{
              updateParentBanners("waiting", "음성 준비 중", meta);
            }}

            // 카드 전체 백업 워치독 (onend/개별 워치독 누락 시에도 예상 시간 + 여유 경과 후 반드시 카운트다운 전환)
            if (hasNextCard) {{
              const backupMs = Math.min(180000, Math.max(9000, totalEstimatedMs + 5000));
              cardBackupTimer = scheduleTimer(() => {{
                if (state.generation !== myGen || cardFinished) return;
                try {{ synth.cancel(); }} catch (e) {{}}
                finishCardOnce("", advanceAfterSec);
              }}, backupMs, myGen);
            }}

            function playChunk(idx, attempt) {{
              if (state.generation !== myGen || cardFinished) return;
              if (idx >= queue.length) {{
                finishCardOnce();
                return;
              }}

              const item = queue[idx];
              if (!isSpeakableText(item.text)) {{
                playChunk(idx + 1, 0);
                return;
              }}

              let started = false;
              let chunkDone = false;
              let startWatchdog = null;
              let speakingPoll = null;
              let endWatchdog = null;
              let resumePulse = null;

              const clearChunkTimers = () => {{
                cancelTimer(startWatchdog);
                cancelTimer(speakingPoll);
                cancelTimer(endWatchdog);
                cancelTimer(resumePulse);
                startWatchdog = null;
                speakingPoll = null;
                endWatchdog = null;
                resumePulse = null;
              }};

              const advanceChunkOnce = (skipPause) => {{
                if (chunkDone || state.generation !== myGen || cardFinished) return;
                chunkDone = true;
                clearChunkTimers();
                if (idx + 1 >= queue.length) {{
                  finishCardOnce();
                  return;
                }}
                const waitMs = skipPause ? 120 : (item.pauseAfter || 0);
                if (waitMs > 0) {{
                  scheduleTimer(() => playChunk(idx + 1, 0), waitMs, myGen);
                }} else {{
                  playChunk(idx + 1, 0);
                }}
              }};

              const markActuallyStarted = () => {{
                if (started || chunkDone || state.generation !== myGen) return;
                started = true;
                spokenCount += 1;
                consecutiveSilentFails = 0;
                state.isPlaying = true;
                cancelTimer(startWatchdog);
                cancelTimer(speakingPoll);
                startWatchdog = null;
                speakingPoll = null;

                if (item.status) setStatus(item.status);
                if (isPlaylist) {{
                  updateParentBanners("playing", item.segment, meta);
                }}

                // 문장 길이 비례 예상 시간 + 4초 여유 종료 워치독
                const endLimitMs = estimateChunkMs(item.text) + 4000;
                endWatchdog = scheduleTimer(() => {{
                  if (chunkDone || state.generation !== myGen) return;
                  try {{ synth.cancel(); }} catch (e) {{}}
                  advanceChunkOnce(true);
                }}, endLimitMs, myGen);

                // 크롬/안드로이드 14초 무음 일시정지 버그 방지
                const pulseResume = () => {{
                  if (chunkDone || state.generation !== myGen) return;
                  try {{
                    if (synth.paused) synth.resume();
                  }} catch (e) {{}}
                  resumePulse = scheduleTimer(pulseResume, 5000, myGen);
                }};
                resumePulse = scheduleTimer(pulseResume, 5000, myGen);
              }};

              const handleStartFailure = (errCode) => {{
                if (chunkDone || state.generation !== myGen || cardFinished) return;
                chunkDone = true;
                clearChunkTimers();

                const parentHidden = Boolean(
                  (window.parent && window.parent.document && window.parent.document.hidden) ||
                  document.hidden
                );
                if (parentHidden) {{
                  state.isPlaying = false;
                  const bgMsg = "일시 멈춤 의심: 화면을 켜 둔 상태에서 다시 재생하세요";
                  setStatus(bgMsg);
                  updateParentBanners("stopped", bgMsg, meta);
                  if (RETRY_EL) RETRY_EL.style.display = "inline-flex";
                  cancelTimer(cardBackupTimer);
                  return;
                }}

                if (errCode === "not-allowed") {{
                  state.isPlaying = false;
                  const blockedMsg = "다음 문제 음성 미재생: TTS 무음·차단 감지 (재시도 실패)";
                  setStatus(blockedMsg);
                  updateParentBanners("stopped", blockedMsg, meta);
                  if (RETRY_EL) RETRY_EL.style.display = "inline-flex";
                  cancelTimer(cardBackupTimer);
                  return;
                }}

                if (attempt < 2) {{
                  const nextAttempt = attempt + 1;
                  const retryLabel = "음성 재시도 중 (" + nextAttempt + "/2)";
                  setStatus("⟳ " + retryLabel);
                  if (isPlaylist) {{
                    updateParentBanners("waiting", retryLabel, meta);
                  }}
                  wakeUpSynth(synth, false);
                  scheduleTimer(() => playChunk(idx, nextAttempt), 140, myGen);
                  return;
                }}

                // 최대 2회 재시도 후에도 무음/차단인 경우 구체적 사유 표시 + 복구 UI 제공
                consecutiveSilentFails += 1;
                try {{ synth.cancel(); }} catch (e) {{}}
                if (spokenCount === 0 && consecutiveSilentFails >= 1) {{
                  const silentMsg = "다음 문제 음성 미재생: TTS 무음·차단 감지 (재시도 실패)";
                  if (RETRY_EL) RETRY_EL.style.display = "inline-flex";
                  if (isPlaylist && hasNextCard) {{
                    finishCardOnce(silentMsg, advanceAfterSec);
                  }} else {{
                    state.isPlaying = false;
                    setStatus(silentMsg);
                    updateParentBanners("stopped", silentMsg, meta);
                    cancelTimer(cardBackupTimer);
                  }}
                  return;
                }}
                // 앞 문장은 정상 재생되었고 특정 청크만 실패한 경우 다음 청크로 스킵
                if (idx + 1 >= queue.length) {{
                  finishCardOnce();
                }} else {{
                  scheduleTimer(() => playChunk(idx + 1, 0), 120, myGen);
                }}
              }};

              const utter = new UtterCtor(item.text);
              utter.rate = EFFECTIVE_RATE;
              utter.pitch = 1.0;

              // 단계별 fallback: 0차 ko-KR + 선택 voice -> 1차 ko-KR / ko 기본 -> 2차 lang 미지정 시스템 기본
              if (attempt === 0) {{
                const voice = pickKoreanVoice(synth);
                utter.lang = (voice && voice.lang) ? voice.lang : "ko-KR";
                if (voice) utter.voice = voice;
              }} else if (attempt === 1) {{
                utter.lang = IS_IPAD ? "ko" : "ko-KR";
              }}

              state.utterances.push(utter);
              retainIPadUtterance(utter);

              utter.onstart = () => {{
                markActuallyStarted();
              }};

              utter.onend = () => {{
                if (!started) {{
                  // 일부 엔진은 onstart 없이 짧은 발화 직후 onend만 호출함
                  spokenCount += 1;
                  consecutiveSilentFails = 0;
                }}
                advanceChunkOnce(false);
              }};

              utter.onerror = (ev) => {{
                if (state.generation !== myGen || chunkDone) return;
                const code = ev && ev.error ? ev.error : "unknown";
                if (code === "canceled" || code === "interrupted") return;
                if (!started) {{
                  handleStartFailure(code);
                }} else {{
                  advanceChunkOnce(true);
                }}
              }};

              try {{
                if (synth.paused) synth.resume();
                synth.speak(utter);
              }} catch (e) {{
                handleStartFailure("exception");
                return;
              }}

              // onstart가 누락되는 일부 모바일 WebView 보완용 speaking/pending 확인
              speakingPoll = scheduleTimer(() => {{
                if (started || chunkDone || state.generation !== myGen) return;
                try {{
                  if (synth.speaking && !synth.paused) {{
                    markActuallyStarted();
                  }}
                }} catch (e) {{}}
              }}, 400, myGen);

              // 2.5초 이내 onstart / speaking 미감지 시 워치독 재시도 또는 스킵
              startWatchdog = scheduleTimer(() => {{
                if (started || chunkDone || state.generation !== myGen) return;
                try {{
                  if (synth.speaking && !synth.paused) {{
                    markActuallyStarted();
                    return;
                  }}
                }} catch (e) {{}}
                handleStartFailure("start-timeout");
              }}, 2500, myGen);
            }}

            // Chromium cancel 직후 speak 무음 버그 방지를 위해 짧은 wake-up 후 음성 목록 대기 및 시작
            waitForVoices(synth, myGen, () => {{
              scheduleTimer(() => playChunk(0, 0), 70, myGen);
            }});
          }}

          const state = getState();

          // 1) 부모 문서에 사용자 클릭 직후 즉시 wake-up / 정지 리스너 1회 바인딩
          try {{
            const host = getHost();
            const parentDoc = host && host.document;
            if (host && parentDoc && !host.__chemTtsWakeupBound) {{
              host.__chemTtsWakeupBound = true;
              parentDoc.addEventListener("click", (ev) => {{
                const btn = ev.target && ev.target.closest ? ev.target.closest("button") : null;
                if (!btn || btn.disabled) return;
                const playTrigger = btn.closest(
                  '.st-key-btn_deck_play_start, [class*="st-key-btn_qm_tts_"], [class*="st-key-btn_qa_tts_"], .st-key-btn_playlist_next'
                );
                if (playTrigger) {{
                  try {{
                    if (IS_IPAD) {{
                      unlockIPadAudioContext();
                    }}
                    const s = host.speechSynthesis || window.speechSynthesis;
                    if (s) {{
                      s.cancel();
                      s.resume();
                      const Ctor = host.SpeechSynthesisUtterance || window.SpeechSynthesisUtterance;
                      if (Ctor) {{
                        const u = new Ctor(" ");
                        u.volume = 0;
                        u.rate = IS_IPAD ? 1.0 : 10;
                        u.pitch = 1.0;
                        if (IS_IPAD) {{
                          u.lang = "ko-KR";
                          retainIPadUtterance(u);
                        }}
                        s.speak(u);
                      }}
                    }}
                  }} catch (e) {{}}
                  return;
                }}
                const stopTrigger = btn.closest(
                  '.st-key-btn_playlist_stop, .st-key-btn_deck_play_stop_active, .st-key-btn_deck_play_stop, .st-key-btn_prev_card, .st-key-btn_next_card, .st-key-btn_mark_correct, .st-key-btn_mark_wrong, .st-key-btn_toggle_answer, .st-key-apply_deck_filter'
                );
                if (stopTrigger) {{
                  const st = host.__chemTtsState;
                  if (st) {{
                    st.generation = (st.generation || 0) + 1;
                    st.token = st.generation;
                    st.isPlaying = false;
                    if (st.timers && typeof st.timers.forEach === "function") {{
                      st.timers.forEach((tid) => {{
                        try {{ (host.clearTimeout || clearTimeout)(tid); }} catch (e) {{}}
                        try {{ clearTimeout(tid); }} catch (e) {{}}
                      }});
                      st.timers.clear();
                    }}
                    st.utterances = [];
                  }}
                  try {{ if (host.speechSynthesis) host.speechSynthesis.cancel(); }} catch (e) {{}}
                }}
              }}, true);
            }}
          }} catch (e) {{}}

          // 2) 탭 숨김/종료 시 잔여 타이머 및 발화 큐 즉시 정리 (중복 리스너 방지)
          try {{
            const host = getHost();
            const parentDoc = host && host.document;
            if (host && !host.__chemTtsLifecycleBound) {{
              host.__chemTtsLifecycleBound = true;
              const handleAbort = (reason) => {{
                const st = host.__chemTtsState;
                if (!st) return;
                const hasTimers = st.timers && st.timers.size > 0;
                if (st.isPlaying || hasTimers) {{
                  st.generation = (st.generation || 0) + 1;
                  st.token = st.generation;
                  st.isPlaying = false;
                  if (st.timers && typeof st.timers.forEach === "function") {{
                    st.timers.forEach((tid) => {{
                      try {{ (host.clearTimeout || clearTimeout)(tid); }} catch (e) {{}}
                      try {{ clearTimeout(tid); }} catch (e) {{}}
                    }});
                    st.timers.clear();
                  }}
                  st.utterances = [];
                  try {{ if (host.speechSynthesis) host.speechSynthesis.cancel(); }} catch (e) {{}}
                  st.lastStatus = "■ " + reason;
                  st.currentBannerKind = "stopped";
                  st.currentSegment = reason;
                  try {{
                    const banners = parentDoc.querySelectorAll('[data-playlist-banner="true"]');
                    banners.forEach((el) => {{
                      el.classList.remove("is-playing", "is-waiting", "is-idle", "is-done");
                      el.classList.add("is-stopped");
                      const sEl = el.querySelector("[data-pl-state]");
                      if (sEl) sEl.textContent = "정지됨";
                      const gEl = el.querySelector("[data-pl-segment]");
                      if (gEl) gEl.textContent = reason;
                    }});
                  }} catch (e) {{}}
                  if (Array.isArray(st.statusListeners)) {{
                    const alive = [];
                    for (const fn of st.statusListeners) {{
                      try {{ fn("■ " + reason); alive.push(fn); }} catch (e) {{}}
                    }}
                    st.statusListeners = alive;
                  }}
                }}
              }};
              if (parentDoc) {{
                parentDoc.addEventListener("visibilitychange", () => {{
                  if (parentDoc.hidden) handleAbort("일시 멈춤 의심: 화면을 켜 둔 상태에서 다시 재생하세요");
                }});
              }}
              host.addEventListener("pagehide", () => handleAbort("일시 멈춤 의심: 화면을 켜 둔 상태에서 다시 재생하세요"));
              host.addEventListener("beforeunload", () => handleAbort("정지됨"));
            }}
          }} catch (e) {{}}

          // 음성 목록 사전 워밍업
          try {{
            const s = getSynth();
            if (s && s.getVoices) {{
              s.getVoices();
            }}
          }} catch (e) {{}}

          if (STATUS_EL) {{
            state.statusListeners.push(setStatus);
          }}
          if (RETRY_EL && PAYLOAD) {{
            RETRY_EL.addEventListener("click", () => runPayload(PAYLOAD, true));
          }}
          if (STOP_EL) {{
            STOP_EL.addEventListener("click", () => {{
              stopSpeech(true, "정지됨");
              if (PAYLOAD && PAYLOAD.playlist_meta && PAYLOAD.playlist_meta.is_playlist) {{
                clickParentButton("btn_playlist_stop", "■ 정지") ||
                  clickParentButton("btn_deck_play_stop_active", "■ 정지");
              }}
            }});
          }}

          if (PAYLOAD && PAYLOAD.id && state.lastPayloadId !== PAYLOAD.id) {{
            state.lastPayloadId = PAYLOAD.id;
            const bootGen = state.generation;
            scheduleTimer(() => {{
              runPayload(PAYLOAD, false);
            }}, 80, bootGen);
          }} else if (PAYLOAD && PAYLOAD.id && state.lastPayloadId === PAYLOAD.id) {{
            if (state.isPlaying && state.lastStatus) {{
              if (STATUS_EL) STATUS_EL.textContent = state.lastStatus;
              if (PAYLOAD.playlist_meta && PAYLOAD.playlist_meta.is_playlist) {{
                updateParentBanners(
                  state.currentBannerKind || "playing",
                  state.currentSegment || "읽는 중",
                  PAYLOAD.playlist_meta
                );
              }}
            }} else {{
              if (STATUS_EL) STATUS_EL.textContent = state.lastStatus || "▶ 다시 들으려면 재생을 누르세요";
              if (PAYLOAD.playlist_meta && PAYLOAD.playlist_meta.is_playlist && state.currentBannerKind) {{
                updateParentBanners(
                  state.currentBannerKind,
                  state.currentSegment || "대기 중",
                  PAYLOAD.playlist_meta
                );
              }}
              if (RETRY_EL) RETRY_EL.style.display = "inline-flex";
            }}
          }} else if (!PAYLOAD && STOP_SEQ > 0 && state.lastStopSeq !== STOP_SEQ) {{
            state.lastStopSeq = STOP_SEQ;
            stopSpeech(true, "정지됨");
          }}
        }})();
      </script>
    </body>
    </html>
    """
    components.html(component_html, height=height, scrolling=False)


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
    st.session_state.setdefault("hints_source", None)
    st.session_state.setdefault("edit_hints_open", False)
    st.session_state.setdefault("hints_save_success", False)
    st.session_state.setdefault("hints_delete_success", False)
    st.session_state.setdefault("show_mnemonic", False)
    st.session_state.setdefault("mnemonic_data", None)
    st.session_state.setdefault("mnemonic_source", None)
    st.session_state.setdefault("edit_mnemonic_open", False)
    st.session_state.setdefault("mnemonic_save_success", False)
    st.session_state.setdefault("mnemonic_delete_success", False)
    st.session_state.setdefault("auto_speak_payload", None)
    st.session_state.setdefault("auto_speak_seq", 0)
    st.session_state.setdefault("force_stop_tts_seq", 0)
    st.session_state.setdefault("playlist_active", False)
    st.session_state.setdefault("playlist_ids", [])
    st.session_state.setdefault("playlist_index", 0)
    st.session_state.setdefault("tts_mode_user_selected", False)
    if not st.session_state.get("tts_mode_user_selected", False):
        st.session_state["playlist_mode"] = DEFAULT_PLAYLIST_MODE
        st.session_state["deck_tts_mode"] = DEFAULT_PLAYLIST_MODE
    else:
        st.session_state.setdefault("playlist_mode", DEFAULT_PLAYLIST_MODE)
        st.session_state.setdefault("deck_tts_mode", DEFAULT_PLAYLIST_MODE)
    st.session_state.setdefault("advance_after_sec", TTS_DEFAULT_ADVANCE_SEC)
    st.session_state.setdefault("playlist_segment", "대기 중")
    st.session_state.setdefault("playlist_status", "idle")
    st.session_state.setdefault("current_card_id", None)
    st.session_state.setdefault("tts_rate_user_selected", False)
    if not st.session_state.get("tts_rate_user_selected", False):
        st.session_state["tts_rate"] = TTS_DEFAULT_RATE
    else:
        st.session_state.setdefault("tts_rate", TTS_DEFAULT_RATE)
    st.session_state.setdefault("hints_cache", {})
    st.session_state.setdefault("mnemonic_cache", {})
    st.session_state.setdefault("db_save_warning", None)
    st.session_state.setdefault("active_decks", [])
    st.session_state.setdefault("pick_mode", "랜덤 출제")
    st.session_state.setdefault("card_history", [])
    st.session_state.setdefault("history_index", 0)
    st.session_state.setdefault("random_queue", [])
    st.session_state.setdefault("random_queue_scope", None)
    st.session_state.setdefault("random_queue_round_notice", False)
    st.session_state.setdefault("edit_card_open", False)
    st.session_state.setdefault("delete_card_confirm_open", False)
    st.session_state.setdefault("card_crud_success", None)
    st.session_state.setdefault("card_crud_error", None)
    st.session_state.setdefault("session_key", get_study_session_key())
    st.session_state.setdefault("study_session_restored", False)
    st.session_state.setdefault("session_restored_notice", False)
    st.session_state.setdefault("session_restore_banner", None)
    st.session_state.setdefault("session_sync_warning", None)
    st.session_state.setdefault("scored_card_ids", set())
    st.session_state.setdefault("all_seen_card_ids", set())

    supabase = init_supabase()
    try:
        all_cards = load_cards(supabase)
    except Exception as exc:
        st.error(f"Supabase `flashcards` 데이터를 불러오지 못했습니다: {exc}")
        return

    deck_options = sorted({c["deck_name"] for c in all_cards if c.get("deck_name")})

    # 로그인 직후 또는 세션 만료 재접속 시 public.study_sessions에서 이전 학습 상태 자동 복원
    if all_cards and not st.session_state.get("study_session_restored", False):
        restore_study_session_from_db(supabase, all_cards, deck_options)

    # 상단 지표 가로 1줄 3열 고정 (모바일 갤럭시 S25+ 최적화)
    acc = (
        round((st.session_state["correct_session"] / st.session_state["solved_count"]) * 100)
        if st.session_state["solved_count"] > 0
        else 0
    )
    st.markdown(
        f"""
        <div class="metric-grid">
            <div class="metric-card">
                <div class="metric-label">점수</div>
                <div class="metric-value">{st.session_state['score']}점</div>
            </div>
            <div class="metric-card">
                <div class="metric-label">콤보</div>
                <div class="metric-value">{st.session_state['combo']}🔥</div>
            </div>
            <div class="metric-card">
                <div class="metric-label">정답률</div>
                <div class="metric-value">{acc}%</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    restore_banner = st.session_state.pop("session_restore_banner", None)
    if restore_banner:
        st.info(f"🔄 {restore_banner}")
    elif st.session_state.pop("session_restored_notice", False):
        st.info("🔄 이전 학습 진행 상태를 이어서 복원했습니다.")
    if st.session_state.get("session_sync_warning"):
        st.warning(st.session_state["session_sync_warning"])
    if st.session_state.get("card_crud_success"):
        st.success(st.session_state.pop("card_crud_success"))
    if st.session_state.get("card_crud_error"):
        st.error(st.session_state.pop("card_crud_error"))

    if not all_cards:
        st.warning(
            "Supabase `flashcards` 테이블에 문항이 없습니다. 아래 `➕ 새 문제 추가`로 문항을 등록하거나 CSV 업로드를 확인해 주세요."
        )
        with st.expander("➕ 새 문제 추가", expanded=True):
            with st.form("add_flashcard_form_empty", clear_on_submit=True):
                custom_deck_empty = st.text_input("덱 이름 (deck_name)", placeholder="예: 1. 지도사 복습")
                new_q_empty = st.text_area("문제 (question)", height=90, placeholder="추가할 문제를 입력하세요")
                new_a_empty = st.text_area("정답 (answer)", height=120, placeholder="추가할 정답을 입력하세요")
                if st.form_submit_button("💾 문제 추가"):
                    if not custom_deck_empty.strip() or not new_q_empty.strip() or not new_a_empty.strip():
                        st.warning("덱 이름, 문제, 정답을 모두 입력해 주세요.")
                    else:
                        _, add_err = insert_flashcard_in_db(
                            supabase,
                            custom_deck_empty.strip(),
                            new_q_empty.strip(),
                            new_a_empty.strip(),
                        )
                        if add_err:
                            st.error(add_err)
                        else:
                            save_study_session_to_db(supabase)
                            st.session_state["card_crud_success"] = "✅ 새 문제를 추가했습니다."
                            st.rerun()
        return

    # 덱 필터 상태 정리 및 현재 출제 범위 계산
    st.session_state["active_decks"] = [
        d for d in st.session_state["active_decks"] if d in deck_options
    ]
    if "deck_multiselect" not in st.session_state:
        st.session_state["deck_multiselect"] = list(st.session_state["active_decks"])
    else:
        st.session_state["deck_multiselect"] = [
            d for d in st.session_state["deck_multiselect"] if d in deck_options
        ]

    modes = ["랜덤 출제", "오답/취약 우선"]
    active_decks = st.session_state["active_decks"]
    pick_mode = st.session_state["pick_mode"]
    if pick_mode not in modes:
        pick_mode = "랜덤 출제"
        st.session_state["pick_mode"] = pick_mode

    filtered_cards = (
        all_cards
        if not active_decks
        else [c for c in all_cards if c.get("deck_name") in active_decks]
    )
    if not filtered_cards:
        filtered_cards = all_cards
        st.session_state["active_decks"] = []
        active_decks = []

    cards_by_id = {c["id"]: c for c in filtered_cards}

    history = st.session_state["card_history"]
    history_idx = st.session_state["history_index"]
    current_id = (
        history[history_idx]
        if history and 0 <= history_idx < len(history)
        else None
    )

    if current_id is None or current_id not in cards_by_id:
        first_card = pick_next_card(filtered_cards, pick_mode, None, is_initial=True)
        st.session_state["card_history"] = [first_card["id"]] if first_card else []
        st.session_state["history_index"] = 0
        reset_card_view_state()
        history = st.session_state["card_history"]
        history_idx = 0
        current_id = history[0] if history else None
        st.session_state["current_card_id"] = current_id
        save_study_session_to_db(supabase)
    else:
        st.session_state["current_card_id"] = current_id
        st.session_state.setdefault("all_seen_card_ids", set()).add(current_id)

    st.session_state["deck_tts_mode"] = normalize_playlist_mode(st.session_state.get("deck_tts_mode"))
    st.session_state["playlist_mode"] = normalize_playlist_mode(st.session_state.get("playlist_mode"))

    remaining_random_count = len(
        [cid for cid in st.session_state.get("random_queue", []) if cid in cards_by_id]
    )
    deck_summary_label = "전체 덱" if not active_decks else f"{len(active_decks)}개 덱"
    remaining_suffix = f" · 남은 {remaining_random_count}" if pick_mode == "랜덤 출제" else ""
    pending_before_open = (
        sorted(st.session_state.get("deck_multiselect", [])) != sorted(active_decks)
        or (
            "draft_pick_mode_select" in st.session_state
            and st.session_state["draft_pick_mode_select"] != pick_mode
        )
    )
    settings_expanded = bool(pending_before_open)

    # 상단 접이식 학습 설정 패널 (실제 문제 카드가 화면 상단에 가깝게 배치되도록 정돈)
    with st.expander(
        f"⚙️ 학습 설정 · {deck_summary_label} ({len(filtered_cards)}문항{remaining_suffix})",
        expanded=settings_expanded,
    ):
        draft_decks = st.multiselect(
            "덱 선택 (미선택 시 전체 덱)",
            options=deck_options,
            key="deck_multiselect",
            placeholder="원하는 덱을 1개 이상 선택하세요 (비우면 전체 덱)",
        )
        draft_pick_mode = st.selectbox(
            "출제 방식",
            modes,
            index=modes.index(pick_mode),
            key="draft_pick_mode_select",
        )
        has_pending_filter = (
            sorted(draft_decks) != sorted(active_decks)
            or draft_pick_mode != pick_mode
        )
        if has_pending_filter:
            st.info("선택 변경됨 — '✓ 선택한 덱 적용'을 누르세요")

        if st.button("✓ 선택한 덱 적용", key="apply_deck_filter", use_container_width=True):
            stop_playlist_autoplay()
            prev_history = list(st.session_state.get("card_history", []))
            prev_idx = int(st.session_state.get("history_index", 0) or 0)
            prev_current_id = st.session_state.get("current_card_id")

            # 기존 풀이 이력은 덱 변경 후에도 유지할 수 있도록 all_seen_card_ids에 보존
            seen_ids = set(st.session_state.get("all_seen_card_ids", set()))
            for cid in prev_history:
                coerced = _coerce_int_id(cid)
                if coerced is not None:
                    seen_ids.add(coerced)
            if prev_current_id is not None:
                coerced_cur = _coerce_int_id(prev_current_id)
                if coerced_cur is not None:
                    seen_ids.add(coerced_cur)
            st.session_state["all_seen_card_ids"] = seen_ids

            st.session_state["active_decks"] = list(draft_decks)
            st.session_state["pick_mode"] = draft_pick_mode
            applied_cards = (
                all_cards
                if not st.session_state["active_decks"]
                else [c for c in all_cards if c.get("deck_name") in st.session_state["active_decks"]]
            )
            applied_ids = {c["id"] for c in applied_cards}
            preserved_history = [cid for cid in prev_history if cid in applied_ids]
            in_scope_current = prev_current_id if prev_current_id in applied_ids else None

            if draft_pick_mode == "랜덤 출제" and applied_cards:
                extra_solved = set(st.session_state.get("scored_card_ids", set())) | seen_ids
                solved_in_scope = collect_solved_card_ids(
                    applied_ids,
                    card_history=preserved_history,
                    current_card_id=in_scope_current,
                    extra_solved_ids=extra_solved,
                )
                new_queue, started_new_round = build_unplayed_random_queue(
                    applied_cards,
                    solved_ids=solved_in_scope,
                    avoid_first_id=in_scope_current,
                )
                if started_new_round:
                    keep_cur = {in_scope_current} if in_scope_current is not None else set()
                    st.session_state["all_seen_card_ids"] = (seen_ids - applied_ids) | keep_cur
                    st.session_state["scored_card_ids"] = (
                        set(st.session_state.get("scored_card_ids", set())) - applied_ids
                    )
                    st.session_state["random_queue_round_notice"] = True
                else:
                    st.session_state["random_queue_round_notice"] = False

                if in_scope_current is not None:
                    if in_scope_current in preserved_history:
                        matches = [i for i, cid in enumerate(preserved_history) if cid == in_scope_current]
                        new_idx = min(matches, key=lambda i: abs(i - prev_idx))
                    else:
                        preserved_history.append(in_scope_current)
                        new_idx = len(preserved_history) - 1
                    st.session_state["card_history"] = preserved_history
                    st.session_state["history_index"] = new_idx
                    st.session_state["current_card_id"] = in_scope_current
                    st.session_state.setdefault("all_seen_card_ids", set()).add(in_scope_current)
                else:
                    first_id = new_queue.pop(0)
                    preserved_history.append(first_id)
                    st.session_state["card_history"] = preserved_history
                    st.session_state["history_index"] = len(preserved_history) - 1
                    st.session_state["current_card_id"] = first_id
                    st.session_state.setdefault("all_seen_card_ids", set()).add(first_id)

                st.session_state["random_queue"] = new_queue
                st.session_state["random_queue_scope"] = tuple(sorted(st.session_state["active_decks"]))
                if not started_new_round and solved_in_scope:
                    st.session_state["session_restore_banner"] = (
                        f"이전 풀이 {len(solved_in_scope)}문항 유지 · 남은 미출제 {len(new_queue)}문항 재셔플"
                    )
                else:
                    st.session_state["session_restore_banner"] = None
            else:
                reset_random_queue()
                if not applied_cards:
                    st.session_state["card_history"] = []
                    st.session_state["history_index"] = 0
                    st.session_state["current_card_id"] = None
                elif in_scope_current is not None:
                    if in_scope_current in preserved_history:
                        matches = [i for i, cid in enumerate(preserved_history) if cid == in_scope_current]
                        new_idx = min(matches, key=lambda i: abs(i - prev_idx))
                    else:
                        preserved_history.append(in_scope_current)
                        new_idx = len(preserved_history) - 1
                    st.session_state["card_history"] = preserved_history
                    st.session_state["history_index"] = new_idx
                    st.session_state["current_card_id"] = in_scope_current
                else:
                    first_card = pick_next_card(applied_cards, draft_pick_mode, None, is_initial=True)
                    if first_card:
                        preserved_history.append(first_card["id"])
                        st.session_state.setdefault("all_seen_card_ids", set()).add(first_card["id"])
                    st.session_state["card_history"] = preserved_history
                    st.session_state["history_index"] = max(0, len(preserved_history) - 1)
                    st.session_state["current_card_id"] = first_card["id"] if first_card else None

            reset_card_view_state()
            save_study_session_to_db(supabase)
            st.rerun()

        st.markdown("---")
        deck_tts_mode = st.radio(
            "⟳ 덱 전체 듣기 방식",
            PLAYLIST_MODES,
            horizontal=True,
            key="deck_tts_mode",
            on_change=_on_deck_tts_mode_change,
        )
        only_with_mnemonic = False
        if deck_tts_mode in (PLAYLIST_MODE_MNEMONIC_ONLY, PLAYLIST_MODE_ANSWER_MNEMONIC):
            only_with_mnemonic = st.checkbox(
                "암기 비법이 저장된 문항만 듣기",
                value=False,
                key="deck_tts_only_mnemonic",
            )
        advance_sec_ui = get_advance_after_sec()
        playable_cards, mnemonic_saved_count = get_playable_deck_cards(
            filtered_cards,
            deck_tts_mode,
            only_with_mnemonic=only_with_mnemonic,
        )
        playable_count = len(playable_cards)
        if deck_tts_mode == PLAYLIST_MODE_ANSWER_ONLY:
            st.caption(
                f"기본 선택: 정답만 · 재생 버튼을 누르면 시작됩니다 (현재 문제부터 {playable_count}문항 · 문제 → 정답 · 종료 후 {advance_sec_ui}초 카운트다운 이동)"
            )
        elif deck_tts_mode == PLAYLIST_MODE_MNEMONIC_ONLY:
            if only_with_mnemonic:
                st.caption(
                    f"현재 문제부터 {playable_count}문항 재생 (문제 → 암기비법 · 저장 문항만 · {advance_sec_ui}초 이동)"
                )
            else:
                st.caption(
                    f"현재 문제부터 {playable_count}문항 재생 (문제 → 암기비법 · 저장 {mnemonic_saved_count}/{len(filtered_cards)} · 미저장 시 안내 후 이동)"
                )
        elif deck_tts_mode == PLAYLIST_MODE_ANSWER_MNEMONIC:
            if only_with_mnemonic:
                st.caption(
                    f"현재 문제부터 {playable_count}문항 재생 (문제 → 정답 → 암기비법 · 저장 문항만 · {advance_sec_ui}초 이동)"
                )
            else:
                st.caption(
                    f"현재 문제부터 {playable_count}문항 재생 (문제 → 정답 → 암기비법 · 비법 저장 {mnemonic_saved_count}/{len(filtered_cards)} · {advance_sec_ui}초 이동)"
                )
        else:
            st.caption(
                f"현재 문제부터 {playable_count}문항 재생 (문제 → 정답 → 저장된 힌트 1~3단계 · 종료 후 {advance_sec_ui}초 카운트다운 이동)"
            )

        # 덱 전체 듣기 실시간 상태 배너 (진행 중 / 정지됨 / 대기 중 한눈에 표시)
        is_pl_running = bool(st.session_state.get("playlist_active"))
        pl_valid_ids = [cid for cid in st.session_state.get("playlist_ids", []) if cid in cards_by_id]
        pl_cur_idx = st.session_state.get("playlist_index", 0)
        if is_pl_running and (not pl_valid_ids or not (0 <= pl_cur_idx < len(pl_valid_ids))):
            st.session_state["playlist_active"] = False
            st.session_state["playlist_status"] = "idle"
            st.session_state["playlist_segment"] = "대기 중"
            is_pl_running = False

        active_card_preview = (
            cards_by_id.get(pl_valid_ids[pl_cur_idx])
            if is_pl_running
            else cards_by_id.get(st.session_state.get("current_card_id"))
        )
        render_playlist_status_banner(
            mode=st.session_state.get("playlist_mode", deck_tts_mode) if is_pl_running else deck_tts_mode,
            status_kind=st.session_state.get("playlist_status", "waiting") if is_pl_running else st.session_state.get("playlist_status", "idle"),
            segment_text=st.session_state.get("playlist_segment", "음성 준비 중" if is_pl_running else "대기 중"),
            pos=(pl_cur_idx + 1) if is_pl_running else 0,
            total=len(pl_valid_ids) if is_pl_running else playable_count,
            card=active_card_preview,
        )

        col_dp_start, col_dp_stop = st.columns(2)
        with col_dp_start:
            if is_pl_running:
                st.button(
                    "● 재생 중...",
                    disabled=True,
                    key="btn_deck_play_start_active",
                    use_container_width=True,
                )
            else:
                if st.button(
                    "⟳ 덱 전체 듣기",
                    disabled=(playable_count == 0),
                    key="btn_deck_play_start",
                    use_container_width=True,
                ):
                    playlist_ids = build_deck_playlist_ids(
                        filtered_cards,
                        playable_cards,
                        current_card_id=st.session_state.get("current_card_id"),
                    )
                    if playlist_ids:
                        st.session_state["playlist_active"] = True
                        st.session_state["playlist_ids"] = playlist_ids
                        st.session_state["playlist_index"] = 0
                        st.session_state["playlist_mode"] = deck_tts_mode
                        st.session_state["playlist_status"] = "waiting"
                        st.session_state["playlist_segment"] = "음성 준비 중"
                        sync_card_for_playlist(
                            cards_by_id[playlist_ids[0]],
                            deck_tts_mode,
                            pos=1,
                            total=len(playlist_ids),
                            supabase=supabase,
                            reset_history=False,
                        )
                        st.rerun()
        with col_dp_stop:
            stop_btn_key = "btn_deck_play_stop_active" if is_pl_running else "btn_deck_play_stop"
            if st.button("■ 정지", key=stop_btn_key, use_container_width=True):
                stop_playlist_autoplay("정지됨")
                st.rerun()

        st.markdown("---")
        st.slider(
            "⏱ 문항 종료 후 자동 이동 대기 (초)",
            min_value=1,
            max_value=10,
            step=1,
            key="advance_after_sec",
        )
        st.slider(
            "🗣️ 음성 읽기 속도 (배속)",
            min_value=0.85,
            max_value=1.35,
            step=0.05,
            key="tts_rate",
            on_change=_on_tts_rate_change,
        )
        show_individual_tts = st.toggle(
            "개별 듣기 버튼 보기 (문제·정답·힌트·비법)",
            value=False,
            key="show_individual_tts",
        )

    # 활성 덱 전체 듣기 진행 바 (설정 패널 외부에 상시 마운트하여 자동 다음 문항 전환 및 실시간 동기화 안정화)
    if st.session_state.get("playlist_active"):
        pl_ids = [cid for cid in st.session_state.get("playlist_ids", []) if cid in cards_by_id]
        pl_idx = st.session_state.get("playlist_index", 0)
        pl_mode = normalize_playlist_mode(st.session_state.get("playlist_mode"))
        if pl_ids and 0 <= pl_idx < len(pl_ids):
            render_playlist_status_banner(
                mode=pl_mode,
                status_kind=st.session_state.get("playlist_status", "waiting"),
                segment_text=st.session_state.get("playlist_segment", "음성 준비 중"),
                pos=pl_idx + 1,
                total=len(pl_ids),
                card=cards_by_id[pl_ids[pl_idx]],
            )
            col_pl_next, col_pl_stop = st.columns(2)
            with col_pl_next:
                if st.button(
                    "⏭ 다음 문항",
                    key="btn_playlist_next",
                    disabled=(pl_idx >= len(pl_ids) - 1),
                    use_container_width=True,
                ):
                    next_idx = pl_idx + 1
                    st.session_state["playlist_index"] = next_idx
                    st.session_state["playlist_status"] = "waiting"
                    st.session_state["playlist_segment"] = "음성 준비 중"
                    sync_card_for_playlist(
                        cards_by_id[pl_ids[next_idx]],
                        pl_mode,
                        pos=next_idx + 1,
                        total=len(pl_ids),
                        supabase=supabase,
                        reset_history=False,
                    )
                    st.rerun()
            with col_pl_stop:
                if st.button("■ 정지", key="btn_playlist_stop", use_container_width=True):
                    stop_playlist_autoplay("정지됨")
                    st.rerun()
        else:
            st.session_state["playlist_active"] = False
            st.session_state["playlist_status"] = "idle"
            st.session_state["playlist_segment"] = "대기 중"

    if st.session_state.pop("random_queue_round_notice", False):
        st.info("🔄 선택 덱 전 문항 완료 → 새 라운드로 재셔플됨")

    card = cards_by_id[history[history_idx]]
    st.session_state["current_card_id"] = card["id"]
    saved_hints = get_saved_study_aid(card, "hints")
    saved_mnemonic = get_saved_study_aid(card, "mnemonic")

    hints_data = st.session_state.get("hints_data")
    mnemonic_data = st.session_state.get("mnemonic_data")

    mnemonic_tts_segments = build_mnemonic_tts_segments(mnemonic_data)

    # ==========================================================
    # 1) 콘텐츠 카드 묶음: [문제] -> [정답] -> [3단계 힌트] -> [암기 비법] 연속 배치
    # ==========================================================
    # [문제] 카드 (화이트 배경 + 슬레이트 블루 왼쪽 강조선 #2563EB)
    safe_deck = html.escape(str(card.get("deck_name", "")))
    safe_question = html.escape(str(card.get("question", ""))).replace("\n", "<br>")
    st.markdown(
        f"""
        <div class="study-card card-question">
            <div class="card-meta-row">
                <span class="deck-badge">{safe_deck}</span>
                <span class="card-stats">기록 {history_idx + 1}/{len(history)} · 정답 {card.get('correct_count', 0)} / 오답 {card.get('wrong_count', 0)}</span>
            </div>
            <div class="card-section-tag tag-question">QUESTION</div>
            <div class="question-body">{safe_question}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if show_individual_tts:
        render_tts_button(
            label="▶ 문제 듣기",
            text=card["question"],
            prefix_label="문제.",
            control_id=f"question-{card['id']}",
        )

    # [정답] 카드 (부드러운 에메랄드 톤 #F0FDF4 + 왼쪽 강조선 #16A34A)
    if st.session_state["show_answer"]:
        safe_answer = html.escape(str(card.get("answer", ""))).replace("\n", "<br>")
        st.markdown(
            f"""
            <div class="study-card card-answer">
                <div class="card-section-tag tag-answer">✓ 정답</div>
                <div class="answer-body">{safe_answer}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if show_individual_tts:
            render_tts_button(
                label="▶ 정답 듣기",
                text=card["answer"],
                prefix_label="정답.",
                control_id=f"answer-{card['id']}",
            )

    # [3단계 힌트] 카드 (차분한 앰버 톤 #FFFBEB + 왼쪽 강조선 #D97706)
    if hints_data and "error" in hints_data:
        st.error(hints_data["error"])
    elif hints_data and st.session_state["hint_level"] >= 1:
        if st.session_state.get("hints_source") == "saved":
            st.caption("💾 저장된 힌트를 불러왔습니다. (API 재호출 없음)")
        elif st.session_state.get("hints_source") == "generated":
            st.caption("✨ 새로 생성해 `flashcards`에 저장했습니다.")
        elif st.session_state.get("hints_source") == "manual":
            st.caption("✏️ 직접 입력·수정한 힌트가 `flashcards`에 저장되었습니다.")

        for lvl in range(1, st.session_state["hint_level"] + 1):
            hint_val = str(hints_data.get(f"hint{lvl}", "")).strip()
            if hint_val:
                safe_hint = html.escape(hint_val).replace("\n", "<br>")
                st.markdown(
                    f"""
                    <div class="study-card card-hint">
                        <div class="card-section-tag tag-hint">💡 힌트 {lvl}단계</div>
                        <div class="hint-body">{safe_hint}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if show_individual_tts:
                    render_tts_button(
                        label=f"▶ {lvl}단계 듣기",
                        text=hint_val,
                        prefix_label=f"힌트 {lvl}단계.",
                        control_id=f"hint-{card['id']}-{lvl}",
                    )

    # [암기 비법] 카드 (은은한 바이올렛 톤 #F5F3FF + 왼쪽 강조선 #7C3AED, 순수 마크다운 유지)
    if st.session_state["show_mnemonic"] and mnemonic_data:
        if "error" in mnemonic_data:
            st.error(mnemonic_data["error"])
        else:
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

            with st.container(key="mnemonic_card", border=True):
                st.markdown("#### 🧠 암기 비법")
                if st.session_state.get("mnemonic_source") == "saved":
                    st.caption("💾 저장된 암기 비법을 불러왔습니다. (API 재호출 없음)")
                elif st.session_state.get("mnemonic_source") == "generated":
                    st.caption("✨ 새로 생성해 `flashcards`에 저장했습니다.")
                elif st.session_state.get("mnemonic_source") == "manual":
                    st.caption("✏️ 직접 입력·수정한 암기 비법이 `flashcards`에 저장되었습니다.")
                if mnemonic_text:
                    st.markdown(mnemonic_text)
                st.markdown("**핵심 포인트**")
                st.markdown(points_md)
                if recall_check:
                    st.markdown("**스스로 점검**")
                    st.markdown(recall_check)
            if show_individual_tts and mnemonic_tts_segments:
                render_tts_button(
                    label="▶ 암기 비법 듣기",
                    segments=mnemonic_tts_segments,
                    control_id=f"mnemonic-{card['id']}",
                )

    # 화면 연동 TTS 실행기 (문제+정답 / 문제+암기비법 / 선택 덱 전체 듣기 / 정지 동기화)
    render_tts_runner(
        st.session_state.get("auto_speak_payload"),
        st.session_state.get("force_stop_tts_seq", 0),
    )

    if st.session_state.get("db_save_warning"):
        st.warning(st.session_state["db_save_warning"])
    if st.session_state.pop("hints_save_success", False):
        st.success("✅ 저장되었습니다")
    if st.session_state.pop("hints_delete_success", False):
        st.info("🗑️ 저장된 힌트를 삭제했습니다. 힌트 보기를 다시 누르면 새로 생성합니다.")
    if st.session_state.pop("mnemonic_save_success", False):
        st.success("✅ 저장되었습니다")
    if st.session_state.pop("mnemonic_delete_success", False):
        st.info("🗑️ 저장된 암기 비법을 삭제했습니다. 암기 비법을 다시 누르면 새로 생성합니다.")

    # 현재 문제·정답 수정 폼 (열려 있을 때만 표시)
    if st.session_state["edit_card_open"]:
        with st.form(key=f"edit_card_form_{card['id']}"):
            st.markdown("**✏️ 현재 문제·정답 수정**")
            edit_deck_input = st.text_input(
                "덱 이름 (deck_name)",
                value=str(card.get("deck_name", "")),
                placeholder="덱 이름을 입력하세요",
            )
            edit_question_input = st.text_area(
                "문제 (question)",
                value=str(card.get("question", "")),
                height=100,
                placeholder="문제를 입력하세요",
            )
            edit_answer_input = st.text_area(
                "정답 (answer)",
                value=str(card.get("answer", "")),
                height=140,
                placeholder="정답을 입력하세요",
            )
            submitted_card_edit = st.form_submit_button("💾 수정 저장")

        if submitted_card_edit:
            new_deck = edit_deck_input.strip()
            new_q = edit_question_input.strip()
            new_a = edit_answer_input.strip()
            if not new_deck or not new_q or not new_a:
                st.warning("덱 이름, 문제, 정답을 모두 입력해 주세요.")
            else:
                upd_err = update_flashcard_in_db(supabase, card, new_deck, new_q, new_a)
                if upd_err:
                    st.session_state["card_crud_error"] = upd_err
                else:
                    st.session_state["edit_card_open"] = False
                    st.session_state["card_crud_success"] = "✅ 문제와 정답을 수정했습니다."
                    st.session_state["db_save_warning"] = None
                st.rerun()

    # 현재 문제 삭제 2단계 확인 패널
    if st.session_state["delete_card_confirm_open"]:
        with st.container(border=True):
            st.warning(
                "⚠️ 현재 문제를 `public.flashcards`에서 영구 삭제합니다. 삭제된 문제는 되돌릴 수 없습니다."
            )
            confirm_del_card = st.checkbox(
                "정말 이 문제를 삭제하겠습니다.",
                key=f"confirm_del_card_chk_{card['id']}",
            )
            col_dc_exec, col_dc_cancel = st.columns(2)
            with col_dc_exec:
                if st.button(
                    "− 삭제 확정",
                    disabled=(not confirm_del_card),
                    key=f"exec_del_card_{card['id']}",
                    use_container_width=True,
                ):
                    deleted_id = card["id"]
                    del_err = delete_flashcard_from_db(supabase, deleted_id)
                    if del_err:
                        st.session_state["card_crud_error"] = del_err
                        st.session_state["delete_card_confirm_open"] = False
                    else:
                        old_idx = st.session_state["history_index"]
                        new_history = [
                            cid for cid in st.session_state["card_history"] if cid != deleted_id
                        ]
                        remaining_cards = [c for c in filtered_cards if c["id"] != deleted_id]

                        if not remaining_cards:
                            st.session_state["card_history"] = []
                            st.session_state["history_index"] = 0
                            st.session_state["current_card_id"] = None
                        elif old_idx < len(new_history):
                            st.session_state["card_history"] = new_history
                            st.session_state["history_index"] = old_idx
                            st.session_state["current_card_id"] = new_history[old_idx]
                        else:
                            next_card = pick_next_card(remaining_cards, pick_mode, None)
                            if next_card is not None:
                                new_history.append(next_card["id"])
                            st.session_state["card_history"] = new_history
                            new_idx = max(0, len(new_history) - 1)
                            st.session_state["history_index"] = new_idx
                            st.session_state["current_card_id"] = (
                                new_history[new_idx] if new_history else None
                            )

                        reset_card_view_state()
                        save_study_session_to_db(supabase)
                        st.session_state["card_crud_success"] = "문제를 삭제하고 다음 문제로 이동했습니다."
                    st.rerun()
            with col_dc_cancel:
                if st.button(
                    "취소",
                    key=f"cancel_del_card_{card['id']}",
                    use_container_width=True,
                ):
                    st.session_state["delete_card_confirm_open"] = False
                    st.rerun()

    # 직접 입력 / 수정 폼 (열려 있을 때만 표시)
    if st.session_state["edit_hints_open"]:
        prefill_hints = (
            hints_data
            if (hints_data and "error" not in hints_data)
            else (saved_hints or {})
        )
        with st.form(key=f"manual_hints_form_{card['id']}"):
            st.markdown("**✏️ 3단계 힌트 직접 입력 / 수정**")
            hint1_input = st.text_area(
                "1단계 힌트 (hint1)",
                value=str(prefill_hints.get("hint1", "")),
                height=80,
                placeholder="초성·글자 수·접근 관점 등을 입력하세요",
            )
            hint2_input = st.text_area(
                "2단계 힌트 (hint2)",
                value=str(prefill_hints.get("hint2", "")),
                height=80,
                placeholder="관련 화공안전 개념·원리 연결을 입력하세요",
            )
            hint3_input = st.text_area(
                "3단계 힌트 (hint3)",
                value=str(prefill_hints.get("hint3", "")),
                height=100,
                placeholder="정답 핵심 골자 힌트를 입력하세요",
            )
            submitted_hints = st.form_submit_button("💾 힌트 저장")

        if submitted_hints:
            manual_hints = {
                "hint1": hint1_input.strip(),
                "hint2": hint2_input.strip(),
                "hint3": hint3_input.strip(),
            }
            if not any(manual_hints.values()):
                st.warning("최소 1개 이상의 힌트를 입력해 주세요.")
            else:
                save_err = save_study_aid_to_db(supabase, card, "hints", manual_hints)
                st.session_state["hints_data"] = manual_hints
                st.session_state["hints_source"] = "manual"
                max_filled_lvl = max(
                    (lvl for lvl in (1, 2, 3) if manual_hints[f"hint{lvl}"]),
                    default=1,
                )
                st.session_state["hint_level"] = max(st.session_state["hint_level"], max_filled_lvl)
                st.session_state["edit_hints_open"] = False
                if save_err is None:
                    st.session_state["hints_save_success"] = True
                    st.session_state["db_save_warning"] = None
                else:
                    st.session_state["db_save_warning"] = save_err
                st.rerun()

    if st.session_state["edit_mnemonic_open"]:
        prefill_mnemonic = (
            mnemonic_data
            if (mnemonic_data and "error" not in mnemonic_data)
            else (saved_mnemonic or {})
        )
        prefill_points = prefill_mnemonic.get("key_points", [])
        if isinstance(prefill_points, list):
            prefill_points_text = "\n".join(str(p).strip() for p in prefill_points if str(p).strip())
        elif isinstance(prefill_points, str):
            prefill_points_text = prefill_points.strip()
        else:
            prefill_points_text = ""

        with st.form(key=f"manual_mnemonic_form_{card['id']}"):
            st.markdown("**✏️ 암기 비법 직접 입력 / 수정**")
            mnemonic_input = st.text_area(
                "암기 비법 · 두음법칙 (mnemonic)",
                value=str(prefill_mnemonic.get("mnemonic", "")),
                height=90,
                placeholder="앞글자 두음법칙이나 연상 문장을 입력하세요",
            )
            key_points_input = st.text_area(
                "핵심 포인트 (key_points · 한 줄에 하나씩 입력)",
                value=prefill_points_text,
                height=110,
                placeholder="핵심 포인트 1\n핵심 포인트 2\n핵심 포인트 3",
            )
            recall_input = st.text_area(
                "스스로 점검 질문 (recall_check)",
                value=str(prefill_mnemonic.get("recall_check", "")),
                height=80,
                placeholder="스스로 떠올려 볼 짧은 확인 질문을 입력하세요",
            )
            submitted_mnemonic = st.form_submit_button("💾 암기 비법 저장")

        if submitted_mnemonic:
            parsed_points = [
                re.sub(r"^\s*[-•·*]+\s*", "", line).strip()
                for line in key_points_input.splitlines()
                if line.strip()
            ]
            parsed_points = [p for p in parsed_points if p]
            manual_mnemonic = {
                "mnemonic": mnemonic_input.strip(),
                "key_points": parsed_points,
                "recall_check": recall_input.strip(),
            }
            if not (manual_mnemonic["mnemonic"] or manual_mnemonic["key_points"] or manual_mnemonic["recall_check"]):
                st.warning("최소 한 가지 항목 이상 입력해 주세요.")
            else:
                save_err = save_study_aid_to_db(supabase, card, "mnemonic", manual_mnemonic)
                st.session_state["mnemonic_data"] = manual_mnemonic
                st.session_state["mnemonic_source"] = "manual"
                st.session_state["show_mnemonic"] = True
                st.session_state["edit_mnemonic_open"] = False
                if save_err is None:
                    st.session_state["mnemonic_save_success"] = True
                    st.session_state["db_save_warning"] = None
                else:
                    st.session_state["db_save_warning"] = save_err
                st.rerun()

    # ==========================================================
    # 2) 조작 버튼 그룹 모음 (정답 보기 최상단 -> 이전/다음 -> 듣기 -> 학습 도우미 -> 판정)
    # ==========================================================
    with st.container(key="quiz_action_buttons"):
        # 1행: 정답 보기/숨기기 버튼 (최상단 핵심 학습 액션 — 전체 너비 슬레이트 블루 채움)
        if st.button(
            "정답 숨기기" if st.session_state["show_answer"] else "정답 보기",
            key="btn_toggle_answer",
            use_container_width=True,
        ):
            stop_playlist_autoplay()
            st.session_state["show_answer"] = not st.session_state["show_answer"]
            st.rerun()

        # 2행: 탐색 2열 가로 그룹 (단색 개나리색): [← 이전] [다음 →]
        col_prev, col_next = st.columns(2)
        with col_prev:
            if st.button("← 이전", key="btn_prev_card", disabled=(history_idx <= 0), use_container_width=True):
                stop_playlist_autoplay()
                new_idx = history_idx - 1
                st.session_state["history_index"] = new_idx
                st.session_state["current_card_id"] = history[new_idx]
                reset_card_view_state()
                save_study_session_to_db(supabase)
                st.rerun()
        with col_next:
            if st.button("다음 →", key="btn_next_card", use_container_width=True):
                advance_to_next_card(filtered_cards, pick_mode, card["id"], supabase=supabase)
                st.rerun()

        # 3행: 현재 문제 조합 듣기 + 화면 연동 (위치 교환 유지): [▶ 정답+힌트] (좌) | [▶ 정답+암기비법] (우)
        col_qa, col_qm = st.columns(2)
        with col_qa:
            if st.button("▶ 정답+힌트", key=f"btn_qa_tts_{card['id']}", use_container_width=True):
                if st.session_state.get("playlist_active"):
                    st.session_state["playlist_active"] = False
                    st.session_state["playlist_status"] = "stopped"
                    st.session_state["playlist_segment"] = "정지됨"
                st.session_state["show_answer"] = True
                current_h = (
                    st.session_state.get("hints_data")
                    if (
                        st.session_state.get("hints_data")
                        and "error" not in st.session_state.get("hints_data", {})
                    )
                    else saved_hints
                )
                if current_h and "error" not in current_h:
                    max_filled = max(
                        (lvl for lvl in (1, 2, 3) if str(current_h.get(f"hint{lvl}", "")).strip()),
                        default=0,
                    )
                    if max_filled > 0:
                        st.session_state["hints_data"] = current_h
                        if not st.session_state.get("hints_source"):
                            st.session_state["hints_source"] = "saved"
                        st.session_state["hint_level"] = max(
                            st.session_state["hint_level"], max_filled
                        )
                qa_segments = build_combo_tts_segments(
                    card=card,
                    mode=PLAYLIST_MODE_ANSWER_HINTS,
                    hints_data=current_h if (current_h and "error" not in current_h) else None,
                    include_question=True,
                    question_prefix="문제.",
                    status_prefix="▶ 정답+힌트",
                    final_pause_ms=0,
                )
                if qa_segments:
                    queue_auto_speak(qa_segments)
                st.rerun()
        with col_qm:
            if st.button("▶ 정답+암기비법", key=f"btn_qm_tts_{card['id']}", use_container_width=True):
                if st.session_state.get("playlist_active"):
                    st.session_state["playlist_active"] = False
                    st.session_state["playlist_status"] = "stopped"
                    st.session_state["playlist_segment"] = "정지됨"
                st.session_state["show_answer"] = True
                current_m = (
                    st.session_state.get("mnemonic_data")
                    if (
                        st.session_state.get("mnemonic_data")
                        and "error" not in st.session_state.get("mnemonic_data", {})
                    )
                    else None
                )
                if current_m is None:
                    if saved_mnemonic is not None:
                        st.session_state["mnemonic_data"] = saved_mnemonic
                        st.session_state["mnemonic_source"] = "saved"
                        current_m = saved_mnemonic
                    else:
                        with st.spinner("암기 비법을 불러오는 중..."):
                            result = call_gemini_study_aid(
                                "mnemonic", card["question"], card["answer"], card["deck_name"]
                            )
                        st.session_state["mnemonic_data"] = result
                        if "error" not in result:
                            st.session_state["mnemonic_source"] = "generated"
                            st.session_state["db_save_warning"] = save_study_aid_to_db(
                                supabase, card, "mnemonic", result
                            )
                            current_m = result

                st.session_state["show_mnemonic"] = True
                qm_segments = build_combo_tts_segments(
                    card=card,
                    mode=PLAYLIST_MODE_ANSWER_MNEMONIC,
                    mnemonic_data=current_m if (current_m and "error" not in current_m) else None,
                    include_question=True,
                    question_prefix="문제.",
                    status_prefix="▶ 정답+암기비법",
                    final_pause_ms=0,
                )
                if qm_segments:
                    queue_auto_speak(qm_segments)
                st.rerun()

        # 4행: 학습 도우미 2열 가로 그룹: [힌트 (x/3)] [암기 비법]
        hint_btn_label = (
            f"힌트 ({st.session_state['hint_level']}/3) · 저장"
            if saved_hints
            else f"힌트 ({st.session_state['hint_level']}/3)"
        )
        mnemonic_btn_label = "암기 비법 · 저장" if saved_mnemonic else "암기 비법"

        col_h, col_m = st.columns(2)
        with col_h:
            if st.button(hint_btn_label, key=f"btn_hint_{card['id']}", use_container_width=True):
                stop_playlist_autoplay()
                if st.session_state["hints_data"] is None or "error" in st.session_state["hints_data"]:
                    if saved_hints is not None:
                        st.session_state["hints_data"] = saved_hints
                        st.session_state["hints_source"] = "saved"
                    else:
                        with st.spinner("3단계 힌트를 생성하는 중..."):
                            result = call_gemini_study_aid(
                                "hints", card["question"], card["answer"], card["deck_name"]
                            )
                        st.session_state["hints_data"] = result
                        if "error" not in result:
                            st.session_state["hints_source"] = "generated"
                            st.session_state["db_save_warning"] = save_study_aid_to_db(
                                supabase, card, "hints", result
                            )
                if (
                    st.session_state["hints_data"]
                    and "error" not in st.session_state["hints_data"]
                    and st.session_state["hint_level"] < 3
                ):
                    st.session_state["hint_level"] += 1
                st.rerun()

        with col_m:
            if st.button(mnemonic_btn_label, key=f"btn_mnemonic_{card['id']}", use_container_width=True):
                stop_playlist_autoplay()
                if (
                    st.session_state["show_mnemonic"]
                    and st.session_state["mnemonic_data"]
                    and "error" not in st.session_state["mnemonic_data"]
                ):
                    st.session_state["show_mnemonic"] = False
                else:
                    if saved_mnemonic is not None:
                        st.session_state["mnemonic_data"] = saved_mnemonic
                        st.session_state["mnemonic_source"] = "saved"
                    else:
                        with st.spinner("암기 비법을 정리하는 중..."):
                            result = call_gemini_study_aid(
                                "mnemonic", card["question"], card["answer"], card["deck_name"]
                            )
                        st.session_state["mnemonic_data"] = result
                        if "error" not in result:
                            st.session_state["mnemonic_source"] = "generated"
                            st.session_state["db_save_warning"] = save_study_aid_to_db(
                                supabase, card, "mnemonic", result
                            )
                    st.session_state["show_mnemonic"] = True
                st.rerun()

        # 5행: 판정 2열 가로 그룹 (핵심 학습 액션): [✓ 정답] [✕ 오답]
        col_ok, col_no = st.columns(2)
        with col_ok:
            if st.button("✓ 정답", key="btn_mark_correct", use_container_width=True):
                used_hints = st.session_state["hint_level"]
                base_pts = {0: 10, 1: 8, 2: 6, 3: 4}.get(used_hints, 4)
                new_combo = st.session_state["combo"] + 1
                bonus = 5 if (new_combo > 0 and new_combo % 3 == 0) else 0
                st.session_state["score"] += base_pts + bonus
                st.session_state["combo"] = new_combo
                st.session_state["solved_count"] += 1
                st.session_state["correct_session"] += 1
                update_card_result(supabase, card, True)

                advance_to_next_card(filtered_cards, pick_mode, card["id"], supabase=supabase)
                st.rerun()

        with col_no:
            if st.button("✕ 오답", key="btn_mark_wrong", use_container_width=True):
                st.session_state["score"] = max(0, st.session_state["score"] - 2)
                st.session_state["combo"] = 0
                st.session_state["solved_count"] += 1
                update_card_result(supabase, card, False)

                advance_to_next_card(filtered_cards, pick_mode, card["id"], supabase=supabase)
                st.rerun()

    # 편집 · 관리 패널 (학습 설정과 동일 접이식 UX, 기본 접힘 — 열기/닫기 시 현재 문제·덱·TTS·세션 유지)
    manage_expanded = bool(
        st.session_state["edit_hints_open"]
        or st.session_state["edit_mnemonic_open"]
        or st.session_state["edit_card_open"]
        or st.session_state["delete_card_confirm_open"]
    )
    with st.expander("🛠️ 편집 · 관리", expanded=manage_expanded):
        with st.container(key="quiz_manage_buttons"):
            # 수정 2열 가로 그룹: [✎ 힌트 수정] [✎ 비법 수정]
            col_eh, col_em = st.columns(2)
            with col_eh:
                if st.button(
                    "✕ 힌트 닫기" if st.session_state["edit_hints_open"] else "✎ 힌트 수정",
                    key=f"toggle_edit_hints_{card['id']}",
                    use_container_width=True,
                ):
                    stop_playlist_autoplay()
                    st.session_state["edit_hints_open"] = not st.session_state["edit_hints_open"]
                    st.rerun()
            with col_em:
                if st.button(
                    "✕ 비법 닫기" if st.session_state["edit_mnemonic_open"] else "✎ 비법 수정",
                    key=f"toggle_edit_mnemonic_{card['id']}",
                    use_container_width=True,
                ):
                    stop_playlist_autoplay()
                    st.session_state["edit_mnemonic_open"] = not st.session_state["edit_mnemonic_open"]
                    st.rerun()

            # 삭제 2열 가로 그룹 (수정 행 바로 아래, 은은한 레드 톤 #DC2626/#BE123C): [− 힌트 삭제] [− 비법 삭제]
            has_deletable_hints = bool(saved_hints) or bool(
                hints_data and "error" not in hints_data and st.session_state["hint_level"] >= 1
            )
            has_deletable_mnemonic = bool(saved_mnemonic) or bool(
                st.session_state["show_mnemonic"] and mnemonic_data and "error" not in mnemonic_data
            )
            col_dh, col_dm = st.columns(2)
            with col_dh:
                if st.button(
                    "− 힌트 삭제",
                    key=f"del_hints_{card['id']}",
                    disabled=(not has_deletable_hints),
                    use_container_width=True,
                ):
                    stop_playlist_autoplay()
                    del_err = delete_study_aid_from_db(supabase, card, "hints")
                    st.session_state["hints_data"] = None
                    st.session_state["hints_source"] = None
                    st.session_state["hint_level"] = 0
                    st.session_state["edit_hints_open"] = False
                    if del_err is None:
                        st.session_state["hints_delete_success"] = True
                        st.session_state["db_save_warning"] = None
                    else:
                        st.session_state["db_save_warning"] = del_err
                    st.rerun()
            with col_dm:
                if st.button(
                    "− 비법 삭제",
                    key=f"del_mnemonic_{card['id']}",
                    disabled=(not has_deletable_mnemonic),
                    use_container_width=True,
                ):
                    stop_playlist_autoplay()
                    del_err = delete_study_aid_from_db(supabase, card, "mnemonic")
                    st.session_state["mnemonic_data"] = None
                    st.session_state["mnemonic_source"] = None
                    st.session_state["show_mnemonic"] = False
                    st.session_state["edit_mnemonic_open"] = False
                    if del_err is None:
                        st.session_state["mnemonic_delete_success"] = True
                        st.session_state["db_save_warning"] = None
                    else:
                        st.session_state["db_save_warning"] = del_err
                    st.rerun()

            # 현재 문제 관리 2열 가로 그룹: [✎ 문제 수정] [− 문제 삭제]
            col_ec, col_dc = st.columns(2)
            with col_ec:
                if st.button(
                    "✕ 수정 닫기" if st.session_state["edit_card_open"] else "✎ 문제 수정",
                    key=f"toggle_edit_card_{card['id']}",
                    use_container_width=True,
                ):
                    stop_playlist_autoplay()
                    st.session_state["edit_card_open"] = not st.session_state["edit_card_open"]
                    if st.session_state["edit_card_open"]:
                        st.session_state["delete_card_confirm_open"] = False
                    st.rerun()
            with col_dc:
                if st.button(
                    "✕ 삭제 취소" if st.session_state["delete_card_confirm_open"] else "− 문제 삭제",
                    key=f"toggle_del_card_{card['id']}",
                    use_container_width=True,
                ):
                    stop_playlist_autoplay()
                    st.session_state["delete_card_confirm_open"] = not st.session_state["delete_card_confirm_open"]
                    if st.session_state["delete_card_confirm_open"]:
                        st.session_state["edit_card_open"] = False
                    st.rerun()

    # 새 문제 추가 (접이식 관리 패널)
    with st.expander("➕ 새 문제 추가", expanded=False):
        with st.form("add_flashcard_form", clear_on_submit=True):
            existing_choices = ["(새 덱 이름 직접 입력)"] + deck_options
            default_idx = 0
            if st.session_state["active_decks"]:
                first_active = st.session_state["active_decks"][0]
                if first_active in deck_options:
                    default_idx = existing_choices.index(first_active)
            elif deck_options:
                default_idx = 1

            chosen_deck = st.selectbox(
                "기존 덱 선택",
                options=existing_choices,
                index=default_idx,
            )
            custom_deck = st.text_input(
                "새 덱 이름 직접 입력 (입력 시 우선 적용)",
                placeholder="새 덱 이름을 입력하거나 비워 두면 위 선택 덱 사용",
            )
            new_question = st.text_area(
                "문제 (question)",
                height=90,
                placeholder="추가할 문제를 입력하세요",
            )
            new_answer = st.text_area(
                "정답 (answer)",
                height=120,
                placeholder="추가할 정답을 입력하세요",
            )
            submitted_add = st.form_submit_button("💾 문제 추가")

        if submitted_add:
            target_deck = custom_deck.strip() or (
                "" if chosen_deck == "(새 덱 이름 직접 입력)" else chosen_deck
            )
            q_clean = new_question.strip()
            a_clean = new_answer.strip()
            if not target_deck or not q_clean or not a_clean:
                st.warning("덱 이름, 문제, 정답을 모두 입력해 주세요.")
            else:
                _, add_err = insert_flashcard_in_db(supabase, target_deck, q_clean, a_clean)
                if add_err:
                    st.error(add_err)
                else:
                    save_study_session_to_db(supabase)
                    st.session_state["card_crud_success"] = (
                        f"✅ 새 문제를 '{target_deck}' 덱에 추가했습니다."
                    )
                    st.session_state["card_crud_error"] = None
                    st.rerun()

    with st.expander("로그아웃 / 세션 초기화"):
        st.caption(
            "기본적으로 로그아웃해도 DB(`public.study_sessions`)의 학습 진행 상태는 유지되어 재로그인 시 자동 복원됩니다."
        )
        reset_db_session = st.checkbox(
            "DB에 저장된 학습 진행 상태도 함께 초기화",
            value=False,
            key="logout_reset_db_session",
        )
        if st.button("잠금 화면으로 나가기", use_container_width=True):
            session_key = st.session_state.get("session_key") or get_study_session_key()
            db_err = None
            if reset_db_session:
                db_err = delete_study_session_from_db(supabase, session_key)
            clear_browser_study_session()
            if db_err:
                st.session_state["session_sync_warning"] = db_err
            st.rerun()


if __name__ == "__main__":
    main()