import os
from datetime import date, datetime

import pandas as pd
import streamlit as st

DATA_FILE = "expenses.csv"
INCOME_FILE = "income.csv"
COLUMNS = ["date", "amount", "category", "description"]
INCOME_COLUMNS = ["month", "amount", "source"]
CATEGORIES = ["Food", "Travel", "Grocery", "Shopping", "Bills & Subscription"]
CATEGORY_COLORS = {
    "Food": "#ff7a59",
    "Travel": "#4facfe",
    "Grocery": "#43e97b",
    "Shopping": "#f7b731",
    "Bills & Subscription": "#a55eea",
}
DEFAULT_COLOR = "#95a5a6"
DISPLAY_FORMAT = "%d\\%m\\%Y"   # dd\mm\yyyy shown in the table and labels
INPUT_FORMAT = "DD/MM/YYYY"    # calendar picker format (Streamlit supports only standard formats)


# ---------- Data layer ----------

def load_csv(file, columns):
    """Read a CSV file. Returns an empty table with the right columns if the file is empty or missing."""
    if not os.path.exists(file) or os.path.getsize(file) == 0:
        return pd.DataFrame(columns=columns)
    df = pd.read_csv(file)
    df.columns = [c.strip().lower() for c in df.columns]
    for col in columns:
        if col not in df.columns:
            df[col] = ""
    return df[columns]


def append_row(file, columns, row):
    """Add one row to the end of a CSV file, making sure the previous line ends properly."""
    new_row = pd.DataFrame([row], columns=columns)
    has_content = os.path.exists(file) and os.path.getsize(file) > 0
    if has_content:
        with open(file, "rb+") as f:
            f.seek(-1, os.SEEK_END)
            if f.read(1) != b"\n":
                f.write(b"\n")
    new_row.to_csv(file, mode="a", header=not has_content, index=False)


def load_expenses():
    df = load_csv(DATA_FILE, COLUMNS)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
    df["description"] = df["description"].fillna("")
    return df


def save_expense(expense_date, amount, category, description):
    append_row(DATA_FILE, COLUMNS, {
        "date": expense_date,
        "amount": amount,
        "category": category,
        "description": description,
    })


def delete_expense(row_index):
    df = load_expenses()
    df = df.drop(row_index)
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    df.to_csv(DATA_FILE, index=False)


def load_income():
    df = load_csv(INCOME_FILE, INCOME_COLUMNS)
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
    df["source"] = df["source"].fillna("")
    return df


def save_income(month_key, amount, source):
    append_row(INCOME_FILE, INCOME_COLUMNS, {
        "month": month_key,
        "amount": amount,
        "source": source,
    })


def delete_income(row_index):
    df = load_income()
    df = df.drop(row_index)
    df.to_csv(INCOME_FILE, index=False)


def parse_amount(text):
    """Convert typed text into a positive number. Returns None if invalid."""
    try:
        value = float(text.replace(",", "").strip())
    except ValueError:
        return None
    return round(value, 2) if value > 0 else None


def format_date(d):
    """Show a date as dd\\mm\\yyyy."""
    return d.strftime(DISPLAY_FORMAT)


def first_day_of_next_month():
    today = date.today()
    if today.month == 12:
        return date(today.year + 1, 1, 1)
    return date(today.year, today.month + 1, 1)


def month_label(month_key):
    """Turn '2026-12' into 'December 2026'."""
    return datetime.strptime(month_key, "%Y-%m").strftime("%B %Y")


def category_donut_html(by_category):
    """Build a colored donut chart and legend from category totals, using HTML/CSS only."""
    total = float(by_category.sum())

    if total <= 0:
        return '<div class="donut-wrap"><div class="donut" style="background:#e5e7eb"><div class="donut-hole"><span>₹0.00</span><small>Spent</small></div></div><div class="legend"><p class="empty-note">No spending this month yet.</p></div></div>'

    segments = []
    rows = []
    start = 0.0
    for category, amount in by_category.items():
        color = CATEGORY_COLORS.get(category, DEFAULT_COLOR)
        pct = amount / total * 100
        if pct > 0:
            segments.append(f"{color} {start:.2f}% {start + pct:.2f}%")
            start += pct
        rows.append(
            f'<div class="cat-row">'
            f'<span class="dot" style="background:{color}"></span>'
            f'<span class="cat-name">{category}</span>'
            f'<span class="cat-amt">₹{amount:,.2f}</span>'
            f'<span class="cat-pct">{pct:.1f}%</span>'
            f'</div>'
        )

    gradient = ", ".join(segments)
    return (
        f'<div class="donut-wrap">'
        f'<div class="donut" style="background: conic-gradient({gradient})">'
        f'<div class="donut-hole"><span>₹{total:,.2f}</span><small>Spent</small></div>'
        f'</div>'
        f'<div class="legend">{"".join(rows)}</div>'
        f'</div>'
    )


