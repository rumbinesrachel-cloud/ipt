import os
import sqlite3
import time
import numpy as np
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from tkinter import ttk, messagebox
import tkinter as tk

try:
    import customtkinter as ctk
except Exception:
    raise RuntimeError("customtkinter required: pip install customtkinter")

# ---------------- Config ----------------
DB_NAME = "students.db"
LOCKOUT_SECONDS = 30
MAX_ATTEMPTS = 5
APP_TITLE = "STUDENT PREDICTION SYSTEM"

# ---------------- Database ----------------
def create_database():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY,
        firstname TEXT,
        lastname TEXT,
        attendance FLOAT,
        midterm FLOAT,
        assignments FLOAT,
        quiz FLOAT DEFAULT 0,
        risk TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS admin (
        username TEXT PRIMARY KEY,
        password TEXT
    )""")
    c.execute("SELECT COUNT(*) FROM admin")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO admin(username,password) VALUES (?,?)", ("admin","admin"))
    conn.commit()
    conn.close()

def add_student_db(id_val, firstname, lastname, attendance, midterm, assignments, quiz=0.0):
    risk, _ = predict_risk(attendance, midterm, assignments)
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # Use INSERT OR REPLACE so adding same ID will update
    c.execute("""INSERT OR REPLACE INTO students
        (id, firstname, lastname, attendance, midterm, assignments, quiz, risk)
        VALUES (?,?,?,?,?,?,?,?)""", (id_val, firstname, lastname, attendance, midterm, assignments, quiz, risk))
    conn.commit()
    conn.close()

def load_students_db(search_text=""):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    if search_text.strip()=="":
        c.execute("SELECT * FROM students ORDER BY id")
    else:
        like = f"%{search_text}%"
        c.execute("SELECT * FROM students WHERE firstname LIKE ? OR lastname LIKE ? ORDER BY id", (like, like))
    data = c.fetchall()
    conn.close()
    return data

# ---------------- AI Risk Prediction ----------------
def predict_risk(attendance, midterm, assignments):
    try:
        score = (0.4*float(attendance) + 0.5*float(midterm) + 0.1*float(assignments))
    except Exception:
        score = 0.0
    if score >= 80:
        return "Low Risk", "green"
    elif score >= 75:
        return "Medium Risk", "orange"
    else:
        return "High Risk", "red"

def predict_pass_fail(attendance, midterm, assignments, pass_threshold=75):
    try:
        score = (0.4*float(attendance) + 0.5*float(midterm) + 0.1*float(assignments))
    except Exception:
        score = 0.0
    if score >= pass_threshold:
        return True, round(score, 1)  # pass
    else:
        return False, round(score, 1)  # fail

# ---------------- Main App ----------------
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

class App:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1200x720")
        self.root.minsize(1000,640)

        self.sidebar = ctk.CTkFrame(self.root, width=290, corner_radius=0, fg_color="#0F172A")
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        self.main_frame = ctk.CTkFrame(self.root, corner_radius=0)
        self.main_frame.pack(side="right", expand=True, fill="both")

        top_sidebar = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        top_sidebar.pack(side="top", fill="x", pady=(18,8), padx=12)

        logo = ctk.CTkLabel(top_sidebar, text=APP_TITLE,
                            text_color="#FFFFFF",
                            font=ctk.CTkFont(size=16, weight="bold"))
        logo.pack(anchor="w")

        nav_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        nav_frame.pack(side="top", fill="x", padx=25, pady=(8,6))

        self.nav_dashboard = ctk.CTkButton(
            nav_frame,
            text="📊 Dashboard",
            fg_color="#456882",
            text_color="#FFFFFF",
            hover_color="#1E293B",
            anchor="w",
            command=self.show_dashboard,
            corner_radius=8,
            height=40,  # 👈 makes button taller
            font=ctk.CTkFont(size=18, weight="bold")  # 👈 bigger text
        )

        self.nav_students = ctk.CTkButton(
            nav_frame,
            text="👥 Students",
            fg_color="#456882",
            text_color="#FFFFFF",
            hover_color="#1E293B",
            anchor="w",
            command=self.show_students,
            corner_radius=8,
            height=40,
            font=ctk.CTkFont(size=18, weight="bold")
        )

        self.nav_analytics = ctk.CTkButton(
            nav_frame,
            text="📈 Deep Analytics",
            fg_color="#456882",
            text_color="#FFFFFF",
            hover_color="#1E293B",
            anchor="w",
            command=self.show_analytics,
            corner_radius=8,
            height=40,
            font=ctk.CTkFont(size=18, weight="bold")
        )

        self.nav_dashboard.pack(fill="x", pady=(6,6))
        self.nav_students.pack(fill="x", pady=(6,6))
        self.nav_analytics.pack(fill="x", pady=(6,6))

        bottom_sidebar = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        bottom_sidebar.pack(side="bottom", fill="x", padx=12, pady=(12,30))

        self.btn_settings = ctk.CTkButton(
            bottom_sidebar,
            text="⚙️ Settings",
            fg_color="#456882",
            text_color="#FFFFFF",
            hover_color="#1E293B",
            anchor="w",
            command=self.show_settings,
            corner_radius=8,
            height=40,
            font=ctk.CTkFont(size=18, weight="bold")
        )

        self.btn_signout = ctk.CTkButton(
            bottom_sidebar,
            text="🚪 Sign Out",
            fg_color="#456882",
            text_color="#FFFFFF",
            hover_color="#1E293B",
            anchor="w",
            command=self.sign_out,
            corner_radius=8,
            height=40,
            font=ctk.CTkFont(size=18, weight="bold")
        )

        self.btn_settings.pack(fill="x", pady=(6,6))
        self.btn_signout.pack(fill="x", pady=(6,6))

        # Header + content frames in main area
        self.header_frame = ctk.CTkFrame(self.main_frame, height=100, fg_color="transparent")
        self.header_frame.pack(fill="x", padx=20, pady=(20,10))

        self.content_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.content_frame.pack(fill="both", expand=True, padx=20, pady=(0,20))

        self.title_label = ctk.CTkLabel(self.header_frame,
                                        text="Class Performance Overview",
                                        font=ctk.CTkFont(size=30, weight="bold"))
        self.title_label.pack(anchor="w", pady=(4,0))

        self.subtitle_label = ctk.CTkLabel(self.header_frame,
                                           text="Real-time insights powered by AI analysis.",
                                           font=ctk.CTkFont(size=20))
        self.subtitle_label.pack(anchor="w")

        self._create_shared_menus()

        self.show_dashboard()

    # ---------------- Helpers ----------------
    def clear_content(self):
        for w in self.content_frame.winfo_children():
            w.destroy()

    def _create_stat_card(self, parent, title, value,
                          subtitle=None, icon=None,
                          icon_bg="#E8E8E8", value_color="#000000",
                          width=200, height=110):

        default_bg = "#F5F5F5"
        hover_bg = "#E0E0E0"


        card = ctk.CTkFrame(parent, width=width, height=height,
                            corner_radius=12, fg_color=default_bg)
        card.pack_propagate(False)

        def on_enter(event):
            card.configure(fg_color=hover_bg)

        def on_leave(event):
            card.configure(fg_color=default_bg)

        card.bind("<Enter>", on_enter)
        card.bind("<Leave>", on_leave)

        if icon:
            icon_frame = ctk.CTkFrame(card, fg_color=icon_bg,
                                      width=32, height=32, corner_radius=8)
            icon_frame.place(x=width - 45, y=10)
            icon_label = ctk.CTkLabel(icon_frame, text=icon,
                                      font=ctk.CTkFont(size=16))
            icon_label.place(relx=0.5, rely=0.5, anchor="center")

        title_label = ctk.CTkLabel(card, text=title,
                                   text_color="#444444",
                                   font=ctk.CTkFont(size=11, weight="bold"))
        title_label.pack(anchor="w", padx=12, pady=(10, 0))

        value_label = ctk.CTkLabel(card, text=str(value),
                                   text_color=value_color,
                                   font=ctk.CTkFont(size=22, weight="bold"))
        value_label.pack(anchor="w", padx=12, pady=(4, 0))

        if subtitle:
            sub_label = ctk.CTkLabel(card, text=subtitle,
                                     text_color="#666666",
                                     font=ctk.CTkFont(size=10))
            sub_label.pack(anchor="w", padx=12, pady=(2, 8))

        return card

    def safe_avg(self, values):
        nums = []
        for v in values:
            try:
                nums.append(float(v))
            except (ValueError, TypeError):
                continue
        if not nums:
            return 0

        return round(float(np.mean(nums)), 1)

    # ---------------- Dashboard ----------------
    def show_dashboard(self):
        self.clear_content()

        cards_row = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        cards_row.pack(fill="x", pady=(6, 12))

        students = load_students_db()
        total_students = len(students)
        low_r = sum(1 for s in students if len(s) > 7 and s[7] == "Low Risk")
        med_r = sum(1 for s in students if len(s) > 7 and s[7] == "Medium Risk")
        high_r = sum(1 for s in students if len(s) > 7 and s[7] == "High Risk")

        avg_attendance = self.safe_avg([s[3] for s in students if len(s) > 3])
        avg_mid = self.safe_avg([s[4] for s in students if len(s) > 4])
        avg_assign = self.safe_avg([s[5] for s in students if len(s) > 5])
        avg_quiz = self.safe_avg([s[6] for s in students if len(s) > 6])

        # Create cards in one row using grid
        card1 = self._create_stat_card(cards_row, "Total Students", total_students,
                                       icon="👥", subtitle="", icon_bg="#E8F0FF", value_color="#000000", width=180)
        card1.grid(row=0, column=0, padx=10, pady=8, sticky="nsew")

        card2 = self._create_stat_card(cards_row, "High Risk", high_r,
                                       icon="⚠️", subtitle="Needs attention", icon_bg="#FFCCCC", value_color="#B00020",
                                       width=180)
        card2.grid(row=0, column=1, padx=10, pady=8, sticky="nsew")

        card3 = self._create_stat_card(cards_row, "Avg Attendance", f"{avg_attendance} %",
                                       icon="📅", subtitle="Engagement", icon_bg="#FFF4CC", value_color="#8A6D00",
                                       width=180)
        card3.grid(row=0, column=2, padx=10, pady=8, sticky="nsew")

        card4 = self._create_stat_card(cards_row, "Avg Midterm", f"{avg_mid}",
                                       icon="✏️", subtitle="Assessment", icon_bg="#E0E7FF", value_color="#1A237E",
                                       width=180)
        card4.grid(row=0, column=3, padx=10, pady=8, sticky="nsew")

        card5 = self._create_stat_card(cards_row, "Avg Assignments", f"{avg_assign}",
                                       icon="📝", subtitle="Tasks", icon_bg="#CCF7D5", value_color="#006400", width=180)
        card5.grid(row=0, column=4, padx=10, pady=8, sticky="nsew")

        card6 = self._create_stat_card(cards_row, "Avg Quiz", f"{avg_quiz}",
                                       icon="❓", subtitle="Performance", icon_bg="#E8E8E8", value_color="#000000",
                                       width=180)
        card6.grid(row=0, column=5, padx=10, pady=8, sticky="nsew")

        # Charts container
        charts_container = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        charts_container.pack(fill="both", expand=True)

        left_chart_frame = ctk.CTkFrame(charts_container, width=520, height=360, corner_radius=12)
        left_chart_frame.pack(side="left", padx=8, pady=6, fill="both", expand=True)
        left_chart_frame.pack_propagate(False)

        right_chart_frame = ctk.CTkFrame(charts_container, width=520, height=360, corner_radius=12)
        right_chart_frame.pack(side="left", padx=8, pady=6, fill="both", expand=True)
        right_chart_frame.pack_propagate(False)

        # Donut chart - Risk distribution (centered)
        fig1, ax1 = plt.subplots(figsize=(5, 4), dpi=90)

        values = [low_r, med_r, high_r]
        if sum(values) == 0:
            values = [1, 0, 0]

        colors = ["#10b981", "#facc15", "#ef4444"]
        explode = [0.02, 0.02, 0.02]

        wedgeprops = dict(width=0.35, edgecolor="white", linewidth=3)

        wedges, _ = ax1.pie(
            values,
            labels=[None, None, None],
            startangle=140,
            colors=colors,
            explode=explode,
            wedgeprops=wedgeprops,
            counterclock=False
        )

        centre_circle = plt.Circle((0, 0), 0.45, fc="white", linewidth=0)
        ax1.add_artist(centre_circle)

        ax1.set_title("Risk Distribution", pad=12, fontsize=12, weight="bold")
        ax1.axis("equal")

        import matplotlib.patches as mpatches
        legend_labels = [
            f"Low Risk: {low_r}",
            f"Medium Risk: {med_r}",
            f"High Risk: {high_r}"
        ]
        patches = [mpatches.Patch(color=colors[i], label=legend_labels[i]) for i in range(len(colors))]
        ax1.legend(handles=patches, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, frameon=False)

        plt.tight_layout(rect=[0, 0, 1, 0.95])

        canvas1 = FigureCanvasTkAgg(fig1, master=left_chart_frame)
        canvas1.draw()
        canvas1.get_tk_widget().pack(expand=True, fill="both")

        fig2, ax2 = plt.subplots(figsize=(4.6, 3.4), dpi=90)
        ranges = [0, 60, 75, 80, 101]
        labels_bar = ["0-59", "60-74", "75-79", "80-100"]
        counts = [0, 0, 0, 0]
        mids = [s[4] for s in students if len(s) > 4 and s[4] is not None]
        for m in mids:
            try:
                mval = float(m)
            except Exception:
                continue
            for i in range(len(ranges) - 1):
                if ranges[i] <= mval < ranges[i + 1]:
                    counts[i] += 1
                    break
        bars = ax2.bar(labels_bar, counts)
        ax2.set_title("Midterm Grade Ranges")
        ax2.set_ylabel("Number of Students")
        for rect in bars:
            height = rect.get_height()
            ax2.annotate('{}'.format(int(height)),
                         xy=(rect.get_x() + rect.get_width() / 2, height),
                         xytext=(0, 4),
                         textcoords="offset points",
                         ha='center', va='bottom', fontsize=9)
        canvas2 = FigureCanvasTkAgg(fig2, master=right_chart_frame)
        canvas2.draw()
        canvas2.get_tk_widget().pack(expand=True, fill="both")

        bottom_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        bottom_frame.pack(fill="x", pady=(12,0))

        left_bottom = ctk.CTkFrame(bottom_frame, fg_color="transparent")
        left_bottom.pack(side="left", fill="x", expand=True)

        right_bottom = ctk.CTkFrame(bottom_frame, width=520, fg_color="transparent")
        right_bottom.pack(side="right", padx=8, pady=4, fill="both", expand=False)

        ctk.CTkLabel(right_bottom, text="Top 5 High-Risk Students", font=ctk.CTkFont(size=12, weight="bold")).pack(
            anchor="w", pady=(0, 6), padx=6)

        tree_frame = ctk.CTkFrame(right_bottom)
        tree_frame.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        small_tree = ttk.Treeview(tree_frame, columns=("id", "name", "midterm", "attendance"), show="headings",
                                  height=6)
        small_tree.heading("id", text="ID")
        small_tree.heading("name", text="Name")
        small_tree.heading("midterm", text="Midterm")
        small_tree.heading("attendance", text="Attendance")

        small_tree.column("id", width=80, anchor="center")
        small_tree.column("name", width=280, anchor="w")
        small_tree.column("midterm", width=90, anchor="center")
        small_tree.column("attendance", width=100, anchor="center")

        vsb2 = ttk.Scrollbar(tree_frame, orient="vertical", command=small_tree.yview)
        small_tree.configure(yscrollcommand=vsb2.set)

        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=small_tree.xview)
        small_tree.configure(xscrollcommand=hsb.set)

        small_tree.pack(side="top", fill="both", expand=True)
        vsb2.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")

        high_students = [s for s in students if len(s) > 7 and s[7] == "High Risk"]
        high_students_sorted = sorted(high_students, key=lambda x: (x[4] if (len(x) > 4 and x[4] is not None) else 999))
        for s in high_students_sorted[:5]:
            sid = s[0]
            name = f"{s[1]} {s[2]}"
            mid = s[4] if len(s) > 4 else ""
            att = s[3] if len(s) > 3 else ""
            small_tree.insert("", "end", values=(sid, name, mid, att))

    def _open_internal_popup(self, title="Popup", width=420, height=480):
        # Remove existing popup if any
        if hasattr(self, "popup_overlay") and self.popup_overlay.winfo_exists():
            self.popup_overlay.destroy()

        # Dark overlay background
        self.popup_overlay = ctk.CTkFrame(
            self.content_frame,
            fg_color="#000000",
            corner_radius=0
        )
        self.popup_overlay.place(relx=0, rely=0, relwidth=1, relheight=1)

        # Fixed-size popup container (CENTERED)
        popup = ctk.CTkFrame(
            self.popup_overlay,
            width=width,
            height=height,
            fg_color="white",
            corner_radius=12
        )
        popup.place(relx=0.5, rely=0.5, anchor="center")
        popup.pack_propagate(False)

        # Title
        ctk.CTkLabel(
            popup,
            text=title,
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=(12, 10))

        return popup

    # ---------------- Students Page ----------------
    def show_students(self):
        self.clear_content()
        top = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        top.pack(fill="x", pady=(6,12))

        title = ctk.CTkLabel(top, text="Student Directory", font=ctk.CTkFont(size=15, weight="bold"))
        title.pack(side="left", padx=(6,0))

        # Search bar (live + enter + clear)
        self.search_var = ctk.StringVar()

        search_frame = ctk.CTkFrame(top, fg_color="transparent")
        search_frame.pack(side="left", padx=(12, 8), pady=10)

        self.search_entry = ctk.CTkEntry(
            search_frame,
            textvariable=self.search_var,
            width=200,
            height=30,
            placeholder_text="🔍 Search students...",
            font=ctk.CTkFont(size=15),
            corner_radius=8,
            fg_color="#57564F",
            border_width=2,
            text_color="#FFFFFF",

        )
        self.search_entry.pack(side="left", padx=(0, 10))

        # Bind Enter and live search
        self.search_entry.bind("<Return>", lambda e: self.populate_tree(self.search_var.get()))
        self.search_entry.bind("<KeyRelease>", lambda e: self.populate_tree(self.search_var.get()))

        # Focus events to toggle border color
        def on_focus_in(event):
            self.search_entry.configure(border_color="#3B82F6")  # blue when active

        def on_focus_out(event):
            self.search_entry.configure(border_color="#1F2937")  # reset to dark gray

        self.search_entry.bind("<FocusIn>", on_focus_in)
        self.search_entry.bind("<FocusOut>", on_focus_out)

        btn_clear = ctk.CTkButton(
            search_frame,
            text="Clear",
            width=100,
            height=30,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="#3B82F6",
            text_color="#FFFFFF",
            hover_color="#2563EB",
            corner_radius=8,
            command=lambda: self._clear_search()
        )
        btn_clear.pack(side="left")

        # Add Student button
        btn_add = ctk.CTkButton(
            top,
            text="➕ Add Student",
            fg_color="#456882",
            text_color="#FFFFFF",
            hover_color="#1E293B",
            font=ctk.CTkFont(size=15, weight="bold"),
            height=30,
            corner_radius=5,
            command=self.add_student_popup
        )
        btn_add.pack(side="right", padx=8, pady=10)

        # Predict Selected button (explicit button)
        btn_predict = ctk.CTkButton(
            top,
            text="✅ Predict Selected",
            fg_color="#456882",
            text_color="#FFFFFF",
            hover_color="#238636",
            font=ctk.CTkFont(size=15, weight="bold"),
            height=30,
            corner_radius=10,
            command=self._predict_selected_button
        )
        btn_predict.pack(side="right", padx=(0, 8), pady=10)

        cols = ("ID","First","Last","Attendance","Midterm","Assignments","Quiz","Risk", "Actions")
        tree_frame = ctk.CTkFrame(self.content_frame)
        tree_frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings", height=14)
        for c in cols:
            self.tree.heading(c, text=c)
            if c == "ID":
                self.tree.column(c, width=60, anchor="center")
            elif c in ("First","Last"):
                self.tree.column(c, width=140)
            elif c == "Risk":
                self.tree.column(c, width=100, anchor="center")
            elif c == "Actions":
                self.tree.column(c, width=140, anchor="center")
            else:
                self.tree.column(c, width=110, anchor="center")
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=vsb.set)
        vsb.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True, side="left")
        # populate using current search (initially empty)
        self.populate_tree(self.search_var.get() if hasattr(self, "search_var") else "")

        # Bindings: double click to edit; left click to detect Actions icon clicks; right click to show context menu
        self.tree.bind("<Double-1>", self.on_tree_double_click)
        self.tree.bind("<Button-1>", self.on_tree_left_click)
        self.tree.bind("<Button-3>", self._show_context_menu)  # right click for context

    def _clear_search(self):
        if hasattr(self, "search_var"):
            self.search_var.set("")
        # repopulate full list
        self.populate_tree("")

    def _create_shared_menus(self):
        # context menu for edit/delete (no predict here because predict is a button)
        try:
            # Prefer ctk menu if available
            if hasattr(ctk, "CTkMenu"):
                self.menu = ctk.CTkMenu(self.root, tearoff=0)
            else:
                raise AttributeError
        except Exception:
            # fallback to tk Menu
            self.menu = tk.Menu(self.root, tearoff=0)

        # Unified commands
        # Add descriptive emoji/text in menu labels
        try:
            self.menu.add_command(label="✏️ Edit", command=self._menu_action_edit)
            self.menu.add_command(label="🗑️ Delete", command=self._menu_action_delete)
        except Exception:
            try:
                self.menu.add_command(label="Edit", command=self._menu_action_edit)
                self.menu.add_command(label="Delete", command=self._menu_action_delete)
            except Exception:
                pass

    def _show_context_menu(self, event):
        try:
            rowid = self.tree.identify_row(event.y)
            if rowid:
                self.tree.selection_set(rowid)

                try:
                    self.menu.post(event.x_root, event.y_root)
                except Exception:
                    self.menu.tk_popup(event.x_root, event.y_root)
        except Exception:
            pass

    def on_tree_double_click(self, event):

        self._edit_selected_student()

    def on_tree_left_click(self, event):

        try:
            region = self.tree.identify_region(event.x, event.y)
            if region != "cell":
                return
            col = self.tree.identify_column(event.x)  # returns like '#1'
            col_index = int(col.replace('#', '')) - 1

            if col_index == len(self.tree["columns"]) - 1:
                rowid = self.tree.identify_row(event.y)
                if not rowid:
                    return
                bbox = self.tree.bbox(rowid, column=col)
                if not bbox:

                    try:
                        self.tree.selection_set(rowid)
                        self.menu.post(event.x_root, event.y_root)
                    except Exception:
                        self.menu.tk_popup(event.x_root, event.y_root)
                    return
                x0, y0, width, height = bbox

                rel_x = event.x - x0

                zone_width = width / 2
                zone_index = int(rel_x // zone_width)

                if zone_index < 0:
                    zone_index = 0
                if zone_index > 1:
                    zone_index = 1

                self.tree.selection_set(rowid)
                vals = self.tree.item(rowid).get("values", [])

                if zone_index == 0:
                    self._edit_selected_student()
                else:

                    if messagebox.askyesno("Confirm Delete", f"Delete student ID {vals[0]}?"):
                        try:
                            conn = sqlite3.connect(DB_NAME); c = conn.cursor()
                            c.execute("DELETE FROM students WHERE id=?", (vals[0],))
                            conn.commit(); conn.close()
                            messagebox.showinfo("Deleted", f"Student ID {vals[0]} deleted.")
                        except Exception as e:
                            messagebox.showerror("Error", str(e))

                        current_search = self.search_var.get() if hasattr(self, "search_var") else ""
                        self.populate_tree(current_search)
        except Exception:

            try:
                rowid = self.tree.identify_row(event.y)
                if rowid:
                    self.tree.selection_set(rowid)
                    self.menu.post(event.x_root, event.y_root)
            except Exception:
                pass

    def _menu_action_edit(self):
        self._edit_selected_student()

    def _menu_action_delete(self):

        vals = self._get_selected_student()
        if not vals:
            return
        sid = vals[0]
        if messagebox.askyesno("Confirm Delete", f"Delete student ID {sid}?"):
            try:
                conn = sqlite3.connect(DB_NAME); c = conn.cursor()
                c.execute("DELETE FROM students WHERE id=?", (sid,))
                conn.commit(); conn.close()
                messagebox.showinfo("Deleted", f"Student ID {sid} deleted.")
            except Exception as e:
                messagebox.showerror("Error", str(e))

            current_search = self.search_var.get() if hasattr(self, "search_var") else ""
            self.populate_tree(current_search)

    def _predict_selected_button(self):
        vals = self._get_selected_student()
        if not vals:
            messagebox.showinfo("Select", "Please select a student to predict.")
            return
        self.predict_for_student_vals(vals)

    def _get_selected_student(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select", "Please select a student first.")
            return None
        item = self.tree.item(sel[0])
        vals = item.get("values", [])
        return vals

    def _edit_selected_student(self):
        vals = self._get_selected_student()
        if not vals:
            return

        popup = self._open_internal_popup("✏️ Edit Student", width=520, height=520)

        container = ctk.CTkFrame(popup, fg_color="transparent")
        container.pack(expand=True, fill="both", padx=20, pady=10)

        form = ctk.CTkFrame(container, corner_radius=12)
        form.pack(fill="both", expand=True, padx=10, pady=10)

        vars_map = {}
        labels = [
            ("Student ID", "id"), ("First Name", "firstname"),
            ("Last Name", "lastname"), ("Attendance %", "attendance"),
            ("Midterm Score", "midterm"), ("Assignments Avg", "assignments"),
            ("Quiz Score", "quiz")
        ]

        for i, (label, key) in enumerate(labels):
            row, col = divmod(i, 2)

            field = ctk.CTkFrame(form, fg_color="transparent")
            field.grid(row=row, column=col, padx=12, pady=10, sticky="ew")

            ctk.CTkLabel(field, text=label,
                         font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w")

            ent = ctk.CTkEntry(field, height=34, corner_radius=10)
            ent.pack(fill="x", pady=4)
            vars_map[key] = ent

        form.grid_columnconfigure(0, weight=1)
        form.grid_columnconfigure(1, weight=1)


        keys = ["id", "firstname", "lastname", "attendance", "midterm", "assignments", "quiz"]
        for k, v in zip(keys, vals):
            vars_map[k].insert(0, v)

        def save_changes():
            try:
                id_val = int(vars_map["id"].get())
                fn = vars_map["firstname"].get().strip()
                ln = vars_map["lastname"].get().strip()
                att = float(vars_map["attendance"].get())
                mid = float(vars_map["midterm"].get())
                ass = float(vars_map["assignments"].get())
                quiz = float(vars_map["quiz"].get())

                if not fn or not ln:
                    messagebox.showerror("Error", "Name is required.")
                    return

                add_student_db(id_val, fn, ln, att, mid, ass, quiz)
                self.populate_tree(self.search_var.get() if hasattr(self, "search_var") else "")
                self.popup_overlay.destroy()

            except Exception as e:
                messagebox.showerror("Error", str(e))

        btn_frame = ctk.CTkFrame(container, fg_color="transparent")
        btn_frame.pack(pady=12)

        ctk.CTkButton(btn_frame, text="💾 Save Changes",
                      width=160, height=38, corner_radius=18,
                      command=save_changes).pack(side="left", padx=10)

        ctk.CTkButton(btn_frame, text="❌ Cancel",
                      width=140, height=38,
                      fg_color="#9ca3af", hover_color="#6b7280",
                      corner_radius=18,
                      command=self.popup_overlay.destroy).pack(side="left", padx=10)

    def _delete_selected_student(self):
        vals = self._get_selected_student()
        if not vals:
            return
        sid = vals[0]
        if messagebox.askyesno("Confirm Delete", f"Delete student ID {sid}?"):
            conn = sqlite3.connect(DB_NAME); c = conn.cursor()
            c.execute("DELETE FROM students WHERE id=?", (sid,))
            conn.commit(); conn.close()
            messagebox.showinfo("Deleted", f"Student ID {sid} deleted.")

            current_search = self.search_var.get() if hasattr(self, "search_var") else ""
            self.populate_tree(current_search)

    def populate_tree(self, search=""):

        for i in self.tree.get_children():
            self.tree.delete(i)
        for s in load_students_db(search):

            row = list(s) + [""]*(8-len(s))

            row_formatted = [
                row[0],
                row[1] or "",
                row[2] or "",
                f"{row[3]}" if row[3] != None else "",
                f"{row[4]}" if row[4] != None else "",
                f"{row[5]}" if row[5] != None else "",
                f"{row[6]}" if row[6] != None else "",
                row[7] or ""
            ]

            actions_text = "✏️  🗑️"
            full_row = row_formatted + [actions_text]
            self.tree.insert("", "end", values=full_row)

    # ---------------- Add Student ----------------
    def add_student_popup(self):
        popup = self._open_internal_popup("➕ Add New Student", width=520, height=520)

        container = ctk.CTkFrame(popup, fg_color="transparent")
        container.pack(expand=True, fill="both", padx=20, pady=10)

        form = ctk.CTkFrame(container, corner_radius=12)
        form.pack(fill="both", expand=True, padx=10, pady=10)

        vars_map = {}
        labels = [
            ("Student ID", "id"), ("First Name", "firstname"),
            ("Last Name", "lastname"), ("Attendance %", "attendance"),
            ("Midterm Score", "midterm"), ("Assignments Avg", "assignments"),
            ("Quiz Score", "quiz")
        ]

        for i, (label, key) in enumerate(labels):
            row, col = divmod(i, 2)

            field = ctk.CTkFrame(form, fg_color="transparent")
            field.grid(row=row, column=col, padx=12, pady=10, sticky="ew")

            ctk.CTkLabel(field, text=label,
                         font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w")

            ent = ctk.CTkEntry(field, height=34, corner_radius=10)
            ent.pack(fill="x", pady=4)
            vars_map[key] = ent

        form.grid_columnconfigure(0, weight=1)
        form.grid_columnconfigure(1, weight=1)

        def save_student():
            try:
                id_val = int(vars_map["id"].get())
                fn = vars_map["firstname"].get().strip()
                ln = vars_map["lastname"].get().strip()
                att = float(vars_map["attendance"].get())
                mid = float(vars_map["midterm"].get())
                ass = float(vars_map["assignments"].get())
                quiz = float(vars_map["quiz"].get())

                if not fn or not ln:
                    messagebox.showerror("Error", "Name is required.")
                    return

                add_student_db(id_val, fn, ln, att, mid, ass, quiz)
                self.populate_tree(self.search_var.get() if hasattr(self, "search_var") else "")
                self.popup_overlay.destroy()

            except Exception as e:
                messagebox.showerror("Error", str(e))

        btn_frame = ctk.CTkFrame(container, fg_color="transparent")
        btn_frame.pack(pady=12)

        ctk.CTkButton(btn_frame, text="✅ Save Student",
                      width=160, height=38, corner_radius=18,
                      command=save_student).pack(side="left", padx=10)

        ctk.CTkButton(btn_frame, text="❌ Cancel",
                      width=140, height=38,
                      fg_color="#9ca3af", hover_color="#6b7280",
                      corner_radius=18,
                      command=self.popup_overlay.destroy).pack(side="left", padx=10)

    # ---------------- Prediction (per-student) ----------------
    def predict_for_student_vals(self, vals):
        # vals expected to be [id, first, last, attendance, midterm, assignments, quiz, risk, actionsText]
        if not vals or len(vals) < 6:
            messagebox.showinfo("Predict", "Incomplete student data.")
            return
        try:
            sid = vals[0]
            fn = vals[1]
            ln = vals[2]
            attendance = float(vals[3]) if vals[3] != "" else 0.0
            midterm = float(vals[4]) if vals[4] != "" else 0.0
            assignments = float(vals[5]) if vals[5] != "" else 0.0
        except Exception:
            messagebox.showerror("Error", "Invalid numeric data for student.")
            return

        passed, score = predict_pass_fail(attendance, midterm, assignments)
        name = f"{fn} {ln}".strip()
        if passed:
            # Congratulate and give short message
            msg = (f"🎉 Congratulations {name}!\n\n"
                   f"Predicted score: {score}\n"
                   f"Status: PASS\n\n"
                   "Keep up the great work — maintain attendance and consistent assignment submissions.")
            messagebox.showinfo("Prediction - Pass", msg)
        else:
            # Encourage and give actionable tips
            tips = []
            if attendance < 75:
                tips.append("- Improve attendance (aim for 80%+).")
            if midterm < 60:
                tips.append("- Review core topics from the midterm and request extra help.")
            if assignments < 70:
                tips.append("- Submit consistent assignments and seek feedback.")
            if not tips:
                tips = ["- Review lessons and practice sample problems.", "- Ask the teacher for clarifications where needed."]
            tips_text = "\n".join(tips)
            msg = (f"💪 Encouragement for {name}:\n\n"
                   f"Predicted score: {score}\n"
                   f"Status: FAIL (at current estimate)\n\n"
                   "Suggested next steps:\n"
                   f"{tips_text}\n\n"
                   "With focused effort, scores can improve — encourage this student to try again!")
            messagebox.showinfo("Prediction - Encourage", msg)

    # ---------------- Analytics ----------------
    def show_analytics(self):
        """
        Interactive scatter: Attendance vs Midterm with hover tooltip.
        Hover near a point to see details (Name, Attendance, Midterm, Assignments, Risk).
        """
        self.clear_content()

        lbl = ctk.CTkLabel(self.content_frame, text="Deep Analytics - Attendance vs Midterm",
                           font=ctk.CTkFont(size=18, weight="bold"))
        lbl.pack(pady=12)

        # load students data
        students = load_students_db()
        # Filter valid numeric rows and capture meta info
        pts = []
        names = []
        mids = []
        atts = []
        assigns = []
        risks = []
        for s in students:
            # s = (id, firstname, lastname, attendance, midterm, assignments, quiz, risk)
            try:
                att = float(s[3]) if s[3] is not None and s[3] != "" else None
                mid = float(s[4]) if s[4] is not None and s[4] != "" else None
            except Exception:
                att = None
                mid = None
            if att is None or mid is None:
                continue
            names.append(f"{s[1]} {s[2]}".strip())
            atts.append(att)
            mids.append(mid)
            assigns.append(s[5] if len(s) > 5 else "")
            risks.append(s[7] if len(s) > 7 else "")
            pts.append((att, mid))

        # empty guard
        if not pts:
            ctk.CTkLabel(self.content_frame, text="No student numeric data to display.",
                         font=ctk.CTkFont(size=14)).pack(pady=20)
            return

        # create figure & axes
        fig, ax = plt.subplots(figsize=(9, 5), dpi=100)
        sc = ax.scatter(atts, mids, s=50, picker=True)  # allow picking if desired
        ax.set_xlabel("Attendance %")
        ax.set_ylabel("Midterm Score")
        ax.set_title("Attendance vs Midterm Score")
        ax.grid(True, linestyle='--', linewidth=0.5, alpha=0.6)

        # set nice margins
        ax.set_xlim(min(atts) - 5, max(atts) + 5)
        ax.set_ylim(min(mids) - 5, max(mids) + 5)

        # Annotation for hover (initially invisible)
        annot = ax.annotate("", xy=(0, 0), xytext=(12, 12), textcoords="offset points",
                            bbox=dict(boxstyle="round", fc="w", ec="#444444", alpha=0.95),
                            fontsize=10)
        annot.set_visible(False)

        # helper to update annotation text/position
        def update_annot(ind):
            # ind can be index dict from scatter pick event OR an integer index
            if isinstance(ind, dict) and "ind" in ind:
                i = ind["ind"][0]
            else:
                i = ind
            x, y = atts[i], mids[i]
            annot.xy = (x, y)
            text = (f"{names[i]}\n"
                    f"Attendance: {x:.1f}%\n"
                    f"Midterm: {y:.1f}\n"
                    f"Assignments: {assigns[i]}\n"
                    f"Risk: {risks[i]}")
            annot.set_text(text)
            # optional: style the text color by risk
            # annot.get_bbox_patch().set_facecolor('#f9f9f9')
            annot.get_bbox_patch().set_alpha(0.95)

        # function to find the nearest point to the mouse (in display coords)
        def hover(event):
            vis = annot.get_visible()
            if event.inaxes == ax:
                # transform data coords to display coords and compute pixel distances
                x_mouse, y_mouse = event.x, event.y  # display coords
                # transform all data points to display coords once
                trans = ax.transData.transform
                disp = trans(list(zip(atts, mids)))  # Nx2 array
                # compute squared distances
                dx = disp[:, 0] - x_mouse
                dy = disp[:, 1] - y_mouse
                dist2 = dx * dx + dy * dy
                # choose a pixel tolerance (e.g. 1000 => ~31 pixels radius)
                tol = 900  # adjust: smaller = more precise
                indmin = dist2.argmin()
                if dist2[indmin] <= tol:
                    update_annot(indmin)
                    annot.set_visible(True)
                    fig.canvas.draw_idle()
                else:
                    if vis:
                        annot.set_visible(False)
                        fig.canvas.draw_idle()
            else:
                if vis:
                    annot.set_visible(False)
                    fig.canvas.draw_idle()

        # optionally allow clicking a point to "pin" the annotation (toggle)
        pinned = {"idx": None}

        def on_click(event):
            if event.inaxes != ax:
                return
            # find nearest point
            trans = ax.transData.transform
            disp = trans(list(zip(atts, mids)))
            dx = disp[:, 0] - event.x
            dy = disp[:, 1] - event.y
            dist2 = dx * dx + dy * dy
            idx = dist2.argmin()
            if dist2[idx] <= 900:  # same tolerance
                if pinned["idx"] == idx:
                    pinned["idx"] = None
                    annot.set_visible(False)
                else:
                    pinned["idx"] = idx
                    update_annot(idx)
                    annot.set_visible(True)
                fig.canvas.draw_idle()

        # connect events
        canvas = FigureCanvasTkAgg(fig, master=self.content_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(expand=True, fill="both", padx=12, pady=12)

        # connect motion and click handlers
        cid_motion = fig.canvas.mpl_connect("motion_notify_event",
                                            lambda e: hover(e) if pinned["idx"] is None else None)
        cid_click = fig.canvas.mpl_connect("button_press_event", on_click)

        # Done — the scatter now shows a tooltip on hover.

    # ---------------- Settings ----------------
    def show_settings(self):
        self.clear_content()
        lbl = ctk.CTkLabel(self.content_frame, text="Settings - Change Admin Credentials", font=ctk.CTkFont(size=18))
        lbl.pack(pady=12)
        frm = ctk.CTkFrame(self.content_frame)
        frm.pack(padx=12, pady=12)

        ctk.CTkLabel(frm, text="Username").grid(row=0, column=0, padx=8, pady=8, sticky="w")
        user_ent = ctk.CTkEntry(frm, width=240); user_ent.grid(row=0, column=1, padx=8, pady=8)
        ctk.CTkLabel(frm, text="Password").grid(row=1, column=0, padx=8, pady=8, sticky="w")
        pass_ent = ctk.CTkEntry(frm, width=240, show="*"); pass_ent.grid(row=1, column=1, padx=8, pady=8)

        def save_admin():
            u = user_ent.get().strip(); p = pass_ent.get().strip()
            if not u or not p:
                messagebox.showerror("Invalid", "Fill both fields"); return
            conn = sqlite3.connect(DB_NAME); c = conn.cursor()
            c.execute("REPLACE INTO admin(username,password) VALUES (?,?)", (u,p))
            conn.commit(); conn.close()
            messagebox.showinfo("Saved", "Admin updated")
        ctk.CTkButton(frm, text="Save Admin", command=save_admin).grid(row=2, column=0, columnspan=2, pady=12)

    # ---------------- Sign Out ----------------
    def sign_out(self):
        if messagebox.askyesno("Confirm Sign Out", "Are you sure you want to sign out?"):
            self.root.destroy()
            launch_login()

# ---------------- Login ----------------
def launch_login():
    global login_root, username_var, password_var

    login_root = ctk.CTk()
    login_root.title(APP_TITLE)

    # ✅ FIXED MAXIMIZED SIZE
    login_root.state("zoomed")
    login_root.resizable(False, False)
    login_root.configure(fg_color="#0F172A")

    attempts = {"count": 0, "locked_until": 0}

    # ✅ Centered modern login card
    card = ctk.CTkFrame(
        login_root,
        width=420,
        height=460,
        corner_radius=24,
        fg_color="#FFFFFF"
    )
    card.place(relx=0.5, rely=0.5, anchor="center")
    card.pack_propagate(False)

    # ✅ App Title
    ctk.CTkLabel(
        card,
        text="STUDENT PREDICTION SYSTEM",
        font=ctk.CTkFont(size=16, weight="bold"),
        text_color="#2563EB"
    ).pack(pady=(35, 10))

    # ✅ Login Header
    ctk.CTkLabel(
        card,
        text="Admin Login",
        font=ctk.CTkFont(size=24, weight="bold"),
        text_color="#0F172A"
    ).pack(pady=(0, 30))

    username_var = ctk.StringVar()
    password_var = ctk.StringVar()

    # ✅ Username
    ctk.CTkLabel(card, text="Username", anchor="w").pack(fill="x", padx=50)
    ent_user = ctk.CTkEntry(
        card,
        textvariable=username_var,
        width=320,
        height=40,
        corner_radius=16,
        font=ctk.CTkFont(size=16)
    )
    ent_user.pack(pady=(6, 20))

    # ✅ Password Label
    ctk.CTkLabel(card, text="Password", anchor="w").pack(fill="x", padx=50)

    # ✅ Password container (for embedded eye)
    pass_container = ctk.CTkFrame(card, fg_color="transparent", width=320, height=40)
    pass_container.pack(pady=(6, 6))
    pass_container.pack_propagate(False)

    ent_pass = ctk.CTkEntry(
        pass_container,
        textvariable=password_var,
        width=320,
        height=40,
        corner_radius=16,
        font=ctk.CTkFont(size=16),
        show="•"
    )
    ent_pass.place(x=0, y=0)

    # ✅ Eye icon INSIDE the input
    def toggle_password():
        if ent_pass.cget("show") == "":
            ent_pass.configure(show="•")
            eye_btn.configure(text="🔒")  # UNLOCK = password hidden again
        else:
            ent_pass.configure(show="")
            eye_btn.configure(text="🔓")  # LOCK = password is now visible

    eye_btn = ctk.CTkLabel(
        pass_container,
        text="🔒",  # default hidden
        font=ctk.CTkFont(size=18),
        text_color="#6B7280",
        cursor="hand2"
    )

    eye_btn.bind("<Button-1>", lambda e: toggle_password())

    # ✅ perfectly inside the textbox
    eye_btn.place(x=290, y=9)

    # ✅ Login Logic
    def login():
        if attempts["locked_until"] > time.time():
            messagebox.showerror("Locked", "Too many attempts. Please wait.")
            return

        u = username_var.get().strip()
        p = password_var.get().strip()

        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("SELECT * FROM admin WHERE username=? AND password=?", (u, p))

        if c.fetchone():
            login_root.destroy()
            root = ctk.CTk()
            App(root)
            root.mainloop()
        else:
            attempts["count"] += 1
            if attempts["count"] >= MAX_ATTEMPTS:
                attempts["locked_until"] = time.time() + LOCKOUT_SECONDS
                attempts["count"] = 0
            messagebox.showerror("Failed", "Invalid credentials")

        conn.close()

    # ✅ Login Button
    ctk.CTkButton(
        card,
        text="Login",
        command=login,
        height=44,
        width=320,
        corner_radius=18,
        font=ctk.CTkFont(size=17, weight="bold"),
        fg_color="#2563EB",
        hover_color="#1D4ED8"
    ).pack(pady=(26, 10))

    # ✅ Footer
    ctk.CTkLabel(
        card,
        text="© 2025 Student Prediction System",
        font=ctk.CTkFont(size=11),
        text_color="#6B7280"
    ).pack(side="bottom", pady=14)

    login_root.mainloop()


# ---------------- Main ----------------
if __name__ == "__main__":
    create_database()
    launch_login()
