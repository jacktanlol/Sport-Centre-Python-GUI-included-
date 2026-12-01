import tkinter as tk
from tkinter import ttk, messagebox
import math 
from datetime import datetime
import os.path
import shutil

#Module 1 
#Declare Variables
courts = {
    "B1": {"sport": "Badminton", "rate": 20.0},   # rate = RM per hour (swimming: RM per person per session)
    "B2": {"sport": "Badminton", "rate": 20.0},
    "F1": {"sport": "Futsal",    "rate": 60.0},
    "T1": {"sport": "Tennis",    "rate": 30.0},
    "T2": {"sport": "Tennis",    "rate": 30.0},
    "P1": {"sport": "Pickleball", "rate": 40.0},
    "P2": {"sport": "Pickleball", "rate": 40.0},
    "S1":{"sport":"Swimming","rate":20.0}
}

# Sports where several bookings may share the same time slot
SHARED_SPORTS = {"Swimming"}
MAX_CAPACITY = 50    # max people per hour in a shared facility

# Bookings: booking_id -> details
# Example:
# "BK001": {"customer": "Ali", "court": "B1", "date": "2026-11-20",
#           "start": 10, "hours": 2, "status": "Confirmed"}
bookings = {}

OPEN_HOUR = 8      # centre opens 8am
CLOSE_HOUR = 22    # centre closes 10pm
booking_counter = 0

# Text files are kept in the same folder as this script
FOLDER = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(FOLDER, "bookings.txt")
BACKUP_FILE = os.path.join(FOLDER, "bookings_backup.txt")

SESSION_HOURS = 2    # length of each fixed swimming session
SESSION_STARTS = range(OPEN_HOUR, CLOSE_HOUR - SESSION_HOURS + 1, SESSION_HOURS)

# --- Text file saving and loading -------------------------------------
# Line 1 of bookings.txt is the last booking number used. Every other line:
# id|customer|court|date|start|hours|people|status
def save_bookings():
    """Rewrite the text file with all current bookings."""
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            f.write(str(booking_counter) + "\n")     # numbers saved as strings
            for bid, b in bookings.items():
                fields = [bid, b["customer"], b["court"], b["date"], str(b["start"]),
                          str(b["hours"]), str(b.get("people", 1)), b["status"]]
                f.write("|".join(fields) + "\n")
    except IOError:
        print("  WARNING: could not save to file. Changes will be lost on exit.")


def load_bookings():
    """Read the text file into memory. Returns False if it cannot be read."""
    global booking_counter
    if not os.path.isfile(DATA_FILE):
        return True    # first run: nothing to load yet

    damaged = 0
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            first = f.readline().strip()
            if first.isdigit():
                booking_counter = int(first)
            else:
                damaged += 1
            for line in f:
                try:
                    bid, customer, court, date, start, hours, people, status = \
                        line.rstrip("\n").split("|")
                    if court not in courts:
                        raise ValueError("unknown court")
                    bookings[bid] = {"customer": customer, "court": court, "date": date,
                                     "start": int(start), "hours": int(hours),
                                     "people": int(people), "status": status}
                    booking_counter = max(booking_counter, int(bid[2:]))
                except ValueError:
                    damaged += 1
        if damaged:
            # keep a copy, because the next save leaves the bad lines out
            shutil.copy(DATA_FILE, BACKUP_FILE)
            print(f"  WARNING: {damaged} damaged line(s) skipped. "
                  "Original copied to bookings_backup.txt")
    except (IOError, UnicodeDecodeError):
        print("  ERROR: bookings.txt exists but could not be read.")
        return False
    return True


#Error validation and input
def get_int(prompt, low, high):
    """Keep asking until user enters an integer between low and high."""
    while True:
        try:
            value = int(input(prompt))
            if low <= value <= high:
                return value
            print(f"  Please enter a number between {low} and {high}.")
        except ValueError:
            print("  Invalid input. Numbers only.")


def get_date(prompt):
    """Ask for a date in DD-MM-YYYY and validate it."""
    while True:
        text = input(prompt).strip()
        try:
            # Always return the same form, so 1-12-2026 matches 01-12-2026
            return datetime.strptime(text, "%d-%m-%Y").strftime("%d-%m-%Y")
        except ValueError:
            print("  Invalid date. Use format DD-MM-YYYY (e.g. 20-11-2026).")


