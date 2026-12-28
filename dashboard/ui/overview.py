import streamlit as st

from dashboard.processing import sales
from dashboard.ui.charts import chart
from dashboard.ui.upload import render_upload, reset_filters


def reset_page():
    st.session_state.pop("page", None)


def filters(lines):
    st.divider()
    st.subheader("Filters")
    products = st.multiselect("Products", sorted(lines["product"].unique()),
                              placeholder="All products", key="products", on_change=reset_page)
    low, high = lines.date.min(), lines.date.max()
    dates = st.date_input("Date range", (low, high), min_value=low, max_value=high,
                          key="period", on_change=reset_page)
    st.button("Reset filters", on_click=reset_filters, width="stretch")
    if len(dates) != 2 or dates[0] > dates[1]:
        return None
    return sales.filter_sales(lines, products, *dates)


def show_metrics(rows, products, currency):
    leaders = sales.top_products(products)
    cards = [
        ("Total revenue", f"{currency} {sales.total_revenue(rows):,.2f}", "payments"),
        ("Total units sold", f"{sales.total_units_sold(rows):,}", "inventory_2"),
        ("Total transactions", f"{sales.transaction_count(rows):,}", "receipt_long"),
        ("Top product by revenue", ", ".join(leaders) or "—", "emoji_events"),
    ]
    for col, (label, value, icon) in zip(st.columns(4), cards):
        with col.container(border=True):
            st.metric(f":green[:material/{icon}:]  {label}", value)
    if leaders:
        st.caption(f"Leading revenue · {currency} {products[leaders[0]]:,.2f}" +
                   (" per product" if len(leaders) > 1 else ""))


def show_charts(rows, products, currency):
    left, right = st.columns(2)
    with left.container(border=True):
        st.subheader("Revenue by product")
        st.caption(f"{currency}  ·  Highest revenue first")
        offset = 0
        if len(products) > 20:
            page = st.number_input("Product page", 1, (len(products)+19)//20, key="page")
            offset = (page - 1) * 20
        selection = dict(list(products.items())[offset:offset+20])
        st.image(chart(selection), width=870)
    with right.container(border=True):
        st.subheader("Daily revenue")
        st.caption(f"{currency}  ·  Sales by business date")
        st.image(chart(sales.daily_revenue(rows), daily=True), width=870)


def show_records(rows, currency):
    table = sales.records(rows)
    with st.container(border=True):
        heading, action = st.columns([2, 1])
        heading.subheader(f"Sales records · {len(table):,}")
        action.download_button("Download CSV", sales.export_csv(table), "filtered_sales.csv",
                               "text/csv", icon=":material/download:", type="primary",
                               on_click="ignore", width="stretch", disabled=table.empty,
                               help="Includes filtered rows only. Formula-like text is prefixed "
                                    "with an apostrophe for spreadsheet safety.")
        if not table.empty:
            labels = {"transaction_id": "Transaction ID", "date": "Date", "product": "Product",
                      "quantity": "Quantity", "unit_price": f"Unit price ({currency})",
                      "revenue": f"Revenue ({currency})"}
            st.dataframe(table.rename(columns=labels), hide_index=True, width="stretch")


def render_dashboard():
    st.set_page_config(page_title="Sales Analytics Dashboard", page_icon=":material/monitoring:",
                       layout="wide", initial_sidebar_state="expanded")
    st.html("""<style>
    .stMainBlockContainer {padding-top:3.8rem;max-width:1560px}
    [data-testid="stVerticalBlockBorderWrapper"] {background:white;border-radius:16px;
      box-shadow:0 3px 12px #15345606}
    [data-testid="stMetricValue"] div {font-size:clamp(1.15rem,1.65vw,2rem);
      font-weight:650;white-space:normal;overflow-wrap:anywhere}
    h1,h3 {letter-spacing:-.035em}
    </style>""")
    with st.sidebar:
        st.badge("Retail analytics", icon=":material/monitoring:", color="green")
        lines = render_upload()
        rows = filters(lines) if lines is not None else None
        st.divider()
        with st.expander("Settings", icon=":material/settings:"):
            company = st.text_input("Company name", "Retail Company", max_chars=60)
            currency = st.selectbox("Currency display", ["PKR", "USD", "EUR", "GBP", "AED", "INR"],
                                    help="Changes labels only. No exchange rates are applied.")
    st.subheader(company.strip() or "Retail Company", anchor=False)
    st.title("Sales Analytics Dashboard")
    if lines is None:
        with st.container(border=True):
            st.subheader("Explore your sales")
            st.write("Upload a CSV in the sidebar or try four fictional sales from a Pakistani "
                     "electronics retailer. Choose products and dates to compare revenue.")
            st.code("Date,Product,Quantity,Unit Price\n2026-12-01,Keyboard,5,2500", language="text")
        return
    if rows is None:
        st.info("Choose both a start and an end date in chronological order.")
        return
    start, end = st.session_state.period
    source = "Fictional sample" if st.session_state.sample else "Uploaded CSV"
    st.caption(f"{source}   /   {start:%d %b %Y} – {end:%d %b %Y}   /   "
               f"{len(rows):,} of {len(lines):,} records")
    if st.session_state.sample and currency != "PKR":
        st.caption(f"Sample prices are in PKR. {currency} changes the label only, without conversion.")
    products = sales.revenue_by_product(rows)
    show_metrics(rows, products, currency)
    if rows.empty:
        st.info("No sales match this selection. Widen the date range or reset the filters.")
    else:
        show_charts(rows, products, currency)
    show_records(rows, currency)