def monthly_bars_html(totals):
    """Build a column chart of total expenses for every month, using HTML/CSS only."""
    if totals.empty:
        return '<div class="bars-wrap"><p class="empty-note">No monthly expenses yet.</p></div>'

    peak = float(totals.max()) or 1
    cols = []
    for month_key, amount in totals.items():
        height = max(amount / peak * 75, 3)
        label = datetime.strptime(month_key, "%Y-%m").strftime("%b %y")
        cols.append(
            f'<div class="bar-col">'
            f'<span class="bar-val">₹{amount:,.0f}</span>'
            f'<div class="bar" style="height:{height:.1f}%"></div>'
            f'<span class="bar-label">{label}</span>'
            f'</div>'
        )
    return '<div class="bars-wrap">' + "".join(cols) + '</div>'


# ---------- Styling (HTML/CSS) ----------

st.set_page_config(page_title="Personal Expense Tracker", page_icon="💰", layout="wide")

st.markdown("""
<style>
    .stApp {
        background: linear-gradient(135deg, #0f2027 0%, #203a43 50%, #2c5364 100%);
        background-attachment: fixed;
    }
    header[data-testid="stHeader"] {
        background: transparent;
    }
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
    h2, h3 {
        color: #ffffff !important;
        font-weight: 700 !important;
    }
    [data-testid="stForm"] {
        background: rgba(255, 255, 255, 0.95);
        border-radius: 18px;
        padding: 1.5rem;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
        border: none;
    }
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
    [data-testid="stDataFrame"] {
        border-radius: 14px;
        overflow: hidden;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25);
    }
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
    [data-testid="stAlert"] {
        border-radius: 12px;
    }
    .donut-wrap {
        display: flex;
        align-items: center;
        justify-content: space-around;
        flex-wrap: wrap;
        gap: 2rem;
        background: rgba(255, 255, 255, 0.95);
        border-radius: 18px;
        padding: 1.8rem;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
    }
    .donut {
        width: 230px;
        height: 230px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.2);
    }
    .donut-hole {
        width: 140px;
        height: 140px;
        border-radius: 50%;
        background: #ffffff;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
    }
    .donut-hole span {
        font-size: 1.2rem;
        font-weight: 800;
        color: #203a43;
    }
    .donut-hole small {
        color: #666;
        font-size: 0.85rem;
    }
    .legend {
        flex: 1;
        min-width: 280px;
        max-width: 480px;
    }
    .cat-row {
        display: flex;
        align-items: center;
        gap: 0.8rem;
        padding: 0.75rem 1rem;
        margin-bottom: 0.6rem;
        border-radius: 12px;
        background: #f5f7fa;
        color: #203a43;
        border-left: 5px solid #ccc;
    }
    .dot {
        width: 14px;
        height: 14px;
        border-radius: 50%;
        flex-shrink: 0;
    }
    .cat-name {
        flex: 1;
        font-weight: 600;
    }
    .cat-amt {
        font-weight: 700;
    }
    .cat-pct {
        width: 56px;
        text-align: right;
        color: #666;
        font-size: 0.9rem;
    }
    .empty-note {
        color: #666;
        font-size: 1rem;
    }
    .bars-wrap {
        display: flex;
        align-items: flex-end;
        gap: 1rem;
        height: 300px;
        background: rgba(255, 255, 255, 0.95);
        border-radius: 18px;
        padding: 1.5rem 1.5rem 1rem 1.5rem;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
        overflow-x: auto;
    }
    .bar-col {
        flex: 1;
        min-width: 64px;
        height: 100%;
        display: flex;
        flex-direction: column;
        justify-content: flex-end;
        align-items: center;
    }
    .bar {
        width: 70%;
        background: linear-gradient(180deg, #667eea, #5a4fcf);
        border-radius: 10px 10px 4px 4px;
        box-shadow: 0 6px 14px rgba(90, 79, 207, 0.35);
    }
    .bar-val {
        font-size: 0.8rem;
        font-weight: 700;
        color: #203a43;
        margin-bottom: 0.3rem;
    }
    .bar-label {
        font-size: 0.85rem;
        color: #555;
        margin-top: 0.4rem;
        font-weight: 600;
    }
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="app-header">
    <h1>💰 Personal Expense Tracker</h1>
    <p>Track your monthly income, expenses and savings</p>
</div>
""", unsafe_allow_html=True)


# ---------- Add income ----------