def get_court_id(prompt):
    while True:
        cid = input(prompt).strip().upper()
        if cid in courts:
            return cid
        print("  Court not found. Available:", ", ".join(courts))

def get_session_start():
    """Show the fixed sessions and return the chosen session's start hour."""
    print("Sessions:")
    for number, h in enumerate(SESSION_STARTS, 1):
        print(f"  {number}. {h:02d}:00-{h + SESSION_HOURS:02d}:00")
    choice = get_int("Choose session: ", 1, len(SESSION_STARTS))
    return SESSION_STARTS[choice - 1]


def generate_booking_id():
    global booking_counter
    booking_counter += 1
    return f"BK{booking_counter:03d}"


def is_slot_free(court, date, start, hours, ignore_id=None, people=1):
    """True if no active booking overlaps this court/date/time range."""
    end = start + hours
    if courts[court]["sport"] in SHARED_SPORTS:
        # exception: overlaps are allowed until any one hour reaches capacity
        for h in range(start, end):
            count = sum(b.get("people", 1) for bid, b in bookings.items()
                        if bid != ignore_id and b["status"] != "Cancelled"
                        and b["court"] == court and b["date"] == date
                        and b["start"] <= h < b["start"] + b["hours"])
            if count + people > MAX_CAPACITY:
                return False
        return True
    for bid, b in bookings.items():
        if bid == ignore_id or b["status"] == "Cancelled":
            continue
        if b["court"] == court and b["date"] == date:
            b_end = b["start"] + b["hours"]
            if start < b_end and b["start"] < end:    # overlap check
                return False
    return True


def show_availability():
    """Visual grid: hours across, courts down. '.' = free, 'X' = booked."""
    date = get_date("Date to check (DD-MM-YYYY): ")
    print(f"\nAvailability on {date}")
    header = "Court  " + " ".join(f"{h:02d}" for h in range(OPEN_HOUR, CLOSE_HOUR))
    print(header)
    print("-" * len(header))
    for cid in courts:
        row = f"{cid:<6} "
        for h in range(OPEN_HOUR, CLOSE_HOUR):
            row += (" . " if is_slot_free(cid, date, h, 1) else " X ")[:3]
        print(row)
    print("(. = free, X = booked)")


def create_booking():
    print("\n--- New Booking ---")
    customer = input("Customer name: ").strip()
    if not customer:
        print("  Name cannot be empty.")
        return
    if "|" in customer:
        print("  Name cannot contain the '|' character.")
        return
    print("Courts:")
    for cid, c in courts.items():
        print(f"  {cid} - {c['sport']} (RM{c['rate']:.2f}{'/person/session' if c['sport'] in SHARED_SPORTS else '/hr'})")
    court = get_court_id("Choose court ID: ")
    date = get_date("Date DD-MM-YYYY): ")
    people = 1
    if courts[court]["sport"] in SHARED_SPORTS:
        start = get_session_start()
        hours = SESSION_HOURS
        people = get_int(f"Number of people (1-{MAX_CAPACITY}): ", 1, MAX_CAPACITY)
    else:
        start = get_int(f"Start hour ({OPEN_HOUR}-{CLOSE_HOUR - 1}): ", OPEN_HOUR, CLOSE_HOUR - 1)
        hours = get_int("Number of hours (1-4): ", 1, 4)

    if start + hours > CLOSE_HOUR:
        print("  Booking goes past closing time.")
        return
    if not is_slot_free(court, date, start, hours, people=people):
        print("  Sorry, that slot is already booked or full.")
        return

    bid = generate_booking_id()
    bookings[bid] = {"customer": customer, "court": court, "date": date,
                     "start": start, "hours": hours, "people": people, "status": "Confirmed"}
    save_bookings()
    print(f"  Booking created! ID: {bid}")


def print_booking(bid, b):
    sport = courts[b["court"]]["sport"]
    pax = f" | {b.get('people', 1)} pax" if sport in SHARED_SPORTS else ""
    print(f"{bid} | {b['customer']:<12} | {b['court']} ({sport}) | {b['date']} | "
          f"{b['start']:02d}:00-{b['start'] + b['hours']:02d}:00 | {b['status']}{pax}")


