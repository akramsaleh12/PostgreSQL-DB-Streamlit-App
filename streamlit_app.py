"""
app.py

Streamlit CRUD app for the sample_store PostgreSQL database
(created by setup_sample_db.py).

Supports Add / Update / Delete / Inquiry (search & view) operations
on the customers, products, orders, and order_items tables.

Requirements:
    pip install streamlit psycopg2-binary pandas

Usage:
    streamlit run app.py
    (or, if streamlit.exe is blocked by an Application Control policy:
     python -m streamlit run app.py)
"""

import streamlit as st
import psycopg2
import pandas as pd

# ----------------------------------------------------------------------
# CONFIG - adjust to match your local PostgreSQL setup
# ----------------------------------------------------------------------
DB_NAME = "sample_store"
DB_USER = "postgres"
DB_PASSWORD = "********"   # change to your actual password
DB_HOST = "localhost"
DB_PORT = "5432"


def get_connection():
    return psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT,
    )


def run_query(query, params=None, fetch=False):
    """Execute a query. If fetch=True, return results as a DataFrame."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(query, params or ())
        if fetch:
            cols = [desc[0] for desc in cur.description]
            rows = cur.fetchall()
            df = pd.DataFrame(rows, columns=cols)
            return df
        else:
            conn.commit()
    finally:
        cur.close()
        conn.close()


def fetch_df(query, params=None):
    return run_query(query, params, fetch=True)


# ----------------------------------------------------------------------
# Table configuration
#
# Each table config includes:
#   table   - actual table name
#   pk      - primary key column
#   columns - editable columns (excludes pk / auto timestamps)
#   labels  - display labels for each column, in the same order
#   fk      - optional dict mapping column -> referenced table key in
#             TABLES, for columns that are foreign keys
#   choices - optional dict mapping column -> fixed list of valid values
#             (rendered as a selectbox instead of free text)
# ----------------------------------------------------------------------
TABLES = {
    "Customers": {
        "table": "customers",
        "pk": "customer_id",
        "columns": ["first_name", "last_name", "email"],
        "labels": ["First Name", "Last Name", "Email"],
    },
    "Products": {
        "table": "products",
        "pk": "product_id",
        "columns": ["name", "description", "price", "stock_qty"],
        "labels": ["Name", "Description", "Price", "Stock Qty"],
    },
    "Orders": {
        "table": "orders",
        "pk": "order_id",
        "columns": ["customer_id", "status"],
        "labels": ["Customer", "Status"],
        "fk": {"customer_id": "Customers"},
        "choices": {"status": ["pending", "shipped", "completed", "cancelled"]},
    },
    "Order Items": {
        "table": "order_items",
        "pk": "order_item_id",
        "columns": ["order_id", "product_id", "quantity", "unit_price"],
        "labels": ["Order", "Product", "Quantity", "Unit Price"],
        "fk": {"order_id": "Orders", "product_id": "Products"},
    },
}

# How to build a human-readable label for each table's rows, used when
# that table is referenced as a foreign key elsewhere.
REF_LABEL_FUNCS = {
    "Customers": lambda row: f"{row['customer_id']} - {row['first_name']} {row['last_name']}",
    "Products": lambda row: f"{row['product_id']} - {row['name']} (${row['price']})",
    "Orders": lambda row: f"{row['order_id']} - order for customer {row['customer_id']} ({row['status']})",
}


def get_all_rows(table_key):
    cfg = TABLES[table_key]
    query = f"SELECT * FROM {cfg['table']} ORDER BY {cfg['pk']}"
    return fetch_df(query)


def get_row_ids(table_key):
    df = get_all_rows(table_key)
    cfg = TABLES[table_key]
    if df.empty:
        return []
    return df[cfg["pk"]].tolist()


def get_fk_options(ref_table_key):
    """Return (ids, labels) lists for populating a foreign-key selectbox."""
    df = get_all_rows(ref_table_key)
    if df.empty:
        return [], []
    label_func = REF_LABEL_FUNCS[ref_table_key]
    ids = df[TABLES[ref_table_key]["pk"]].tolist()
    labels = [label_func(row) for _, row in df.iterrows()]
    return ids, labels


def render_field_input(col, label, cfg, current_val=None):
    """Render the right widget for a column and return the entered value."""
    fk = cfg.get("fk", {})
    choices = cfg.get("choices", {})

    if col in fk:
        ref_key = fk[col]
        ids, labels = get_fk_options(ref_key)
        if not ids:
            st.warning(f"No {ref_key} records exist yet. Add one first.")
            return None
        default_index = 0
        if current_val is not None and current_val in ids:
            default_index = ids.index(current_val)
        chosen_label = st.selectbox(label, labels, index=default_index, key=f"fk_{col}")
        return ids[labels.index(chosen_label)]

    elif col in choices:
        options = choices[col]
        default_index = options.index(current_val) if current_val in options else 0
        return st.selectbox(label, options, index=default_index, key=f"choice_{col}")

    elif col == "price" or col == "unit_price":
        return st.number_input(
            label, min_value=0.0, step=0.01, format="%.2f",
            value=float(current_val) if current_val is not None else 0.0,
            key=f"num_{col}",
        )

    elif col == "stock_qty" or col == "quantity":
        return st.number_input(
            label, min_value=0 if col == "stock_qty" else 1, step=1,
            value=int(current_val) if current_val is not None else (0 if col == "stock_qty" else 1),
            key=f"int_{col}",
        )

    elif col == "description":
        return st.text_area(label, value=str(current_val or ""), key=f"txt_{col}")

    else:
        return st.text_input(label, value=str(current_val or ""), key=f"txt_{col}")


# ----------------------------------------------------------------------
# UI - page setup
# ----------------------------------------------------------------------
st.set_page_config(page_title="Sample Store DB Manager", layout="wide")
st.title("📦 Sample Store — Database Manager")

with st.sidebar:
    st.header("Navigation")
    table_key = st.selectbox("Select table", list(TABLES.keys()))
    action = st.radio("Action", ["Inquiry", "Add", "Update", "Delete"])

cfg = TABLES[table_key]

st.subheader(f"{action} — {table_key}")

# ------------------------------------------------------------------
# INQUIRY
# ------------------------------------------------------------------
if action == "Inquiry":
    search_col = st.selectbox(
        "Search by column (optional)", ["(none)"] + cfg["columns"]
    )
    search_val = ""
    if search_col != "(none)":
        search_val = st.text_input(f"Search value for {search_col}")

    if search_col != "(none)" and search_val:
        query = f"SELECT * FROM {cfg['table']} WHERE {search_col}::text ILIKE %s ORDER BY {cfg['pk']}"
        df = fetch_df(query, (f"%{search_val}%",))
    else:
        df = get_all_rows(table_key)

    st.dataframe(df, use_container_width=True)
    st.caption(f"{len(df)} row(s) found.")

    # Convenience view: for Orders, show a joined summary with items
    if table_key == "Orders" and not df.empty:
        st.markdown("---")
        st.markdown("**Order detail (with items)**")
        order_id_choice = st.selectbox("View items for order_id", df["order_id"].tolist())
        detail = fetch_df("""
            SELECT oi.order_item_id, p.name AS product, oi.quantity, oi.unit_price,
                   (oi.quantity * oi.unit_price) AS line_total
            FROM order_items oi
            JOIN products p ON p.product_id = oi.product_id
            WHERE oi.order_id = %s
            ORDER BY oi.order_item_id
        """, (order_id_choice,))
        st.dataframe(detail, use_container_width=True)
        if not detail.empty:
            st.caption(f"Order total: ${detail['line_total'].sum():.2f}")

# ------------------------------------------------------------------
# ADD
# ------------------------------------------------------------------
elif action == "Add":
    with st.form("add_form"):
        inputs = {}
        for col, label in zip(cfg["columns"], cfg["labels"]):
            inputs[col] = render_field_input(col, label, cfg)

        submitted = st.form_submit_button("Add Record")

        if submitted:
            if any(v is None for v in inputs.values()):
                st.error("Cannot add record: a required referenced table is empty.")
            else:
                cols_sql = ", ".join(cfg["columns"])
                placeholders = ", ".join(["%s"] * len(cfg["columns"]))
                values = tuple(inputs[c] for c in cfg["columns"])
                try:
                    run_query(
                        f"INSERT INTO {cfg['table']} ({cols_sql}) VALUES ({placeholders})",
                        values,
                    )
                    st.success(f"Record added to {cfg['table']}.")
                except Exception as e:
                    st.error(f"Error adding record: {e}")

# ------------------------------------------------------------------
# UPDATE
# ------------------------------------------------------------------
elif action == "Update":
    ids = get_row_ids(table_key)
    if not ids:
        st.info("No records available to update.")
    else:
        selected_id = st.selectbox(f"Select {cfg['pk']} to update", ids)

        current = fetch_df(
            f"SELECT * FROM {cfg['table']} WHERE {cfg['pk']} = %s", (selected_id,)
        ).iloc[0]

        with st.form("update_form"):
            inputs = {}
            for col, label in zip(cfg["columns"], cfg["labels"]):
                inputs[col] = render_field_input(col, label, cfg, current_val=current[col])

            submitted = st.form_submit_button("Update Record")

            if submitted:
                set_clause = ", ".join([f"{c} = %s" for c in cfg["columns"]])
                values = tuple(inputs[c] for c in cfg["columns"]) + (selected_id,)
                try:
                    run_query(
                        f"UPDATE {cfg['table']} SET {set_clause} WHERE {cfg['pk']} = %s",
                        values,
                    )
                    st.success(f"Record {selected_id} updated.")
                except Exception as e:
                    st.error(f"Error updating record: {e}")

# ------------------------------------------------------------------
# DELETE
# ------------------------------------------------------------------
elif action == "Delete":
    ids = get_row_ids(table_key)
    if not ids:
        st.info("No records available to delete.")
    else:
        selected_id = st.selectbox(f"Select {cfg['pk']} to delete", ids)

        row = fetch_df(
            f"SELECT * FROM {cfg['table']} WHERE {cfg['pk']} = %s", (selected_id,)
        )
        st.write("Record to delete:")
        st.dataframe(row, use_container_width=True)

        if table_key == "Orders":
            st.caption("Note: deleting an order will fail if it still has order_items. Delete those first.")

        confirm = st.checkbox("I confirm I want to delete this record.")
        if st.button("Delete Record", type="primary", disabled=not confirm):
            try:
                run_query(
                    f"DELETE FROM {cfg['table']} WHERE {cfg['pk']} = %s", (selected_id,)
                )
                st.success(f"Record {selected_id} deleted.")
                st.rerun()
            except Exception as e:
                st.error(
                    f"Error deleting record (it may be referenced by other tables): {e}"
                )
