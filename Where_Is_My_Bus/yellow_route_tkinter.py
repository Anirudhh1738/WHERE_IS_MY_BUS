from tkinter import messagebox
from tkinter import *
from tkinter import ttk
import json

# YELLOW ROUTE - Original Tkinter desktop application by Ronit
# This is a standalone Windows desktop app, not the Flask website backend.
# Required files/packages:
#   - databasegit.json in the same folder
#   - pip install tkintermapview

# DESIGN COLORS
YELLOW = "#FFC400"
INK = "#1B1B1B"
CREAM = "#FFFBEA"
MUD = "#9A9378"
LINE = "#E4DCC0"
GREEN = "#1E8E3E"

window = Tk()
window.title("YELLOW ROUTE")
window.geometry("1000x650")
window.resizable(False, False)
window.config(bg=CREAM)

window.columnconfigure(0, weight=0)
window.columnconfigure(1, weight=1)
window.rowconfigure(0, weight=1)

# BRAND PANEL
brand = Canvas(window, width=400, height=650, bg=INK, highlightthickness=0)
brand.grid(row=0, column=0, sticky="ns")
brand.create_text(50, 120, text="YELLOW", anchor="w", fill=YELLOW,
                  font=("Segoe UI", 52, "bold"))
brand.create_text(50, 185, text="ROUTE", anchor="w", fill="white",
                  font=("Segoe UI", 52, "bold"))
brand.create_text(50, 250, text="Track your college bus\nin a few taps.",
                  anchor="w", fill="#BDB8A3", font=("Segoe UI", 14))

# Road and illustrated bus
brand.create_rectangle(0, 525, 400, 650, fill="#2E2E2E", outline="")
brand.create_line(0, 590, 400, 590, fill=YELLOW, width=4, dash=(30, 20))
brand.create_rectangle(50, 380, 350, 510, fill=YELLOW, outline="")
for i in range(5):
    brand.create_rectangle(70 + i * 52, 400, 110 + i * 52, 445,
                           fill=INK, outline="")
brand.create_rectangle(50, 462, 350, 470, fill=INK, outline="")
brand.create_rectangle(340, 478, 356, 496, fill="#FFF3B0", outline="")
brand.create_oval(85, 490, 135, 540, fill="#F5F5F5", outline=INK, width=5)
brand.create_oval(265, 490, 315, 540, fill="#F5F5F5", outline=INK, width=5)
brand.create_oval(103, 508, 117, 522, fill="#888888", outline="")
brand.create_oval(283, 508, 297, 522, fill="#888888", outline="")

# FORM PANEL
panel = Frame(window, bg=CREAM)
panel.grid(row=0, column=1, sticky="nsew")
card = Frame(panel, bg="white", highlightbackground=LINE, highlightthickness=1,
             padx=40, pady=40)
card.place(relx=0.5, rely=0.5, anchor="center")

Label(card, text="Welcome to Yellow Route", bg="white", fg=INK, anchor="w",
      font=("Segoe UI", 22, "bold")).grid(row=0, column=0, sticky="w")
Label(card, text="Verify your details to pick your bus.", bg="white", fg=MUD,
      anchor="w", font=("Segoe UI", 11)).grid(
          row=1, column=0, sticky="w", pady=(2, 26))

Label(card, text="Full name", bg="white", fg=INK,
      font=("Segoe UI", 10, "bold")).grid(
          row=2, column=0, sticky="w", pady=(0, 6))

name = Entry(card, font=("Segoe UI", 13), fg=MUD, bg="#FFFDF3",
             relief="flat", highlightthickness=2, highlightbackground=LINE,
             highlightcolor=YELLOW, insertbackground=INK, width=30)
name.insert(0, "ENTER YOUR FULL NAME")
name.grid(row=3, column=0, sticky="ew", ipady=8)

Label(card, text="USN", bg="white", fg=INK,
      font=("Segoe UI", 10, "bold")).grid(
          row=4, column=0, sticky="w", pady=(18, 6))

usn = Entry(card, font=("Segoe UI", 13), fg=MUD, bg="#FFFDF3",
            relief="flat", highlightthickness=2, highlightbackground=LINE,
            highlightcolor=YELLOW, insertbackground=INK, width=30)
usn.insert(0, "ENTER YOUR USN")
usn.grid(row=5, column=0, sticky="ew", ipady=8)


def clear_placeholder(event):
    if event.widget == name and name.get() == "ENTER YOUR FULL NAME":
        name.delete(0, END)
        name.config(fg=INK)
    elif event.widget == usn and usn.get() == "ENTER YOUR USN":
        usn.delete(0, END)
        usn.config(fg=INK)


def add_placeholder(event):
    if name.get() == "":
        name.insert(0, "ENTER YOUR FULL NAME")
        name.config(fg=MUD)
    if usn.get() == "":
        usn.insert(0, "ENTER YOUR USN")
        usn.config(fg=MUD)