def view_bookings():
    print("\n--- All Bookings ---")
    if not bookings:
        print("  No bookings yet.")
        return
    for bid, b in bookings.items():
        print_booking(bid, b)


def search_bookings():
    print("\n--- Search Bookings ---")
    print("1. By Booking ID\n2. By Customer name\n3. By Date")
    choice = get_int("Choose: ", 1, 3)
    keyword = input("Enter search value: ").strip().lower()
    if choice == 3:
        try:
            keyword = datetime.strptime(keyword, "%d-%m-%Y").strftime("%d-%m-%Y")
        except ValueError:
            pass    # not a valid date, so nothing will match
    found = False
    for bid, b in bookings.items():
        if ((choice == 1 and bid.lower() == keyword) or
                (choice == 2 and keyword in b["customer"].lower()) or
                (choice == 3 and b["date"] == keyword)):
            print_booking(bid, b)
            found = True
    if not found:
        print("  No matching booking found.")


def update_booking():
    print("\n--- Reschedule Booking ---")
    bid = input("Booking ID: ").strip().upper()
    if bid not in bookings or bookings[bid]["status"] == "Cancelled":
        print("  Booking not found or already cancelled.")
        return
    b = bookings[bid]
    print_booking(bid, b)
    new_date = get_date("New date (DD-MM-YYYY): ")
    if courts[b["court"]]["sport"] in SHARED_SPORTS:
        new_start = get_session_start()
    else:
        new_start = get_int(f"New start hour ({OPEN_HOUR}-{CLOSE_HOUR - 1}): ", OPEN_HOUR, CLOSE_HOUR - 1)
    if new_start + b["hours"] > CLOSE_HOUR:
        print("  Booking goes past closing time.")
        return
    if not is_slot_free(b["court"], new_date, new_start, b["hours"], ignore_id=bid,
                        people=b.get("people", 1)):
        print("  That new slot is not available.")
        return
    b["date"], b["start"] = new_date, new_start
    save_bookings()
    print("  Booking updated.")


def cancel_booking():
    print("\n--- Cancel Booking ---")
    bid = input("Booking ID: ").strip().upper()
    if bid not in bookings:
        print("  Booking not found.")
        return
    if bookings[bid]["status"] == "Cancelled":
        print("  Already cancelled.")
        return
    if input("Confirm cancel? (y/n): ").lower() == "y":
        bookings[bid]["status"] = "Cancelled"
        save_bookings()
        print("  Booking cancelled.")


def delete_booking():
    """Permanently remove a record (only allowed for cancelled bookings)."""
    print("\n--- Delete Booking Record ---")
    bid = input("Booking ID: ").strip().upper()
    if bid not in bookings:
        print("  Booking not found.")
    elif bookings[bid]["status"] != "Cancelled":
        print("  Cancel the booking first before deleting the record.")
    else:
        del bookings[bid]
        save_bookings()
        print("  Record deleted.")


# --- Functions other modules can call --------------------------------
def get_booking_fee(bid):
    """MODULE 5 uses this to know how much a booking costs."""
    b = bookings[bid]
    court = courts[b["court"]]
    if court["sport"] in SHARED_SPORTS:
        return court["rate"] * b.get("people", 1)    # flat fee per session
    return court["rate"] * b["hours"]

