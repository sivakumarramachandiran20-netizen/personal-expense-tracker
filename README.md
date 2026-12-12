# Personal Expense Tracker

A simple web app built with Python and Streamlit to record, view, and delete personal expenses.

## Features

- Add expenses with date (DD/MM/YYYY), amount (₹), category, and description
- Date defaults to the first day of next month
- View all expenses in a sorted table
- See total spending and a spending-by-category chart
- Delete any expense from a dropdown
- Data is saved to a CSV file, so it stays after restarting the app
- Custom styled interface using HTML/CSS inside Streamlit

## Technologies Used

- Python
- Streamlit
- pandas
- CSV file
- HTML/CSS

## How to Run

1. Create and activate a virtual environment:

   ```
   python -m venv venv
   venv\Scripts\activate
   ```

2. Install the dependencies:

   ```
   pip install streamlit pandas
   ```

3. Start the app:

   ```
   streamlit run app.py
   ```

4. Open `http://localhost:8501` in your browser.