name.bind("<FocusIn>", clear_placeholder)
name.bind("<FocusOut>", add_placeholder)
usn.bind("<FocusIn>", clear_placeholder)
usn.bind("<FocusOut>", add_placeholder)


def load_data():
    with open("databasegit.json", "r", encoding="utf-8") as file:
        return json.load(file)


def next_page():
    window.destroy()
    next_window = Tk()
    next_window.title("YELLOW ROUTE")
    next_window.geometry("1000x650")
    next_window.config(bg=CREAM)
    next_window.columnconfigure(0, weight=1)
    next_window.columnconfigure(1, weight=1)
    next_window.columnconfigure(2, weight=1)
    next_window.rowconfigure(1, weight=1)
    next_window.rowconfigure(2, weight=1)

    bar = Frame(next_window, bg=YELLOW)
    bar.grid(row=0, column=0, columnspan=3, sticky="nsew")
    Label(bar, text="Choose your bus", bg=YELLOW, fg=INK, anchor="w",
          font=("Segoe UI", 30, "bold")).pack(
              fill="x", padx=48, pady=(34, 0))
    Label(bar, text="Pick your route from the list below.", bg=YELLOW,
          fg="#5C4A00", anchor="w", font=("Segoe UI", 12)).pack(
              fill="x", padx=48, pady=(0, 30))

    buses = [
        "BUS 1 - KAKATI",
        "BUS 3 - HANUMAN NAGAR",
        "BUS 5 - SHAHAPUR",
        "BUS 6 - UCHAGAON / GANESHPUR",
        "BUS 8 - RTO CIRCLE & CBT",
        "BUS 9 - MARIHAL (SAMBRA)",
        "BUS 10 - KHANAPUR",
        "BUS 12 - RC NAGAR",
        "BUS 13 - VADGAON",
        "BUS 14 - SHAHU NAGAR",
        "BUS 15 - RAMTEERTH NAGAR",
        "BUS 16 - BHAGYA NAGAR"
    ]

    pick = Frame(next_window, bg="white", highlightbackground=LINE,
                 highlightthickness=1, padx=40, pady=34)
    pick.grid(row=1, column=0, columnspan=3)
    Label(pick, text="Your route", bg="white", fg=INK,
          font=("Segoe UI", 10, "bold")).grid(
              row=0, column=0, sticky="w", pady=(0, 8))

    bus = ttk.Combobox(pick, width=38, height=20,
                       font=("Segoe UI", 14), values=buses)
    bus.grid(row=1, column=0, sticky="ew", ipady=4)
    Label(pick, text="Start typing a stop name to filter the list.",
          bg="white", fg=MUD, font=("Segoe UI", 10)).grid(
              row=2, column=0, sticky="w", pady=(10, 0))

    road = Canvas(next_window, height=60, bg="#2E2E2E",
                  highlightthickness=0)
    road.grid(row=2, column=0, columnspan=3, sticky="ew")
    road.create_line(0, 30, 1000, 30, fill=YELLOW, width=4, dash=(30, 20))

    submit = Button(pick, text="confirm bus selection?", bg=GREEN,
                    fg=CREAM, width=10, height=2, relief="flat",
                    font=("Segoe UI", 11, "bold"),
                    highlightbackground="darkgreen",
                    highlightcolor="yellow", padx=3, pady=3,
                    cursor="hand2", activebackground=YELLOW)
    submit.grid(row=3, column=0, columnspan=3, sticky="ew")

    def open_tracking_page():
        selected_bus = bus.get().strip()
        if not selected_bus:
            messagebox.showwarning("Select Bus", "Please select your bus first.")
            return

        tracking_window = Toplevel(next_window)
        tracking_window.title("YELLOW ROUTE - LIVE TRACKING")
        tracking_window.state("zoomed")
        tracking_window.config(bg=CREAM)
        next_window.withdraw()

        tracking_window.columnconfigure(0, weight=0)
        tracking_window.columnconfigure(1, weight=1)
        tracking_window.rowconfigure(1, weight=1)

        bus_number_var = StringVar(value=selected_bus.split(" - ")[0])
        route_name_var = StringVar(value=selected_bus.split(" - ", 1)[-1])
        bus_status_var = StringVar(value="")
        speed_var = StringVar(value="")
        eta_var = StringVar(value="")
        distance_var = StringVar(value="")
        next_stop_var = StringVar(value="")
        last_updated_var = StringVar(value="")
        driver_phone_var = StringVar(value="")

        header = Frame(tracking_window, bg=INK, height=85)
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.grid_propagate(False)
        Label(header, text="YELLOW ROUTE", bg=INK, fg=YELLOW,
              font=("Segoe UI", 24, "bold")).pack(
                  side="left", padx=30, pady=15)
        Label(header, text="LIVE BUS TRACKING", bg=INK, fg="white",
              font=("Segoe UI", 13, "bold")).pack(side="right", padx=35)

        info_panel = Frame(tracking_window, bg=CREAM, width=320,
                           padx=20, pady=20)
        info_panel.grid(row=1, column=0, sticky="nsew")
        info_panel.grid_propagate(False)
        Label(info_panel, text="BUS INFORMATION", bg=CREAM, fg=INK,
              font=("Segoe UI", 17, "bold")).pack(anchor="w", pady=(0, 20))

        def info_label(title, variable):
            Label(info_panel, text=title, bg=CREAM, fg=MUD,
                  font=("Segoe UI", 10, "bold")).pack(
                      anchor="w", pady=(9, 2))
            Label(info_panel, textvariable=variable, bg=CREAM, fg=INK,
                  font=("Segoe UI", 12), wraplength=270).pack(anchor="w")

        info_label("BUS NUMBER", bus_number_var)
        info_label("ROUTE", route_name_var)
        info_label("BUS STATUS", bus_status_var)
        info_label("BUS SPEED", speed_var)
        info_label("ESTIMATED ARRIVAL (ETA)", eta_var)
        info_label("DISTANCE REMAINING", distance_var)
        info_label("NEXT STOP", next_stop_var)
        info_label("LAST UPDATED", last_updated_var)
        info_label("DRIVER CONTACT", driver_phone_var)

        map_frame = Frame(tracking_window, bg="white")
        map_frame.grid(row=1, column=1, sticky="nsew")
        map_frame.rowconfigure(0, weight=1)
        map_frame.columnconfigure(0, weight=1)

        from tkintermapview import TkinterMapView
        map_widget = TkinterMapView(map_frame, corner_radius=0)
        map_widget.grid(row=0, column=0, sticky="nsew")
        map_widget.set_tile_server(
            "https://a.tile.openstreetmap.org/{z}/{x}/{y}.png"
        )

        # College reference location only. Live bus GPS is not connected yet.
        try:
            map_widget.set_address(
                "KLS Gogte Institute of Technology, Udyambag, Belagavi, Karnataka, India",
                marker=True,
                text="KLS GIT - College"
            )
            map_widget.set_zoom(14)
        except Exception as error:
            print("Map loading error:", error)

        # Future GPS integration examples:
        # bus_marker.set_position(latitude, longitude)
        # map_widget.set_path(route_coordinates)
        # speed_var.set(actual_speed)
        # eta_var.set(actual_eta)
        # distance_var.set(actual_distance)
        # next_stop_var.set(actual_next_stop)
        # last_updated_var.set(actual_time)

        tracking_window.protocol(
            "WM_DELETE_WINDOW",
            lambda: (tracking_window.destroy(), next_window.destroy())
        )

    submit.config(command=open_tracking_page)

    def search(event):
        entered_text = bus.get().upper()
        filtered_bus = [item for item in buses if entered_text in item.upper()]
        bus["values"] = filtered_bus
        if filtered_bus:
            bus.after(150, lambda: bus.event_generate("<Down>"))

    bus.bind("<KeyRelease>", search)
    next_window.mainloop()