# --- Window (tkinter) ------------------------------------------------
def open_booking_window():
    """All booking features in one window. Close it to return to the menu."""
    root = tk.Tk()
    root.title("Facility & Court Booking")
    tabs = ttk.Notebook(root)
    tabs.pack(fill="both", expand=True, padx=8, pady=8)
    new_tab = ttk.Frame(tabs, padding=10)
    grid_tab = ttk.Frame(tabs, padding=10)
    manage_tab = ttk.Frame(tabs, padding=10)
    tabs.add(new_tab, text="New booking")
    tabs.add(grid_tab, text="Availability")
    tabs.add(manage_tab, text="Manage bookings")

    # ---------- shared helpers ----------
    def error(message):
        messagebox.showerror("Error", message, parent=root)

    def info(message):
        messagebox.showinfo("Success", message, parent=root)

    def read_date(entry):
        """Return the date as DD-MM-YYYY, or None if it is invalid."""
        try:
            return datetime.strptime(entry.get().strip(), "%d-%m-%Y").strftime("%d-%m-%Y")
        except ValueError:
            error("Date must be DD-MM-YYYY (e.g. 20-11-2026).")
            return None

    def is_shared(court):
        return courts[court]["sport"] in SHARED_SPORTS

    def start_choices(court):
        starts = SESSION_STARTS if is_shared(court) else range(OPEN_HOUR, CLOSE_HOUR)
        return [f"{h:02d}:00" for h in starts]

    def add_row(frame, row, label, widget):
        ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", padx=4, pady=3)
        widget.grid(row=row, column=1, sticky="w", padx=4, pady=3)
        return widget

    # ---------- tab 1: new booking ----------
    name_entry = add_row(new_tab, 0, "Customer name", ttk.Entry(new_tab))
    court_box = add_row(new_tab, 1, "Court",
                        ttk.Combobox(new_tab, values=list(courts), state="readonly"))
    date_entry = add_row(new_tab, 2, "Date (DD-MM-YYYY)", ttk.Entry(new_tab))
    start_box = add_row(new_tab, 3, "Start / session",
                        ttk.Combobox(new_tab, state="readonly"))
    hours_box = add_row(new_tab, 4, "Hours",
                        ttk.Combobox(new_tab, values=[1, 2, 3, 4], state="readonly"))
    people_entry = add_row(new_tab, 5, "People (swimming)",
                           ttk.Entry(new_tab, state="disabled"))
    price_label = add_row(new_tab, 6, "Price", ttk.Label(new_tab, text="-"))
    hours_box.set(1)

    def on_court_change(event=None):
        court = court_box.get()
        shared = is_shared(court)
        hours_box.config(state="disabled" if shared else "readonly")
        people_entry.config(state="normal" if shared else "disabled")
        start_box.config(values=start_choices(court))
        start_box.set("")
        unit = "per person per session" if shared else "per hour"
        price_label.config(text=f"RM{courts[court]['rate']:.2f} {unit}")

    def add_booking():
        customer = name_entry.get().strip()
        court = court_box.get()
        if not customer or "|" in customer:
            return error("Enter a name without the '|' character.")
        if not court or not start_box.get():
            return error("Choose a court and a start time.")
        date = read_date(date_entry)
        if date is None:
            return
        start = int(start_box.get()[:2])
        people = 1
        if is_shared(court):
            hours = SESSION_HOURS
            text = people_entry.get().strip()
            if not text.isdecimal() or not 1 <= int(text) <= MAX_CAPACITY:
                return error(f"People must be 1-{MAX_CAPACITY}.")
            people = int(text)
        else:
            hours = int(hours_box.get())
        if start + hours > CLOSE_HOUR:
            return error("Booking goes past closing time.")
        if not is_slot_free(court, date, start, hours, people=people):
            return error("That slot is already booked or full.")

        bid = generate_booking_id()
        bookings[bid] = {"customer": customer, "court": court, "date": date,
                         "start": start, "hours": hours, "people": people,
                         "status": "Confirmed"}
        save_bookings()
        refresh_all()
        info(f"Booking created: {bid}\nFee: RM{get_booking_fee(bid):.2f}")

    court_box.bind("<<ComboboxSelected>>", on_court_change)
    ttk.Button(new_tab, text="Create booking", command=add_booking).grid(
        row=7, column=1, sticky="w", padx=4, pady=8)

    # ---------- tab 2: availability grid ----------
    top = ttk.Frame(grid_tab)
    top.pack(anchor="w")
    ttk.Label(top, text="Date (DD-MM-YYYY)").pack(side="left")
    check_entry = ttk.Entry(top, width=14)
    check_entry.pack(side="left", padx=5)
    check_entry.insert(0, datetime.now().strftime("%d-%m-%Y"))
    grid_title = ttk.Label(grid_tab)
    grid_title.pack(anchor="w", pady=5)
    grid_area = ttk.Frame(grid_tab)
    grid_area.pack(anchor="w")
    shown_date = [None]    # date currently drawn in the grid

    def draw_grid():
        date = shown_date[0]
        if date is None:
            return
        for widget in grid_area.winfo_children():
            widget.destroy()
        grid_title.config(text=f"Availability on {date}   (green = free, red = booked/full, "
                               "swimming shows places left)")
        hours = range(OPEN_HOUR, CLOSE_HOUR)
        for col, h in enumerate(hours, 1):
            tk.Label(grid_area, text=f"{h:02d}", width=4).grid(row=0, column=col)
        for row, court in enumerate(courts, 1):
            tk.Label(grid_area, text=court, width=6).grid(row=row, column=0)
            for col, h in enumerate(hours, 1):
                free = is_slot_free(court, date, h, 1)
                text = "." if free else "X"
                if free and is_shared(court):
                    taken = sum(b.get("people", 1) for b in bookings.values()
                                if b["status"] != "Cancelled" and b["court"] == court
                                and b["date"] == date
                                and b["start"] <= h < b["start"] + b["hours"])
                    text = str(MAX_CAPACITY - taken)
                tk.Label(grid_area, text=text, width=4, relief="ridge",
                         bg="pale green" if free else "salmon", fg="black").grid(
                             row=row, column=col)

    def check_availability():
        date = read_date(check_entry)
        if date is not None:
            shown_date[0] = date
            draw_grid()

    ttk.Button(top, text="Show", command=check_availability).pack(side="left")

    # ---------- tab 3: view, search, reschedule, cancel, delete ----------
    search_bar = ttk.Frame(manage_tab)
    search_bar.pack(anchor="w")
    ttk.Label(search_bar, text="Search by").pack(side="left")
    by_box = ttk.Combobox(search_bar, values=["Booking ID", "Customer name", "Date"],
                          state="readonly", width=15)
    by_box.pack(side="left", padx=5)
    by_box.set("Customer name")
    search_entry = ttk.Entry(search_bar)
    search_entry.pack(side="left")
    current_filter = ["", ""]    # [search by, keyword]; empty = show all

    columns = ("ID", "Customer", "Court", "Date", "Time", "People", "Fee", "Status")
    table = ttk.Treeview(manage_tab, columns=columns, show="headings",
                         selectmode="browse")
    for col in columns:
        table.heading(col, text=col)
        table.column(col, width=95)
    table.pack(fill="both", expand=True, pady=8)

    def matches(bid, b):
        by, keyword = current_filter
        if by == "Booking ID":
            return bid.lower() == keyword
        if by == "Customer name":
            return keyword in b["customer"].lower()
        if by == "Date":
            return b["date"] == keyword
        return True

    def refresh_table():
        table.delete(*table.get_children())
        for bid, b in bookings.items():
            if matches(bid, b):
                end = b["start"] + b["hours"]
                table.insert("", "end", iid=bid, values=(
                    bid, b["customer"], b["court"], b["date"],
                    f"{b['start']:02d}:00-{end:02d}:00", b.get("people", 1),
                    f"RM{get_booking_fee(bid):.2f}", b["status"]))

    def refresh_all():
        refresh_table()
        draw_grid()

    def search():
        by = by_box.get()
        keyword = search_entry.get().strip().lower()
        if not keyword:
            return error("Enter something to search for.")
        if by == "Date":
            keyword = read_date(search_entry)
            if keyword is None:
                return
        current_filter[:] = [by, keyword]
        refresh_table()
        if not table.get_children():
            messagebox.showinfo("Search", "No matching booking found.", parent=root)

    def show_all():
        current_filter[:] = ["", ""]
        search_entry.delete(0, "end")
        refresh_table()

    ttk.Button(search_bar, text="Search", command=search).pack(side="left", padx=5)
    ttk.Button(search_bar, text="Show all", command=show_all).pack(side="left")

    actions = ttk.Frame(manage_tab)
    actions.pack(anchor="w")
    ttk.Label(actions, text="New date").pack(side="left")
    new_date_entry = ttk.Entry(actions, width=12)
    new_date_entry.pack(side="left", padx=5)
    ttk.Label(actions, text="New start").pack(side="left")
    new_start_box = ttk.Combobox(actions, state="readonly", width=7)
    new_start_box.pack(side="left", padx=5)

    def selected_id():
        selected = table.selection()
        if not selected:
            error("Select a booking in the table first.")
            return None
        return selected[0]

    def on_select(event=None):
        selected = table.selection()
        if selected:
            b = bookings[selected[0]]
            new_date_entry.delete(0, "end")
            new_date_entry.insert(0, b["date"])
            new_start_box.config(values=start_choices(b["court"]))
            new_start_box.set(f"{b['start']:02d}:00")

    def reschedule():
        bid = selected_id()
        if bid is None:
            return
        b = bookings[bid]
        if b["status"] == "Cancelled":
            return error("A cancelled booking cannot be rescheduled.")
        date = read_date(new_date_entry)
        if date is None:
            return
        start = int(new_start_box.get()[:2])
        if start + b["hours"] > CLOSE_HOUR:
            return error("Booking goes past closing time.")
        if not is_slot_free(b["court"], date, start, b["hours"], ignore_id=bid,
                            people=b.get("people", 1)):
            return error("That new slot is not available.")
        b["date"], b["start"] = date, start
        save_bookings()
        refresh_all()
        info(f"{bid} rescheduled.")

    def cancel():
        bid = selected_id()
        if bid is None:
            return
        if bookings[bid]["status"] == "Cancelled":
            return error("Already cancelled.")
        if messagebox.askyesno("Confirm", f"Cancel {bid}?", parent=root):
            bookings[bid]["status"] = "Cancelled"
            save_bookings()
            refresh_all()

    def delete():
        bid = selected_id()
        if bid is None:
            return
        if bookings[bid]["status"] != "Cancelled":
            return error("Cancel the booking first before deleting the record.")
        if messagebox.askyesno("Confirm", f"Permanently delete {bid}?", parent=root):
            del bookings[bid]
            save_bookings()
            refresh_all()

    table.bind("<<TreeviewSelect>>", on_select)
    ttk.Button(actions, text="Reschedule", command=reschedule).pack(side="left", padx=5)
    ttk.Button(actions, text="Cancel booking", command=cancel).pack(side="left", padx=5)
    ttk.Button(actions, text="Delete record", command=delete).pack(side="left")

    refresh_table()
    check_availability()
    root.mainloop()


