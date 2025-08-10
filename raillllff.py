import tkinter as tk
from tkinter import messagebox, ttk
import cx_Oracle
from datetime import date
import pandas as pd
from fpdf import FPDF

# Oracle connection
conn = cx_Oracle.connect("system", "connect", "localhost:1521/XE")
cur = conn.cursor()

# Global login session
session = {'user_id': None, 'username': '', 'is_admin': False}

def clear_frame():
    for widget in root.winfo_children():
        widget.destroy()

def start_screen():
    clear_frame()
    root.geometry("400x300")
    tk.Label(root, text="Login as:", font=('Arial', 16)).pack(pady=20)
    tk.Button(root, text="Admin", command=admin_login_screen, width=20).pack(pady=10)
    tk.Button(root, text="User", command=user_login_register_screen, width=20).pack(pady=10)

def admin_login_screen():
    clear_frame()
    tk.Label(root, text="Admin Login", font=('Arial', 16)).pack(pady=10)

    tk.Label(root, text="Username").pack()
    admin_user = tk.Entry(root)
    admin_user.pack()

    tk.Label(root, text="Password").pack()
    admin_pass = tk.Entry(root, show="*")
    admin_pass.pack()

    def login():
        uname = admin_user.get()
        pwd = admin_pass.get()
        cur.execute("SELECT * FROM admin_user WHERE username=:1 AND password=:2", (uname, pwd))
        if cur.fetchone():
            session['is_admin'] = True
            session['username'] = uname
            admin_dashboard()
        else:
            messagebox.showerror("Error", "Invalid admin credentials")

    tk.Button(root, text="Login", command=login).pack(pady=10)
    tk.Button(root, text="Back", command=start_screen).pack()

def user_login_register_screen():
    clear_frame()
    tk.Label(root, text="User Panel", font=('Arial', 16)).pack(pady=10)
    tk.Button(root, text="Login", command=user_login_screen, width=20).pack(pady=10)
    tk.Button(root, text="Register", command=user_register_screen, width=20).pack(pady=10)
    tk.Button(root, text="Back", command=start_screen).pack()

def user_login_screen():
    clear_frame()
    tk.Label(root, text="User Login", font=('Arial', 16)).pack(pady=10)
    tk.Label(root, text="Username").pack()
    uname_entry = tk.Entry(root)
    uname_entry.pack()
    tk.Label(root, text="Password").pack()
    pwd_entry = tk.Entry(root, show="*")
    pwd_entry.pack()

    def login_user():
        uname = uname_entry.get()
        pwd = pwd_entry.get()
        cur.execute("SELECT user_id FROM users WHERE username=:1 AND password=:2", (uname, pwd))
        row = cur.fetchone()
        if row:
            session['user_id'] = row[0]
            session['username'] = uname
            session['is_admin'] = False
            user_dashboard()
        else:
            messagebox.showerror("Login Failed", "Invalid credentials.")

    tk.Button(root, text="Login", command=login_user).pack(pady=10)
    tk.Button(root, text="Back", command=user_login_register_screen).pack()

def user_register_screen():
    clear_frame()
    tk.Label(root, text="User Registration", font=('Arial', 16)).pack(pady=10)
    tk.Label(root, text="Username").pack()
    uname_entry = tk.Entry(root)
    uname_entry.pack()
    tk.Label(root, text="Password").pack()
    pwd_entry = tk.Entry(root, show="*")
    pwd_entry.pack()

    def register_user():
        uname = uname_entry.get()
        pwd = pwd_entry.get()
        try:
            cur.execute("INSERT INTO users (user_id, username, password) VALUES (users_seq.NEXTVAL, :1, :2)", (uname, pwd))
            conn.commit()
            messagebox.showinfo("Success", "Registered successfully.")
            user_login_screen()
        except cx_Oracle.IntegrityError:
            messagebox.showerror("Error", "Username already exists.")

    tk.Button(root, text="Register", command=register_user).pack(pady=10)
    tk.Button(root, text="Back", command=user_login_register_screen).pack()

