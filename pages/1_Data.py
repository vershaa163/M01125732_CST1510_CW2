
import streamlit as st
from pathlib import Path

from app_model.db import connect_database
from app_model.records import (
    count_records,
    get_all_records,
    get_columns,
    search_records
)
from app_model.session import require_login

st.set_page_config(
    page_title="CoviScope | Explore Data",
    page_icon="🌍",
    layout="wide"
)

require_login()

# Load Data page CSS
css_path = Path(__file__).resolve().parent.parent / "Assets" / "data.css"

with open(css_path, encoding="utf-8") as file:
    st.markdown(
        f"<style>{file.read()}</style>",
        unsafe_allow_html=True
    )

# Page heading
st.markdown(
    """
    <div class="data-title">
        Explore COVID-19 Data
    </div>
    <div class="data-subtitle">
        Browse, search and analyse global COVID-19 records.
    </div>
    """,
    unsafe_allow_html=True
)

# Retrieve records
conn = connect_database()

try:
    df = get_all_records(conn)
    total_records = count_records(conn)
    columns = get_columns(conn)

except Exception:
    conn.close()
    st.info(
        "The database has no data yet. "
        "Run python load_data.py first."
    )
    st.stop()

# Search and sorting controls
st.subheader("Search and filter")

with st.container(border=True):

    left, right = st.columns([1, 2])

    search_column = left.selectbox(
        "Search in column",
        columns,
        index=columns.index("country"),
        format_func=lambda c: c.replace("_", " ").title()
    )

    search_text = right.text_input(
        "Search records",
        placeholder="Enter a country, continent or keyword..."
    )

    if search_text:
        df = search_records(
            conn,
            search_column,
            search_text.strip()
        )

    sort_left, sort_right = st.columns(2)

    sort_column = sort_left.selectbox(
        "Sort by",
        list(df.columns),
        index=list(df.columns).index("cases"),
        format_func=lambda c: c.replace("_", " ").title()
    )

    sort_order = sort_right.selectbox(
        "Sort order",
        ["Largest first", "Smallest first"]
    )

    df = df.sort_values(
        sort_column,
        ascending=(sort_order == "Smallest first")
    )

conn.close()

# Summary metric cards
st.write("")

c1, c2, c3 = st.columns(3)

c1.metric(
    "Total Records",
    f"{total_records:,}"
)

c2.metric(
    "Matching Records",
    f"{len(df):,}"
)

c3.metric(
    "Matching Continents",
    df["continent"].replace("", None).nunique()
)

st.divider()

# Dataset heading and download button
left, right = st.columns([3, 1])

with left:
    st.subheader("Dataset records")
    st.caption(
        f"Showing {len(df):,} of {total_records:,} records"
    )

with right:
    st.download_button(
        label="⬇ Download CSV",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name="coviscope_data.csv",
        mime="text/csv",
        use_container_width=True
    )

# Display the data table
if df.empty:
    st.warning("No records match your search.")

else:
    st.dataframe(
        df,
        hide_index=True,
        use_container_width=True,
        height=500,
        column_config={
            "row_id": st.column_config.NumberColumn(
                "ID",
                format="%d"
            ),
            "country": st.column_config.TextColumn(
                "Country"
            ),
            "continent": st.column_config.TextColumn(
                "Continent"
            ),
            "cases": st.column_config.NumberColumn(
                "Total Cases",
                format="localized"
            ),
            "deaths": st.column_config.NumberColumn(
                "Total Deaths",
                format="localized"
            ),
            "population": st.column_config.NumberColumn(
                "Population",
                format="localized"
            ),
            "active": st.column_config.NumberColumn(
                "Active Cases",
                format="localized"
            )
        }
    )

# Footer
st.divider()

st.markdown(
    """
    <div class="data-footer">
        CoviScope | Global COVID-19 Analytics & Intelligence
    </div>
    """,
    unsafe_allow_html=True
)
