# 📦 Sample Store — Database Manager

A [Streamlit](https://streamlit.io/) CRUD (Create, Read, Update, Delete) application for managing a `sample_store` PostgreSQL database. It provides a simple web UI to **Add**, **Update**, **Delete**, and **Inquiry** (search/view) records across four related tables: `customers`, `products`, `orders`, and `order_items`.

---

## Features

- **Table selector** — switch between Customers, Products, Orders, and Order Items from the sidebar.
- **Inquiry** — browse all rows, or filter by a chosen column using a partial, case-insensitive text search (`ILIKE`). Selecting an order also shows a joined detail view of its line items and total.
- **Add** — insert a new record via an auto-generated form. Foreign key fields (e.g. `customer_id` on Orders) are rendered as dropdowns populated with human-readable labels rather than raw IDs.
- **Update** — pick an existing record by its primary key and edit its fields, pre-filled with current values.
- **Delete** — select a record, view it, confirm via checkbox, then delete. Deletion errors (e.g. from foreign key constraints) are surfaced to the user.
- **Smart field widgets** — prices and quantities use numeric inputs with appropriate bounds/steps; status fields use fixed-choice dropdowns; descriptions use multi-line text areas.

---

## Prerequisites

- Python 3.8+
- A running PostgreSQL server with the `sample_store` database created (see [Database Schema](#database-schema) below)
- The following Python packages:

```bash
pip install streamlit psycopg2-binary pandas
```

---

## Database Schema

This app expects the following tables to already exist in the `sample_store` database:

```sql
CREATE TABLE customers (
    customer_id SERIAL PRIMARY KEY,
    first_name  VARCHAR(100) NOT NULL,
    last_name   VARCHAR(100) NOT NULL,
    email       VARCHAR(255)
);

CREATE TABLE products (
    product_id  SERIAL PRIMARY KEY,
    name        VARCHAR(200) NOT NULL,
    description TEXT,
    price       NUMERIC(10,2) NOT NULL,
    stock_qty   INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE orders (
    order_id    SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
    status      VARCHAR(20) NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'shipped', 'completed', 'cancelled'))
);

CREATE TABLE order_items (
    order_item_id SERIAL PRIMARY KEY,
    order_id      INTEGER NOT NULL REFERENCES orders(order_id),
    product_id    INTEGER NOT NULL REFERENCES products(product_id),
    quantity      INTEGER NOT NULL DEFAULT 1,
    unit_price    NUMERIC(10,2) NOT NULL
);
```

> If you have a `setup_sample_db.py` script that creates and seeds this schema, run it first before launching the app.

---

## Configuration

Database connection settings are defined near the top of `streamlit_app.py`:

```python
DB_NAME = "sample_store"
DB_USER = "postgres"
DB_PASSWORD = "your_password_here"
DB_HOST = "localhost"
DB_PORT = "5432"
```

Update these values to match your local PostgreSQL setup before running the app.

### ⚠️ Security note

The database password in this file is stored in **plain text** in the source code. This is fine for local experimentation, but it is **not safe for shared or production environments**. Consider one of these safer alternatives instead:

- **Environment variables**, e.g.:
  ```python
  import os
  DB_PASSWORD = os.environ.get("DB_PASSWORD")
  ```
  and set `export DB_PASSWORD=yourpassword` (or use a `.env` file with `python-dotenv`) before running the app.
- **Streamlit secrets** (`.streamlit/secrets.toml`), accessed via `st.secrets["db_password"]`.

If you plan to share this code (e.g. commit it to a repository), be sure to remove any real credentials first.

---

## Running the App

From the directory containing `streamlit_app.py`:

```bash
streamlit run streamlit_app.py
```

If `streamlit.exe` is blocked by an Application Control / execution policy on your machine, run it as a module instead:

```bash
python -m streamlit run streamlit_app.py
```

Streamlit will start a local web server and open the app in your browser (typically at `http://localhost:8501`).

---

## Usage Guide

1. **Select a table** from the sidebar: Customers, Products, Orders, or Order Items.
2. **Choose an action**: Inquiry, Add, Update, or Delete.
3. **Inquiry**
   - Optionally pick a column and enter a search value to filter results.
   - For Orders, select an `order_id` to see its itemized line items and running total.
4. **Add**
   - Fill in the form fields (foreign keys and fixed-choice fields appear as dropdowns).
   - Click **Add Record**. If a required referenced table (e.g. Customers, for a new Order) has no rows yet, add one there first.
5. **Update**
   - Select the record's primary key from the dropdown.
   - Edit the pre-filled fields and click **Update Record**.
6. **Delete**
   - Select the record's primary key, review the row shown, check the confirmation box, then click **Delete Record**.
   - Deleting an Order will fail if it still has associated `order_items` — delete those first.

---

## Project Structure

```
.
├── streamlit_app.py     # Main Streamlit application
└── README.md            # This file
```

---

## Troubleshooting

| Issue | Likely cause / fix |
|---|---|
| `psycopg2.OperationalError: connection refused` | PostgreSQL isn't running, or `DB_HOST`/`DB_PORT` are wrong. |
| `psycopg2.OperationalError: password authentication failed` | `DB_USER`/`DB_PASSWORD` don't match your PostgreSQL role. |
| `relation "..." does not exist` | The schema hasn't been created yet — run your setup script first. |
| Delete fails with a foreign key error | Remove dependent child rows first (e.g. `order_items` before deleting an `order`). |
| `streamlit` command not found / blocked | Use `python -m streamlit run streamlit_app.py` instead. |

---

## License

Add your preferred license here (e.g. MIT).
