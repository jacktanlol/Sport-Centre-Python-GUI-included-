from tkinter import *
from tkinter import messagebox, ttk
import calendar
from datetime import datetime, date
import os.path
import shutil

# module 3's import
import os
import csv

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
    date = get_date("Date (DD-MM-YYYY): ")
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
        print("0. Back to main menu")
        choice = input("Choose: ").strip()
        if choice == "1":   show_availability()
        elif choice == "2": create_booking()
        elif choice == "3": view_bookings()
        elif choice == "4": search_bookings()
        elif choice == "5": update_booking()
        elif choice == "6": cancel_booking()
        elif choice == "7": delete_booking()
        elif choice == "0": break
        else: print("  Invalid choice.")

# ====================================================================
# MODULE 2 : placehilder
# ====================================================================

def module2_menu():
    print("\n===== MODULE 2: MEMBERSHIP REGISTRATION =====")
    print("  (Not implemented yet wf;afjawfw)")

# ====================================================================
# MODULE 3 : COACHING & CLASS MANAGEMENT
# --------------------------------------------------------------------
# ====================================================================

# GROUP ASSIGNMENT
# Coaching & Class Management Module

COACH_FILE = os.path.join(os.path.dirname(__file__), "coachrecord.txt")#Coach Record
WORK_FILE = os.path.join(os.path.dirname(__file__), "workingrecord.txt")#Working Hours
HOURLY_PAY = 50
COMMISSION_RATE = 0.10

# MAIN MENU
def module3_menu():
    
    while True:
        
        print("\n======== MODULE 3: COACHING & CLASS MANAGEMENT ========")
        print("1. Coach Management")
        print("2. Working Hours")
        print("3. Retrieve Record")
        print("0. Exit")
        
        try:
    
            Choice = int(input("Enter Your Choice: "))
    
            if Choice == 1:
                CoachManagement()
   
            elif Choice == 2:
                WorkingHours()
   
            elif Choice == 3:
                RetrieveRecord()   
        
            elif Choice == 0:
                break
        
            else : 
                print("Invalid choice please enter your choice between 0 to 4") 
                
        except ValueError:
                print("Invalid choice please enter your choice betweem 0 to 4")
            
            

def IDgenerator():

    try:
        with open(COACH_FILE, "r") as file:
            records = file.readlines()

        numbers = {
            int(line.split("|")[0][1:])
            for line in records if line.strip()
        }

        num = 1

        while num in numbers:
            num += 1

    except FileNotFoundError:
        num = 1

    return f"C{num:03d}"



# Coach Management (main function)
def CoachManagement():
    
    while True:
            
        print("\n===== COACH MANAGEMENT =====")
        print("1. Register Coach")
        print("2. Delete Coach")
        print("3. Assign Coach")
        print("4. Unassign Coach")
        print("0. Return To Main Menu")
    
        choice = input("Enter your choice: ")
    
        if choice == "1":
            Register()
    
        elif choice == "2":
            Delete()
    
        elif choice == "3":
            AssignCoach()
    
        elif choice == "4":
            UnassignCoach()
    
        elif choice == "0":
            return
    
        else:
            print("Invalid choice please choose between 1 - 5")
                
 
 # Register Function (inner function)             
def Register():

        CoachName = input("Enter your name: ")
        CoachAge = int(input("Enter your age: "))
        CoachPhonenum = input("Enter your phone number: ")
        CoachSport = input("Enter the sport: ")

        CoachID = IDgenerator()

        with open(COACH_FILE, "a") as file:
            file.write(
                f"{CoachID}|{CoachName}|{CoachAge}|"
                f"{CoachPhonenum}|{CoachSport}|None|None\n"
)

        print("Coach registered successfully!")
        print("Coach ID:", CoachID)


# Delete Function (inner function)
def Delete():

    DeleteID = input("Enter Coach ID to delete: ").strip().upper()

    try:
        with open(COACH_FILE, "r") as file:
            records = file.readlines()

        new_records = [
            line for line in records
            if line.split("|")[0].strip().upper() != DeleteID
        ]

        if len(new_records) == len(records):
            print("Coach ID not found!")

        else:
            with open(COACH_FILE, "w") as file:
                file.writelines(new_records)

            print("Coach deleted successfully!")

    except FileNotFoundError:
        print("Coach record file not found!")
            
    
# Assign Function (inner function)
def AssignCoach():

    CoachID = input("Enter Coach ID: ").strip().upper()

    try:
        with open(COACH_FILE, "r") as file:
            records = file.readlines()

        found = False

        for i in range(len(records)):

            data = records[i].strip().split("|")

            if data[0] == CoachID:
                
                found = True

                if data[5] != "None":
                    print("Coach is already assigned!")
                    return

                print("1. Public Class (PB)")
                print("2. Private Class (PV)")

                choice = input("Enter your choice: ")

                if choice == "1":
                    data[5] = "PB"

                elif choice == "2":
                    data[5] = "PV"

                else:
                    print("Invalid choice!")
                    return

                ClassID = input("Enter Class ID: ").strip().upper()

                data[6] = ClassID

                records[i] = "|".join(data) + "\n"

                with open(COACH_FILE, "w") as file:
                    file.writelines(records)

                print("Coach assigned successfully!")
                break

        if not found:
            print("Coach ID not found!")

    except FileNotFoundError:
        print("Coach record file not found!")
        
        
# Unassign Function (inner function)
def UnassignCoach():
    CoachID = input("Enter coach id to unassign: ").strip().upper()

    try:
        with open(COACH_FILE, "r") as file:
            records = file.readlines()
    except FileNotFoundError:
        print("Coach record file not found!")
        return

    found = False

    for i, line in enumerate(records):
        data = line.rstrip("\n").split("|")

        if len(data) != 7:
            continue

        if data[0].strip().upper() == CoachID:
            found = True

            if data[5] == "None":
                print("Coach is not assigned to any class!")
            else:
                data[5] = "None"
                data[6] = "None"
                records[i] = "|".join(data) + "\n"

                with open(COACH_FILE, "w") as file:
                    file.writelines(records)

                print("Coach unassigned successfully!")

            break

    if not found:
        print("Coach ID not found!")
    


# Record or reduce working hours
def WorkingHours():
    while True:
        print("\n===== WORKING RECORD =====")
        print("1. Record working hours")
        print("2. Reduce working hours")
        print("0. Return to main menu")

        choice = input("Enter your choice: ").strip()

        if choice == "1":
            coach_id = input("Enter Coach ID: ").strip().upper()

            try:
                with open(COACH_FILE, "r") as file:
                    coach_ids = {
                        line.split("|")[0].strip().upper()
                        for line in file
                        if line.strip()
                    }
            except FileNotFoundError:
                print("Coach record file not found. Register a coach first.")
                continue

            if coach_id not in coach_ids:
                print("Coach ID not found!")
                continue

            try:
                hours = float(input("Enter hours worked: "))
                if hours <= 0:
                    print("Hours must be greater than 0.")
                    continue
            except ValueError:
                print("Please enter a number, such as 3.5.")
                continue

            work_date = date.today().isoformat()
            # Working Hours only stores hours. It does not calculate commission.
            with open(WORK_FILE, "a") as file:
                file.write(f"{coach_id}|{work_date}|{hours:g}\n")

            print("Working hours recorded successfully.")
            UpdateWorkingCommission()

        elif choice == "2":
            ReduceWorkingHours()

        elif choice == "0":
            return

        else:
            print("Please enter your choice between 1 and 3.")


def ReduceWorkingHours():
    if not os.path.exists(WORK_FILE):
        print("No working records found.")
        return

    coach_id = input("Enter Coach ID: ").strip().upper()
    records = []
    total_hours = 0.0

    # Read records and convert older 4-field records to the new 3-field format.
    with open(WORK_FILE, "r") as file:
        for line in file:
            raw = line.rstrip("\n")
            data = raw.split("|")
            if len(data) in (3, 4):
                try:
                    record_hours = float(data[2])
                    normalized = [data[0].strip().upper(), data[1], f"{record_hours:g}"]
                    records.append(normalized)
                    if normalized[0] == coach_id:
                        total_hours += record_hours
                    continue
                except ValueError:
                    pass
            # Keep malformed/unrecognized lines unchanged.
            records.append(raw)

    if total_hours <= 0:
        print("No working hours found for this coach.")
        return

    print(f"Current total working hours for {coach_id}: {total_hours:.2f}")

    try:
        reduce_hours = float(input("Enter hours to reduce: "))
        if reduce_hours <= 0:
            print("Hours to reduce must be greater than 0.")
            return
        if reduce_hours > total_hours:
            print("Cannot reduce more than the recorded working hours.")
            return
    except ValueError:
        print("Please enter a valid number.")
        return

    remaining = reduce_hours
    # Deduct from the most recent working records first.
    for data in reversed(records):
        if isinstance(data, list) and data[0] == coach_id and remaining > 0:
            recorded_hours = float(data[2])
            deduction = min(recorded_hours, remaining)
            data[2] = f"{recorded_hours - deduction:g}"
            remaining -= deduction

    # Save the updated hours only; commission is recalculated separately.
    with open(WORK_FILE, "w") as file:
        for data in records:
            if isinstance(data, list):
                if float(data[2]) <= 0:
                    continue
                file.write("|".join(data) + "\n")
            else:
                file.write(data + "\n")

    print("Working hours reduced successfully.")
    UpdateWorkingCommission()
    
    
    
    
def UpdateWorkingCommission():
    try:
        with open(WORK_FILE, "r") as file:
            records = file.readlines()

        updated_records = []

        for line in records:
            record = line.strip().split("|")

            if len(record) >= 3:
                coach_id = record[0]
                date = record[1]
                hours = float(record[2])

                commission = hours * HOURLY_PAY * COMMISSION_RATE

                updated_records.append(
                    f"{coach_id}|{date}|{hours}|{commission:.2f}\n"
                )

        with open(WORK_FILE, "w") as file:
            file.writelines(updated_records)

    except FileNotFoundError:
        print("No working records found.")


