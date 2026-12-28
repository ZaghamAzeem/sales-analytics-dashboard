from pathlib import Path

import streamlit as st

from dashboard.processing.sales import calculate_revenue
from dashboard.validation.sales import validate_sales

SAMPLE = Path(__file__).resolve().parents[2] / "data" / "sales.csv"


def reset_filters():
    for key in ("products", "period", "page"):
        st.session_state.pop(key, None)


def clear_data():
    reset_filters()
    st.session_state.pop("lines", None)
    st.session_state.sample = False


def load_sample():
    clear_data()
    st.session_state.sample = True
    st.session_state.version += 1


def render_upload():
    state = st.session_state
    state.setdefault("version", 0)
    state.setdefault("sample", False)
    st.subheader("Sales data")
    file = st.file_uploader("Sales CSV", type=["csv"], key=f"csv_{state.version}",
                            on_change=clear_data, label_visibility="collapsed")
    if state.sample:
        st.button("Clear sample", on_click=clear_data, width="stretch")
    else:
        st.button("Load sample data", on_click=load_sample, icon=":material/dataset:",
                  width="stretch", type="primary")
    with st.expander("CSV format"):
        st.caption("Use either header in a UTF-8 CSV up to 10 MiB.")
        st.code("transaction_id,date,product,quantity,unit_price", language="text")
        st.code("Date,Product,Quantity,Unit Price", language="text")
        st.caption("Use YYYY-MM-DD, positive whole quantities and nonnegative prices "
                   "with at most two decimal places. Extra columns are omitted.")
    if not state.sample and file is None:
        return None
    if "lines" not in state:
        try:
            content = SAMPLE.read_bytes() if state.sample else file.getvalue()
            state.lines = calculate_revenue(validate_sales(content))
        except ValueError as error:
            st.error("Check your CSV and upload a corrected file.")
            st.text(str(error))
            return None
        except OSError:
            st.error("Sample unavailable. Upload a CSV to continue.")
            return None
    return state.lines
