"""Session settings and presentation for the filtered revenue target."""

import re
from decimal import Decimal

import streamlit as st

from dashboard import settings_client, target_client


def parse_target(raw):
    if re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]{1,2})?", raw):
        amount = Decimal(raw.replace(",", ""))
        if amount > 0:
            return amount
    return None


def persist(action):
    # Button callbacks run before widget creation, so successful loads can set widget keys.
    state = st.session_state
    pending = state.pop("confirm_settings", None)
    draft = (state.company, state.currency, state.target_input)
    raw = state.target_input.strip()
    target = parse_target(raw)
    name = state.company.strip()
    try:
        if action == "save":
            if not name or not name.isprintable() or len(name) > 60:
                state.notice = ("error", "Enter a company name of 1–60 printable characters.")
                return
            if raw and (target is None or target >= Decimal("1e18")):
                state.notice = ("error", "Use a positive target with up to 18 whole digits and two decimals, or clear it.")
                return
            profile = dict(company_name=name, currency=state.currency,
                           revenue_target=format(target, ".2f") if target is not None else None)
            result = settings_client.exchange(profile, replace=pending == ("save", draft))
            message = "Settings saved."
            if "recent_history" in state:
                refresh_history()
        else:
            result = settings_client.exchange()
            if result is None:
                state.notice = ("info", "No settings have been saved yet.")
                return
            loaded = (result["company_name"], result["currency"], result["revenue_target"] or "")
            if draft not in (("Retail Company", "PKR", ""), loaded) and pending != ("load", draft, result):
                state.confirm_settings = ("load", draft, result)
                state.notice = ("warning", "Load saved settings again to replace your current entries.")
                return
            state.company, state.currency, state.target_input = loaded
            message = "Settings loaded."
        state.notice = ("success", f"{message} Last saved: {result['updated_at']}")
    except settings_client.AlreadySaved:
        state.confirm_settings = ("save", draft)
        state.notice = ("warning", "A shared profile already exists. Click Save settings again to replace it.")
    except settings_client.Unavailable:
        message = ("Save could not be confirmed. Load saved settings to verify."
                   if action == "save" else "Could not load saved settings.")
        state.notice = ("error", f"{message} Your current entries are still available in this session.")


def persistence_controls():
    disabled = not settings_client.enabled()
    if disabled:
        st.caption("Session only. Connect the settings API to save or load.")
    else:
        st.caption("One shared profile. Each save retains company, currency and target in history.")
    st.button("Save settings", key="save_settings", on_click=persist, args=("save",),
              disabled=disabled, width="stretch")
    st.button("Load saved settings", key="load_settings", on_click=persist, args=("load",),
              disabled=disabled, width="stretch")
    notice = st.session_state.pop("notice", None)
    if notice:
        kind, message = notice
        {"info": st.info, "warning": st.warning, "error": st.error, "success": st.success}[kind](message)
    else:
        st.session_state.pop("confirm_settings", None)


def refresh_history():
    try:
        st.session_state.recent_history = settings_client.exchange(history=True)
    except settings_client.Unavailable:
        st.session_state.recent_history = None


def render_history():
    with st.expander("Recent settings history"):
        if not settings_client.enabled():
            st.caption("Connect the settings API to view history.")
            return
        st.button("Refresh history", key="refresh_history", on_click=refresh_history)
        if "recent_history" not in st.session_state:
            return
        rows = st.session_state.recent_history
        if rows is None:
            st.warning("Settings history is temporarily unavailable.")
        elif not rows:
            st.caption("No settings have been saved yet.")
        else:
            st.table([{"Saved at": row["saved_at"], "Company": row["company_name"],
                       "Currency": row["currency"],
                       "Target": format(Decimal(row["revenue_target"]), ",.2f")
                       if row["revenue_target"] else "—"} for row in rows])


def render_settings():
    with st.expander("Settings", icon=":material/settings:", expanded=True):
        company = st.text_input("Company name", "Retail Company", max_chars=60, key="company")
        currency = st.selectbox("Currency display", settings_client.CURRENCIES,
                                key="currency")
        st.caption("Currency changes display labels only. No currency conversion is performed.")
        raw = st.text_input("Revenue target", placeholder="e.g. 150,000.00",
                            max_chars=40, key="target_input").strip()
        st.caption("Optional · Applies to filtered sales.")
        target = parse_target(raw)
        if raw and target is None:
            st.warning("Enter a target greater than zero with up to two decimal places.")
        persistence_controls()
    render_history()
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
