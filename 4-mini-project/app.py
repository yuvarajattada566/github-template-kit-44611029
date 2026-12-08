import hashlib
import io
import os

import pandas as pd
import requests
import streamlit as st

from metrics import read_orders, score_orders
from writing import ROOT, build_report


def read_dataset(raw):
    dataset = pd.read_csv(io.BytesIO(raw))
    if dataset.empty:
        raise ValueError("The CSV must contain at least one data row.")
    dataset.columns = [str(column) for column in dataset.columns]
    for column in dataset.columns:
        values = dataset[column].dropna()
        if values.empty or pd.api.types.is_numeric_dtype(dataset[column]):
            continue
        name_tokens = "".join(
            character if character.isalnum() else " "
            for character in column.lower()
        ).split()
        looks_like_date = any(
            token in name_tokens for token in ("date", "datetime", "time", "timestamp"))
        text_values = values.astype(str).str.strip()
        has_date_markers = text_values.str.contains(
            r"[-/:]|(?<=\d)T(?=\d)", regex=True).mean() >= 0.8
        if not looks_like_date and not has_date_markers:
            continue
        parsed = pd.to_datetime(dataset[column], format="mixed", errors="coerce")
        if parsed.loc[values.index].notna().mean() >= 0.8:
            dataset[column] = parsed
    return dataset


