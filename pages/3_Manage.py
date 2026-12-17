
import pandas as pd
import streamlit as st
from pathlib import Path

from app_model.db import connect_database
from app_model.records import (
    add_record,
    delete_record,
    get_all_records,
    get_columns,
    update_record,
    DuplicateCountryError
)
from app_model.session import require_login

st.set_page_config(
    page_title="CoviScope | Manage Records",
    page_icon="⚙️",
    layout="wide"
)

require_login()

# Load Manage page CSS
css_path = Path(__file__).resolve().parent.parent / "assets" / "manage.css"

with open(css_path, encoding="utf-8") as file:
    st.markdown(
        f"<style>{file.read()}</style>",
        unsafe_allow_html=True
    )

# Page heading
st.markdown(
    """
    <div class="manage-title">
        Manage Records
    </div>
    <div class="manage-subtitle">
        Maintain and update your global COVID-19 dataset.
    </div>
    """,
    unsafe_allow_html=True
)

# Retrieve database records
conn = connect_database()

try:
    df = get_all_records(conn)
    columns = get_columns(conn)

except Exception:
    conn.close()
    st.info(
        "The database has not been initialised. "
        "Run python load_data.py first."
    )
    st.stop()

# Identify numerical columns
numeric_columns = [
    "cases",
    "deaths",
    "population",
    "active"
]

is_number = {
    c: c in numeric_columns
    or pd.api.types.is_numeric_dtype(df[c])
    for c in columns
}

# Readable column labels
labels = {
    "country": "Country",
    "continent": "Continent",
    "cases": "Total Cases",
    "deaths": "Total Deaths",
    "population": "Population",
    "active": "Active Cases"
}


def field_label(column):
    return labels.get(
        column,
        column.replace("_", " ").title()
    )


# Summary metric cards
c1, c2 = st.columns(2)

c1.metric("Total Records", f"{len(df):,}")
c2.metric("Data Fields", len(columns))

# Display feedback after refreshing
if "manage_message" in st.session_state:
    st.success(st.session_state.pop("manage_message"))

st.write("")

# Management tabs
section = st.segmented_control(
    "Management section",
    options=[
        "➕ Add Record",
        "✏️ Edit Record",
        "🗑️ Delete Record"
    ],
    default="➕ Add Record",
    selection_mode="single",
    key="manage_section",
    label_visibility="collapsed"
)

# ==============================
# ADD RECORD
# ==============================


# ==============================
# ADD RECORD
# ==============================

if section == "➕ Add Record":

    st.subheader("Add a new record")

    st.caption(
        "Enter the details of the new COVID-19 record."
    )

    # Clear form only after successful insertion
    if st.session_state.pop("clear_add_form", False):
        for column in columns:
            st.session_state.pop(f"add_{column}", None)

    with st.form("add_form", clear_on_submit=False):

        values = {}

        left, right = st.columns(2)

        for i, column in enumerate(columns):

            container = left if i % 2 == 0 else right

            with container:

                if is_number[column]:
                    values[column] = st.number_input(
                        field_label(column),
                        value=0,
                        step=1,
                        key=f"add_{column}"
                    )

                else:
                    values[column] = st.text_input(
                        field_label(column),
                        placeholder=f"Enter {field_label(column).lower()}",
                        key=f"add_{column}"
                    )

        submitted = st.form_submit_button(
            "➕ Add Record",
            use_container_width=True
        )

        if submitted:

            if (
                not values["country"].strip()
                or not values["continent"].strip()
            ):
                st.error(
                    "Country and continent cannot be empty."
                )

            else:
                values["country"] = values["country"].strip()
                values["continent"] = values["continent"].strip()

                try:
                    add_record(conn, values)

                except DuplicateCountryError as error:
                    st.error(str(error))

                else:
                    st.session_state["manage_message"] = (
                        "Record added successfully."
                    )

                    st.session_state["clear_add_form"] = True

                    conn.close()
                    st.rerun()


# ==============================
# EDIT RECORD
# ==============================

