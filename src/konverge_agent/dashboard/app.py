"""Streamlit dashboard entry point.

Run with: ``streamlit run src/konverge_agent/dashboard/app.py``
"""

from __future__ import annotations

import streamlit as st

from konverge_agent.config import get_settings
from konverge_agent.dashboard.client import AgentApiClient, ApiError
from konverge_agent.dashboard.views import (
    render_chat,
    render_data,
    render_monitoring,
    render_skills,
)


def main() -> None:
    st.set_page_config(page_title="Konverge Skill Agent", page_icon="🏢", layout="wide")
    st.title("Konverge Skill Agent")
    settings = get_settings()
    api_key = settings.api_key.get_secret_value() if settings.api_key else None
    client = AgentApiClient(settings.api_base_url, api_key=api_key)

    try:
        health = client.health()
    except ApiError as exc:
        st.error(f"API unavailable: {exc}")
        st.stop()
    st.caption(
        f"Model `{health['model_id']}` · {health['skills']} skills · {health['entities']} entities"
    )

    tabs = st.tabs(["💬 Chat", "📈 Monitoring", "🧩 Skills", "🗂️ Data"])
    renderers = (render_chat, render_monitoring, render_skills, render_data)
    for tab, render in zip(tabs, renderers, strict=True):
        with tab:
            try:
                render(client)
            except ApiError as exc:
                st.error(str(exc))


main()