st.subheader("💼 Add monthly income")
with st.form("add_income", clear_on_submit=True):
    i_col1, i_col2, i_col3 = st.columns(3)
    with i_col1:
        income_date = st.date_input(
            "Month date (dd\\mm\\yyyy)",
            value=date.today(),
            format=INPUT_FORMAT,
        )
    with i_col2:
        income_text = st.text_input("Income amount (₹)", placeholder="e.g. 50000")
    with i_col3:
        income_source = st.text_input("Source", placeholder="e.g. Salary")
    income_submitted = st.form_submit_button("Add income")

if income_submitted:
    income_value = parse_amount(income_text)
    if income_value is None:
        st.error("Please type a valid income amount greater than 0 (numbers only).")
    else:
        save_income(income_date.strftime("%Y-%m"), income_value, income_source.strip())
        st.success("Income added!")


# ---------- Add expense ----------

st.subheader("➕ Add an expense")
with st.form("add_expense", clear_on_submit=True):
    d_col, a_col, c_col = st.columns(3)
    with d_col:
        expense_date = st.date_input(
            "Date (dd\\mm\\yyyy)",
            value=first_day_of_next_month(),
            format=INPUT_FORMAT,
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


# ---------- Load data ----------

all_expenses = load_expenses()
all_income = load_income()

expense_months = all_expenses["date"].dt.strftime("%Y-%m")
current_month = date.today().strftime("%Y-%m")

month_set = set(expense_months.dropna()) | set(all_income["month"]) | {current_month}
month_options = sorted(month_set, reverse=True)


# ---------- Monthly overview chart (all months) ----------

st.subheader("📈 Monthly expenses overview")
monthly_totals = (
    all_expenses.dropna(subset=["date"])
    .assign(month=lambda d: d["date"].dt.strftime("%Y-%m"))
    .groupby("month")["amount"]
    .sum()
    .sort_index()
)
st.markdown(monthly_bars_html(monthly_totals), unsafe_allow_html=True)


# ---------- Monthly summary ----------

st.subheader("📅 Monthly summary")
selected_month = st.selectbox(
    "Select month",
    month_options,
    index=month_options.index(current_month),
    format_func=month_label,
)

month_expenses = all_expenses[expense_months == selected_month]
month_income = all_income[all_income["month"] == selected_month]["amount"].sum()
month_spent = month_expenses["amount"].sum()
balance = month_income - month_spent

m1, m2, m3 = st.columns(3)
m1.metric("Income", f"₹{month_income:,.2f}")
m2.metric("Expenses", f"₹{month_spent:,.2f}")
m3.metric("Balance (saved)" if balance >= 0 else "Balance (overspent)", f"₹{balance:,.2f}")


# ---------- Income list and delete ----------

st.subheader("💼 Income entries")
if all_income.empty:
    st.info("No income recorded yet.")
else:
    income_sorted = all_income.sort_values("month", ascending=False)
    st.dataframe(
        income_sorted,
        hide_index=True,
        width="stretch",
        column_config={
            "month": st.column_config.TextColumn("month (YYYY-MM)"),
            "amount": st.column_config.NumberColumn("amount (₹)", format="%.2f"),
        },
    )

    income_labels = {
        idx: f"{month_label(row['month'])} | ₹{row['amount']:.2f} | {row['source']}"
        for idx, row in income_sorted.iterrows()
    }
    selected_income = st.selectbox(
        "Choose an income entry to delete",
        options=list(income_labels.keys()),
        format_func=lambda idx: income_labels[idx],
        key="income_delete_select",
    )
    if st.button("Delete selected income", key="income_delete_button"):
        delete_income(selected_income)
        st.success("Income deleted!")
        st.rerun()


# ---------- Category chart ----------

st.subheader("🍩 Spending by category")
by_category = month_expenses.groupby("category")["amount"].sum().sort_values(ascending=False)
st.markdown(category_donut_html(by_category), unsafe_allow_html=True)


# ---------- Expense list ----------

st.subheader("📋 Expenses for " + month_label(selected_month))

if month_expenses.empty:
    st.info("No expenses recorded for this month yet.")
else:
    month_sorted = month_expenses.sort_values("date", ascending=False)

    # Show the date column as text in dd\mm\yyyy
    table_view = month_sorted.copy()
    table_view["date"] = table_view["date"].dt.strftime(DISPLAY_FORMAT)

    st.dataframe(
        table_view,
        hide_index=True,
        width="stretch",
        column_config={
            "date": st.column_config.TextColumn("date (dd\\mm\\yyyy)"),
            "amount": st.column_config.NumberColumn("amount (₹)", format="%.2f"),
        },
    )

    # Delete section
    st.subheader("🗑️ Delete an expense")
    labels = {
        idx: f"{format_date(row['date'].date())} | ₹{row['amount']:.2f} | {row['category']} | {row['description']}"
        for idx, row in month_sorted.iterrows()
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