
import streamlit as st
from pathlib import Path
import altair as alt

from app_model.db import connect_database
from app_model.records import get_all_records
from app_model.session import require_login

st.set_page_config(
    page_title="CoviScope | Dashboard",
    page_icon="📊",
    layout="wide"
)

require_login()

# Load dashboard CSS
css_path = Path(__file__).resolve().parent.parent / "assets" / "dashboard.css"

with open(css_path, encoding="utf-8") as file:
    st.markdown(
        f"<style>{file.read()}</style>",
        unsafe_allow_html=True
    )

# Dashboard heading
st.markdown(
    """
    <div class="dashboard-title">
        Global COVID-19 Overview
    </div>
    <div class="dashboard-subtitle">
        Explore global statistics and discover meaningful insights.
    </div>
    """,
    unsafe_allow_html=True
)

# Retrieve data from the database
conn = connect_database()
df = get_all_records(conn)
conn.close()

if df.empty:
    st.info("The database is empty. Run python load_data.py first.")
    st.stop()

# Global summary cards
st.subheader("Global statistics")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Cases", f"{df['cases'].sum():,.0f}")
c2.metric("Total Deaths", f"{df['deaths'].sum():,.0f}")
c3.metric("Active Cases", f"{df['active'].sum():,.0f}")
c4.metric("Countries & Territories", df["country"].nunique())

st.caption("Statistics are based on the stored dataset, not live figures.")

st.divider()

# Dashboard filters
text_columns = list(
    df.select_dtypes(exclude="number").columns
)

number_columns = [
    c for c in df.select_dtypes("number").columns
    if c != "row_id"
]

st.sidebar.divider()
st.sidebar.subheader("Dashboard Filters")

category = st.sidebar.selectbox(
    "Group by",
    text_columns,
    index=text_columns.index("continent")
)

value = st.sidebar.selectbox(
    "Measure",
    number_columns
)

choices = sorted(df[category].dropna().unique())

chosen = st.sidebar.multiselect(
    f"Select {category}",
    choices,
    default=choices
)

filtered_df = df[
    df[category].isin(chosen)
].dropna(subset=[value])

if filtered_df.empty:
    st.warning("No rows match these filters.")
    st.stop()

# Dynamic statistics
st.subheader("Filtered insights")

m1, m2, m3 = st.columns(3)

m1.metric("Records", f"{len(filtered_df):,}")
m2.metric(
    f"Average {value.title()}",
    f"{filtered_df[value].mean():,.2f}"
)
m3.metric(
    f"Highest {value.title()}",
    f"{filtered_df[value].max():,.0f}"
)

st.divider()

# Prepare chart data
counts = (
    filtered_df[category]
    .value_counts()
    .rename_axis(category)
    .reset_index(name="count")
)

averages = (
    filtered_df.groupby(category)[value]
    .mean()
    .reset_index()
)

# Charts
st.subheader("Data visualisation")

left, right = st.columns(2)

with left:
    st.markdown(f"#### Records by {category.title()}")

    bar_chart = alt.Chart(counts).mark_bar(
        color="#A855F7",
        opacity=1,
        cornerRadiusEnd=5
    ).encode(
        x=alt.X(
            f"{category}:N",
            sort="-y",
            title=category.title(),
            axis=alt.Axis(
                labelAngle=-30,
                grid=False
            )
        ),
        y=alt.Y(
            "count:Q",
            title="Records",
            scale=alt.Scale(zero=True),
            axis=alt.Axis(grid=True)
        ),
        tooltip=[category, "count"]
    ).properties(
        height=320
    ).configure_axis(
        labelColor="#D8C5E8",
        titleColor="#D8A1E9",
        gridColor="#49305F",
        gridOpacity=0.6
    ).configure_view(
        stroke=None
    )

    st.altair_chart(
        bar_chart,
        use_container_width=True,
        theme=None
    )

with right:
    st.markdown(
        f"#### Average {value.title()} by {category.title()}"
    )

    average_chart = alt.Chart(averages).mark_bar(
        color="#D946EF",
        opacity=1,
        cornerRadiusEnd=5
    ).encode(
        x=alt.X(
            f"{category}:N",
            sort="-y",
            title=category.title(),
            axis=alt.Axis(
                labelAngle=-30,
                grid=False
            )
        ),
        y=alt.Y(
            f"{value}:Q",
            title=f"Average {value}",
            scale=alt.Scale(zero=True),
            axis=alt.Axis(
                grid=True,
                format="~s"
            )
        ),
        tooltip=[category, value]
    ).properties(
        height=320
    ).configure_axis(
        labelColor="#D8C5E8",
        titleColor="#D8A1E9",
        gridColor="#49305F",
        gridOpacity=0.6
    ).configure_view(
        stroke=None
    )

    st.altair_chart(
        average_chart,
        use_container_width=True,
        theme=None
    )

st.divider()

# Distribution chart
st.subheader(f"{value.title()} distribution by {category}")

distribution = (
    filtered_df.groupby(category)[value]
    .sum()
    .reset_index()
)

donut_chart = alt.Chart(distribution).mark_arc(
    innerRadius=80,
    outerRadius=140
).encode(
    theta=alt.Theta(f"{value}:Q"),
    color=alt.Color(
        f"{category}:N",
        scale=alt.Scale(scheme="purples")
    ),
    tooltip=[category, value]
).properties(height=350)

st.altair_chart(
    donut_chart,
    use_container_width=True
)

# Individual records chart
st.divider()
st.subheader(f"{value.title()} by individual record")

st.line_chart(
    filtered_df[value].reset_index(drop=True),
    color="#A855F7"
)

st.caption(
    "This chart represents individual records, "
    "not changes over time."
)

st.divider()
st.caption("CoviScope | Global COVID-19 Analytics & Intelligence")
