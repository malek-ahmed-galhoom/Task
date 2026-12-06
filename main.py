
import customtkinter as ctk
import sqlite3
import hashlib
import os
from tkinter import messagebox
from datetime import datetime

# ==========================================
# UNIFLOW - SMART STUDENT MANAGEMENT SYSTEM
# ==========================================

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

APP_NAME = "UniFlow"
DB_NAME = "uniflow.db"

COLORS = {
    "dark": {
        "bg": "#0B1120",
        "sidebar": "#111B2E",
        "card": "#17243A",
        "card2": "#1D2C45",
        "text": "#F1F5F9",
        "muted": "#94A3B8",
        "accent": "#38BDF8",
        "success": "#34D399",
        "danger": "#FB7185",
        "border": "#293B56"
    },
    "light": {
        "bg": "#F1F5F9",
        "sidebar": "#FFFFFF",
        "card": "#FFFFFF",
        "card2": "#E8F0FA",
        "text": "#172033",
        "muted": "#64748B",
        "accent": "#0284C7",
        "success": "#059669",
        "danger": "#E11D48",
        "border": "#DCE5EF"
    }
}


# ==========================================
# DATABASE
# ==========================================

class Database:

    def __init__(self):
        self.conn = sqlite3.connect(DB_NAME)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.create_tables()

    def create_tables(self):
        cursor = self.conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                priority TEXT DEFAULT 'Medium',
                status TEXT DEFAULT 'Pending',
                due_date TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS subjects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS grades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                subject TEXT NOT NULL,
                score REAL NOT NULL,
                total REAL NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)

        self.conn.commit()

    @staticmethod
    def hash_password(password):
        return hashlib.sha256(password.encode()).hexdigest()

    def register(self, username, password):
        try:
            self.conn.execute(
                "INSERT INTO users(username, password) VALUES (?, ?)",
                (username, self.hash_password(password))
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def login(self, username, password):
        result = self.conn.execute(
            "SELECT id FROM users WHERE username=? AND password=?",
            (username, self.hash_password(password))
        ).fetchone()

        return result[0] if result else None

    def get_tasks(self, user_id):
        return self.conn.execute(
            "SELECT id,title,priority,status,due_date FROM tasks "
            "WHERE user_id=? ORDER BY id DESC",
            (user_id,)
        ).fetchall()

    def add_task(self, user_id, title, priority, due_date):
        self.conn.execute(
            "INSERT INTO tasks(user_id,title,priority,due_date) "
            "VALUES(?,?,?,?)",
            (user_id, title, priority, due_date)
        )
        self.conn.commit()

    def update_task(self, task_id, status):
        self.conn.execute(
            "UPDATE tasks SET status=? WHERE id=?",
            (status, task_id)
        )
        self.conn.commit()

    def delete_task(self, task_id):
        self.conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))
        self.conn.commit()

    def get_subjects(self, user_id):
        return self.conn.execute(
            "SELECT id,name FROM subjects WHERE user_id=? ORDER BY id DESC",
            (user_id,)
        ).fetchall()

    def add_subject(self, user_id, name):
        self.conn.execute(
            "INSERT INTO subjects(user_id,name) VALUES(?,?)",
            (user_id, name)
        )
        self.conn.commit()

    def delete_subject(self, subject_id):
        self.conn.execute(
            "DELETE FROM subjects WHERE id=?", (subject_id,)
        )
        self.conn.commit()

    def get_grades(self, user_id):
        return self.conn.execute(
            "SELECT id,subject,score,total FROM grades "
            "WHERE user_id=? ORDER BY id DESC",
            (user_id,)
        ).fetchall()

    def add_grade(self, user_id, subject, score, total):
        self.conn.execute(
            "INSERT INTO grades(user_id,subject,score,total) "
            "VALUES(?,?,?,?)",
            (user_id, subject, score, total)
        )
        self.conn.commit()

    def delete_grade(self, grade_id):
        self.conn.execute("DELETE FROM grades WHERE id=?", (grade_id,))
        self.conn.commit()


# ==========================================
# MAIN APPLICATION
# ==========================================

