"""Session settings and presentation for the filtered revenue target."""

import re
from decimal import Decimal

import streamlit as st

from dashboard import target_client


def render_settings():
    with st.expander("Settings", icon=":material/settings:", expanded=True):
        company = st.text_input("Company name", "Retail Company", max_chars=60, key="company")
        currency = st.selectbox("Currency display", ["PKR", "USD", "EUR", "GBP", "AED", "INR"],
                                key="currency")
        st.caption("Currency changes display labels only. No currency conversion is performed.")
        raw = st.text_input("Revenue target", placeholder="e.g. 150,000.00",
                            max_chars=40, key="target_input").strip()
        st.caption("Optional · Applies to filtered sales. Settings last for this session.")
        target = None
        if raw:
            if re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]{1,2})?", raw):
                target = Decimal(raw.replace(",", ""))
            if not target or target <= 0:
                st.warning("Enter a target greater than zero with up to two decimal places.")
                target = None
    return company.strip() or "Retail Company", currency, target


def show_target(actual, target, currency):
    result, fallback = target_client.analyze(actual, target)
    if fallback:
        st.warning("The revenue API could not provide a result. This target was calculated locally.")
    with st.container(border=True):
        title, status = st.columns([3, 1])
        title.markdown("**Revenue performance**")
        if result.status == "below_target":
            status.badge("Below target", color="orange")
        else:
            status.badge("Target achieved", icon=":material/check_circle:", color="green")

        percent = result.achievement_percent
        st.progress(float(min(percent, 100) / 100), text=f"**{percent:,.2f}%** achieved")
        amounts = [
            ("Revenue target", target),
            ("Remaining target", result.remaining),
            ("Exceeded by", result.exceeded_by),
        ]
        for col, (label, amount) in zip(st.columns(3), amounts):
            col.caption(label)
            col.markdown(f"**{currency} {amount:,.2f}**")
