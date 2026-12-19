# Expense Tracker

A desktop application for managing and tracking personal expenses, developed with Python.

## Download

Latest Release: [Expense Tracker v1.0.1](https://github.com/rezagols/Expense_tracker/releases/tag/v1.0.1)

Download `ExpenseTracker.exe` from the Assets section of the release page and run it on Windows.

No Python installation required.

## Features

- Add, edit, and delete expenses
- Search expenses by title, category, date, and amount
- Filter expenses by category
- Sort expenses by date and amount
- View total expenses, transaction count, and average expense
- Generate detailed expense reports
- Visualize spending data with pie and bar charts
- Export expense reports to CSV
- Store expense data locally using SQLite
- Persistent data storage between application sessions
- Modern dark-themed graphical user interface

## Data Storage

Expense Tracker uses SQLite to store expense records locally.

The database file is automatically created in the following location:

`%APPDATA%\ExpenseTracker\expense.db`

Your expense data remains saved between application sessions. No external database server or internet connection is required.

## Screenshots

### Main Dashboard

![Main Dashboard](screenshots/dashboard.png)

### Expense Reports

![Expense Reports](screenshots/reports.png)

## Technologies Used

- **Python 3.14** – Core programming language
- **CustomTkinter** – Modern graphical user interface
- **SQLite** – Local database management
- **Matplotlib** – Data visualization and charts
- **CTkMessagebox** – User notifications and dialog boxes
- **PyInstaller** – Packaging the application into a standalone executable

## Project Structure

```text
Expense_tracker/
│
├── main.py
├── requirements.txt
├── ExpenseTracker.spec
├── ExpenseTracker.ico
├── screenshots/
│   ├── dashboard.png
│   └── reports.png
│
├── README.md
├── LICENSE
└── .gitignore
```

## Installation & Usage

### Option 1: Download the Executable

1. Go to the [Latest Release](https://github.com/rezagols/Expense_tracker/releases/latest).
2. Download `ExpenseTracker.exe`.
3. Run the application.

No Python installation is required.

### Option 2: Run from Source

1. Clone the repository:
   ```bash
   git clone https://github.com/rezagols/Expense_tracker.git
   ```
2. Navigate to the project directory:
   ```bash
   cd Expense_tracker
   ```
3. Install the required dependencies:
   ```bash
   py -m pip install -r requirements.txt
   ```
4. Run the application:
   ```bash
   py main.py
   ```

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

## Author

Mohammadreza Golestan