class UniFlow(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.db = Database()
        self.user_id = None
        self.username = None
        self.theme = self.load_theme()
        self.timer_seconds = 25 * 60
        self.timer_running = False
        self.timer_job = None

        ctk.set_appearance_mode(self.theme)

        self.title("UniFlow | Student Management System")
        self.geometry("1200x750")
        self.minsize(950, 600)

        self.configure(fg_color=self.c("bg"))

        self.show_login()

    def load_theme(self):
        try:
            with open("theme.txt", "r") as file:
                theme = file.read().strip()
                return theme if theme in COLORS else "dark"
        except FileNotFoundError:
            return "dark"

    def save_theme(self):
        with open("theme.txt", "w") as file:
            file.write(self.theme)

    def c(self, key):
        return COLORS[self.theme][key]

    def clear_screen(self):
        for widget in self.winfo_children():
            widget.destroy()

    def make_button(self, parent, text, command, color=None):
        return ctk.CTkButton(
            parent,
            text=text,
            command=command,
            fg_color=color or self.c("accent"),
            hover_color=self.c("card2"),
            text_color="#FFFFFF",
            corner_radius=10,
            height=38,
            font=("Segoe UI", 13, "bold")
        )

    def make_entry(self, parent, placeholder):
        return ctk.CTkEntry(
            parent,
            placeholder_text=placeholder,
            height=42,
            corner_radius=10,
            border_color=self.c("border"),
            fg_color=self.c("card"),
            text_color=self.c("text")
        )

    # ======================================
    # LOGIN / REGISTER
    # ======================================

    def show_login(self):
        self.clear_screen()
        self.configure(fg_color=self.c("bg"))

        container = ctk.CTkFrame(
            self, fg_color=self.c("card"),
            corner_radius=22, width=430, height=520
        )
        container.place(relx=0.5, rely=0.5, anchor="center")
        container.pack_propagate(False)

        ctk.CTkLabel(
            container, text="◆  UNIFLOW",
            font=("Segoe UI", 30, "bold"),
            text_color=self.c("accent")
        ).pack(pady=(55, 10))

        ctk.CTkLabel(
            container,
            text="Your Academic Life, Organized.",
            text_color=self.c("muted"),
            font=("Segoe UI", 13)
        ).pack(pady=(0, 35))

        self.login_user = self.make_entry(container, "Username")
        self.login_user.pack(fill="x", padx=45, pady=9)

        self.login_pass = self.make_entry(container, "Password")
        self.login_pass.configure(show="*")
        self.login_pass.pack(fill="x", padx=45, pady=9)

        self.make_button(
            container, "SIGN IN", self.login_action
        ).pack(fill="x", padx=45, pady=(20, 12))

        ctk.CTkButton(
            container,
            text="Create a new account",
            fg_color="transparent",
            text_color=self.c("accent"),
            hover_color=self.c("card2"),
            command=self.show_register
        ).pack(pady=8)

        ctk.CTkLabel(
            container,
            text="UNIFLOW • STUDENT PRODUCTIVITY",
            text_color=self.c("muted"),
            font=("Segoe UI", 10)
        ).pack(side="bottom", pady=20)

    def login_action(self):
        username = self.login_user.get().strip()
        password = self.login_pass.get()

        if not username or not password:
            messagebox.showwarning("Missing Data", "Enter your username and password.")
            return

        user_id = self.db.login(username, password)

        if user_id:
            self.user_id = user_id
            self.username = username
            self.show_dashboard()
        else:
            messagebox.showerror("Login Failed", "Incorrect username or password.")

    def show_register(self):
        self.clear_screen()

        container = ctk.CTkFrame(
            self, fg_color=self.c("card"),
            corner_radius=22, width=430, height=510
        )
        container.place(relx=0.5, rely=0.5, anchor="center")
        container.pack_propagate(False)

        ctk.CTkLabel(
            container, text="CREATE ACCOUNT",
            font=("Segoe UI", 26, "bold"),
            text_color=self.c("accent")
        ).pack(pady=(55, 35))

        self.reg_user = self.make_entry(container, "Choose username")
        self.reg_user.pack(fill="x", padx=45, pady=10)

        self.reg_pass = self.make_entry(container, "Choose password")
        self.reg_pass.configure(show="*")
        self.reg_pass.pack(fill="x", padx=45, pady=10)

        self.reg_confirm = self.make_entry(container, "Confirm password")
        self.reg_confirm.configure(show="*")
        self.reg_confirm.pack(fill="x", padx=45, pady=10)

        self.make_button(
            container, "CREATE ACCOUNT", self.register_action
        ).pack(fill="x", padx=45, pady=20)

        ctk.CTkButton(
            container, text="Back to Login",
            fg_color="transparent",
            text_color=self.c("accent"),
            command=self.show_login
        ).pack()

    def register_action(self):
        username = self.reg_user.get().strip()
        password = self.reg_pass.get()
        confirm = self.reg_confirm.get()

        if len(username) < 3 or len(password) < 6:
            messagebox.showwarning(
                "Invalid Data",
                "Username must have at least 3 characters and password at least 6."
            )
            return

        if password != confirm:
            messagebox.showerror("Error", "Passwords do not match.")
            return

        if self.db.register(username, password):
            messagebox.showinfo("Success", "Account created successfully!")
            self.show_login()
        else:
            messagebox.showerror("Error", "This username already exists.")

    # ======================================
    # DASHBOARD LAYOUT
    # ======================================

    def show_dashboard(self):
        self.clear_screen()
        self.configure(fg_color=self.c("bg"))

        self.sidebar = ctk.CTkFrame(
            self, width=230,
            fg_color=self.c("sidebar"),
            corner_radius=0
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        self.content = ctk.CTkFrame(
            self, fg_color=self.c("bg"),
            corner_radius=0
        )
        self.content.pack(side="right", fill="both", expand=True)

        ctk.CTkLabel(
            self.sidebar, text="◆  UNIFLOW",
            font=("Segoe UI", 24, "bold"),
            text_color=self.c("accent")
        ).pack(pady=(35, 45))

        nav_items = [
            ("▦", "Dashboard", self.page_dashboard),
            ("☑", "Tasks", self.page_tasks),
            ("▤", "Subjects", self.page_subjects),
            ("▥", "Grades", self.page_grades),
            ("◷", "Focus Timer", self.page_focus),
            ("⚙", "Settings", self.page_settings)
        ]

        for icon, name, command in nav_items:
            ctk.CTkButton(
                self.sidebar,
                text=f"  {icon}   {name}",
                command=command,
                anchor="w",
                fg_color="transparent",
                hover_color=self.c("card2"),
                text_color=self.c("text"),
                height=45,
                corner_radius=9,
                font=("Segoe UI", 14)
            ).pack(fill="x", padx=15, pady=4)

        ctk.CTkLabel(
            self.sidebar,
            text=f"Logged in as\n{self.username}",
            text_color=self.c("muted"),
            font=("Segoe UI", 12)
        ).pack(side="bottom", pady=(10, 8))

        ctk.CTkButton(
            self.sidebar,
            text="Log Out",
            fg_color=self.c("danger"),
            hover_color="#BE123C",
            command=self.logout
        ).pack(side="bottom", fill="x", padx=20, pady=(5, 25))

        self.page_dashboard()

    def page_header(self, title, subtitle):
        for widget in self.content.winfo_children():
            widget.destroy()

        header = ctk.CTkFrame(self.content, fg_color="transparent")
        header.pack(fill="x", padx=35, pady=(30, 20))

        ctk.CTkLabel(
            header, text=title,
            font=("Segoe UI", 28, "bold"),
            text_color=self.c("text")
        ).pack(anchor="w")

        ctk.CTkLabel(
            header, text=subtitle,
            font=("Segoe UI", 13),
            text_color=self.c("muted")
        ).pack(anchor="w", pady=5)

        return header

    def create_card(self, parent, title, value, description):
        card = ctk.CTkFrame(
            parent, fg_color=self.c("card"),
            corner_radius=15, border_width=1,
            border_color=self.c("border")
        )

        ctk.CTkLabel(
            card, text=title,
            text_color=self.c("muted"),
            font=("Segoe UI", 13)
        ).pack(anchor="w", padx=18, pady=(18, 5))

        ctk.CTkLabel(
            card, text=str(value),
            text_color=self.c("text"),
            font=("Segoe UI", 30, "bold")
        ).pack(anchor="w", padx=18)

        ctk.CTkLabel(
            card, text=description,
            text_color=self.c("accent"),
            font=("Segoe UI", 11)
        ).pack(anchor="w", padx=18, pady=(3, 18))

        return card

    # ======================================
    # DASHBOARD PAGE
    # ======================================

    def page_dashboard(self):
        self.page_header(
            "Dashboard",
            f"Welcome back, {self.username}. Here's your overview."
        )

        tasks = self.db.get_tasks(self.user_id)
        subjects = self.db.get_subjects(self.user_id)
        grades = self.db.get_grades(self.user_id)

        completed = sum(1 for task in tasks if task[3] == "Completed")
        pending = len(tasks) - completed

        stats = ctk.CTkFrame(self.content, fg_color="transparent")
        stats.pack(fill="x", padx=25)

        cards = [
            ("Total Tasks", len(tasks), "All your tasks"),
            ("Completed", completed, "Finished tasks"),
            ("Pending", pending, "Tasks remaining"),
            ("Subjects", len(subjects), "Your study subjects")
        ]

        for i, (title, value, desc) in enumerate(cards):
            card = self.create_card(stats, title, value, desc)
            card.grid(
                row=0, column=i, padx=8, pady=10,
                sticky="nsew"
            )
            stats.grid_columnconfigure(i, weight=1)

        overview = ctk.CTkFrame(
            self.content, fg_color=self.c("card"),
            corner_radius=15
        )
        overview.pack(fill="both", expand=True, padx=33, pady=20)

        ctk.CTkLabel(
            overview, text="Academic Overview",
            font=("Segoe UI", 19, "bold"),
            text_color=self.c("text")
        ).pack(anchor="w", padx=22, pady=(20, 12))

        percentage = (completed / len(tasks) * 100) if tasks else 0

        ctk.CTkLabel(
            overview, text=f"{percentage:.1f}% Task Completion",
            font=("Segoe UI", 14),
            text_color=self.c("muted")
        ).pack(anchor="w", padx=22, pady=5)

        progress = ctk.CTkProgressBar(
            overview, height=14,
            progress_color=self.c("accent")
        )
        progress.pack(fill="x", padx=22, pady=10)
        progress.set(percentage / 100)

        average = (
            sum((g[2] / g[3]) * 100 for g in grades) / len(grades)
            if grades else 0
        )

        ctk.CTkLabel(
            overview,
            text=f"Grade Average: {average:.1f}%",
            text_color=self.c("success"),
            font=("Segoe UI", 16, "bold")
        ).pack(anchor="w", padx=22, pady=12)

        ctk.CTkLabel(
            overview,
            text="Stay consistent. Small progress every day leads to big results.",
            text_color=self.c("muted"),
            font=("Segoe UI", 12)
        ).pack(anchor="w", padx=22, pady=(5, 20))

    # ======================================
    # TASKS PAGE
    # ======================================

    def page_tasks(self):
        self.page_header("Task Manager", "Organize and track your academic tasks.")

        form = ctk.CTkFrame(
            self.content, fg_color=self.c("card"),
            corner_radius=15
        )
        form.pack(fill="x", padx=35, pady=10)

        self.task_title = self.make_entry(form, "Task title")
        self.task_title.pack(
            side="left", fill="x", expand=True,
            padx=(15, 8), pady=15
        )

        self.task_priority = ctk.CTkOptionMenu(
            form, values=["Low", "Medium", "High"],
            width=110
        )
        self.task_priority.pack(side="left", padx=8)

        self.task_date = self.make_entry(form, "Due date (YYYY-MM-DD)")
        self.task_date.pack(side="left", padx=8, pady=15)

        self.make_button(
            form, "Add Task", self.add_task
        ).pack(side="left", padx=15)

        self.task_list = ctk.CTkScrollableFrame(
            self.content, fg_color="transparent"
        )
        self.task_list.pack(
            fill="both", expand=True, padx=35, pady=15
        )

        self.refresh_tasks()

    def add_task(self):
        title = self.task_title.get().strip()
        priority = self.task_priority.get()
        due_date = self.task_date.get().strip()

        if not title:
            messagebox.showwarning("Missing Data", "Enter a task title.")
            return

        if due_date:
            try:
                datetime.strptime(due_date, "%Y-%m-%d")
            except ValueError:
                messagebox.showwarning(
                    "Invalid Date", "Use YYYY-MM-DD format."
                )
                return

        self.db.add_task(self.user_id, title, priority, due_date)
        self.task_title.delete(0, "end")
        self.task_date.delete(0, "end")
        self.refresh_tasks()

    def refresh_tasks(self):
        for widget in self.task_list.winfo_children():
            widget.destroy()

        tasks = self.db.get_tasks(self.user_id)

        if not tasks:
            ctk.CTkLabel(
                self.task_list, text="No tasks yet. Add your first task!",
                text_color=self.c("muted")
            ).pack(pady=30)
            return

        for task_id, title, priority, status, due_date in tasks:
            row = ctk.CTkFrame(
                self.task_list, fg_color=self.c("card"),
                corner_radius=12
            )
            row.pack(fill="x", pady=6)

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", fill="x", expand=True, padx=15, pady=12)

            ctk.CTkLabel(
                info, text=title,
                font=("Segoe UI", 14, "bold"),
                text_color=self.c("text")
            ).pack(anchor="w")

            ctk.CTkLabel(
                info,
                text=f"{priority} Priority  •  {status}  •  Due: {due_date or 'Not set'}",
                text_color=self.c("muted"),
                font=("Segoe UI", 11)
            ).pack(anchor="w", pady=3)

            if status == "Pending":
                self.make_button(
                    row, "Complete",
                    lambda tid=task_id: self.change_task(tid, "Completed"),
                    self.c("success")
                ).pack(side="right", padx=5)

            else:
                ctk.CTkLabel(
                    row, text="✓ Completed",
                    text_color=self.c("success")
                ).pack(side="right", padx=8)

            ctk.CTkButton(
                row, text="Delete", width=65,
                fg_color=self.c("danger"),
                hover_color="#BE123C",
                command=lambda tid=task_id: self.remove_task(tid)
            ).pack(side="right", padx=8)

    def change_task(self, task_id, status):
        self.db.update_task(task_id, status)
        self.refresh_tasks()

    def remove_task(self, task_id):
        self.db.delete_task(task_id)
        self.refresh_tasks()

    # ======================================
    # SUBJECTS PAGE
    # ======================================

    def page_subjects(self):
        self.page_header("My Subjects", "Manage your university subjects.")

        form = ctk.CTkFrame(
            self.content, fg_color=self.c("card"),
            corner_radius=15
        )
        form.pack(fill="x", padx=35, pady=10)

        self.subject_entry = self.make_entry(form, "Subject name")
        self.subject_entry.pack(
            side="left", fill="x", expand=True,
            padx=15, pady=15
        )

        self.make_button(
            form, "Add Subject", self.add_subject
        ).pack(side="left", padx=15)

        self.subject_list = ctk.CTkScrollableFrame(
            self.content, fg_color="transparent"
        )
        self.subject_list.pack(
            fill="both", expand=True, padx=35, pady=15
        )

        self.refresh_subjects()

    def add_subject(self):
        name = self.subject_entry.get().strip()

        if not name:
            return

        self.db.add_subject(self.user_id, name)
        self.subject_entry.delete(0, "end")
        self.refresh_subjects()

    def refresh_subjects(self):
        for widget in self.subject_list.winfo_children():
            widget.destroy()

        subjects = self.db.get_subjects(self.user_id)

        if not subjects:
            ctk.CTkLabel(
                self.subject_list, text="No subjects added yet.",
                text_color=self.c("muted")
            ).pack(pady=25)

        for subject_id, name in subjects:
            row = ctk.CTkFrame(
                self.subject_list, fg_color=self.c("card"),
                corner_radius=10
            )
            row.pack(fill="x", pady=5)

            ctk.CTkLabel(
                row, text=f"▤   {name}",
                text_color=self.c("text"),
                font=("Segoe UI", 14)
            ).pack(side="left", padx=18, pady=15)

            ctk.CTkButton(
                row, text="Delete", width=70,
                fg_color=self.c("danger"),
                hover_color="#BE123C",
                command=lambda sid=subject_id: self.remove_subject(sid)
            ).pack(side="right", padx=12)

    def remove_subject(self, subject_id):
        self.db.delete_subject(subject_id)
        self.refresh_subjects()

    # ======================================
    # GRADES PAGE
    # ======================================

    def page_grades(self):
        self.page_header("Grade Tracker", "Track your academic performance.")

        form = ctk.CTkFrame(
            self.content, fg_color=self.c("card"),
            corner_radius=15
        )
        form.pack(fill="x", padx=35, pady=10)

        self.grade_subject = self.make_entry(form, "Subject")
        self.grade_subject.pack(
            side="left", fill="x", expand=True,
            padx=8, pady=15
        )

        self.grade_score = self.make_entry(form, "Your score")
        self.grade_score.pack(side="left", padx=8)

        self.grade_total = self.make_entry(form, "Total score")
        self.grade_total.pack(side="left", padx=8)

        self.make_button(
            form, "Save Grade", self.add_grade
        ).pack(side="left", padx=12)

        self.grade_list = ctk.CTkScrollableFrame(
            self.content, fg_color="transparent"
        )
        self.grade_list.pack(
            fill="both", expand=True, padx=35, pady=15
        )

        self.refresh_grades()

    def add_grade(self):
        subject = self.grade_subject.get().strip()

        try:
            score = float(self.grade_score.get())
            total = float(self.grade_total.get())

            if not subject or total <= 0 or score < 0 or score > total:
                raise ValueError

        except ValueError:
            messagebox.showwarning(
                "Invalid Grade",
                "Enter a subject and valid scores. Score must be between 0 and total."
            )
            return

        self.db.add_grade(self.user_id, subject, score, total)

        self.grade_subject.delete(0, "end")
        self.grade_score.delete(0, "end")
        self.grade_total.delete(0, "end")

        self.refresh_grades()

    def refresh_grades(self):
        for widget in self.grade_list.winfo_children():
            widget.destroy()

        grades = self.db.get_grades(self.user_id)

        if not grades:
            ctk.CTkLabel(
                self.grade_list, text="No grades recorded yet.",
                text_color=self.c("muted")
            ).pack(pady=25)

        for grade_id, subject, score, total in grades:
            percentage = score / total * 100

            row = ctk.CTkFrame(
                self.grade_list, fg_color=self.c("card"),
                corner_radius=12
            )
            row.pack(fill="x", pady=6)

            ctk.CTkLabel(
                row,
                text=f"{subject}  |  {score:g} / {total:g}  |  {percentage:.1f}%",
                text_color=self.c("text"),
                font=("Segoe UI", 14, "bold")
            ).pack(side="left", padx=18, pady=15)

            ctk.CTkButton(
                row, text="Delete", width=70,
                fg_color=self.c("danger"),
                hover_color="#BE123C",
                command=lambda gid=grade_id: self.remove_grade(gid)
            ).pack(side="right", padx=12)

    def remove_grade(self, grade_id):
        self.db.delete_grade(grade_id)
        self.refresh_grades()

    # ======================================
    # FOCUS TIMER
    # ======================================

    def page_focus(self):
        self.page_header(
            "Focus Timer",
            "Stay focused. Work smarter. Achieve more."
        )

        timer_card = ctk.CTkFrame(
            self.content, fg_color=self.c("card"),
            corner_radius=20
        )
        timer_card.pack(
            expand=True, padx=60, pady=30
        )

        ctk.CTkLabel(
            timer_card, text="POMODORO SESSION",
            font=("Segoe UI", 15, "bold"),
            text_color=self.c("muted")
        ).pack(pady=(45, 15))

        self.timer_label = ctk.CTkLabel(
            timer_card, text="25:00",
            font=("Segoe UI", 65, "bold"),
            text_color=self.c("accent")
        )
        self.timer_label.pack(pady=15)

        self.timer_status = ctk.CTkLabel(
            timer_card, text="Ready to focus?",
            text_color=self.c("muted")
        )
        self.timer_status.pack(pady=5)

        controls = ctk.CTkFrame(
            timer_card, fg_color="transparent"
        )
        controls.pack(pady=25)

        self.make_button(
            controls, "Start", self.start_timer,
            self.c("success")
        ).pack(side="left", padx=8)

        self.make_button(
            controls, "Pause", self.pause_timer
        ).pack(side="left", padx=8)

        self.make_button(
            controls, "Reset", self.reset_timer,
            self.c("danger")
        ).pack(side="left", padx=8)

        ctk.CTkLabel(
            timer_card,
            text="25 minutes focus • 5 minutes break",
            text_color=self.c("muted")
        ).pack(pady=(10, 35))

    def start_timer(self):
        if not self.timer_running:
            self.timer_running = True
            self.timer_status.configure(text="Focus session in progress...")
            self.countdown()

    def countdown(self):
        if not self.timer_running:
            return

        if self.timer_seconds <= 0:
            self.timer_running = False
            self.timer_status.configure(text="Session completed!")
            messagebox.showinfo("UniFlow", "Great work! Focus session completed.")
            return

        minutes, seconds = divmod(self.timer_seconds, 60)

        self.timer_label.configure(
            text=f"{minutes:02d}:{seconds:02d}"
        )

        self.timer_seconds -= 1
        self.timer_job = self.after(1000, self.countdown)

    def pause_timer(self):
        self.timer_running = False

        if self.timer_job:
            self.after_cancel(self.timer_job)
            self.timer_job = None

        self.timer_status.configure(text="Timer paused.")

    def reset_timer(self):
        self.pause_timer()
        self.timer_seconds = 25 * 60
        self.timer_label.configure(text="25:00")
        self.timer_status.configure(text="Ready to focus?")

    # ======================================
    # SETTINGS
    # ======================================

    def page_settings(self):
        self.page_header(
            "Settings",
            "Customize your UniFlow experience."
        )

        card = ctk.CTkFrame(
            self.content, fg_color=self.c("card"),
            corner_radius=15
        )
        card.pack(fill="x", padx=35, pady=15)

        ctk.CTkLabel(
            card, text="Appearance",
            font=("Segoe UI", 20, "bold"),
            text_color=self.c("text")
        ).pack(anchor="w", padx=22, pady=(22, 8))

        ctk.CTkLabel(
            card, text="Choose your preferred interface theme.",
            text_color=self.c("muted")
        ).pack(anchor="w", padx=22, pady=5)

        self.theme_switch = ctk.CTkSegmentedButton(
            card,
            values=["Dark", "Light"],
            command=self.change_theme
        )
        self.theme_switch.set(self.theme.capitalize())
        self.theme_switch.pack(anchor="w", padx=22, pady=20)

        ctk.CTkLabel(
            card, text=f"Application: {APP_NAME}",
            text_color=self.c("muted")
        ).pack(anchor="w", padx=22, pady=8)

        ctk.CTkLabel(
            card, text=f"Account: {self.username}",
            text_color=self.c("muted")
        ).pack(anchor="w", padx=22, pady=(5, 22))

    def change_theme(self, value):
        self.theme = value.lower()
        self.save_theme()
        ctk.set_appearance_mode(self.theme)
        self.show_dashboard()
        self.page_settings()

    # ======================================
    # LOGOUT
    # ======================================

    def logout(self):
        self.pause_timer()
        self.user_id = None
        self.username = None
        self.show_login()

    def on_close(self):
        self.pause_timer()
        self.db.conn.close()
        self.destroy()


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":
    app = UniFlow()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()
