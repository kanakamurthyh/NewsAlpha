"""Streamlit dashboard for NewsAlpha demo mode."""

from __future__ import annotations

import os


def main() -> None:
    import httpx
    import pandas as pd
    import streamlit as st

    st.set_page_config(page_title="NewsAlpha", layout="wide")
    st.title("NewsAlpha")
    st.caption("Decision-support and paper-trading demo. Synthetic data is clearly labelled.")

    api_url = os.getenv("NEWSALPHA_API_URL", "http://127.0.0.1:8000").rstrip("/")

    @st.cache_data(ttl=5, show_spinner=False)
    def fetch(path: str) -> dict[str, object]:
        response = httpx.get(f"{api_url}{path}", timeout=5.0)
        response.raise_for_status()
        return response.json()

    if st.button("Refresh"):
        st.cache_data.clear()
    try:
        signals_payload = fetch("/api/v1/signals")
        news_payload = fetch("/api/v1/news")
        announcements_payload = fetch("/api/v1/announcements")
    except (httpx.HTTPError, ValueError) as exc:
        st.error(f"NewsAlpha API is unavailable at {api_url}: {exc}")
        st.stop()

    recommendations = list(signals_payload.get("items", []))
    processed_stories = int(news_payload.get("total", 0)) + int(
        announcements_payload.get("total", 0)
    )

    active = [signal for signal in recommendations if signal["recommendation"] != "NO_TRADE"]
    confirmed = [signal for signal in active if not signal["rejection_reasons"]]
    rejected = [signal for signal in recommendations if signal["recommendation"] == "NO_TRADE"]
    cols = st.columns(4)
    cols[0].metric("Processed stories", processed_stories)
    cols[1].metric("Active signals", len(active))
    cols[2].metric("Confirmed signals", len(confirmed))
    cols[3].metric("Rejected signals", len(rejected))

    st.subheader("Signal Feed")
    rows = [
        {
            "Ticker": rec["ticker"],
            "Headline": rec["headline"],
            "Event": rec["event_type"],
            "Sentiment": rec["textual_signal"]["sentiment"],
            "Price confirmed": not rec["rejection_reasons"],
            "Recommendation": rec["recommendation"],
            "Confidence": rec["confidence"],
            "Reasons": "; ".join(rec["reasons"]),
            "Rejections": "; ".join(rec["rejection_reasons"]),
        }
        for rec in recommendations
    ]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    if not recommendations:
        st.info("No recommendations are currently available.")
        return
    ticker = st.selectbox("Ticker analysis", sorted({rec["ticker"] for rec in recommendations}))
    selected = [rec for rec in recommendations if rec["ticker"] == ticker]
    for rec in selected:
        st.markdown(f"**{rec['headline']}**")
        st.json(rec)


if __name__ == "__main__":
    main()
