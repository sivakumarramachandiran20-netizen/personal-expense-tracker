import os
from datetime import date

import pandas as pd
import streamlit as st

DATA_FILE = "expenses.csv"
COLUMNS = ["date", "amount", "category", "description"]
CATEGORIES = ["Food", "Transport", "Bills", "Shopping", "Entertainment", "Health", "Other"]


# ---------- Data layer ----------

def load_expenses():
    """Load all expenses from the CSV file. Returns an empty table if none exist yet."""
    if not os.path.exists(DATA_FILE) or os.path.getsize(DATA_FILE) == 0:
        return pd.DataFrame(columns=COLUMNS)
    df = pd.read_csv(DATA_FILE, parse_dates=["date"])
    df.columns = [c.strip().lower() for c in df.columns]
    for col in COLUMNS:
        if col not in df.columns:
            df[col] = ""
    df["description"] = df["description"].fillna("")
    return df


def save_expense(expense_date, amount, category, description):
    """Add one expense to the CSV file."""
    new_row = pd.DataFrame([{
        "date": expense_date,
        "amount": amount,
        "category": category,
        "description": description,
    }])
    has_content = os.path.exists(DATA_FILE) and os.path.getsize(DATA_FILE) > 0
    if has_content:
        # Make sure the last line ends with a newline before appending
        with open(DATA_FILE, "rb+") as f:
            f.seek(-1, os.SEEK_END)
            if f.read(1) != b"\n":
                f.write(b"\n")
    new_row.to_csv(DATA_FILE, mode="a", header=not has_content, index=False)


def delete_expense(row_index):
    """Remove one expense by its row number and rewrite the CSV file."""
    df = load_expenses()
    df = df.drop(row_index)
    df.to_csv(DATA_FILE, index=False)


def parse_amount(text):
    """Convert typed text into a positive number. Returns None if invalid."""
    try:
        value = float(text.replace(",", "").strip())
    except ValueError:
        return None
    return round(value, 2) if value > 0 else None


def first_day_of_next_month():
    """Return the 1st day of next month, moving into next year when needed."""
    today = date.today()
    if today.month == 12:
        return date(today.year + 1, 1, 1)
    return date(today.year, today.month + 1, 1)


# ---------- Styling (HTML/CSS) ----------

st.set_page_config(page_title="Personal Expense Tracker", page_icon="💰", layout="wide")

st.markdown("""
<style>
    /* Background */
    .stApp {
        background: linear-gradient(135deg, #0f2027 0%, #203a43 50%, #2c5364 100%);
        background-attachment: fixed;
    }

    /* Hide default header bar */
    header[data-testid="stHeader"] {
        background: transparent;
    }

    /* Page title banner */
    .app-header {
        text-align: center;
        padding: 1.5rem 1rem;
        margin-bottom: 1.5rem;
        border-radius: 18px;
        background: rgba(255, 255, 255, 0.08);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.15);
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.25);
    }
    .app-header h1 {
        color: #ffffff;
        font-size: 2.4rem;
        font-weight: 800;
        margin: 0;
        letter-spacing: 1px;
    }
    .app-header p {
        color: #a8e6cf;
        margin: 0.4rem 0 0 0;
        font-size: 1rem;
    }

    /* Section headings */
    h2, h3 {
        color: #ffffff !important;
        font-weight: 700 !important;
    }

    /* Form card */
    [data-testid="stForm"] {
        background: rgba(255, 255, 255, 0.95);
        border-radius: 18px;
        padding: 1.5rem;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
        border: none;
    }

    /* Metric card */
    [data-testid="stMetric"] {
        background: linear-gradient(135deg, #11998e, #38ef7d);
        border-radius: 16px;
        padding: 1rem 1.2rem;
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.25);
    }
    [data-testid="stMetric"] label,
    [data-testid="stMetric"] [data-testid="stMetricValue"],
    [data-testid="stMetric"] div {
        color: #062c24 !important;
    }

    /* Table card */
    [data-testid="stDataFrame"] {
        border-radius: 14px;
        overflow: hidden;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25);
    }

    /* Buttons */
    .stButton > button, [data-testid="stFormSubmitButton"] > button {
        background: linear-gradient(90deg, #ff512f, #dd2476);
        color: #ffffff;
        border: none;
        border-radius: 12px;
        padding: 0.6rem 1.6rem;
        font-weight: 700;
        box-shadow: 0 6px 16px rgba(221, 36, 118, 0.4);
        transition: transform 0.15s ease;
    }
    .stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
        transform: translateY(-2px);
        color: #ffffff;
    }

    /* Alerts */
    [data-testid="stAlert"] {
        border-radius: 12px;
    }

    /* Hide footer */
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="app-header">
    <h1>💰 Personal Expense Tracker</h1>
    <p>Track every rupee, understand every expense</p>
</div>
""", unsafe_allow_html=True)


# ---------- User interface ----------

st.subheader("➕ Add an expense")
with st.form("add_expense", clear_on_submit=True):
    d_col, a_col, c_col = st.columns(3)
    with d_col:
        expense_date = st.date_input(
            "Date (DD/MM/YYYY)",
            value=first_day_of_next_month(),
            format="DD/MM/YYYY",
        )
    with a_col:
        amount_text = st.text_input("Amount (₹)", placeholder="e.g. 150.50")
    with c_col:
        category = st.selectbox("Category", CATEGORIES)
    description = st.text_input("Description", placeholder="e.g. Lunch with friends")
    submitted = st.form_submit_button("Add expense")

if submitted:
    amount = parse_amount(amount_text)
    if amount is None:
        st.error("Please type a valid amount greater than 0 (numbers only).")
    else:
        save_expense(expense_date.isoformat(), amount, category, description.strip())
        st.success("Expense added!")

# Show saved expenses, total, and category chart
df = load_expenses()

st.subheader("📋 All expenses")
if df.empty:
    st.info("No expenses yet. Add your first one above.")
else:
    df_sorted = df.sort_values("date", ascending=False)
    st.dataframe(df_sorted, hide_index=True, use_container_width=True)

    st.metric("Total spent", f"₹{df['amount'].sum():,.2f}")

    st.subheader("📊 Spending by category")
    by_category = df.groupby("category")["amount"].sum().sort_values(ascending=False)
    st.bar_chart(by_category)

    # Delete section
    st.subheader("🗑️ Delete an expense")
    labels = {
        idx: f"{row['date'].date()} | ₹{row['amount']:.2f} | {row['category']} | {row['description']}"
        for idx, row in df_sorted.iterrows()
    }
    selected = st.selectbox(
        "Choose an expense to delete",
        options=list(labels.keys()),
        format_func=lambda idx: labels[idx],
    )
    if st.button("Delete selected expense"):
        delete_expense(selected)
        st.success("Expense deleted!")
        st.rerun()