# Retrieve Record (main function)
def RetrieveRecord():
    while True:
        print("\n===== RETRIEVE RECORDS =====")
        print("1. View Coach Records")
        print("2. View Working Records")
        print("0. Return to Main Menu")

        choice = input("Enter your choice: ").strip()

        if choice == "1":
            ViewCoachRecords()

        elif choice == "2":
            ViewWorkingAndCommissionRecord()

        elif choice == "0":
            return

        else:
            print("Please enter a valid choice between 0 - 2.")

# Record including coach detail (inner function)
def ViewCoachRecords():
    try:
        with open(COACH_FILE, "r") as file:
            print(f"\n{'CoachID':<12}{'Name':<15}{'Age':<10}"
                  f"{'PhoneNumber':<20}{'Sport':<18}"
                  f"{'ClassType':<15}{'ClassID'}")
            print("-" * 100)

            for line in file:
                coach = line.rstrip("\n").split("|")
                if len(coach) == 7:
                    print(f"{coach[0]:<12}{coach[1]:<15}{coach[2]:<10}"
                          f"{coach[3]:<20}{coach[4]:<18}"
                          f"{coach[5]:<15}{coach[6]}")

    except FileNotFoundError:
        print("Coach record file not found!")
        

# Record including working hours and commission (inner function)
def ViewWorkingAndCommissionRecord():
    try:
        with open(WORK_FILE, "r") as file:
            print(f"\n{'CoachID':<12}{'Date':<15}{'Hours':<10}{'Commission (RM)'}")
            print("-" * 55)

            found_record = False

            for line in file:
                record = line.strip().split("|")

                if len(record) >= 4:
                    print(
                        f"{record[0]:<12}"
                        f"{record[1]:<15}"
                        f"{record[2]:<10}"
                        f"{record[3]}"
                    )
                    found_record = True

            if not found_record:
                print("No working records yet.")

    except FileNotFoundError:
        print("No working records yet.")

def module3_menu():
    main()

# ====================================================================
# MODULE 4 placeholder
# ====================================================================

def module4_menu():
    print("\n===== MODULE 4: PLAYER RANKINGS & RATINGS =====")
    print("  (Not implemented yet owiwr[ak])")

# ====================================================================
# MODULE 5 : BILLING, PAYMENTS & FINANCE
# --------------------------------------------------------------------
# Uses from Module 1: bookings, courts, SHARED_SPORTS, get_booking_fee(),
#                     get_int(), get_date(), FOLDER
# Uses from Module 3: WORK_FILE, HOURLY_PAY
# Every payment is saved to payments.txt, one per line:
# id|date|category|reference|amount|method
# Category:  Court, Retail, Membership
# (Coaching income from module 3)
# ====================================================================

PAY_FILE = os.path.join(FOLDER, "payments.txt")

PAY_METHODS = ["Cash", "Card", "E-Wallet"]

# placeholder.
MEMBERSHIP_FEES = {
    "Monthly": 50.0,
    "Annual": 500.0,
    "Pay-As-You-Go": 10.0,
    "VIP": 800.0,
    "Youth": 30.0,
    "Senior": 30.0,
    "Family": 900.0
}


