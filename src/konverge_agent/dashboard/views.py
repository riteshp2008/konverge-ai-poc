"""One render function per dashboard tab. Views only display; the client fetches."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from konverge_agent.dashboard.client import AgentApiClient

BAR_COLOR = "#3b6fd8"  # single series -> one hue, no legend
OUTCOME_LABELS = {
    "answered": "✅ answered",
    "out_of_scope": "↪️ out of scope",
    "blocked_input": "🛡️ blocked (input)",
    "blocked_output": "🛡️ blocked (output)",
    "error": "⚠️ error",
}


def render_chat(client: AgentApiClient) -> None:
    st.caption("Ask about an entity's closest parent, ultimate parent or profile.")
    history: list[dict[str, Any]] = st.session_state.setdefault("history", [])
    for turn in history:
        _render_turn(turn)
    if question := st.chat_input("e.g. Who is the parent of iShares Core S&P 500 ETF?"):
        with st.spinner("Thinking…"):
            response = client.ask(question)
        turn = {"question": question, "response": response}
        history.append(turn)
        _render_turn(turn)


def _render_turn(turn: dict[str, Any]) -> None:
    response = turn["response"]
    with st.chat_message("user"):
        st.write(turn["question"])
    with st.chat_message("assistant"):
        st.write(response["answer"])
        details = [
            OUTCOME_LABELS.get(response["outcome"], response["outcome"]),
            f"skill: `{response['skill'] or '—'}`",
            f"tools: `{', '.join(response['tools_used']) or '—'}`",
            f"{response['latency_ms']:.0f} ms",
        ]
        if response["guardrail"]:
            details.append(f"guardrail: `{response['guardrail']}`")
        st.caption(" · ".join(details))


def render_monitoring(client: AgentApiClient) -> None:
    data = client.metrics(recent=100)
    summary, recent = data["summary"], data["recent"]
    total = summary["total_requests"]
    outcomes: dict[str, int] = summary["outcomes"]
    blocked = outcomes.get("blocked_input", 0) + outcomes.get("blocked_output", 0)

    cols = st.columns(4)
    cols[0].metric("Requests", total)
    cols[1].metric("Answered", f"{_pct(outcomes.get('answered', 0), total)}")
    cols[2].metric("Blocked by guardrails", blocked)
    cols[3].metric("p95 latency", f"{summary['p95_latency_ms']:.0f} ms")

    if total == 0:
        st.info("No traffic yet - ask something in the Chat tab.")
        return

    left, right = st.columns(2)
    with left:
        _bar("Outcomes", {OUTCOME_LABELS.get(k, k): v for k, v in outcomes.items()})
        _bar("Guardrails triggered", summary["guardrails_triggered"])
    with right:
        _bar("Skills used", summary["skills"])
        _bar("Tool calls", summary["tools"])

    st.subheader("Recent interactions")
    frame = pd.DataFrame(recent)
    frame["tools_used"] = frame["tools_used"].map(", ".join)
    st.dataframe(
        frame[
            ["timestamp", "question", "outcome", "skill", "tools_used", "guardrail", "latency_ms"]
        ],
        hide_index=True,
    )


def render_skills(client: AgentApiClient) -> None:
    for skill in client.skills():
        with st.expander(f"**{skill['name']}** - {skill['description']}"):
            st.markdown("**Tools:** " + ", ".join(f"`{t}`" for t in skill["tools"]))
            st.markdown("**Examples**\n" + "\n".join(f"- {e}" for e in skill["examples"]))
            st.markdown(
                "**Acceptance criteria**\n"
                + "\n".join(f"- {c}" for c in skill["acceptance_criteria"])
            )


def render_data(client: AgentApiClient) -> None:
    st.dataframe(pd.DataFrame(client.entities()), hide_index=True)


def _bar(title: str, counts: dict[str, int]) -> None:
    st.markdown(f"**{title}**")
    if not counts:
        st.caption("None yet.")
        return
    series = pd.Series(counts, name="count").sort_values()
    st.bar_chart(series, horizontal=True, color=BAR_COLOR, height=40 + 36 * len(series))


def _pct(part: int, whole: int) -> str:
    return f"{part / whole:.0%}" if whole else "—"