def user_dashboard():
    clear_frame()
    tk.Label(root, text=f"Welcome {session['username']}", font=('Arial', 14)).pack(pady=10)
    tk.Button(root, text="Search Trains", command=search_trains).pack(pady=5)
    tk.Button(root, text="Booking History", command=view_booking_history).pack(pady=5)
    tk.Button(root, text="Cancel Ticket", command=cancel_ticket).pack(pady=5)
    tk.Button(root, text="Export to Excel/PDF", command=export_data).pack(pady=5)
    tk.Button(root, text="Logout", command=start_screen).pack(pady=10)

def admin_dashboard():
    clear_frame()
    tk.Label(root, text="Admin Dashboard", font=('Arial', 16)).pack(pady=10)
    tk.Button(root, text="View All Reservations", command=view_all_reservations).pack(pady=5)
    tk.Button(root, text="Export All to Excel/PDF", command=export_data_admin).pack(pady=5)
    tk.Button(root, text="Logout", command=start_screen).pack(pady=10)

def search_trains():
    clear_frame()
    tk.Label(root, text="Train Search", font=('Arial', 14)).pack(pady=10)
    tk.Label(root, text="Source").pack()
    src = tk.Entry(root)
    src.pack()
    tk.Label(root, text="Destination").pack()
    dst = tk.Entry(root)
    dst.pack()
    tk.Label(root, text="Travel Date (YYYY-MM-DD)").pack()
    date_entry = tk.Entry(root)
    date_entry.pack()

    def show_results():
        cur.execute("""
            SELECT ts.schedule_id, t.train_name, t.source, t.destination, ts.travel_date, ts.seats_available
            FROM trains t JOIN train_schedule ts ON t.train_id = ts.train_id
            WHERE t.source=:1 AND t.destination=:2 AND ts.travel_date = TO_DATE(:3, 'YYYY-MM-DD')
        """, (src.get(), dst.get(), date_entry.get()))
        results = cur.fetchall()
        if not results:
            messagebox.showerror("No Trains", "No trains found.")
            return
        for widget in root.winfo_children():
            widget.destroy()
        tk.Label(root, text="Available Trains", font=('Arial', 14)).pack(pady=10)
        for sched in results:
            info = f"{sched[1]} | {sched[4].strftime('%Y-%m-%d')} | Seats: {sched[5]}"
            tk.Button(root, text=info, command=lambda s=sched: reserve_ticket(s)).pack(pady=5)
        tk.Button(root, text="Back", command=user_dashboard).pack(pady=10)

    tk.Button(root, text="Search", command=show_results).pack(pady=10)
    tk.Button(root, text="Back", command=user_dashboard).pack()

def reserve_ticket(schedule):
    clear_frame()
    tk.Label(root, text="Passenger Details", font=('Arial', 14)).pack(pady=10)
    tk.Label(root, text="Name").pack()
    name = tk.Entry(root)
    name.pack()
    tk.Label(root, text="Age").pack()
    age = tk.Entry(root)
    age.pack()
    tk.Label(root, text="Gender").pack()
    gender = tk.Entry(root)
    gender.pack()

    def confirm():
        cur.execute("SELECT NVL(MAX(passenger_id), 0) + 1 FROM passengers")
        pid = cur.fetchone()[0]
        cur.execute("INSERT INTO passengers VALUES (:1, :2, :3, :4)", (pid, name.get(), int(age.get()), gender.get()))
        cur.execute("SELECT NVL(MAX(reservation_id), 0) + 1 FROM reservations")
        rid = cur.fetchone()[0]
        cur.execute("""INSERT INTO reservations VALUES (:1, :2, :3, :4, SYSDATE, 'CONFIRMED')""",
                    (rid, session['user_id'], pid, schedule[0]))
        conn.commit()
        messagebox.showinfo("Success", "Ticket reserved.")
        user_dashboard()

    tk.Button(root, text="Reserve", command=confirm).pack(pady=10)
    tk.Button(root, text="Back", command=user_dashboard).pack()