def api_key():
    def usable(value):
        return value and value.strip() not in ("", "your_groq_api_key_here")

    key = os.getenv("GROQ_API_KEY")
    if usable(key):
        return key
    try:
        key = st.secrets.get("GROQ_API_KEY")
        if usable(key):
            return key
    except FileNotFoundError:
        pass
    path = ROOT / ".env"
    if path.exists():
        for line in path.read_text(encoding="utf8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "GROQ_API_KEY":
                candidate = value.strip().strip("\"'")
                if usable(candidate):
                    return candidate
    return None


st.set_page_config(page_title="Supplier Performance Evaluator", layout="wide")
st.title("Supplier Performance Evaluator")
st.caption("Explore any CSV locally. Supplier scoring and optional AI drafts require purchase-order data; use synthetic or public data for AI drafts.")
upload = st.file_uploader("Upload a CSV dataset", type="csv")
raw = upload.getvalue() if upload else (ROOT / "data/purchase_orders.csv").read_bytes()
if upload is None:
    st.caption("Showing the included synthetic sample.")
try:
    dataset = read_dataset(raw)
except (ValueError, UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
    st.error(f"Could not read the CSV dataset. {exc}")
    st.stop()
try:
    orders = read_orders(io.BytesIO(raw))
    scorecard_error = None
except (ValueError, UnicodeError) as exc:
    orders = None
    scorecard_error = str(exc)

with st.expander("Dataset explorer", expanded=True):
    st.caption("Filters and grouping apply to this view only; they do not change supplier scoring.")
    filtered = dataset.copy()
    date_columns = [
        column for column in dataset.columns
        if pd.api.types.is_datetime64_any_dtype(dataset[column])
    ]
    if date_columns:
        date_column = st.selectbox("Timeline column", date_columns, key="explorer_date_column")
        dates = dataset[date_column].dropna()
        minimum_date = dates.min().date()
        maximum_date = dates.max().date()
        date_range = st.date_input(
            "Timeline range",
            value=(minimum_date, maximum_date),
            min_value=minimum_date,
            max_value=maximum_date,
            key="explorer_date_range",
        )
        if isinstance(date_range, tuple) and len(date_range) == 2:
            start_date, end_date = date_range
        elif isinstance(date_range, tuple) and len(date_range) == 1:
            start_date = end_date = date_range[0]
        elif date_range:
            start_date = end_date = date_range
        else:
            start_date = end_date = None
        if start_date is not None:
            filtered = filtered[
                filtered[date_column].dt.date.between(start_date, end_date)
            ]
    else:
        st.info("No date-like column was detected, so timeline filtering is unavailable for this file.")

    filter_columns = [column for column in dataset.columns if column not in date_columns]
    if filter_columns:
        filter_column = st.selectbox(
            "Filter column", ["No additional filter", *filter_columns], key="explorer_filter_column")
        if filter_column != "No additional filter":
            values = filtered[filter_column]
            unique_count = values.nunique(dropna=True)
            if pd.api.types.is_numeric_dtype(values) and unique_count > 100:
                minimum = values.min()
                maximum = values.max()
                if pd.api.types.is_integer_dtype(values.dtype):
                    minimum, maximum = int(minimum), int(maximum)
                else:
                    minimum, maximum = float(minimum), float(maximum)
                numeric_mask = pd.Series(True, index=filtered.index)
                if minimum < maximum:
                    value_range = st.slider(
                        f"Range for {filter_column}",
                        min_value=minimum,
                        max_value=maximum,
                        value=(minimum, maximum),
                        key="explorer_numeric_range",
                    )
                    numeric_mask = filtered[filter_column].between(*value_range)
                if filtered[filter_column].isna().any() and st.checkbox(
                        "Include missing values", value=True, key="explorer_include_numeric_missing"):
                    numeric_mask |= filtered[filter_column].isna()
                filtered = filtered[numeric_mask]
            elif unique_count <= 100:
                options = sorted(values.dropna().unique().tolist(), key=str)
                selected_values = st.multiselect(
                    f"Values for {filter_column}",
                    options,
                    default=options,
                    key="explorer_category_values",
                )
                include_missing = not values.isna().any() or st.checkbox(
                    "Include missing values", value=True, key="explorer_include_category_missing")
                mask = filtered[filter_column].isin(selected_values)
                if include_missing:
                    mask |= filtered[filter_column].isna()
                filtered = filtered[mask]
            else:
                query = st.text_input(f"Search {filter_column}", key="explorer_text_query")
                if query:
                    mask = filtered[filter_column].astype("string").str.contains(
                        query, case=False, regex=False, na=False)
                    filtered = filtered[mask]

    view = st.radio("View", ["Rows", "Grouped summary"], horizontal=True, key="explorer_view")
    if view == "Grouped summary":
        group_columns = st.multiselect(
            "Group by columns", list(filtered.columns), key="explorer_group_columns")
        if group_columns:
            numeric_columns = [
                column for column in filtered.select_dtypes(include="number").columns
                if column not in group_columns
            ]
            summary_columns = st.multiselect(
                "Numeric columns to summarize",
                numeric_columns,
                default=numeric_columns,
                key="explorer_summary_columns",
            )
            aggregation = st.selectbox(
                "Summary method", ["sum", "mean", "min", "max"], key="explorer_aggregation")
            grouped = filtered.groupby(group_columns, dropna=False, sort=False)
            row_count_column = "record_count"
            while row_count_column in filtered.columns:
                row_count_column += "_"
            summary = grouped.size().rename(row_count_column).to_frame()
            if summary_columns:
                summary = grouped[summary_columns].agg(aggregation).join(summary)
            preview = summary.reset_index()
        else:
            st.info("Choose at least one column to group the dataset.")
            preview = filtered
    else:
        preview = filtered

    sort_column = st.selectbox("Sort by", list(preview.columns), key="explorer_sort_column")
    sort_direction = st.radio(
        "Sort order", ["Ascending", "Descending"], horizontal=True, key="explorer_sort_direction")
    st.caption(f"Showing {len(filtered)} of {len(dataset)} rows after filtering.")
    st.dataframe(preview.sort_values(
        sort_column, ascending=sort_direction == "Ascending", kind="stable", na_position="last"))

if orders is None:
    st.info(
        "Supplier scoring and AI reviews are available only for purchase-order CSVs with the required columns. "
        f"This upload remains available in the data explorer. Validation detail: {scorecard_error}"
    )
else:
    quarter = st.selectbox(
        "Order quarter", sorted(orders.order_date.dt.to_period("Q").astype(str).unique(), reverse=True))
    scores = score_orders(orders, quarter)
    st.subheader("Supplier scorecard")
    st.markdown("**Score = 45% delivery + 35% quality + 20% cost**")
    st.caption("Delivery = on-time % of orders received or due by quarter end. Quality = 100 − rejected % of received units. Cost = 100 × (highest supplier mean price − supplier mean price) / range of supplier mean prices. Equal prices receive 100. Missing delivery or quality evidence leaves a supplier unranked.")
    st.dataframe(scores.round(2))
    st.bar_chart(scores[["delivery_pct","cost_pct"]].assign(quality_pct=100-scores.reject_pct), stack=False)
    st.subheader("Quarterly review")
    st.caption("Generate sends anonymized supplier-level metrics to Groq. Review drafts before sharing.")
    signature = (hashlib.sha256(raw).hexdigest(), quarter)
    if st.button("Generate review drafts"):
        key = api_key()
        if not key:
            st.warning("Add GROQ_API_KEY to Streamlit Secrets or the local .env file to generate drafts.")
        else:
            try:
                with st.spinner("Writing quarterly reviews…"):
                    st.session_state.report = (signature, build_report(scores, quarter, key))
            except requests.RequestException as exc:
                status = exc.response.status_code if exc.response is not None else "connection error"
                st.error(f"Groq request failed ({status}). Check credentials, quota and connectivity, then retry.")
            except ValueError as exc:
                st.error(str(exc))
    if st.session_state.get("report", (None,))[0] == signature:
        reviews, email, summary = st.session_state.report[1]
        st.write(summary)
        st.text(reviews)
        st.download_button("Download review notes", f"{quarter}\n\n{summary}\n\n{reviews}", f"reviews-{quarter}.txt")
        if email:
            st.text(email)
            st.download_button("Download email draft", email, f"email-{quarter}.txt")
        else:
            st.info("There is no ranked supplier for an improvement email.")
