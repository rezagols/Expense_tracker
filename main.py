from CTkMessagebox import CTkMessagebox
import customtkinter as ctk
import sqlite3
import tkinter.ttk as ttk
from datetime import datetime
import re
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import csv
from tkinter import filedialog
from pathlib import Path
import os
import math

ctk.set_appearance_mode("dark")

root = ctk.CTk()

root.title("Expense Tracker")

root.geometry("1200x720")
root.minsize(1000 , 650)

root.configure(fg_color = "#0B1120")

screen_width = root.winfo_screenwidth()
screen_height = root.winfo_screenheight()

x = (screen_width - 1200)//2
y = (screen_height - 720)//2

root.geometry(f"1200x720+{x}+{y}")

#Project_database
app_data_dir = Path(os.environ["APPDATA"]) / "ExpenseTracker"
app_data_dir.mkdir(parents=True, exist_ok=True)

db_path = app_data_dir / "expense.db"

conn = sqlite3.connect(db_path)

cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS expenses (
id INTEGER PRIMARY KEY AUTOINCREMENT ,
title TEXT,
amount REAL,
category TEXT,
date TEXT
)
""")

# Migrate old date format to new date format

cursor.execute("SELECT id, date FROM expenses")
old_dates = cursor.fetchall()

for expense_id, old_date in old_dates:
    try:
        parsed_date = datetime.strptime(
            old_date,
            "%Y-%m-%d %I:%M %p"
        )

        new_date = parsed_date.strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute(
            "UPDATE expenses SET date = ? WHERE id = ?",
            (new_date, expense_id)
        )

    except (ValueError, TypeError):
        continue

conn.commit()

cursor.execute("""
    UPDATE expenses
    SET amount = CAST(REPLACE(amount, '$', '') AS REAL)
    WHERE typeof(amount) = 'text'