def view_booking_history():
    clear_frame()
    cur.execute("""
        SELECT r.reservation_id, p.name, p.age, p.gender, ts.travel_date, t.train_name, r.status
        FROM reservations r JOIN passengers p ON r.passenger_id = p.passenger_id
        JOIN train_schedule ts ON r.schedule_id = ts.schedule_id
        JOIN trains t ON ts.train_id = t.train_id
        WHERE r.user_id = :1
    """, (session['user_id'],))
    rows = cur.fetchall()
    tk.Label(root, text="Booking History", font=('Arial', 14)).pack(pady=10)
    for r in rows:
        info = f"{r[1]} | {r[5]} | {r[4].strftime('%Y-%m-%d')} | {r[6]}"
        tk.Label(root, text=info).pack()
    tk.Button(root, text="Back", command=user_dashboard).pack(pady=10)

def cancel_ticket():
    clear_frame()
    tk.Label(root, text="Cancel Ticket", font=('Arial', 14)).pack(pady=10)
    tk.Label(root, text="Reservation ID").pack()
    rid_entry = tk.Entry(root)
    rid_entry.pack()
    tk.Label(root, text="Reason").pack()
    reason = tk.Entry(root)
    reason.pack()

    def cancel():
        rid = int(rid_entry.get())
        cur.execute("SELECT * FROM reservations WHERE reservation_id=:1 AND user_id=:2", (rid, session['user_id']))
        if not cur.fetchone():
            messagebox.showerror("Error", "Invalid reservation ID")
            return
        cur.execute("INSERT INTO cancelled_tickets VALUES (cancelled_tickets_seq.NEXTVAL, :1, SYSDATE, :2)", (rid, reason.get()))
        cur.execute("DELETE FROM reservations WHERE reservation_id=:1", (rid,))
        conn.commit()
        messagebox.showinfo("Cancelled", "Reservation cancelled.")
        user_dashboard()

    tk.Button(root, text="Cancel Ticket", command=cancel).pack(pady=10)
    tk.Button(root, text="Back", command=user_dashboard).pack()

def export_data():
    cur.execute("""
        SELECT r.reservation_id, p.name, p.age, p.gender, t.train_name, ts.travel_date, r.status
        FROM reservations r JOIN passengers p ON r.passenger_id = p.passenger_id
        JOIN train_schedule ts ON r.schedule_id = ts.schedule_id
        JOIN trains t ON ts.train_id = t.train_id
        WHERE r.user_id = :1
    """, (session['user_id'],))
    rows = cur.fetchall()
    cols = ['Reservation ID', 'Name', 'Age', 'Gender', 'Train', 'Date', 'Status']
    df = pd.DataFrame(rows, columns=cols)
    df.to_excel("user_bookings.xlsx", index=False)
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=10)
    for i, row in df.iterrows():
        pdf.cell(200, 10, txt=str(row.values.tolist()), ln=True)
    pdf.output("user_bookings.pdf")
    messagebox.showinfo("Exported", "Data exported to Excel and PDF.")

def view_all_reservations():
    clear_frame()
    cur.execute("SELECT * FROM reservations")
    rows = cur.fetchall()
    tk.Label(root, text="All Reservations", font=('Arial', 14)).pack(pady=10)
    for row in rows:
        tk.Label(root, text=str(row)).pack()
    tk.Button(root, text="Back", command=admin_dashboard).pack(pady=10)

def export_data_admin():
    cur.execute("SELECT * FROM reservations")
    rows = cur.fetchall()
    df = pd.DataFrame(rows, columns=['ResID', 'UserID', 'PassengerID', 'ScheduleID', 'BookingDate', 'Status'])
    df.to_excel("all_bookings.xlsx", index=False)
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=10)
    for i, row in df.iterrows():
        pdf.cell(200, 10, txt=str(row.values.tolist()), ln=True)
    pdf.output("all_bookings.pdf")
    messagebox.showinfo("Exported", "All bookings exported.")

# ----------------
root = tk.Tk()
root.title("Railway Reservation System")
start_screen()
root.mainloop()