# --- Small helper functions -------------------------------------------
def next_payment_id():
    """Count the lines in payments.txt and add 1 to make the next ID."""
    count = 0
    try:
        with open(PAY_FILE, "r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    count += 1
    except FileNotFoundError:
        pass    # no file yet, so this is payment number 1
    return f"PAY{count + 1:03d}"


def get_pay_method():
    """Show the payment methods and return the one the user picks."""
    print("Payment method:")
    for number, method in enumerate(PAY_METHODS, 1):
        print(f"  {number}. {method}")
    choice = get_int("Choose method: ", 1, len(PAY_METHODS))
    return PAY_METHODS[choice - 1]


def get_amount(prompt):
    """Keep asking until user enters a number bigger than 0."""
    while True:
        try:
            value = float(input(prompt))
            if value > 0:
                return value
            print("  Amount must be greater than 0.")
        except ValueError:
            print("  Invalid input. Numbers only (e.g. 12.50).")


def save_payment(category, reference, amount, method):
    """Add one payment line to the end of payments.txt."""
    pay_id = next_payment_id()
    pay_date = datetime.now().strftime("%d-%m-%Y")    # same format as Module 1
    try:
        with open(PAY_FILE, "a", encoding="utf-8") as file:
            file.write(f"{pay_id}|{pay_date}|{category}|{reference}|"
                       f"{amount:.2f}|{method}\n")
        print(f"  Payment recorded! ID: {pay_id}")
    except IOError:
        print("  WARNING: could not save the payment to file.")


def is_booking_paid(bid):
    """True if payments.txt already has a Court payment for this booking."""
    try:
        with open(PAY_FILE, "r", encoding="utf-8") as file:
            for line in file:
                data = line.strip().split("|")
                if len(data) == 6 and data[2] == "Court" and data[3] == bid:
                    return True
    except FileNotFoundError:
        pass
    return False


# --- Menu options -----------------------------------------------------
def generate_bill():
    """Print a bill for one booking (does not record a payment)."""
    print("\n--- Generate Bill ---")
    bid = input("Booking ID: ").strip().upper()
    if bid not in bookings:
        print("  Booking not found.")
        return
    b = bookings[bid]
    if b["status"] == "Cancelled":
        print("  This booking is cancelled. No bill needed.")
        return

    sport = courts[b["court"]]["sport"]
    rate = courts[b["court"]]["rate"]
    fee = get_booking_fee(bid)    # Module 1 works out the price

    if sport in SHARED_SPORTS:
        detail = f"RM{rate:.2f} x {b.get('people', 1)} people"
    else:
        detail = f"RM{rate:.2f} x {b['hours']} hour(s)"

    if is_booking_paid(bid):
        status = "PAID"
    else:
        status = "UNPAID"

    print("\n=============== BILL ===============")
    print(f"Booking ID : {bid}")
    print(f"Customer   : {b['customer']}")
    print(f"Court      : {b['court']} ({sport})")
    print(f"Date       : {b['date']}")
    print(f"Time       : {b['start']:02d}:00-{b['start'] + b['hours']:02d}:00")
    print(f"Charge     : {detail}")
    print(f"TOTAL      : RM{fee:.2f}")
    print(f"Status     : {status}")
    print("====================================")


def pay_booking():
    """Record the payment for a court booking."""
    print("\n--- Pay Court Booking ---")
    bid = input("Booking ID: ").strip().upper()
    if bid not in bookings:
        print("  Booking not found.")
        return
    if bookings[bid]["status"] == "Cancelled":
        print("  This booking is cancelled. Nothing to pay.")
        return
    if is_booking_paid(bid):
        print("  This booking is already paid.")
        return

    fee = get_booking_fee(bid)
    print(f"  Amount to pay: RM{fee:.2f}")
    method = get_pay_method()
    if input("Confirm payment? (y/n): ").lower() == "y":
        save_payment("Court", bid, fee, method)
    else:
        print("  Payment cancelled.")


def record_retail_sale():
    """Record a shop sale (drinks, shuttlecocks, etc.)."""
    print("\n--- Record Retail Sale ---")
    item = input("Item sold: ").strip()
    if not item:
        print("  Item name cannot be empty.")
        return
    if "|" in item:
        print("  Item name cannot contain the '|' character.")
        return
    quantity = get_int("Quantity (1-100): ", 1, 100)
    price = get_amount("Price per item (RM): ")
    total = quantity * price
    print(f"  Total: RM{total:.2f}")
    method = get_pay_method()
    save_payment("Retail", f"{item} x{quantity}", total, method)


def record_membership_fee():
    """Record a membership fee payment."""
    print("\n--- Record Membership Fee ---")
    name = input("Member name: ").strip()
    if not name:
        print("  Name cannot be empty.")
        return
    if "|" in name:
        print("  Name cannot contain the '|' character.")
        return

    types = list(MEMBERSHIP_FEES)    # list of the membership names
    print("Membership types:")
    for number, m_type in enumerate(types, 1):
        print(f"  {number}. {m_type} (RM{MEMBERSHIP_FEES[m_type]:.2f})")
    choice = get_int("Choose type: ", 1, len(types))
    m_type = types[choice - 1]
    fee = MEMBERSHIP_FEES[m_type]

    print(f"  Amount to pay: RM{fee:.2f}")
    method = get_pay_method()
    save_payment("Membership", f"{name} ({m_type})", fee, method)


def daily_revenue_summary():
    """Add up one day's income, split by court, coaching, retail, membership."""
    print("\n--- Daily Revenue Summary ---")
    summary_date = get_date("Date (DD-MM-YYYY): ")

    court_total = 0
    coaching_total = 0
    retail_total = 0
    membership_total = 0

    # Court, retail and membership income come from payments.txt
    try:
        with open(PAY_FILE, "r", encoding="utf-8") as file:
            for line in file:
                data = line.strip().split("|")
                if len(data) != 6 or data[1] != summary_date:
                    continue
                try:
                    amount = float(data[4])
                except ValueError:
                    continue    # skip damaged lines

                if data[2] == "Court":
                    court_total += amount
                elif data[2] == "Retail":
                    retail_total += amount
                elif data[2] == "Membership":
                    membership_total += amount
    except FileNotFoundError:
        pass    # no payments yet, totals stay at 0

    # Coaching income from module 3
    # coachID|YYYY-MM-DD|hours|commission
    try:
        with open(WORK_FILE, "r") as file:
            for line in file:
                record = line.strip().split("|")
                try:
                    # Module 3 saves dates as YYYY-MM-DD, so change the format
                    work_date = datetime.strptime(record[1], "%Y-%m-%d").strftime("%d-%m-%Y")
                    hours = float(record[2])
                except (ValueError, IndexError):
                    continue
                if work_date == summary_date:
                    coaching_total += hours * HOURLY_PAY
    except FileNotFoundError:
        pass

    total = court_total + coaching_total + retail_total + membership_total

    print(f"\n====== REVENUE SUMMARY: {summary_date} ======")
    print(f"{'Court rentals':<20}RM{court_total:>10.2f}")
    print(f"{'Coaching':<20}RM{coaching_total:>10.2f}")
    print(f"{'Retail sales':<20}RM{retail_total:>10.2f}")
    print(f"{'Membership fees':<20}RM{membership_total:>10.2f}")
    print("-" * 32)
    print(f"{'TOTAL':<20}RM{total:>10.2f}")


def view_payments():
    """Show every payment saved in payments.txt."""
    print("\n--- All Payments ---")
    try:
        with open(PAY_FILE, "r", encoding="utf-8") as file:
            print(f"{'ID':<8}{'Date':<13}{'Category':<12}{'Reference':<28}"
                  f"{'Amount':<11}{'Method'}")
            print("-" * 80)
            found = False
            for line in file:
                data = line.strip().split("|")
                if len(data) == 6:
                    print(f"{data[0]:<8}{data[1]:<13}{data[2]:<12}{data[3]:<28}"
                          f"RM{data[4]:<9}{data[5]}")
                    found = True
            if not found:
                print("  No payments yet.")
    except FileNotFoundError:
        print("  No payments yet.")


def module5_menu():
    while True:
        print("\n===== MODULE 5: BILLING, PAYMENTS & FINANCE =====")
        print("1. Generate bill for a booking")
        print("2. Pay court booking")
        print("3. Record retail sale")
        print("4. Record membership fee")
        print("5. Daily revenue summary")
        print("6. View all payments")
        print("0. Back to main menu")
        choice = input("Choose: ").strip()
        if choice == "1":   generate_bill()
        elif choice == "2": pay_booking()
        elif choice == "3": record_retail_sale()
        elif choice == "4": record_membership_fee()
        elif choice == "5": daily_revenue_summary()
        elif choice == "6": view_payments()
        elif choice == "0": break
        else: print("  Invalid choice.")

def main():
    if not load_bookings():
        return    # stop, so unreadable file is not overwritten
    while True:
        print("\n========== SPORTS CENTRE MANAGEMENT SYSTEM ==========")
        print("1. Facility & Court Booking")
        print("2. Membership Registration")
        print("3. Coaching & Class Management")
        print("4. Player Rankings & Ratings")
        print("5. Billing, Payments & Finance")
        print("0. Exit")
        choice = input("Choose: ").strip()
        if choice == "1":   module1_menu()
        elif choice == "2": module2_menu()
        elif choice == "3": module3_menu()
        elif choice == "4": module4_menu()
        elif choice == "5": module5_menu()
        elif choice == "0":
            print("Goodbye!")
            break
        else:
            print("  Invalid choice.")


#=========================================================================================
#GUI
#=========================================================================================          
            
            
# ==============================
# LOGIN SETTINGS
# ==============================
ADMIN_ID = "admin"
ADMIN_PASSWORD = "12345"

BLUE = "#0785F9"
WHITE = "#FFFFFF"
DARK = "#222222"
LIGHT_GREY = "#F0F0F4"


# ==============================
# LOGIN PAGE
# ==============================
def login_page():

    root = Tk()
    root.title("Sports Center Management System")
    root.geometry("1280x720")
    root.configure(bg="#292929")
    root.resizable(False, False)

    # Login panel
    panel = Frame(root, bg=WHITE, width=700, height=600)
    panel.place(relx=0.5, rely=0.5, anchor="center")
    panel.pack_propagate(False)

    Label(
        panel,
        text="LOGIN",
        font=("Arial", 20, "bold"),
        bg=WHITE
    ).pack(pady=(70, 30))


    # Admin ID
    admin_entry = Entry(
        panel,
        font=("Arial", 13),
        width=28,
        bg=LIGHT_GREY,
        relief="flat"
        )
    admin_entry.pack(ipady=10, pady=10)

    admin_entry.insert(0, "Admin ID")
    admin_entry.config(fg="grey")

    def admin_focus_in(event):
        if admin_entry.get() == "Admin ID":
            admin_entry.delete(0, END)
            admin_entry.config(fg="black")

    def admin_focus_out(event):
        if not admin_entry.get():
            admin_entry.insert(0, "Admin ID")
            admin_entry.config(fg="grey")

    admin_entry.bind("<FocusIn>", admin_focus_in)
    admin_entry.bind("<FocusOut>", admin_focus_out)


    # Password
    password_entry = Entry(
        panel,
        font=("Arial", 13),
        width=28,
        bg=LIGHT_GREY,
        relief="flat"
        )
    password_entry.pack(ipady=10, pady=10)

    password_entry.insert(0, "Password")
    password_entry.config(fg="grey")

    def password_focus_in(event):
        if password_entry.get() == "Password":
            password_entry.delete(0, END)
            password_entry.config(fg="black", show="*")

    def password_focus_out(event):
        if not password_entry.get():
            password_entry.config(show="")
            password_entry.insert(0, "Password")
            password_entry.config(fg="grey")

    password_entry.bind("<FocusIn>", password_focus_in)
    password_entry.bind("<FocusOut>", password_focus_out)


    def login():

        admin = admin_entry.get().strip()
        password = password_entry.get()

        if admin == "Admin ID":
            admin = ""

        if password == "Password":
            password = ""

        if admin == ADMIN_ID and password == ADMIN_PASSWORD:

            messagebox.showinfo("Login", "Login successful!")

            panel.destroy()
            dashboard_page(root)

        else:
            messagebox.showerror(
                "Login Failed",
                "Incorrect Admin ID or Password!"
            )

    # Login button
    Button(
        panel,
        text="Login",
        font=("Arial", 12),
        bg=BLUE,
        fg=WHITE,
        width=25,
        relief="flat",
        command=login
    ).pack(pady=35, ipady=7)

    root.bind("<Return>", lambda event: login())

    root.mainloop()


# ==============================
# DASHBOARD PAGE
# ==============================
def dashboard_page(root):

    root.configure(bg=WHITE)

    # Sidebar
    sidebar = Frame(root, bg=BLUE, width=180)
    sidebar.pack(side="left", fill="y")
    sidebar.pack_propagate(False)

    Label(
        sidebar,
        text="SPORT CENTER",
        font=("Arial", 13, "bold"),
        bg=BLUE,
        fg=WHITE
    ).pack(pady=25)

    # Main content
    content = Frame(root, bg=WHITE)
    content.pack(side="left", fill="both", expand=True)

    def show_dashboard():

        for widget in content.winfo_children():
            widget.destroy()

        Label(
            content,
            text="Dashboard",
            font=("Arial", 22, "bold"),
            bg=WHITE
        ).pack(anchor="w", padx=35, pady=30)

        # Get coach count
        coach_count = 0

        try:
            with open(COACH_FILE, "r") as file:
                coach_count = sum(
                    1 for line in file if line.strip()
                )
        except FileNotFoundError:
            pass

        # Get customer count
        customers = set()

        for booking in bookings.values():
            customers.add(booking["customer"])

        stats = [
            ("Total Customer", len(customers)),
            ("Total Booking", len(bookings)),
            ("Total Coach", coach_count),
            ("Total Earnings", "RM 0.00")
        ]

        # Summary cards
        card_area = Frame(content, bg=WHITE)
        card_area.pack(anchor="nw", padx=35)

        for index, (title, value) in enumerate(stats):

            card = Frame(
                card_area,
                bg=WHITE,
                width=220,
                height=110,
                highlightbackground="#DDDDDD",
                highlightthickness=1
            )

            card.grid(
                row=index // 2,
                column=index % 2,
                padx=15,
                pady=15
            )

            card.pack_propagate(False)

            Label(
                card,
                text=title,
                font=("Arial", 10),
                fg="grey",
                bg=WHITE
            ).pack(anchor="w", padx=12, pady=(15, 5))

            Label(
                card,
                text=str(value),
                font=("Arial", 18, "bold"),
                fg=DARK,
                bg=WHITE
            ).pack(anchor="w", padx=12)

    # Navigation
    def show_page(page):

        if page == "Dashboard":
            show_dashboard()
            
        elif page == "Coach management":
            show_coach_menu()

        elif page == "Booking management":
            booking_menu_page(content)

        else:
            for widget in content.winfo_children():
                widget.destroy()

            Label(
                content,
                text=page,
                font=("Arial", 22, "bold"),
                bg=WHITE
            ).pack(anchor="w", padx=35, pady=30)

            Label(
                content,
                text="dev somedays.",
                font=("Arial", 12),
                bg=WHITE,
                fg="grey"
            ).pack(anchor="w", padx=35)

    menu_items = [
        "Dashboard",
        "Booking management",
        "Coach management",
        "Finance management"
    ]

    for item in menu_items:

        Button(
            sidebar,
            text=item,
            font=("Arial", 10),
            bg=BLUE,
            fg=WHITE,
            activebackground="#006ACB",
            activeforeground=WHITE,
            relief="flat",
            anchor="w",
            padx=15,
            command=lambda name=item: show_page(name)
        ).pack(fill="x", pady=8, ipady=5)

    # Bottom menu
    Button(
        sidebar,
        text="Setting",
        font=("Arial", 10),
        bg=BLUE,
        fg=WHITE,
        relief="flat",
        anchor="w",
        padx=15,
        command=lambda: show_page("Setting")
    ).pack(side="bottom", fill="x", pady=10)

    Button(
        sidebar,
        text="Log out",
        font=("Arial", 10),
        bg=BLUE,
        fg=WHITE,
        relief="flat",
        anchor="w",
        padx=15,
        command=lambda: logout(root)
    ).pack(side="bottom", fill="x", pady=5)

    show_dashboard()
    
    
    # Coach Management Menu
    def show_coach_menu():

        for widget in content.winfo_children():
            widget.destroy()

        # Header
        header = Frame(content, bg=BLUE, height=55)
        header.pack(fill="x")
        header.pack_propagate(False)

        Label(
            header,
            text="Coach Management",
            font=("Arial", 20, "bold"),
            bg=BLUE,
            fg="black"
        ).pack(expand=True)

        # Menu buttons
        menu_frame = Frame(content, bg=WHITE)
        menu_frame.pack(anchor="nw", padx=50, pady=35)

        Button(
            menu_frame,
            text="Coach Management",
            font=("Arial", 12),
            width=22,
            bg=WHITE,
            command=show_coach_operations
        ).pack(anchor="w", pady=12, ipady=8)

        Button(
            menu_frame,
            text="Working Hours",
            font=("Arial", 12),
            width=22,
            bg=WHITE,
            command=show_working_hours
        ).pack(anchor="w", pady=12, ipady=8)

        Button(
            menu_frame,
            text="Retrieve Record",
            font=("Arial", 12),
            width=22,
            bg=WHITE,
            command=lambda: retrieve_record_page(content, show_coach_menu)
        ).pack(anchor="w", pady=12, ipady=8)
        
        
     
    # Coach Management Operations (CM1)
    def show_coach_operations():

        # Clear previous page
        for widget in content.winfo_children():
            widget.destroy()

        # Header
        header = Frame(content, bg=BLUE, height=55)
        header.pack(fill="x")
        header.pack_propagate(False)

        Button(
            header,
            text="‹",
            font=("Arial", 24),
            bg=BLUE,
            fg="black",
            relief="flat",
            command=show_coach_menu
        ).pack(side="left", padx=15)

        Label(
            header,
            text="Coach Management",
            font=("Arial", 16, "bold"),
            bg=BLUE,
            fg="black"
        ).place(relx=0.5, rely=0.5, anchor="center")

        # Button area
        menu_frame = Frame(content, bg=WHITE)
        menu_frame.pack(anchor="nw", padx=50, pady=20)

        # Register Coach
        Button(
            menu_frame,
            text="Register Coach",
            font=("Arial", 11),
            width=22,
            bg=WHITE,
            command=show_register_coach
        ).pack(anchor="w", pady=12, ipady=8)

        # Delete Coach
        Button(
            menu_frame,
            text="Delete Coach",
            font=("Arial", 11),
            width=22,
            bg=WHITE,
            command=show_delete_coach
        ).pack(anchor="w", pady=12, ipady=8)

        # Assign Coach
        Button(
            menu_frame,
            text="Assign Coach",
            font=("Arial", 11),
            width=22,
            bg=WHITE,
            command=show_assign_coach
        ).pack(anchor="w", pady=12, ipady=8)

        # Unassign Coach
        Button(
            menu_frame,
            text="Unassign Coach",
            font=("Arial", 11),
            width=22,
            bg=WHITE,
            command=show_unassign_coach
        ).pack(anchor="w", pady=12, ipady=8)
        
        
    # Register Coach GUI (CM2)
    def show_register_coach():

        # Clear previous page
        for widget in content.winfo_children():
            widget.destroy()

        # Header
        header = Frame(content, bg=BLUE, height=55)
        header.pack(fill="x")
        header.pack_propagate(False)

        Button(
            header,
            text="‹",
            font=("Arial", 24),
            bg=BLUE,
            fg="black",
            relief="flat",
            command=show_coach_operations
        ).pack(side="left", padx=15)

        Label(
            header,
            text="Register Coach",
            font=("Arial", 16, "bold"),
            bg=BLUE,
            fg="black"
        ).place(relx=0.5, rely=0.5, anchor="center")

        # Form area
        form_frame = Frame(content, bg=WHITE)
        form_frame.place(relx=0.5, rely=0.45, anchor="center")

        # Name
        name_entry = Entry(
            form_frame,
            font=("Arial", 11),
            width=25,
            justify="center"
        )
        name_entry.pack(pady=5, ipady=8)

        # Age
        age_entry = Entry(
            form_frame,
            font=("Arial", 11),
            width=25,
            justify="center"
        )
        age_entry.pack(pady=5, ipady=8)

        # Phone Number
        phone_entry = Entry(
            form_frame,
            font=("Arial", 11),
            width=25,
            justify="center"
        )
        phone_entry.pack(pady=5, ipady=8)

        # Sport
        sport_entry = Entry(
            form_frame,
            font=("Arial", 11),
            width=25,
            justify="center"
        )
        sport_entry.pack(pady=5, ipady=8)

        # Placeholder function
        def add_placeholder(entry, placeholder):

            entry.insert(0, placeholder)
            entry.config(fg="grey")

            def on_focus_in(event):
                if entry.get() == placeholder:
                    entry.delete(0, END)
                    entry.config(fg="black")

            def on_focus_out(event):
                if entry.get().strip() == "":
                    entry.insert(0, placeholder)
                    entry.config(fg="grey")

            entry.bind("<FocusIn>", on_focus_in)
            entry.bind("<FocusOut>", on_focus_out)

        # Add placeholders
        add_placeholder(name_entry, "Name")
        add_placeholder(age_entry, "Age")
        add_placeholder(phone_entry, "Phone Number")
        add_placeholder(sport_entry, "Sport")

        # Register function
        def register_coach():

            CoachName = "" if name_entry.get() == "Name" else name_entry.get().strip()
            CoachAge = "" if age_entry.get() == "Age" else age_entry.get().strip()
            CoachPhonenum = "" if phone_entry.get() == "Phone Number" else phone_entry.get().strip()
            CoachSport = "" if sport_entry.get() == "Sport" else sport_entry.get().strip()

            # Check empty fields
            if not all([
                CoachName,
                CoachAge,
                CoachPhonenum,
                CoachSport
            ]):
                messagebox.showwarning(
                    "Missing Information",
                    "Please fill in all fields."
                )
                return

            # Validate age
            try:
                CoachAge = int(CoachAge)

                if CoachAge <= 0:
                    raise ValueError

            except ValueError:
                messagebox.showerror(
                    "Invalid Age",
                    "Please enter a valid positive age."
                )
                return

            # Generate Coach ID
            CoachID = IDgenerator()

            # Save coach record
            try:
                with open(COACH_FILE, "a", encoding="utf-8") as file:
                    file.write(
                        f"{CoachID}|{CoachName}|{CoachAge}|"
                        f"{CoachPhonenum}|{CoachSport}|None|None\n"
                    )

                messagebox.showinfo(
                    "Registration Successful",
                    f"Coach registered successfully!\n\n"
                    f"Coach ID: {CoachID}"
                )

                # Clear fields
                name_entry.delete(0, END)
                age_entry.delete(0, END)
                phone_entry.delete(0, END)
                sport_entry.delete(0, END)

                # Restore placeholders
                add_placeholder(name_entry, "Name")
                add_placeholder(age_entry, "Age")
                add_placeholder(phone_entry, "Phone Number")
                add_placeholder(sport_entry, "Sport")

            except OSError as error:
                messagebox.showerror(
                    "File Error",
                    f"Unable to save coach record:\n{error}"
                )

        # Register button
        Button(
            form_frame,
            text="Register",
            font=("Arial", 12),
            bg=BLUE,
            fg=WHITE,
            width=25,
            relief="flat",
            command=register_coach
        ).pack(pady=20, ipady=8)
        
    def show_delete_coach():
        for widget in content.winfo_children():
            widget.destroy()

        # Header
        header = Frame(content, bg=BLUE, height=55)
        header.pack(fill="x")
        header.pack_propagate(False)

        Button(
            header,
            text="‹",
            command=show_coach_operations,
            bg=BLUE,
            fg="black",
            font=("Arial", 25),
            bd=0,
            relief=FLAT,
            activebackground="#087ff5",
            activeforeground="black",
            cursor="hand2"
        ).place(x=25, rely=0.5, anchor="center")

        Label(
            header,
            text="Delete Coach",
            bg=BLUE,
            fg="black",
            font=("Arial", 18, "bold")
        ).place(relx=0.5, rely=0.5, anchor="center")

        # Form
        form = Frame(content, bg="white")
        form.pack(expand=True)

        coach_id_entry = Entry(
            form,
            font=("Arial", 12),
            width=30,
            bd=1,
            relief="solid"
        )
        coach_id_entry.pack(pady=10, ipady=8)

        # Placeholder text
        coach_id_entry.insert(0, "Coach ID")
        coach_id_entry.config(fg="grey")

        def on_entry_click(event):
            if coach_id_entry.get() == "Coach ID":
                coach_id_entry.delete(0, END)
                coach_id_entry.config(fg="black")

        def on_entry_leave(event):
            if coach_id_entry.get().strip() == "":
                coach_id_entry.insert(0, "Coach ID")
                coach_id_entry.config(fg="grey")

        coach_id_entry.bind("<FocusIn>", on_entry_click)
        coach_id_entry.bind("<FocusOut>", on_entry_leave)

        confirm_var = BooleanVar()

        Checkbutton(
            form,
            text="Click me to confrim!!!",
            variable=confirm_var,
            bg="white",
            font=("Arial", 10)
        ).pack(pady=20)

        def delete_coach():
            DeleteID = coach_id_entry.get().strip().upper()
            
            if DeleteID == "COACH ID":
                DeleteID = ""

            if not DeleteID:
                messagebox.showwarning("Warning", "Please enter a Coach ID.")
                return

            if not confirm_var.get():
                messagebox.showwarning(
                    "Confirmation Required",
                    "Please tick the confirmation checkbox."
                )
                return

            try:
                with open(COACH_FILE, "r") as file:
                    records = file.readlines()

                new_records = [
                    line for line in records
                    if line.split("|")[0].strip().upper() != DeleteID
                ]

                if len(new_records) == len(records):
                    messagebox.showerror("Error", "Coach ID not found!")
                    return

                with open(COACH_FILE, "w") as file:
                    file.writelines(new_records)

                messagebox.showinfo(
                    "Success",
                    f"Coach {DeleteID} deleted successfully!"
             )

                coach_id_entry.delete(0, END)
                coach_id_entry.insert(0, "Coach ID")
                coach_id_entry.config(fg="grey")
                confirm_var.set(False)

            except FileNotFoundError:
                messagebox.showerror(
                    "Error",
                 "Coach record file not found!"
                )

        Button(
            form,
            text="Delete Coach",
            command=delete_coach,
            bg="#d9534f",
            fg="white",
            font=("Arial", 12, "bold"),
            width=25
        ).pack(pady=15, ipady=8)   
        
        
    
    def show_assign_coach():
        for widget in content.winfo_children():
            widget.destroy()

        # Header
        header = Frame(content, bg=BLUE, height=55)
        header.pack(fill="x")
        header.pack_propagate(False)

        Button(
            header,
            text="‹",
            command=show_coach_operations,
            bg=BLUE,
            fg="black",
            font=("Arial", 25),
            bd=0,
            relief=FLAT,
            activebackground=BLUE,
            activeforeground="black"
        ).place(x=25, rely=0.5, anchor="center")

        Label(
            header,
            text="Assign Coach",
            bg=BLUE,
            fg="black",
            font=("Arial", 18, "bold")
        ).place(relx=0.5, rely=0.5, anchor="center")

        # Form
        form = Frame(content, bg="white")
        form.pack(expand=True)

        # Coach ID
        coach_id_entry = Entry(
            form,
            font=("Arial", 12),
            width=30,
            bd=1,
            relief="solid"
        )
        coach_id_entry.pack(pady=10, ipady=8)

        coach_id_entry.insert(0, "Coach ID")
        coach_id_entry.config(fg="grey")

        # Class ID
        class_id_entry = Entry(
            form,
            font=("Arial", 12),
            width=30,
            bd=1,
            relief="solid"
        )
        class_id_entry.pack(pady=10, ipady=8)

        class_id_entry.insert(0, "Class ID")
        class_id_entry.config(fg="grey")

        # Placeholder functions
        def add_placeholder(entry, placeholder):

            def on_click(event):
                if entry.get() == placeholder:
                    entry.delete(0, END)
                    entry.config(fg="black")

            def on_leave(event):
                if entry.get().strip() == "":
                    entry.delete(0, END)
                    entry.insert(0, placeholder)
                    entry.config(fg="grey")

            entry.bind("<FocusIn>", on_click)
            entry.bind("<FocusOut>", on_leave)


        add_placeholder(coach_id_entry, "Coach ID")
        add_placeholder(class_id_entry, "Class ID")

        # Prevent the first Entry from keeping automatic focus
        form.focus_set()

        # Class Type
        Label(
            form,
            text="Class Type",
            bg="white",
            font=("Arial", 12)
        ).pack(pady=(15, 5))

        class_type_var = StringVar(value="")

        class_type_var = StringVar()
        class_type_var.set("NONE")

        Radiobutton(
            form,
            text="Public Class (PB)",
            variable=class_type_var,
            value="PB",
            bg="white",
            font=("Arial", 11)
        ).pack()

        Radiobutton(
            form,
            text="Private Class (PV)",
            variable=class_type_var,
            value="PV",
            bg="white",
            font=("Arial", 11)
        ).pack()

        # Assign function
        def assign_coach():
            CoachID = coach_id_entry.get().strip().upper()
            ClassID = class_id_entry.get().strip().upper()
            ClassType = class_type_var.get()

            if CoachID == "COACH ID":
                CoachID = ""

            if ClassID == "CLASS ID":
                ClassID = ""

            if not CoachID or not ClassID or not class_type_var.get() == "NONE":
                messagebox.showwarning(
                    "Please complete all fields."
                )
                return

            try:
                with open(COACH_FILE, "r") as file:
                    records = file.readlines()

                found = False

                for i in range(len(records)):
                    data = records[i].strip().split("|")

                    if data[0].strip().upper() == CoachID:
                        found = True

                        if data[5] != "None":
                            messagebox.showwarning(
                                "Warning",
                                "Coach is already assigned!"
                            )
                            return

                        data[5] = ClassType
                        data[6] = ClassID

                        records[i] = "|".join(data) + "\n"

                        with open(COACH_FILE, "w") as file:
                            file.writelines(records)

                        messagebox.showinfo(
                            "Success",
                            "Coach assigned successfully!"
                        )

                        coach_id_entry.delete(0, END)
                        coach_id_entry.insert(0, "Coach ID")
                        coach_id_entry.config(fg="grey")

                        class_id_entry.delete(0, END)
                        class_id_entry.insert(0, "Class ID")
                        class_id_entry.config(fg="grey")

                        class_type_var.set("")
                        break

                if not found:
                    messagebox.showerror(
                        "Error",
                        "Coach ID not found!"
                    )

            except FileNotFoundError:
                messagebox.showerror(
                    "Error",
                "   Coach record file not found!"
                )

        # Assign Button
        Button(
            form,
            text="Assign Coach",
            command=assign_coach,
            bg=BLUE,
            fg="white",
            font=("Arial", 12, "bold"),
            width=25
        ).pack(pady=20, ipady=8)
        
    #Unassign coach   
    def show_unassign_coach():
        for widget in content.winfo_children():
            widget.destroy()

        # Header
        header = Frame(content, bg=BLUE, height=55)
        header.pack(fill="x")
        header.pack_propagate(False)

        Button(
            header,
            text="‹",
            command=show_coach_operations,
            bg=BLUE,
            fg="black",
            font=("Arial", 25),
            bd=0,
            relief=FLAT,
            activebackground=BLUE,
            activeforeground="black"
        ).place(x=25, rely=0.5, anchor="center")

        Label(
            header,
            text="Unassign Coach",
            bg=BLUE,
            font=("Arial", 18, "bold")
        ).place(relx=0.5, rely=0.5, anchor="center")

        # Form
        form = Frame(content, bg="white")
        form.pack(expand=True)

        # Coach ID Entry
        coach_id_entry = Entry(
            form,
            font=("Arial", 12),
            width=30,
            bd=1,
            relief="solid"
        )
        coach_id_entry.pack(pady=10, ipady=8)

        # Placeholder
        coach_id_entry.insert(0, "Coach ID")
        coach_id_entry.config(fg="grey")

        def on_entry_click(event):
            if coach_id_entry.get() == "Coach ID":
                coach_id_entry.delete(0, END)
                coach_id_entry.config(fg="black")

        def on_entry_leave(event):
            if coach_id_entry.get().strip() == "":
                coach_id_entry.delete(0, END)
                coach_id_entry.insert(0, "Coach ID")
                coach_id_entry.config(fg="grey")

        coach_id_entry.bind("<FocusIn>", on_entry_click)
        coach_id_entry.bind("<FocusOut>", on_entry_leave)

        # Confirmation Checkbox
        confirm_var = BooleanVar(value=False)

        Checkbutton(
            form,
            text="Click me to confrim!!!",
            variable=confirm_var,
            bg="white",
            font=("Arial", 10)
        ).pack(pady=20)

        # Unassign Function
        def unassign_coach():
            CoachID = coach_id_entry.get().strip().upper()

            if CoachID == "COACH ID":
                CoachID = ""

            if not CoachID:
                messagebox.showwarning(
                    "Warning",
                    "Please enter a Coach ID."
                )
                return

            if not confirm_var.get():
                messagebox.showwarning(
                    "Warning",
                    "Please confirm before unassigning."
                )
                return

            try:
                with open(COACH_FILE, "r") as file:
                    records = file.readlines()

            except FileNotFoundError:
                messagebox.showerror(
                        "Error",
                        "Coach record file not found!"
                        )
                return

            found = False

            for i, line in enumerate(records):
                data = line.rstrip("\n").split("|")

                if len(data) != 7:
                    continue

                if data[0].strip().upper() == CoachID:
                    found = True

                    if data[5] == "None":
                        messagebox.showwarning(
                            "Warning",
                            "Coach is not assigned to any class!"
                        )
                        return

                    data[5] = "None"
                    data[6] = "None"

                    records[i] = "|".join(data) + "\n"

                    with open(COACH_FILE, "w") as file:
                        file.writelines(records)

                    messagebox.showinfo(
                        "Success",
                        "Coach unassigned successfully!"
                    )

                    coach_id_entry.delete(0, END)
                    coach_id_entry.insert(0, "Coach ID")
                    coach_id_entry.config(fg="grey")
                    confirm_var.set(False)

                    break

            if not found:
                messagebox.showerror(
                    "Error",
                    "Coach ID not found!"
                )

        # Unassign Button
        Button(
            form,
            text="Unassign Coach",
            command=unassign_coach,
            bg=BLUE,
            fg="white",
            font=("Arial", 12, "bold"),
            width=25
        ).pack(pady=15, ipady=8)
        
        
    #working hours
    def show_working_hours():
        for widget in content.winfo_children():
            widget.destroy()

        # Header
        header = Frame(content, bg=BLUE, height=55)
        header.pack(fill="x")
        header.pack_propagate(False)

        Button(
            header,
            text="‹",
            command=show_coach_menu,
            bg=BLUE,
            fg="black",
            font=("Arial", 25),
            bd=0,
            relief=FLAT,
            activebackground=BLUE,
            activeforeground="black"
        ).place(x=25, rely=0.5, anchor="center")

        Label(
            header,
            text="Working Hours",
            bg=BLUE,
            fg="black",
            font=("Arial", 18, "bold")
        ).place(relx=0.5, rely=0.5, anchor="center")

        # Form
        form = Frame(content, bg="white")
        form.pack(expand=True)

        def create_placeholder(placeholder):
            entry = Entry(
                form,
                font=("Arial", 12),
                width=30,
                bd=1,
                relief="solid"
            )
            entry.pack(pady=8, ipady=8)

            entry.insert(0, placeholder)
            entry.config(fg="grey")

            def on_click(event):
                if entry.get() == placeholder:
                    entry.delete(0, END)
                    entry.config(fg="black")

            def on_leave(event):
                if entry.get().strip() == "":
                    entry.delete(0, END)
                    entry.insert(0, placeholder)
                    entry.config(fg="grey")

            entry.bind("<FocusIn>", on_click)
            entry.bind("<FocusOut>", on_leave)

            return entry

        # Entries
        coach_id_entry = create_placeholder("Coach ID")
        hours_entry = create_placeholder("Hours Worked")
        reduce_entry = create_placeholder("Hours to Reduce")

        form.focus_set()

        # Record Working Hours
        def record_hours():
            coach_id = coach_id_entry.get().strip().upper()
            hours_text = hours_entry.get().strip()

            if coach_id == "COACH ID":
                coach_id = ""

            if hours_text == "HOURS WORKED":
                hours_text = ""

            if not coach_id or not hours_text:
                messagebox.showwarning(
                    "Please enter Coach ID and working hours."
                )
                return

            try:
                with open(COACH_FILE, "r") as file:
                    coach_ids = {
                    line.split("|")[0].strip().upper()
                    for line in file if line.strip()
                    }
            except FileNotFoundError:
                    messagebox.showerror(
                    "Error",
                    "Coach record file not found. Register a coach first."
                    )
                    return

            if coach_id not in coach_ids:
                messagebox.showerror("Error", "Coach ID not found!")
                return

            try:
                hours = float(hours_text)
                if hours <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showwarning(
                    "Hours must be greater than 0."
                )
                return

            work_date = date.today().isoformat()

            with open(WORK_FILE, "a") as file:
                file.write(f"{coach_id}|{work_date}|{hours:g}\n")

            UpdateWorkingCommission()

            messagebox.showinfo(
                "Working hours recorded successfully."
            )

            coach_id_entry.delete(0, END)
            hours_entry.delete(0, END)

            coach_id_entry.insert(0, "Coach ID")
            coach_id_entry.config(fg="grey")

            hours_entry.insert(0, "Hours Worked")
            hours_entry.config(fg="grey")

        Button(
            form,
            text="Record Working Hours",
            command=record_hours,
            bg="#087ff5",
            fg="white",
            font=("Arial", 12, "bold"),
            width=25
        ).pack(pady=12, ipady=8)

        # Reduce Working Hours
        def reduce_hours():
            coach_id = coach_id_entry.get().strip().upper()
            reduce_text = reduce_entry.get().strip()

            if coach_id == "COACH ID":
             coach_id = ""

            if reduce_text == "HOURS TO REDUCE":
                reduce_text = ""

            if not coach_id or not reduce_text:
                messagebox.showwarning(
                    "Please enter Coach ID and hours to reduce."
                )
                return

            if not os.path.exists(WORK_FILE):
                messagebox.showwarning(
                    "No working records found."
                )
                return

            records = []
            total_hours = 0.0

            with open(WORK_FILE, "r") as file:
                for line in file:
                    data = line.rstrip("\n").split("|")

                    if len(data) in (3, 4):
                        try:
                            record_hours = float(data[2])
                            normalized = [
                                data[0].strip().upper(),
                                    data[1],
                                f"{record_hours:g}"
                            ]
                            records.append(normalized)

                            if normalized[0] == coach_id:
                                total_hours += record_hours

                            continue
                        except ValueError:
                            pass

                    records.append(line.rstrip("\n"))

            if total_hours <= 0:
                messagebox.showwarning(
                    "Warning",
                    "No working hours found for this coach."
                )
                return

            try:
                amount = float(reduce_text)

                if amount <= 0 or amount > total_hours:
                    raise ValueError

            except ValueError:
                messagebox.showwarning(
                    f"Enter a valid amount. Current total: {total_hours:.2f} hours."
                )
                return

            remaining = amount

            for data in reversed(records):
                if isinstance(data, list) and data[0] == coach_id:
                    recorded_hours = float(data[2])
                    deduction = min(recorded_hours, remaining)

                    data[2] = f"{recorded_hours - deduction:g}"
                    remaining -= deduction

                    if remaining <= 0:
                        break

            with open(WORK_FILE, "w") as file:
                for data in records:
                    if isinstance(data, list):
                        if float(data[2]) <= 0:
                            continue
                        file.write("|".join(data) + "\n")
                    else:
                        file.write(data + "\n")

            UpdateWorkingCommission()

            messagebox.showinfo(
                "Working hours reduced successfully."
            )

            reduce_entry.delete(0, END)
            reduce_entry.insert(0, "Hours to Reduce")
            reduce_entry.config(fg="grey")

        Button(
            form,
            text="Reduce Working Hours",
            command=reduce_hours,
            bg="#d9534f",
            fg="white",
            font=("Arial", 12, "bold"),
            width=25
        ).pack(pady=12, ipady=8)



        

   
    
      
































# ==============================
# LOG OUT
# ==============================
def logout(root):

    confirm = messagebox.askyesno(
        "Log out",
        "Are you sure you want to log out?"
    )

    if confirm:
        for widget in root.winfo_children():
            widget.destroy()

        login_page_again(root)


def login_page_again(root):

    root.destroy()
    login_page()
    


# ==============================
# RETRIEVE RECORD GUI
# ==============================
def retrieve_record_page(parent, back_command):

    # Clear the previous page
    for widget in parent.winfo_children():
        widget.destroy()

    # Main header
    header = Frame(parent, bg=BLUE, height=55)
    header.pack(fill="x")
    header.pack_propagate(False)

    Button(
        header,
        text="‹",
        font=("Arial", 24),
        bg=BLUE,
        fg="black",
        relief="flat",
        command=back_command
    ).pack(side="left", padx=15)

    Label(
        header,
        text="Coach Record",
        font=("Arial", 20, "bold"),
        bg=BLUE,
        fg="black"
    ).place(relx=0.5, rely=0.5, anchor="center")

    # Main content
    body = Frame(parent, bg=WHITE)
    body.pack(fill="both", expand=True, padx=25, pady=25)

    # Record tabs
    tab_frame = Frame(body, bg=WHITE)
    tab_frame.pack(fill="x", pady=(0, 25))

    # Search and sorting
    control_frame = Frame(body, bg=WHITE)
    control_frame.pack(fill="x", pady=(0, 20))

    search_entry = Entry(
        control_frame,
        font=("Arial", 12),
        relief="solid",
        bd=1
    )
    search_entry.pack(
        side="left",
        fill="x",
        expand=True,
        ipady=7,
        padx=(0, 15)
    )
    
    placeholder_text = "Search by Coach ID or Name"

    search_entry.insert(0, placeholder_text)
    search_entry.config(fg="grey")

    def search_focus_in(event):
        if search_entry.get() == placeholder_text:
            search_entry.delete(0, END)
            search_entry.config(fg="black")

    def search_focus_out(event):
        if search_entry.get().strip() == "":
            search_entry.delete(0, END)
            search_entry.insert(0, placeholder_text)
            search_entry.config(fg="grey")

    search_entry.bind("<FocusIn>", search_focus_in)
    search_entry.bind("<FocusOut>", search_focus_out)
    
    

    sort_label = Label(
        control_frame,
        text="Sort by:",
        font=("Arial", 12),
        bg=WHITE
    )
    sort_label.pack(side="left", padx=5)

    sort_var = StringVar()

    sort_box = ttk.Combobox(
        control_frame,
        textvariable=sort_var,
        state="readonly",
        width=18
    )
    sort_box.pack(side="left")

    # Table area
    table_frame = Frame(body, bg=WHITE)
    table_frame.pack(fill="both", expand=True)

    tree = ttk.Treeview(
        table_frame,
        show="headings"
    )

    scrollbar_y = ttk.Scrollbar(
        table_frame,
        orient="vertical",
        command=tree.yview
    )

    scrollbar_x = ttk.Scrollbar(
        table_frame,
        orient="horizontal",
        command=tree.xview
    )

    tree.configure(
        yscrollcommand=scrollbar_y.set,
        xscrollcommand=scrollbar_x.set
    )

    
    # Configure table layout
    table_frame.grid_rowconfigure(0, weight=1)
    table_frame.grid_columnconfigure(0, weight=1)

    # Table
    tree.grid(row=0, column=0, sticky="nsew")

    # Vertical scrollbar (right side)
    scrollbar_y.grid(row=0, column=1, sticky="ns")

    # Horizontal scrollbar (bottom)
    scrollbar_x.grid(row=1, column=0, sticky="ew")


    # Current record type
    current_mode = "coach"
    current_rows = []

    # Load records from text files
    def load_records():

        rows = []

        if current_mode == "coach":

            try:
                with open(COACH_FILE, "r", encoding="utf-8") as file:

                    for line in file:
                        record = line.strip().split("|")

                        if len(record) == 7:
                            rows.append(record)

            except FileNotFoundError:
                pass

        else:

            try:
                with open(WORK_FILE, "r", encoding="utf-8") as file:

                    for line in file:
                        record = line.strip().split("|")

                        if len(record) >= 3:
                            commission = (
                                f"RM {float(record[3]):.2f}"
                                if len(record) >= 4
                                else "Pending"
                            )

                            rows.append([
                                record[0],
                                record[1],
                                record[2],
                                commission
                            ])

            except FileNotFoundError:
                pass

        return rows

    # Display records
    def refresh_table():

        tree.delete(*tree.get_children())

        keyword = search_entry.get().strip().lower()

        if keyword == placeholder_text.lower():
            keyword = ""

        selected_sort = sort_var.get()

        filtered_rows = [
            row for row in current_rows
            if keyword in " ".join(row).lower()
        ]

        # Sort records
        if selected_sort:
            sort_index = columns.index(selected_sort)

            filtered_rows.sort(
                key=lambda row: row[sort_index].lower()
            )

        for row in filtered_rows:
            tree.insert("", "end", values=row)

    # Change between Coach Record and Working Record
    def switch_tab(mode):

        nonlocal current_mode, current_rows, columns

        current_mode = mode

        if mode == "coach":

            columns = [
                "Coach ID",
                "Name",
                "Age",
                "Phone Number",
                "Sport",
                "Class Type",
                "Class ID"
            ]

            search_entry.delete(0, END)
            search_entry.insert(0, placeholder_text)
            search_entry.config(fg="grey")
            fg="black"
            

            coach_button.config(bg="#929297", fg="black")
            working_button.config(bg=WHITE, fg="black")

        else:

            columns = [
                "Coach ID",
                "Date",
                "Working Hours",
                "Commission"
            ]

            search_entry.delete(0, END)
            search_entry.insert(0, placeholder_text)
            search_entry.config(fg="grey")

            coach_button.config(bg=WHITE, fg="black")
            working_button.config(bg="#929297", fg="black")

        tree["columns"] = columns

        for column in columns:

            tree.heading(column, text=column)

            tree.column(
                column,
                width=130,
                minwidth=100,
                anchor="center"
            )

        sort_box["values"] = columns
        sort_var.set(columns[0])

        current_rows = load_records()
        refresh_table()

    # Tab buttons
    coach_button = Button(
        tab_frame,
        text="Coach Record",
        font=("Arial", 15),
        bg="#929297",
        fg="black",
        relief="flat",
        command=lambda: switch_tab("coach")
    )
    coach_button.pack(
        side="left",
        fill="x",
        expand=True,
        padx=(0, 10),
        ipady=5
    )

    working_button = Button(
        tab_frame,
        text="Working Record",
        font=("Arial", 15),
        bg=WHITE,
        fg="black",
        relief="flat",
        command=lambda: switch_tab("working")
    )
    working_button.pack(
        side="left",
        fill="x",
        expand=True,
        padx=(10, 0),
        ipady=5
    )

    # Update table when searching or changing sort
    search_entry.bind(
        "<KeyRelease>",
        lambda event: refresh_table()
    )

    sort_box.bind(
        "<<ComboboxSelected>>",
        lambda event: refresh_table()
    )

    # Start with Coach Record
    columns = []
    switch_tab("coach")

def clear(parent):
    for widget in parent.winfo_children():
        widget.destroy()


def make_header(parent, title, back_command=None):
    header = Frame(parent, bg=BLUE, height=55)
    header.pack(fill="x")
    header.pack_propagate(False)

    if back_command:
        Button(header, text="‹", font=("Arial", 24), bg=BLUE, fg="black",
               relief="flat", command=back_command).pack(side="left", padx=15)

    Label(header, text=title, font=("Arial", 18, "bold"),
          bg=BLUE, fg="black").place(relx=0.5, rely=0.5, anchor="center")


def time_text(b):
    return f"{b['start']:02d}:00-{b['start'] + b['hours']:02d}:00"


def parse_date(text):
    """Return DD-MM-YYYY string, or None if the text is not a valid date."""
    try:
        return datetime.strptime(text.strip(), "%d-%m-%Y").strftime("%d-%m-%Y")
    except ValueError:
        return None


# ---------- STEP 3: booking menu ----------
def booking_menu_page(parent):
    clear(parent)
    make_header(parent, "Booking Management")

    menu = Frame(parent, bg=WHITE)
    menu.pack(anchor="nw", padx=50, pady=35)

    options = [
        ("Check Availability", lambda: availability_page(parent)),
        ("New Booking",        lambda: new_booking_page(parent)),
        ("View / Manage Bookings", lambda: view_bookings_page(parent)),
    ]
    for text, command in options:
        Button(menu, text=text, font=("Arial", 12), width=22, bg=WHITE,
               command=command).pack(anchor="w", pady=12, ipady=8)


# ---------- STEP 4: new booking form ----------
class DatePicker(Frame):
    """A read-only date box with a button that opens a pop-up calendar.
    get() returns DD-MM-YYYY, set(text) changes it."""

    def __init__(self, parent, initial=None, on_change=None):
        super().__init__(parent, bg=WHITE)
        self.on_change = on_change
        self.var = StringVar(value=initial or datetime.now().strftime("%d-%m-%Y"))

        Entry(self, textvariable=self.var, font=("Arial", 11), justify="center",
              state="readonly", readonlybackground=WHITE).pack(
            side="left", fill="both", expand=True)
        Button(self, text="Select", relief="flat", bg=BLUE, fg=WHITE,
               command=self.open_calendar).pack(side="left", fill="y", padx=(6, 0))

    def get(self):
        return self.var.get()

    def set(self, text):
        self.var.set(text)

    def open_calendar(self):
        current = datetime.strptime(self.var.get(), "%d-%m-%Y")
        self.year, self.month = current.year, current.month

        self.win = Toplevel(self)
        self.win.title("Select date")
        self.win.configure(bg=WHITE)
        self.win.resizable(False, False)
        self.win.geometry(f"+{self.winfo_rootx()}+{self.winfo_rooty() + self.winfo_height()}")
        self.win.grab_set()
        self.draw()

    def draw(self):
        for widget in self.win.winfo_children():
            widget.destroy()

        # Month navigation
        nav = Frame(self.win, bg=WHITE)
        nav.pack(fill="x", pady=8)
        Button(nav, text="‹", font=("Arial", 12), relief="flat", bg=WHITE,
               command=lambda: self.shift(-1)).pack(side="left", padx=10)
        Button(nav, text="›", font=("Arial", 12), relief="flat", bg=WHITE,
               command=lambda: self.shift(1)).pack(side="right", padx=10)
        Label(nav, text=f"{calendar.month_name[self.month]} {self.year}",
              font=("Arial", 12, "bold"), bg=WHITE).pack(expand=True)

        # Day grid (same cell size for every day)
        days = Frame(self.win, bg=WHITE)
        days.pack(padx=10, pady=(0, 10))
        for col, name in enumerate(["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]):
            Label(days, text=name, width=4, bg=WHITE, fg="grey").grid(row=0, column=col)

        selected = self.var.get()
        for row, week in enumerate(calendar.monthcalendar(self.year, self.month), 1):
            for col, day in enumerate(week):
                if day == 0:
                    continue
                text = f"{day:02d}-{self.month:02d}-{self.year}"
                chosen = (text == selected)
                Button(days, text=str(day), width=4, relief="flat",
                       bg=BLUE if chosen else LIGHT_GREY,
                       fg=WHITE if chosen else "black",
                       command=lambda t=text: self.choose(t)).grid(
                    row=row, column=col, padx=1, pady=1)

    def shift(self, step):
        self.month += step
        if self.month == 0:
            self.month, self.year = 12, self.year - 1
        elif self.month == 13:
            self.month, self.year = 1, self.year + 1
        self.draw()

    def choose(self, text):
        self.var.set(text)
        self.win.destroy()
        if self.on_change:
            self.on_change()

def new_booking_page(parent):
    clear(parent)
    make_header(parent, "New Booking", lambda: booking_menu_page(parent))

    form = Frame(parent, bg=WHITE)
    form.pack(expand=True)

    # Fixed column sizes: every label sits in the same column and every input
    # stretches (sticky="ew") to exactly the same width.
    form.grid_columnconfigure(0, minsize=170)
    form.grid_columnconfigure(1, minsize=290)

    def add_field(row, text, widget):
        Label(form, text=text, font=("Arial", 11), bg=WHITE, anchor="e").grid(
            row=row, column=0, sticky="e", padx=(0, 15), pady=9)
        widget.grid(row=row, column=1, sticky="ew", pady=9, ipady=3)
        return widget

    name_entry = add_field(0, "Customer name", Entry(form, font=("Arial", 11)))

    court_var = StringVar()
    court_box = add_field(1, "Court", ttk.Combobox(
        form, textvariable=court_var, state="readonly", font=("Arial", 11),
        values=[f"{cid} - {c['sport']} (RM{c['rate']:.2f})" for cid, c in courts.items()]))

    date_entry = add_field(2, "Date", DatePicker(form))

    start_var = StringVar()
    start_box = add_field(3, "Start time", ttk.Combobox(
        form, textvariable=start_var, state="readonly", font=("Arial", 11)))

    hours_var = StringVar(value="1")
    hours_box = add_field(4, "Hours", ttk.Combobox(
        form, textvariable=hours_var, state="readonly", font=("Arial", 11),
        values=["1", "2", "3", "4"]))

    people_var = StringVar(value="1")
    people_spin = add_field(5, "People (swimming)", Spinbox(
        form, from_=1, to=MAX_CAPACITY, textvariable=people_var,
        font=("Arial", 11), state="disabled"))

    def current_court():
        text = court_var.get()
        return text.split(" - ")[0] if text else ""

    def on_court_change(event=None):
        cid = current_court()
        if not cid:
            return
        if courts[cid]["sport"] in SHARED_SPORTS:
            start_box["values"] = [f"{h:02d}:00-{h + SESSION_HOURS:02d}:00"
                                   for h in SESSION_STARTS]
            hours_var.set(str(SESSION_HOURS))
            hours_box.config(state="disabled")
            people_spin.config(state="normal")
        else:
            start_box["values"] = [f"{h:02d}:00" for h in range(OPEN_HOUR, CLOSE_HOUR)]
            hours_box.config(state="readonly")
            people_var.set("1")
            people_spin.config(state="disabled")
        start_var.set("")

    court_box.bind("<<ComboboxSelected>>", on_court_change)

    def save_new_booking():
        customer = name_entry.get().strip()
        if not customer:
            messagebox.showwarning("Missing Information", "Customer name cannot be empty.")
            return
        if "|" in customer:
            messagebox.showwarning("Invalid Name", "Name cannot contain the '|' character.")
            return

        cid = current_court()
        if not cid or not start_var.get():
            messagebox.showwarning("Missing Information", "Please choose a court and a start time.")
            return

        date_text = parse_date(date_entry.get())
        if date_text is None:
            messagebox.showerror("Invalid Date", "Please select a valid date.")
            return

        start = int(start_var.get()[:2])
        hours = int(hours_var.get())

        try:
            people = int(people_var.get())
            if not 1 <= people <= MAX_CAPACITY:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid People", f"People must be 1 to {MAX_CAPACITY}.")
            return

        if start + hours > CLOSE_HOUR:
            messagebox.showerror("Too Late", "Booking goes past closing time.")
            return
        if not is_slot_free(cid, date_text, start, hours, people=people):
            messagebox.showerror("Not Available", "Sorry, that slot is already booked or full.")
            return

        bid = generate_booking_id()
        bookings[bid] = {"customer": customer, "court": cid, "date": date_text,
                         "start": start, "hours": hours, "people": people,
                         "status": "Confirmed"}
        save_bookings()
        messagebox.showinfo("Booking Created", f"Booking created!\n\nBooking ID: {bid}")

        name_entry.delete(0, END)
        court_var.set("")
        start_var.set("")

    Button(form, text="Create Booking", font=("Arial", 12, "bold"), bg=BLUE, fg=WHITE,
           relief="flat", command=save_new_booking).grid(
        row=6, column=0, columnspan=2, sticky="ew", pady=(25, 0), ipady=8)

# ---------- STEP 5: view / search / manage bookings ----------
def view_bookings_page(parent):
    clear(parent)
    make_header(parent, "All Bookings", lambda: booking_menu_page(parent))

    body = Frame(parent, bg=WHITE)
    body.pack(fill="both", expand=True, padx=25, pady=20)

    # Search bar
    top = Frame(body, bg=WHITE)
    top.pack(fill="x", pady=(0, 10))
    Label(top, text="Search (ID, name, court, date):", font=("Arial", 11),
          bg=WHITE).pack(side="left")
    search_var = StringVar()
    Entry(top, textvariable=search_var, font=("Arial", 11), width=30).pack(
        side="left", padx=10, ipady=4)

    # Table
    columns = ("ID", "Customer", "Court", "Sport", "Date", "Time", "Status", "People")
    tree = ttk.Treeview(body, columns=columns, show="headings", height=14)
    for col in columns:
        tree.heading(col, text=col)
        tree.column(col, width=100, anchor="center")
    tree.pack(fill="both", expand=True)

    def refresh(*args):
        tree.delete(*tree.get_children())
        keyword = search_var.get().strip().lower()
        for bid, b in bookings.items():
            sport = courts[b["court"]]["sport"]
            people = b.get("people", 1) if sport in SHARED_SPORTS else "-"
            row = (bid, b["customer"], b["court"], sport, b["date"],
                   time_text(b), b["status"], people)
            if keyword in " ".join(str(x) for x in row).lower():
                tree.insert("", "end", values=row)

    search_var.trace_add("write", refresh)
    refresh()

    def selected_id():
        selection = tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Click a booking in the table first.")
            return None
        return str(tree.item(selection[0])["values"][0])

    def cancel_selected():
        bid = selected_id()
        if not bid:
            return
        if bookings[bid]["status"] == "Cancelled":
            messagebox.showinfo("Cancel", "This booking is already cancelled.")
            return
        if messagebox.askyesno("Cancel Booking", f"Cancel booking {bid}?"):
            bookings[bid]["status"] = "Cancelled"
            save_bookings()
            refresh()

    def delete_selected():
        bid = selected_id()
        if not bid:
            return
        if bookings[bid]["status"] != "Cancelled":
            messagebox.showwarning("Delete", "Cancel the booking first before deleting the record.")
            return
        if messagebox.askyesno("Delete Record", f"Permanently delete {bid}?"):
            del bookings[bid]
            save_bookings()
            refresh()

    def reschedule_selected():
        bid = selected_id()
        if bid:
            edit_booking_dialog(bid, refresh)

    # Action buttons
    buttons = Frame(body, bg=WHITE)
    buttons.pack(fill="x", pady=15)
    Button(buttons, text="Reschedule", font=("Arial", 11), bg=BLUE, fg=WHITE,
           relief="flat", width=15, command=reschedule_selected).pack(side="left", padx=(0, 10), ipady=5)
    Button(buttons, text="Cancel Booking", font=("Arial", 11), bg="#f0ad4e", fg="white",
           relief="flat", width=15, command=cancel_selected).pack(side="left", padx=10, ipady=5)
    Button(buttons, text="Delete Record", font=("Arial", 11), bg="#d9534f", fg="white",
           relief="flat", width=15, command=delete_selected).pack(side="left", padx=10, ipady=5)


# ---------- STEP 6: reschedule pop-up ----------
# ==============================
# EDIT BOOKING DIALOG
# Replaces reschedule_dialog() in Gui.py.
# Also in view_bookings_page(), change:
#     reschedule_dialog(bid, refresh)   ->   edit_booking_dialog(bid, refresh)
# and rename the button text from "Reschedule" to "Edit Booking".
# ==============================
def edit_booking_dialog(bid, on_done):
    b = bookings[bid]
    if b["status"] == "Cancelled":
        messagebox.showwarning("Edit Booking", "A cancelled booking cannot be edited.")
        return

    shared = courts[b["court"]]["sport"] in SHARED_SPORTS

    win = Toplevel()
    win.title(f"Edit Booking {bid}")
    win.geometry("360x420")
    win.configure(bg=WHITE)
    win.grab_set()    # block the main window until this one closes

    Label(win, text=f"{bid}  |  Court {b['court']} ({courts[b['court']]['sport']})",
          font=("Arial", 11, "bold"), bg=WHITE).pack(pady=(15, 5))

    # Customer name
    Label(win, text="Customer name", bg=WHITE).pack(pady=(10, 3))
    name_entry = Entry(win, justify="center", width=26)
    name_entry.insert(0, b["customer"])
    name_entry.pack(ipady=4)

    # Date
    Label(win, text="Date (DD-MM-YYYY)", bg=WHITE).pack(pady=(10, 3))
    date_entry = Entry(win, justify="center", width=26)
    date_entry.insert(0, b["date"])
    date_entry.pack(ipady=4)

    # Start time / session
    Label(win, text="Start time", bg=WHITE).pack(pady=(10, 3))
    if shared:
        values = [f"{h:02d}:00-{h + SESSION_HOURS:02d}:00" for h in SESSION_STARTS]
        current = f"{b['start']:02d}:00-{b['start'] + b['hours']:02d}:00"
    else:
        values = [f"{h:02d}:00" for h in range(OPEN_HOUR, CLOSE_HOUR)]
        current = f"{b['start']:02d}:00"
    start_box = ttk.Combobox(win, values=values, state="readonly", width=23)
    start_box.set(current)
    start_box.pack()

    # Hours (not for swimming: sessions are a fixed length)
    Label(win, text="Hours", bg=WHITE).pack(pady=(10, 3))
    hours_box = ttk.Combobox(win, values=["1", "2", "3", "4"], width=23,
                             state="disabled" if shared else "readonly")
    hours_box.set(str(b["hours"]))
    hours_box.pack()

    # People (swimming only)
    Label(win, text="People", bg=WHITE).pack(pady=(10, 3))
    people_var = StringVar(value=str(b.get("people", 1)))
    Spinbox(win, from_=1, to=MAX_CAPACITY, textvariable=people_var, width=24,
            state="normal" if shared else "disabled").pack()

    def apply():
        customer = name_entry.get().strip()
        if not customer:
            messagebox.showwarning("Missing Information", "Name cannot be empty.", parent=win)
            return
        if "|" in customer:
            messagebox.showwarning("Invalid Name", "Name cannot contain the '|' character.", parent=win)
            return

        new_date = parse_date(date_entry.get())
        if new_date is None:
            messagebox.showerror("Invalid Date", "Use format DD-MM-YYYY.", parent=win)
            return

        new_start = int(start_box.get()[:2])
        new_hours = SESSION_HOURS if shared else int(hours_box.get())

        try:
            new_people = int(people_var.get()) if shared else 1
            if not 1 <= new_people <= MAX_CAPACITY:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid People", f"People must be 1 to {MAX_CAPACITY}.", parent=win)
            return

        if new_start + new_hours > CLOSE_HOUR:
            messagebox.showerror("Too Late", "Booking goes past closing time.", parent=win)
            return
        # ignore_id=bid so the booking does not clash with its own old slot
        if not is_slot_free(b["court"], new_date, new_start, new_hours,
                            ignore_id=bid, people=new_people):
            messagebox.showerror("Not Available", "That slot is not available.", parent=win)
            return

        b["customer"] = customer
        b["date"] = new_date
        b["start"] = new_start
        b["hours"] = new_hours
        b["people"] = new_people
        save_bookings()
        win.destroy()
        on_done()
        messagebox.showinfo("Updated", "Booking updated.")

    Button(win, text="Save Changes", bg=BLUE, fg=WHITE, relief="flat", width=18,
           command=apply).pack(pady=25, ipady=5)


# ---------- STEP 7: availability grid ----------
def availability_page(parent):
    clear(parent)
    make_header(parent, "Availability", lambda: booking_menu_page(parent))

    top = Frame(parent, bg=WHITE)
    top.pack(anchor="w", padx=25, pady=20)
    Label(top, text="Date:", font=("Arial", 11), bg=WHITE).pack(side="left", padx=(0, 10))

    grid_frame = Frame(parent, bg=WHITE)
    grid_frame.pack(anchor="w", padx=25)

    FREE, BOOKED = "#4CAF50", "#E53935"
    hours_list = list(range(OPEN_HOUR, CLOSE_HOUR))

    def show_grid():
        clear(grid_frame)
        date_text = parse_date(date_picker.get())
        if date_text is None:
            return

        # Every hour column gets the same width ("uniform"), every row the same height
        grid_frame.grid_columnconfigure(0, minsize=60)
        for col in range(1, len(hours_list) + 1):
            grid_frame.grid_columnconfigure(col, minsize=50, uniform="slot")

        for col, h in enumerate(hours_list, 1):
            Label(grid_frame, text=f"{h:02d}", font=("Arial", 10, "bold"),
                  bg=WHITE).grid(row=0, column=col, pady=(0, 4))

        for row, cid in enumerate(courts, 1):
            grid_frame.grid_rowconfigure(row, minsize=32)
            Label(grid_frame, text=cid, font=("Arial", 10, "bold"),
                  bg=WHITE).grid(row=row, column=0, sticky="w")
            for col, h in enumerate(hours_list, 1):
                free = is_slot_free(cid, date_text, h, 1)
                Label(grid_frame, bg=FREE if free else BOOKED).grid(
                    row=row, column=col, sticky="nsew", padx=2, pady=2)

        # Legend
        legend = Frame(grid_frame, bg=WHITE)
        legend.grid(row=len(courts) + 1, column=0, columnspan=len(hours_list) + 1,
                    sticky="w", pady=(18, 0))
        for color, text in ((FREE, "Free"), (BOOKED, "Booked / full")):
            Label(legend, bg=color, width=3).pack(side="left")
            Label(legend, text=text, font=("Arial", 10), bg=WHITE).pack(side="left", padx=(5, 20))

    # Picking a date redraws the grid automatically
    date_picker = DatePicker(top, on_change=show_grid)
    date_picker.pack(side="left")

    show_grid()



# ==============================
# START PROGRAM
# ==============================
if __name__ == "__main__":
    if load_bookings():
        login_page()