def checking():
    try:
        data = load_data()
    except (OSError, json.JSONDecodeError) as error:
        messagebox.showerror(
            "Database Error",
            f"Could not load databasegit.json:\n{error}"
        )
        return

    entered_usn = usn.get().strip().upper()
    entered_name = name.get().strip().upper()

    if (entered_usn and entered_usn != "ENTER YOUR USN"
            and entered_name and entered_name != "ENTER YOUR FULL NAME"
            and entered_usn in data and data[entered_usn] == entered_name):
        Label(card, text="Entry verified at GIT's database",
              bg="#E6F4EA", fg=GREEN, pady=8,
              font=("Segoe UI", 11, "bold")).grid(
                  row=7, column=0, sticky="ew", pady=(16, 0))
        Button(card, text="Continue to bus selection", fg=INK, bg=YELLOW,
               activebackground="#E6B000", relief="flat", cursor="hand2",
               font=("Segoe UI", 12, "bold"),
               command=next_page).grid(
                   row=8, column=0, sticky="ew", pady=(10, 0), ipady=8)
    elif (entered_usn in ("", "ENTER YOUR USN")
          or entered_name in ("", "ENTER YOUR FULL NAME")):
        messagebox.showerror("Can not verify", "Please fill the required details")
    else:
        messagebox.showerror(
            "Verification Failed",
            "Incorrect USN or Name. Please try again."
        )


check = Button(card, text="Verify details", bg=INK, fg=YELLOW,
               activebackground="#333333", activeforeground=YELLOW,
               relief="flat", cursor="hand2",
               font=("Segoe UI", 12, "bold"), command=checking)
check.grid(row=6, column=0, sticky="ew", pady=(26, 0), ipady=8)

window.mainloop()