def module1_menu():
    while True:
        print("\n===== MODULE 1: FACILITY & COURT BOOKING =====")
        print("1. Check availability grid")
        print("2. Create booking")
        print("3. View all bookings")
        print("4. Search bookings")
        print("5. Reschedule booking")
        print("6. Cancel booking")
        print("7. Delete cancelled record")
        print("8. Open booking window (all features)")
        print("0. Back to main menu")
        choice = input("Choose: ").strip()
        if choice == "1":   show_availability()
        elif choice == "2": create_booking()
        elif choice == "3": view_bookings()
        elif choice == "4": search_bookings()
        elif choice == "5": update_booking()
        elif choice == "6": cancel_booking()
        elif choice == "7": delete_booking()
        elif choice == "8": open_booking_window()
        elif choice == "0": break
        else: print("  Invalid choice.")

# ====================================================================
# MODULE 3 : COACHING & CLASS MANAGEMENT     (Integrated)
# --------------------------------------------------------------------
# Redirects main program call directly to Module 3's mainmenu.
# ====================================================================

def module3_menu():
    print("\n===== MODULE 3: Coach and Training =====")
    print("  (Not implemented yet - teammate to code this)")
    
# ====================================================================
# MODULE 5 : BILLING, PAYMENTS & FINANCE     (Member: <TEAMMATE NAME>)
# --------------------------------------------------------------------
# Ideas: generate bill using get_booking_fee(bid), record payment,
# daily revenue summary (court rental vs coaching).
# ====================================================================

def module5_menu():
    print("\n===== MODULE 5: BILLING, PAYMENTS & FINANCE =====")
    print("  (Not implemented yet - teammate to code this)")

def main():
    if not load_bookings():
        return    # stop, so the unreadable file is not overwritten
    while True:
        print("\n========== SPORTS CENTRE MANAGEMENT SYSTEM ==========")
        print("1. Facility & Court Booking")
        print("2. Coaching & Class Management")
        print("3. Billing, Payments & Finance")
        print("0. Exit")
        choice = input("Choose: ").strip()
        if choice == "1":   module1_menu()
        elif choice == "2": module3_menu()
        elif choice == "3": module5_menu()
        elif choice == "0":
            print("Goodbye!")
            break
        else:
            print("  Invalid choice.")


if __name__ == "__main__":
    main()