""")

conn.commit()

editing_expense_id = None


#Project_Funcions

def update_total():
    try:
        cursor.execute("""
            SELECT
            SUM(amount),
            COUNT(*),
            AVG(amount)
            FROM expenses
        """)

        total, count, average = cursor.fetchone()

    except sqlite3.Error as e:
        CTkMessagebox(
            title="Database Error",
            message=f"Could not update dashboard:\n{e}",
            icon="cancel"
        )
        return

    total = total if total is not None else 0
    count = count if count is not None else 0
    average = average if average is not None else 0

    total_value.configure(
        text=format_amount(total)
    )

    transactions_value.configure(text=str(count))

    average_value.configure(
        text=f"{average:,.2f}$"
    )
def add_expense():
    if title_entry.get().strip() == "" or amount_entry.get() == "" or date_entry.get().strip() == "" :
            CTkMessagebox(
                title = "Missing information"
                , message = "Please fill in all fields"
                , icon = "cancel"
                , justify = "center"
            )
            return

    category = category_combobox.get()

    valid_categories = [
        "Food",
        "Transport",
        "Shopping",
        "Entertainment",
        "Other"
    ]

    if category not in valid_categories:
        CTkMessagebox(
            title = "Invalid category",
            message = "Please select a valid category!",
            icon = "cancel"
        )
        return

    title = title_entry.get().strip()
    amount = amount_entry.get()
    date = date_entry.get().strip()

    try:
        parsed_date = datetime.strptime(date, "%Y-%m-%d %H:%M:%S")
        date = parsed_date.strftime("%Y-%m-%d %H:%M:%S")

    except ValueError :
        CTkMessagebox(title = "Invalid date"
                    , message = "Please enter date and time in the format :\n YYYY-MM-DD HH:MM:SS" 
                    , icon = "cancel")
        return
    try :
        amount = float(amount)
    except ValueError :
        CTkMessagebox(title = "Invalid amount"
            , message = "Please enter a valid number for the amount!"
            , icon = "cancel")
        return
    if not math.isfinite(amount) or amount <= 0:
        CTkMessagebox(
            title="Error",
            message="Please enter a valid positive amount."
        )
        return
    
    try:
        cursor.execute("""
            INSERT INTO expenses (title, amount, category, date)
            VALUES (?, ?, ?, ?)
        """, (title, amount, category, date))

        conn.commit()

    except sqlite3.Error as e:
        conn.rollback()

        CTkMessagebox(
            title="Database Error",
            message=f"Could not save expense:\n{e}",
            icon="cancel"
        )
        return

    expense_tree.insert("" 
                        , "end" 
                        ,iid = str(cursor.lastrowid)
                        , values = (len(expense_tree.get_children()) + 1 
                        , title , format_amount(amount) , category , date))

    CTkMessagebox(
        title = "Success" ,
        message = "Expense added successfully!" ,
        justify = "center"
    )

    title_entry.delete(0 , "end")
    amount_entry.delete(0, "end")
    date_entry.delete(0 , "end")
    category_combobox.set("Select category")
    update_total()

def show_expenses():
    try:
        cursor.execute("SELECT * FROM expenses")
        expenses = cursor.fetchall()
    except sqlite3.Error as e:
        CTkMessagebox(
            title="Database Error",
            message=f"Could not load expenses:\n{e}",
            icon="cancel"
        )
        return

    for number , expense in enumerate(expenses , start = 1):
        expense_id , title , amount , category , date = expense
        expense_tree.insert("" 
            , "end" 
            ,iid = str(expense_id) 
            , values = [number , title , format_amount(amount) , category , date] )

def search_expenses():
    search_text = search_entry.get().strip()

    if search_text == "":
        CTkMessagebox(
            title="Missing search",
            message="Please enter something to search!",
            icon="cancel",
            justify="center"
        )
        return

    search_text = search_text.replace("$","").strip()

    match = re.fullmatch(
        r"(.*?)(>=|<=|>|<|=)\s*(-?\d+(?:\.\d+)?)", search_text
    )
    if match :
        text_part = match.group(1).strip()
        operator = match.group(2)
        amount_value = float(match.group(3))
        operators = {
            ">" : ">",
            "<" : "<",
            ">=" : ">=",
            "<=" : "<=",
            "=" : "="}
        sql_operator = operators[operator]

        if text_part :
            search_pattern = f"%{text_part}%"

            query = f"""
                SELECT *
                FROM expenses
                WHERE(
                LOWER(title) LIKE LOWER(?)
                OR LOWER(CAST(amount AS TEXT)) LIKE LOWER(?)
                OR LOWER(category) LIKE LOWER(?)
                OR LOWER(date) LIKE LOWER(?)
                )
                AND amount{sql_operator}?
            """
        
            cursor.execute(query,(search_pattern
                        ,search_pattern
                        ,search_pattern
                        ,search_pattern
                        ,amount_value))
        else:
            query = f"""
                SELECT*
                FROM expenses
                WHERE amount{sql_operator}?
            """        
            cursor.execute(query , (amount_value,))
        
    else:
            search_pattern = f"%{search_text}%"
            cursor.execute("""
            SELECT *
            FROM expenses
            WHERE(
            LOWER(title) LIKE LOWER(?)
            OR LOWER(CAST(amount AS TEXT)) LIKE LOWER(?)
            OR LOWER(category) LIKE LOWER(?)
            OR LOWER(date) LIKE LOWER(?)
            )
    """,(
        search_pattern,
        search_pattern,
        search_pattern,
        search_pattern
    ))

    expenses = cursor.fetchall()

    for item in expense_tree.get_children():
        expense_tree.delete(item)

    for number, expense in enumerate(expenses , start = 1):
        expense_id , title , amount , category , date = expense
        expense_tree.insert("" ,
                            "end" ,
                            iid = str(expense_id) ,
                            values = (number ,
                                    title ,
                                    format_amount(amount) ,
                                    category ,
                                    date
                                    )
                                )

def cancel_search():
    search_entry.delete(0 , "end")
    apply_filters()

def update_row_numbers():
    items = expense_tree.get_children()

    for number , item in enumerate(items , start = 1) :
        values = list(expense_tree.item(item , "values"))
        values[0] = number

        expense_tree.item(item , values = values)

def select_expense(event):
    selected_item = expense_tree.selection()

    if selected_item :
        item = selected_item[0]

        values = expense_tree.item(item , "values")

        row_number = values[0]

def cancel_selection():
    selected_item = expense_tree.selection()

    if not selected_item :
        CTkMessagebox(title = "Missing selection" ,
                message = "No expense is selected!" ,
                icon = "cancel" ,
                justify = "center")
        return

    expense_tree.selection_remove(expense_tree.selection())

def edit_expense():
    global editing_expense_id

    selected_item = expense_tree.selection()

    if not selected_item :
        CTkMessagebox(title = "Missing selection" 
                    , message = "Please select an expense to edit!"
                    , icon = "cancel")
        return

    editing_expense_id = int(selected_item[0])

    try:
        cursor.execute(
            """
            SELECT title, amount, category, date
            FROM expenses
            WHERE id = ?
            """,
            (editing_expense_id,)
        )

        expense = cursor.fetchone()

    except sqlite3.Error as e:
        CTkMessagebox(
            title="Database Error",
            message=f"Could not retrieve expense:\n{e}",
            icon="cancel"
        )
        return

    if expense is None:
        CTkMessagebox(
            title="Error",
            message="The selected expense no longer exists.",
            icon="cancel"
        )
        return
    
    title , amount , category , date = expense

    title_entry.delete(0 , "end")
    title_entry.insert(0 , title)

    amount_entry.delete(0 , "end")
    amount_entry.insert(0 , amount)

    category_combobox.set(category)

    date_entry.delete(0 , "end")
    date_entry.insert(0 , date)

def update_expense():
        global editing_expense_id

        if editing_expense_id is None :
            CTkMessagebox(
                title = "Missing selection"
                , message = "Please select an expense to update!"
                , icon = "cancel"
            )
            return

        title = title_entry.get().strip()
        amount = amount_entry.get()
        category = category_combobox.get()
        date = date_entry.get().strip()

        if title == "" or amount.strip() == "" or date == "" :
            CTkMessagebox(title = "Missing information" 
                        , message = "Please fill in all fields!" 
                        , icon = "cancel" , justify = "center")
            return

        valid_categories = [
            "Food",
            "Transport",
            "Shopping",
            "Entertainment",
            "Other"
        ]
        
        if category not in  valid_categories :
            CTkMessagebox(
                title = "Invalid category",
                message = "Please select a valid category!", 
                icon = "cancel",
                justify = "center"
            )
            return

        try:
            parsed_date = datetime.strptime(date, "%Y-%m-%d %H:%M:%S")
            date = parsed_date.strftime("%Y-%m-%d %H:%M:%S")
        
        except ValueError :
            CTkMessagebox(title = "Invalid date"
                        , message = "Please enter date and time in the format :\nYYYY-MM-DD HH:MM:SS" 
                        , icon = "cancel")
            return

        
        try :
                amount = float(amount)
        except ValueError :
            CTkMessagebox(title = "Invalid amount"
                        , message = "Pleasr enter a valid number for the amount!"
                        , icon = "cancel")
            return

        if not math.isfinite(amount) or amount <= 0:
            CTkMessagebox(
                title="Error",
                message="Please enter a valid positive amount."
            )
            return

        try:
            cursor.execute("""
                UPDATE expenses
                SET title = ?, amount = ?, category = ?, date = ?
                WHERE id = ?
                """, (title, amount, category, date, editing_expense_id))

            conn.commit()

        except sqlite3.Error as e:
            conn.rollback()
            CTkMessagebox(
                title="Database Error",
                message=f"Could not update expense:\n{e}",
                icon="cancel"
            )
            return

        update_total()

        current_values = expense_tree.item(str(editing_expense_id) , "values")

        expense_tree.item(str(editing_expense_id) , values = (current_values[0] , title , format_amount(amount) , category , date))
        
        CTkMessagebox(
            title = "Success" 
            ,message = "Expense updated successfully!"
            ,justify = "center"
        )

        title_entry.delete(0 , "end")
        amount_entry.delete(0 , "end")
        category_combobox.set("Select category")
        date_entry.delete(0 , "end")
        
        expense_tree.selection_remove(expense_tree.selection())

        editing_expense_id = None

def cancel_edit():
    global editing_expense_id

    if editing_expense_id is None : 
        CTkMessagebox(
            title = "No edit"
            , message = "There is no expense being edited!"
            , icon = "cancel"
        )
        return

    title_entry.delete(0 , "end")
    amount_entry.delete(0 , "end")
    category_combobox.set("Select category")
    date_entry.delete(0 , "end")

    editing_expense_id = None

def delete_expense():
    selected_item = expense_tree.selection()

    if not selected_item :
        CTkMessagebox(
            title = "Missing selection"
            , message = "Please select an expense to delete!"
            , icon = "cancel"
        )
        return

    expense_id = int(selected_item[0])

    try:
        cursor.execute(
            "DELETE FROM expenses WHERE id = ?",
            (expense_id,)
    )
        conn.commit()

    except sqlite3.Error as e:
        conn.rollback()
        CTkMessagebox(
            title="Database Error",
            message=f"Could not delete expense:\n{e}",
            icon="cancel"
        )
        return

    expense_tree.delete(selected_item[0])
    update_row_numbers()
    update_total()

    CTkMessagebox(title = "Success" 
                , message = "Expense deleted successfully!" 
                , justify = "center")

def format_amount(amount):
    try:
        amount = float(str(amount).replace("$" , "").strip())
        return f"{amount:g}$"
    except ValueError:
        return str(amount)

def filter_expenses():
    selected_category = filter_combobox.get()

    if selected_category == "All" :
        cursor.execute("""
        SELECT *
        FROM expenses
        WHERE category = ?
    """)
    else:
        cursor.execute("""
            SELECT *
            FROM expenses
            WHERE category = ?
    """ , (selected_category,))

    expenses = cursor.fetchall()

    for item in expense_tree.get_children():
        expense_tree.delete(item)

    for number, expense in enumerate(expenses , start = 1):
        expense_id,title,amount,category,date = expense
        expense_tree.insert(
            "",
            "end",
            iid = str(expense_id),
            values = (
                number,
                title,
                format_amount(amount),
                category,
                date
            )
        )

def cancel_filter():
    filter_combobox.set("All")
    apply_filters()

def parse_expense_date(expense):
    try:
        return datetime.strptime(
            expense[4],
            "%Y-%m-%d %H:%M:%S"
        )
    except (ValueError, TypeError):
        return datetime.min

def apply_filters():
    search_text = search_entry.get().strip()
    selected_category = filter_combobox.get()
    sort_option = sort_combobox.get()

    conditions = []
    parameters = []

    if selected_category != "All" :
        conditions.append("category = ?")
        parameters.append(selected_category)
    
    match = re.fullmatch(
            r"(.*?)(>=|<=|>|<|=)\s*(-?\d+(?:\.\d+)?)", search_text
        )
    text_part = ""
    text_condition = """
        (
        LOWER(title) LIKE LOWER(?)
        OR LOWER(CAST(amount AS TEXT)) LIKE LOWER(?)
        OR LOWER(category) LIKE LOWER(?)
        OR LOWER(date) LIKE LOWER(?)
        )
    """
    if match :
        text_part = match.group(1).strip()
        operator = match.group(2)
        amount_value = float(match.group(3))

    
        if text_part:
            search_pattern = f"%{text_part}%"
            conditions.append(text_condition)
            parameters.extend([search_pattern]*4)

        conditions.append(f"amount{operator} ? ")
        parameters.append(amount_value)

    elif search_text:
        search_pattern = f"%{search_text}%"
        conditions.append(text_condition)
        parameters.extend([search_pattern]*4)

    query = "SELECT * FROM expenses "

    if conditions :
        query+=" WHERE "+" AND ".join(conditions)+" "

    #Amount sorting
    if sort_option == "Amount : Low to High" :
        query += " ORDER BY amount ASC"

    elif sort_option == "Amount : High to Low" :
        query += " ORDER BY amount DESC"

    else:
        query += " ORDER BY id ASC"

    try:
        cursor.execute(query, parameters)
        expenses = cursor.fetchall()

    except sqlite3.Error as e:
        CTkMessagebox(
            title="Database Error",
            message=f"Could not retrieve expenses:\n{e}",
            icon="cancel"
        )
        return

    #Date sorting
    if sort_option == "Date : Newest First":
        expenses.sort(
            key=parse_expense_date,
            reverse=True
        )

    elif sort_option == "Date : Oldest First":
        expenses.sort(
            key=parse_expense_date
    )
    #Display expenses
    for item in expense_tree.get_children():
        expense_tree.delete(item)

    for number , expense in enumerate(expenses , start = 1):
        expense_id , title , amount , category , date = expense

        expense_tree.insert(
            "",
            "end",
            iid = str(expense_id),
            values = (
                number ,
                title ,
                format_amount(amount) ,
                category ,
                date
            )
        )

def show_expense_reports():
    report_window = ctk.CTkToplevel(root)
    report_window.title("Expense Reports")
    report_window.geometry("1000x750")
    report_window.minsize(900 , 650)
    report_window.configure(fg_color = "#0B1120")
    report_window.resizable(False, False)
    
    #window_title
    title_label = ctk.CTkLabel(
        report_window,
        text = "Expense Reports",
        font = ("Arial" , 24 , "bold"),
        text_color = "#F1F5F9"
    )
    title_label.pack(pady = 20)

    #Get expenses grouped by category
    try:
        cursor.execute("""
            SELECT category, SUM(amount), COUNT(*)
            FROM expenses
            GROUP BY category
            ORDER BY SUM(amount) DESC
        """)

        report_data = cursor.fetchall()

    except sqlite3.Error as e:
        CTkMessagebox(
            title="Database Error",
            message=f"Could not generate expense report:\n{e}",
            icon="cancel"
        )
        report_window.destroy()
        return

    if not report_data:
        empty_label = ctk.CTkLabel(
            report_window,
            text = "No expenses recorded yet.",
            font = ("Arial" , 18),
            text_color = "#94A3B8"
        )
        empty_label.pack(expand = True)

        return

    #Calculate overall totals
# Calculate overall totals
    try:
        cursor.execute("""
            SELECT
            COALESCE(SUM(amount), 0),
            COUNT(*)
            FROM expenses
        """)

        total_amount, total_transactions = cursor.fetchone()

    except sqlite3.Error as e:
        CTkMessagebox(
            title="Database Error",
            message=f"Could not calculate report totals:\n{e}",
            icon="cancel"
        )
        report_window.destroy()
        return

    #Calculate percentage for each category
    category_percentages = []
    for row in report_data:
        category = row[0]
        amount = row[1]

        percentage = (amount/total_amount) * 100 if total_amount > 0 else 0
        category_percentages.append(
            (category , amount , percentage)
            )

    def export_report():
        file_path = filedialog.asksaveasfilename(
            defaultextension = ".csv",
            filetypes = [("CSV files" , "*.csv")],
            initialfile = "expense_report.csv"
        )

        if not file_path:
            return
        try:
            with open(file_path,
                    "w",
                    newline = "",
                    encoding = "utf-8-sig") as file:
                writer = csv.writer(file)
                writer.writerow([
                    "Category",
                    "Total Amount",
                    "Transactions",
                    "Percentage"
                ])
                for category , amount , count in report_data:
                    percentage = (amount / total_amount) * 100 if total_amount > 0 else 0
                    
                    writer.writerow([
                        category,
                        amount,
                        count,
                        f"{percentage:.2f}%"
                    ])
                writer.writerow([])
                writer.writerow(["Total Expenses" , total_amount])
                writer.writerow(["Total transactions" , total_transactions])

        except (OSError, csv.Error) as e:
            CTkMessagebox(
                title="Export Error",
                message=f"Could not export report:\n{e}",
                icon="cancel"
            )
            return
        CTkMessagebox(title = "Success",
                    message = "Report exported successfully!")

    # Export Button
    export_button = ctk.CTkButton(
        report_window,
        text="Export to CSV",
        command=export_report,
        width=250,
        height=45,
        fg_color="#0F2C76",
        hover_color="#1D4ED8",
        font=("Arial", 14, "bold")
    )
    export_button.pack(
        side="bottom",
        fill="x",
        padx=25,
        pady=15
    )
    
    #summary
    summary_frame = ctk.CTkFrame(report_window, 
                                fg_color = "#172033", 
                                corner_radius = 12)
    summary_frame.pack(fill = "x" , padx = 25 , pady = 10)
    total_label = ctk.CTkLabel(summary_frame,
        text = f"Total Expenses: {format_amount(total_amount)}",
        font = ("Arial" , 22 , "bold") , text_color = "#F1F5F9"
        )
    total_label.pack(pady = (20 , 8))

    count_label = ctk.CTkLabel(
        summary_frame,
        text = f"Total Transactions: {total_transactions}",
        font = ("Arial" , 15),
        text_color = "#94A3B8"
    )
    count_label.pack(pady = (5 , 20))

    #Category report table
    report_tree = ttk.Treeview(
        report_window,
        columns = ("category" , "amount" , "count" , "percentage"),
        show = "headings",
        height = 5
    )
    report_tree.heading("category", text = "Category")
    report_tree.heading("amount", text = "Total Amount")
    report_tree.heading("count", text = "Transactions")
    report_tree.heading("percentage" , text = "Percentage")

    report_tree.column("category" , anchor = "center" , width = 180)
    report_tree.column("amount" , anchor = "center" , width = 220)
    report_tree.column("count" , anchor = "center" , width = 180)
    report_tree.column("percentage" , anchor = "center" , width = 120)

    report_tree.pack(fill = "x" , expand = False , padx = 25 , pady = 10)

    for category , amount , percentage in category_percentages:
        report_tree.insert(
            "",
            "end",
            values = (category,
                    format_amount(amount),
                    next(row[2] for row in report_data if row[0] == category),
                    f"{percentage:.2f}%"
            )
        )

    chart_frame = ctk.CTkFrame(
        report_window,
        fg_color = "transparent"
    )

    chart_frame.pack(
        fill = "both",
        expand = True,
        padx = 15,
        pady = 10
    )

    chart_frame.grid_columnconfigure((0,1),weight = 1)
    chart_frame.grid_rowconfigure(0,weight = 1)

    #Create Pie Chart
    bar_colors = ["#3B82F6",
                "#F59E0B",
                "#64748B",
                "#60A5FA",
                "#D97706"]
    if category_percentages:
        categories = [row[0] for row in category_percentages]
        percentages = [row[2] for row in category_percentages]

        figure = Figure(figsize=(6,4))
        ax = figure.add_subplot(111)
        ax.pie(
            percentages,
            labels = categories,
            autopct = "%1.2f%%",
            startangle = 90,
            colors = [
                bar_colors[i % len(bar_colors)]
                for i in range(len(categories))
                ],
            textprops = {"color" : "#F1F5F9" , "fontsize" : 11}
        )
        ax.set_position([0.02,0.1,0.9,0.8])
        ax.set_title(
            "Expenses Distribution",
            color = "#F1F5F9"
        )
        figure.patch.set_facecolor("#0B1120")
        ax.set_facecolor("#0B1120")

        chart_canvas = FigureCanvasTkAgg(
            figure,
            master = chart_frame
        )
        chart_canvas.draw()
        chart_canvas.get_tk_widget().grid(
            row = 0,
            column = 0,
            padx = 10,
            pady = 10,
            sticky = "nsew"
        )

        #Create Bar Chart
        bar_figure = Figure(figsize = (6,4) , dpi = 100)
        bar_ax = bar_figure.add_subplot(111)

        categories = [row[0] for row in category_percentages]
        amounts = [row[1] for row in category_percentages]

        bars = bar_ax.bar(categories,
                        amounts,
                        color = [
                            bar_colors[i % len(bar_colors)]
                            for i in range(len(categories))
                        ],
                        width = 0.65
                        )

        bar_ax.bar_label(
            bars,
            labels = [format_amount(amount) for amount in amounts],
            padding = 5,
            color = "#F1F5F9",
            fontsize = 11
        )
        bar_ax.margins(y = 0.15)

        bar_ax.set_title("Expenses by Category" , color = "#F1F5F9")
        bar_ax.set_xlabel("Category" , color = "#F1F5F9")
        bar_ax.set_ylabel("Amount ($)" , color = "#F1F5F9")

        bar_ax.tick_params(axis = "x" , colors = "#F1F5F9")
        bar_ax.tick_params(axis = "y" , colors = "#F1F5F9")

        bar_figure.patch.set_facecolor("#0B1120")
        bar_ax.set_facecolor("#172033")

        bar_figure.tight_layout()
        bar_canvas = FigureCanvasTkAgg(bar_figure , master = chart_frame)
        bar_canvas.draw()

        bar_canvas.get_tk_widget().grid(
            row = 0,
            column = 1,
            padx = 10,
            pady = 10,
            sticky = "nsew")

#Project_widgets

root.grid_rowconfigure(0 , weight = 1)
root.grid_columnconfigure(0 , weight = 1)

main_frame = ctk.CTkFrame(
    root,
    fg_color = "transparent"
)

main_frame.grid(
    row = 0,
    column = 0,
    padx = 30,
    pady = 25,
    sticky = "nsew"
)

main_frame.grid_columnconfigure(0 , weight = 1)
main_frame.grid_columnconfigure(1 , weight = 1)
main_frame.grid_rowconfigure(2 , weight = 1)


header_label = ctk.CTkLabel(
    main_frame,
    text = "EXPENSE TRACKER",
    font = ("Arial" , 28 , "bold"),
    text_color = "#F1F5F9"
)

header_label.grid(
    row = 0,
    column = 0,
    columnspan = 2,
    padx = 10,
    pady = (0,20),
    sticky = "w"
)


subtitle_label = ctk.CTkLabel(
    main_frame,
    text = "Manage your money, track your expenses.",
    font = ("Arial" , 13),
    text_color = "#94A3B8"
)
subtitle_label.grid(
    row = 0,
    column = 0,
    columnspan = 2,
    padx = 10,
    pady = (42,0),
    sticky = "w"
)

status_frame = ctk.CTkFrame(
    main_frame,
    fg_color="transparent"
)

status_frame.grid(
    row=1,
    column=0,
    columnspan=2,
    padx=10,
    pady=(15, 20),
    sticky="ew"
)

status_frame.grid_columnconfigure((0, 1, 2), weight=1)

#Total Expenses Card
total_card = ctk.CTkFrame(
    status_frame,
    fg_color="#172033",
    corner_radius=18,
    border_width = 1,
    border_color = "#263449",
    height = 110
)
total_card.grid(row=0, column=0, padx=10, pady = 5 , sticky="ew")
total_card.grid_propagate(False)

ctk.CTkLabel(
    total_card,
    text="TOTAL EXPENSES",
    font=("Arial", 12, "bold"),
    text_color="#94A3B8"
).pack(pady=(15, 5))

total_value = ctk.CTkLabel(
    total_card,
    text="0",
    font=("Arial", 24, "bold"),
    text_color="#F1F5F9"
)
total_value.pack(pady=(0, 15))


# Transactions Card
transactions_card = ctk.CTkFrame(
    status_frame,
    fg_color="#172033",
    corner_radius=18,
    border_width = 1,
    border_color = "#263449",
    height = 110
)
transactions_card.grid(row=0, column=1, padx=10, pady=5, sticky="ew")
transactions_card.grid_propagate(False)

ctk.CTkLabel(
    transactions_card,
    text="TRANSACTIONS",
    font=("Arial", 12, "bold"),
    text_color="#94A3B8"
).pack(pady=(15, 5))

transactions_value = ctk.CTkLabel(
    transactions_card,
    text="0",
    font=("Arial", 24, "bold"),
    text_color="#F1F5F9"
)
transactions_value.pack(pady=(0, 15))


# Average Expense Card
average_card = ctk.CTkFrame(
    status_frame,
    fg_color="#172033",
    corner_radius=18,
    border_width = 1,
    border_color = "#263449",
    height = 110
)
average_card.grid(row=0, column=2, padx=10, pady=5, sticky="ew")
average_card.grid_propagate(False)

ctk.CTkLabel(
    average_card,
    text="AVERAGE EXPENSE",
    font=("Arial", 12, "bold"),
    text_color="#94A3B8"
).pack(pady=(15, 5))

average_value = ctk.CTkLabel(
    average_card,
    text="0",
    font=("Arial", 24, "bold"),
    text_color="#F1F5F9"
)
average_value.pack(pady=(0, 15))

#Left Panel
left_frame = ctk.CTkFrame(
    main_frame,
    width = 330,
    corner_radius = 18,
    fg_color = "#172033"
)

left_frame.grid(
    row = 2,
    column = 0,
    padx = (0,15),
    sticky = "nsew"
)

left_frame.grid_propagate(False)

#Right Panel
right_frame = ctk.CTkFrame(
    main_frame,
    corner_radius = 18,
    fg_color = "#172033"
)

right_frame.grid(
    row = 2,
    column = 1,
    sticky = "nsew"
)

right_frame.grid_columnconfigure((0,1,2,3) , weight = 1)
right_frame.grid_rowconfigure(4 , weight = 1)

form_title = ctk.CTkLabel(
    left_frame,
    text = "Add New Expense",
    font = ("Arial" , 20 , "bold")
)
form_title.grid(row = 0,
                column = 0,
                columnspan = 2,
                padx = 20,
                pady = (25 , 20)
                )


title_label = ctk.CTkLabel(left_frame , text = "Title")
title_entry = ctk.CTkEntry(left_frame ,
                        width = 180 ,
                        fg_color = "#263449" ,
                        text_color = "#F1F5F9" ,
                        border_color = "#334155" ,
                        border_width = 1)
title_label.grid(row = 1 , column = 0  , padx = 15 , pady = 10 , sticky = "w")
title_entry.grid(row = 1 , column = 1 , padx = 15 , pady = 10)


amount_label = ctk.CTkLabel(left_frame , text = "Amount")
amount_entry = ctk.CTkEntry(left_frame ,
                            width = 180,
                            fg_color = "#263449" ,
                            text_color = "#F1F5F9" ,
                            border_color = "#334155" ,
                            border_width = 1)
amount_label.grid(row = 2 , column = 0 , padx = 15 , pady = 10 , sticky = "w" )
amount_entry.grid(row = 2 , column = 1 , padx = 15 , pady = 10 )


category_label = ctk.CTkLabel(left_frame , text = "Category")
category_combobox = ctk.CTkComboBox(left_frame , values = [
    "Food" 
    , "Transport"
    , "Shopping"
    , "Entertainment"
    , "Other"],
    width = 180,
    fg_color = "#263449" ,
    text_color = "#F1F5F9" ,
    border_color = "#334155" ,
    border_width = 1,
    button_color = "#0F2C76",
    button_hover_color = "#1A3D91",
    dropdown_fg_color = "#1E293B",
    dropdown_text_color = "#F1F5F9",
    dropdown_hover_color = "#0F2C76"
)
category_label.grid(row = 3 , column = 0 , padx =15 , pady = 10 , sticky = "w")
category_combobox.grid(row = 3 , column = 1 , padx = 15 , pady = 10 )
category_combobox.set("Select category")


date_label = ctk.CTkLabel(left_frame , text = "Date")
date_entry = ctk.CTkEntry(left_frame ,
                        width = 180 ,
                        fg_color = "#263449" ,
                        text_color = "#F1F5F9" ,
                        border_color = "#334155" ,
                        border_width = 1,
                        placeholder_text = "YYYY-MM-DD HH:MM:SS" )
date_label.grid(row = 4 , column = 0 , padx = 15 , pady = 10 , sticky = "w" )
date_entry.grid(row = 4 , column = 1 , padx = 15 , pady = 10 )


add_button = ctk.CTkButton(left_frame , text = "Add expense" , command = add_expense)
add_button.grid(row = 5 , column = 1 , columnspan = 20 , padx = 20 , pady = 20 )


cancel_selection_button = ctk.CTkButton(right_frame , text = "Cancel selection" , command = cancel_selection)
cancel_selection_button.grid(row = 5 , column = 3 , padx = 8 , pady = 12 , sticky = "ew")


delete_button = ctk.CTkButton(right_frame , text = "Delete expense" , command = delete_expense)
delete_button.grid(row = 5 , column = 2 , padx = 8 , pady = 12 , sticky = "ew")


edit_button = ctk.CTkButton(right_frame , text = "Edit expense" , command = edit_expense)
edit_button.grid(row = 5 , column = 0 , padx = 8 , pady = 12 , sticky = "ew")



update_button = ctk.CTkButton(right_frame , text = "Update expense" , command = update_expense)
update_button.grid(row = 5 , column = 1 , padx = 8 , pady = 12 , sticky = "ew")


cancel_edit_button = ctk.CTkButton(right_frame , text = "Cancel edit" , command = cancel_edit)
cancel_edit_button.grid(row = 6 , column = 0 , columnspan = 2 , padx = 8 , pady = 5 , sticky = "ew")

report_button = ctk.CTkButton(
    right_frame,
    text = "Expense Reports",
    command = show_expense_reports
)
report_button.grid(row = 6 , column = 2 , columnspan = 2 , padx = 8 , pady = 10 , sticky = "ew")

transactions_title = ctk.CTkLabel(
    right_frame,
    text = "Transactions",
    font = ("Arial" , 22 , "bold")
)
transactions_title.grid(row = 0,
                        column = 0 ,
                        columnspan = 4,
                        padx = 20,
                        pady = (20 , 15),
                        sticky ="w")

search_label = ctk.CTkLabel(right_frame , text = "Search")
search_label.grid(row = 1 , column = 0 , padx = 10 , pady = 10)
search_entry = ctk.CTkEntry(right_frame ,
                            width = 180 ,
                            fg_color = "#263449" ,
                            text_color = "#F1F5F9" ,
                            border_color = "#334155" ,
                            border_width = 1)
search_entry.grid(row = 1 , column = 1 , padx = 10 , pady = 10)
search_button = ctk.CTkButton(right_frame , text = "Search" , command = apply_filters)
search_button.grid(row = 1 , column = 2 , padx = 10 , pady = 10)


cancel_search_button = ctk.CTkButton(right_frame , text = "Clear Search" , command = cancel_search)
cancel_search_button.grid(row = 1 , column = 3 , padx = 10 , pady = 10)


sort_label = ctk.CTkLabel(
    right_frame,
    text = "Sort By"
)
sort_label.grid(row = 3 , column = 0  , padx = 10 , pady = 10)
sort_combobox = ctk.CTkComboBox(
    right_frame,
    values = [
        "Default",
        "Amount : Low to High",
        "Amount : High to Low",
        "Date : Newest First",
        "Date : Oldest First"
    ],
    width = 180,
    fg_color = "#263449",
    text_color = "#F1F5F9",
    border_color = "#334155",
    border_width = 1,
    button_color = "#0F2C76",
    button_hover_color = "#1A3D91",
    dropdown_fg_color = "#1E293B",
    dropdown_text_color = "#F1F5F9",
    dropdown_hover_color = "#0F2C76"
)
sort_combobox.grid(row = 3 , column = 1 , padx = 10 , pady = 10)
sort_combobox.set("Default")
sort_button = ctk.CTkButton(right_frame ,
                            text = "Sort" ,
                            command = apply_filters ,
                            fg_color = "#0F2C76",
                            text_color = "#F1F5F9")
sort_button.grid(row = 3 , column = 2 , padx = 10 , pady = 10)

#Category Filter

filter_label = ctk.CTkLabel(right_frame , text = "Category")
filter_label.grid(row = 2 , column = 0 , padx = 10 , pady = 10)
filter_combobox = ctk.CTkComboBox(
    right_frame, 
    values = [
        "All" ,
        "Food",
        "Transport",
        "Shopping",
        "Entertainment",
        "Other"
    ],
    width = 180,
    fg_color = "#263449" ,
    text_color = "#F1F5F9" ,
    border_color = "#334155" ,
    border_width = 1,
    button_color = "#0F2C76",
    button_hover_color = "#1A3D91",
    dropdown_fg_color = "#1E293B",
    dropdown_text_color = "#F1F5F9",
    dropdown_hover_color = "#0F2C76"
)
filter_combobox.grid(row = 2 , column = 1 , padx = 10 , pady = 10)

filter_button = ctk.CTkButton(
    right_frame,
    text = "Filter",
    command = apply_filters
)

filter_button.grid(row =2 , column = 2 , padx = 10 , pady = 10)

cancel_filter_button = ctk.CTkButton(
    right_frame,
    text = "Clear Filter",
    command = cancel_filter
)
cancel_filter_button.grid(row = 2,column = 3,padx = 10,pady = 10)


#Treeview
style = ttk.Style()

style.theme_use("clam")

style.configure(
    "Treeview",
    background = "#1E293B",
    foreground = "#E2E8F0",
    fieldbackground = "#1E293B",
    rowheight = 40,
    font = ("Arial" , 11),
    borderwidth = 0
    )

style.configure(
    "Treeview.Heading",
    background = "#172033",
    foreground = "#FFFFFF",
    font = ("Arial" , 11),
    relief = "flat"
)

style.map(
    "Treeview",
    background = [("selected" , "#0F766E")],
    foreground = [("selected" , "#FFFFFF")]
)

style.map(
    "Treeview.Heading",
    background = [("active" , "#334155")]
)

expense_tree = ttk.Treeview(right_frame , columns = ("row" , "Title" , "Amount" , "Category" , "Date") , show = "headings")
expense_tree.heading("row" , text = "#")
expense_tree.heading("Title" , text = "Title")
expense_tree.heading("Amount" , text = "Amount")
expense_tree.heading("Category" , text = "Category")
expense_tree.heading("Date" , text = "Date")


expense_tree.column("row" , width = 40)
expense_tree.column("Title" , width = 90)
expense_tree.column("Amount" , width =70)
expense_tree.column("Category" , width = 100)
expense_tree.column("Date" , width = 90)


expense_tree.grid(row = 4 , column = 0 , columnspan = 4 ,  padx = 15 , pady = 15 , sticky = "nseW")
expense_tree.bind("<<TreeviewSelect>>" , select_expense)


button_color = "#0F2C76"
hover_color = "#0F2C76"

all_buttons = (
    add_button , search_button , cancel_search_button,
    filter_button , cancel_filter_button , edit_button,
    update_button , delete_button , cancel_edit_button,
    cancel_selection_button , report_button
)

for button in all_buttons :
    button.configure(
        fg_color = button_color,
        hover_color = button_color,
        text_color = "#FFFFFF"
    )

show_expenses()
update_total()

def on_closing():
    conn.close()
    root.destroy()

root.protocol("WM_DELETE_WINDOW", on_closing)

root.mainloop()