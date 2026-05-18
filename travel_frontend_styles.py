from __future__ import annotations

from html import escape
import re


TRAVEL_ADVISOR_CHAT_KEY = "travel-advisor-chat"
TRAVEL_ADVISOR_CHAT_HEIGHT = 560
_SCROLLBAR_WIDTH_DESKTOP = 16
_SCROLLBAR_WIDTH_MOBILE = 12


def _to_streamlit_key_class(key: str) -> str:
    normalized_key = re.sub(r"[^a-zA-Z0-9_-]", "-", key.strip())
    return f"st-key-{normalized_key}"


def build_travel_advisor_scroll_css(chat_key: str) -> str:
    chat_key_class = _to_streamlit_key_class(chat_key)
    wrapper_selector = (
        'div[data-testid="stVerticalBlockBorderWrapper"]'
        f':has(> div[data-testid="stVerticalBlock"].{chat_key_class})'
    )
    content_selector = f'div[data-testid="stVerticalBlock"].{chat_key_class}'

    return f"""
<style>
{wrapper_selector} {{
    scrollbar-width: auto;
    scrollbar-color: #ff6b6b #e9edf5;
    scrollbar-gutter: stable;
    overscroll-behavior: contain;
    scroll-behavior: smooth;
    padding-right: 0.1rem;
    border-radius: 1rem;
}}

{wrapper_selector}::-webkit-scrollbar {{
    width: {_SCROLLBAR_WIDTH_DESKTOP}px;
}}

{wrapper_selector}::-webkit-scrollbar-track {{
    background: #e9edf5;
    border-radius: 999px;
    border: 4px solid transparent;
    background-clip: padding-box;
}}

{wrapper_selector}::-webkit-scrollbar-thumb {{
    background: linear-gradient(180deg, #ff8a7a 0%, #ff6b6b 100%);
    border-radius: 999px;
    border: 3px solid transparent;
    background-clip: padding-box;
    min-height: 56px;
}}

{wrapper_selector}::-webkit-scrollbar-thumb:hover {{
    background: linear-gradient(180deg, #ff7a68 0%, #ff5252 100%);
    background-clip: padding-box;
}}

{content_selector} {{
    padding-right: 0.35rem;
    padding-bottom: 0.5rem;
}}

@media (max-width: 768px) {{
    {wrapper_selector}::-webkit-scrollbar {{
        width: {_SCROLLBAR_WIDTH_MOBILE}px;
    }}

    {content_selector} {{
        padding-right: 0.2rem;
    }}
}}
</style>
""".strip()


def build_sidebar_profile_card(user_id: str, level: str, preference: str) -> str:
    safe_user_id = escape(user_id or "User")
    safe_level = escape(level or "普通游客")
    safe_preference = escape(preference or "旅行偏好")

    return f"""
<style>
.sidebar-profile-card {{
    display: flex;
    align-items: center;
    gap: 0.7rem;
    padding: 0.85rem 0.8rem;
    margin: 0.2rem 0 0.85rem;
    border: 1px solid #e3e8f2;
    border-left: 4px solid #ff6b6b;
    border-radius: 0.75rem;
    background: #ffffff;
    box-shadow: 0 8px 24px rgba(29, 39, 59, 0.06);
}}

.sidebar-profile-icon {{
    width: 2.3rem;
    height: 2.3rem;
    flex: 0 0 2.3rem;
    display: grid;
    place-items: center;
    border-radius: 50%;
    color: #ff5c5c;
    background: #fff0f0;
    font-size: 1.25rem;
    line-height: 1;
}}

.sidebar-profile-main {{
    flex: 1 1 auto;
    min-width: 0;
}}

.sidebar-profile-name {{
    color: #1f2937;
    font-size: 1.02rem;
    font-weight: 700;
    line-height: 1.25;
    overflow-wrap: anywhere;
}}

.sidebar-profile-meta {{
    display: flex;
    flex-wrap: nowrap;
    gap: 0.28rem;
    margin-top: 0.42rem;
    min-width: 0;
}}

.sidebar-profile-pill {{
    display: inline-flex;
    align-items: center;
    flex: 0 0 auto;
    max-width: none;
    padding: 0.14rem 0.42rem;
    border-radius: 999px;
    background: #f4f6fb;
    color: #667085;
    font-size: 0.76rem;
    line-height: 1.35;
    white-space: nowrap;
}}
</style>
<div class="sidebar-profile-card">
    <div class="sidebar-profile-icon" aria-hidden="true">✈</div>
    <div class="sidebar-profile-main">
        <div class="sidebar-profile-name">{safe_user_id}</div>
        <div class="sidebar-profile-meta">
            <span class="sidebar-profile-pill">{safe_level}</span>
            <span class="sidebar-profile-pill">{safe_preference}</span>
        </div>
    </div>
</div>
""".strip()