elif section == "✏️ Edit Record":

    st.subheader("Update an existing record")

    st.caption(
        "Select a record and modify its existing information."
    )

    if df.empty:
        st.info("There are no records to edit.")

    else:

        with st.container(border=True):

            row_id = st.selectbox(
                "Select a record",
                df["row_id"].tolist(),
                format_func=lambda rid: (
                    f"ID {rid} — "
                    f"{df.loc[df['row_id'] == rid, 'country'].iloc[0]}"
                ),
                key="edit_id"
            )

            selected_record = df.loc[
                df["row_id"] == row_id
            ]

            st.markdown("**Selected record**")

            st.dataframe(
                selected_record,
                hide_index=True,
                use_container_width=True
            )

            column = st.selectbox(
                "Column to update",
                columns,
                format_func=field_label,
                key="edit_col"
            )

            current_value = selected_record[column].iloc[0]

            st.markdown("**Current value**")

            if is_number[column] and pd.notna(current_value):
                st.write(f"{current_value:,}")
            else:
                st.write(current_value)

            # Separate widget state for each record and field
            widget_key = f"edit_{row_id}_{column}"

            if is_number[column]:

                new_value = st.number_input(
                    "New value",
                    value=int(current_value)
                    if pd.notna(current_value) else 0,
                    step=1,
                    key=widget_key
                )

            else:

                new_value = st.text_input(
                    "New value",
                    value=str(current_value)
                    if pd.notna(current_value) else "",
                    key=widget_key
                )

            if st.button(
                "💾 Save Changes",
                use_container_width=True
            ):

                if (
                    column in ["country", "continent"]
                    and not new_value.strip()
                ):
                    st.error(
                        f"{field_label(column)} cannot be empty."
                    )

                else:

                    if isinstance(new_value, str):
                        new_value = new_value.strip()

                    
                    try:
                        updated = update_record(
                            conn,
                            int(row_id),
                            column,
                            new_value
                        )

                    except DuplicateCountryError as error:
                        st.error(str(error))

                    else:
                        if updated:
                            st.session_state["manage_message"] = (
                                "Record updated successfully."
                            )

                            conn.close()
                            st.rerun()

                        else:
                            st.error("Unable to update the record.")


# ==============================
# DELETE RECORD
# ==============================

elif section == "🗑️ Delete Record":

    st.subheader("Delete a record")

    st.warning(
        "This action permanently removes the selected record "
        "and cannot be undone."
    )

    if df.empty:
        st.info("There are no records to delete.")

    else:

        with st.container(border=True):

            delete_id = st.selectbox(
                "Select the record to delete",
                df["row_id"].tolist(),
                format_func=lambda rid: (
                    f"ID {rid} — "
                    f"{df.loc[df['row_id'] == rid, 'country'].iloc[0]}"
                ),
                key="delete_id"
            )

            selected_record = df.loc[
                df["row_id"] == delete_id
            ]

            st.markdown("**Record to be deleted**")

            st.dataframe(
                selected_record,
                hide_index=True,
                use_container_width=True
            )

            if st.session_state.pop("reset_delete_confirmation", False):
                for key in list(st.session_state.keys()):
                    if key.startswith("confirm_delete_"):
                        del st.session_state[key]

            sure = st.checkbox(
                "I confirm that I want to permanently delete this record.",
                key=f"confirm_delete_{delete_id}"
            )

            if st.button(
                "🗑️ Delete Record",
                disabled=not sure,
                use_container_width=True,
                key="delete_action"
            ):

                if delete_record(conn, int(delete_id)):

                    st.session_state["reset_delete_confirmation"] = True

                    st.session_state["manage_message"] = (
                        "Record deleted successfully."
                    )

                    conn.close()
                    st.rerun()

                else:
                    st.error("Unable to delete the record.")


conn.close()

# Footer
st.divider()

st.markdown(
    """
    <div class="manage-footer">
        CoviScope | Dataset Management
    </div>
    """,
    unsafe_allow_html=True
)
