DATA_FILE = "tasks.txt"
SCREEN_COLS = 78
DAILY_LIMIT = 8.0


# ------------------------------------------------------------------------------
# SCREEN & DISPLAY HELPERS
# ------------------------------------------------------------------------------
def space_screen():
    print("\n" * 2)


def wait_for_key():
    input("\n  >> Press ENTER to return to menu...")


def draw_banner(heading, subheading=""):
    line = "=" * SCREEN_COLS
    print(line)
    print(heading.center(SCREEN_COLS))
    if subheading != "":
        print(subheading.center(SCREEN_COLS))
    print(line)


def draw_divider(label):
    tag = "[ " + label + " ]"
    side = (SCREEN_COLS - len(tag)) // 2
    print("\n" + "-" * side + tag + "-" * (SCREEN_COLS - side - len(tag)))


def trim_label(value, limit):
    text = str(value)
    if len(text) <= limit:
        return text
    return text[:limit - 3] + "..."


def build_meter(filled_val, total_val, slots=24, fill_char="|", empty_char="."):
    if total_val <= 0:
        return "[" + empty_char * slots + "] 0%"
    ratio = filled_val / total_val
    if ratio > 1.0:
        ratio = 1.0
    count = int(ratio * slots)
    bar = fill_char * count + empty_char * (slots - count)
    pct = int(round(ratio * 100))
    return "[" + bar + "] " + str(pct) + "%"


def render_grid(records, numbered=False):
    col_names = ["Title", "Course", "Due(d)", "Total", "Daily", "Level", "State"]
    col_sizes = [16, 11, 6, 6, 6, 7, 7]

    if numbered:
        col_names = ["No."] + col_names
        col_sizes = [3] + col_sizes

    sep_parts = []
    for w in col_sizes:
        sep_parts.append("-" * (w + 2))
    rule = "+" + "+".join(sep_parts) + "+"

    print(rule)
    header_cells = []
    for i in range(len(col_names)):
        title = col_names[i]
        w = col_sizes[i]
        header_cells.append(" " + title.center(w) + " ")
    print("|" + "|".join(header_cells) + "|")
    print(rule)

    idx = 1
    for item in records:
        if item["done"]:
            state_text = "DONE"
        else:
            state_text = "OPEN"

        row_vals = [
            trim_label(item["title"], 16).ljust(16),
            trim_label(item["course"], 11).ljust(11),
            str(item["days"]).rjust(6),
            f"{item['total_hrs']:.1f}".rjust(6),
            f"{item['per_day']:.2f}".rjust(6),
            item["level"].center(7),
            state_text.center(7)
        ]
        if numbered:
            row_vals = [str(idx).rjust(3)] + row_vals

        formatted = []
        for val in row_vals:
            formatted.append(" " + val + " ")
        print("|" + "|".join(formatted) + "|")
        idx += 1

    print(rule)


# ------------------------------------------------------------------------------
# USER INPUT VALIDATION
# ------------------------------------------------------------------------------
def ask_text(label):
    while True:
        ans = input(label).strip()
        if len(ans) == 0:
            print("  ** Error: Field cannot be blank.")
        elif "|" in ans:
            print("  ** Error: The '|' character is not allowed. Please omit it.")
        else:
            return ans


def ask_whole_number(label, lowest=0):
    while True:
        raw = input(label).strip()
        try:
            num = int(raw)
            if num < lowest:
                print(f"  ** Error: Value must be {lowest} or higher.")
            else:
                return num
        except ValueError:
            print("  ** Error: Enter digits only (whole number).")


def ask_decimal(label, lowest=0.1):
    while True:
        raw = input(label).strip()
        try:
            num = float(raw)
            if num < lowest:
                print(f"  ** Error: Minimum allowed is {lowest}.")
            else:
                return round(num, 2)
        except ValueError:
            print("  ** Error: Enter a numeric value (e.g. 1.5).")


def ask_confirm(label):
    while True:
        reply = input(label).strip().lower()
        if reply == "y" or reply == "yes":
            return True
        elif reply == "n" or reply == "no":
            return False
        print("  ** Error: Type y (yes) or n (no).")


# ------------------------------------------------------------------------------
# PRIORITY & SORTING ENGINE
# ------------------------------------------------------------------------------
def compute_urgency(days, total_hrs):
    if days == 0:
        per_day = total_hrs
    else:
        per_day = total_hrs / days

    if days <= 1 or per_day >= 3.0:
        level = "HIGH"
    elif per_day >= 1.5:
        level = "MEDIUM"
    else:
        level = "LOW"

    return round(per_day, 2), level


def get_level_rank(level):
    if level == "HIGH":
        return 1
    elif level == "MEDIUM":
        return 2
    else:
        return 3


def rank_entries(records):
    # Copy list so original order is not altered
    ranked = []
    for item in records:
        ranked.append(item)

    # Simple bubble sort by priority rank first, then nearest deadline
    n = len(ranked)
    for i in range(n):
        for j in range(0, n - i - 1):
            rank_a = get_level_rank(ranked[j]["level"])
            rank_b = get_level_rank(ranked[j + 1]["level"])

            swap = False
            if rank_a > rank_b:
                swap = True
            elif rank_a == rank_b and ranked[j]["days"] > ranked[j + 1]["days"]:
                swap = True

            if swap:
                temp = ranked[j]
                ranked[j] = ranked[j + 1]
                ranked[j + 1] = temp

    return ranked


# ------------------------------------------------------------------------------
# TEXT FILE PERSISTENCE
# ------------------------------------------------------------------------------
def fetch_records():
    records = []
    try:
        f = open(DATA_FILE, "r")
        for raw_line in f:
            line = raw_line.strip()
            if line == "":
                continue
            fields = line.split("|")
            if len(fields) == 7:
                records.append({
                    "title": fields[0],
                    "course": fields[1],
                    "days": int(fields[2]),
                    "total_hrs": float(fields[3]),
                    "per_day": float(fields[4]),
                    "level": fields[5],
                    "done": (fields[6] == "DONE")
                })
        f.close()
    except FileNotFoundError:
        # File will be created automatically when the first task is saved
        return []
    except Exception as err:
        print(f"  ** Warning: Could not read saved records ({err}).")
        return []

    return records


def write_records(records):
    try:
        f = open(DATA_FILE, "w")
        for r in records:
            if r["done"]:
                flag = "DONE"
            else:
                flag = "OPEN"
            row = (
                f"{r['title']}|{r['course']}|{r['days']}|"
                f"{r['total_hrs']}|{r['per_day']}|{r['level']}|{flag}\n"
            )
            f.write(row)
        f.close()
    except Exception as err:
        print(f"  ** Error: Unable to write to {DATA_FILE} ({err}).")


# ------------------------------------------------------------------------------
# APPLICATION FEATURES
# ------------------------------------------------------------------------------
def screen_create_task(records):
    space_screen()
    draw_banner("NEW STUDY ENTRY", "Enter task details to compute daily workload")
    print()

    title = ask_text("  1. Task Title         : ")
    course = ask_text("  2. Subject / Course   : ")
    days = ask_whole_number("  3. Days Until Due     : ", lowest=1)
    total_hrs = ask_decimal("  4. Est. Hours Needed  : ", lowest=0.1)

    per_day, level = compute_urgency(days, total_hrs)
    entry = {
        "title": title,
        "course": course,
        "days": days,
        "total_hrs": round(total_hrs, 2),
        "per_day": per_day,
        "level": level,
        "done": False
    }

    draw_divider("SUMMARY BEFORE SAVING")
    render_grid([entry])

    if ask_confirm("\n  Confirm and save entry? (y/n): "):
        records.append(entry)
        write_records(records)
        print(f"\n  Saved! Assigned [{level}] priority ({per_day:.2f} hrs/day).")
    else:
        print("\n  Discarded. Entry was not saved.")
    wait_for_key()


def screen_list_all(records):
    space_screen()
    draw_banner("TASK INVENTORY", f"Total Stored Records: {len(records)}")
    print()

    if len(records) == 0:
        print("  Your task list is currently empty.")
    else:
        render_grid(records, numbered=True)
    wait_for_key()


def screen_priority_schedule(records):
    space_screen()
    draw_banner("DAILY STUDY SCHEDULE", "Ordered by Urgency & Nearest Deadline")

    open_items = []
    for r in records:
        if not r["done"]:
            open_items.append(r)

    if len(open_items) == 0:
        print("\n  All caught up! Zero pending tasks remaining.")
        wait_for_key()
        return

    ordered = rank_entries(open_items)

    draw_divider("RECOMMENDED EXECUTION ORDER")
    render_grid(ordered, numbered=True)

    daily_sum = 0.0
    for item in ordered:
        daily_sum += item["per_day"]

    top_task = ordered[0]
    draw_divider("WORKLOAD DIAGNOSTICS")
    print(f"  Immediate Focus   : {top_task['title']} [{top_task['course']}]")
    print(f"  Combined Load     : {daily_sum:.2f} hrs/day (Limit: {DAILY_LIMIT:.1f} hrs/day)")

    if daily_sum > DAILY_LIMIT:
        excess = daily_sum - DAILY_LIMIT
        print(f"  Status            : OVERLOADED (+{excess:.2f} hrs/day over limit)")
        print("  Tip               : Focus strictly on HIGH items and defer LOW tasks.")
    else:
        print("  Status            : BALANCED (Within safe daily study limit)")

    wait_for_key()


def screen_complete_task(records):
    space_screen()
    draw_banner("UPDATE TASK STATUS", "Mark an open task as finished")

    open_items = []
    for r in records:
        if not r["done"]:
            open_items.append(r)

    if len(open_items) == 0:
        print("\n  There are no open tasks to mark complete.")
        wait_for_key()
        return

    print()
    render_grid(open_items, numbered=True)

    pick = ask_whole_number("\n  Select task number to close (0 to abort): ", lowest=0)
    if pick == 0:
        print("\n  Operation aborted.")
    elif pick <= len(open_items):
        chosen = open_items[pick - 1]
        if ask_confirm(f"  Close '{chosen['title']}'? (y/n): "):
            chosen["done"] = True
            write_records(records)
            print(f"\n  Updated: '{chosen['title']}' is now marked DONE.")
        else:
            print("\n  Status unchanged.")
    else:
        print("\n  ** Error: Invalid task number.")
    wait_for_key()


def screen_analytics(records):
    space_screen()
    draw_banner("PROGRESS & WORKLOAD REPORT")

    if len(records) == 0:
        print("\n  No data available yet. Add tasks to view analytics.")
        wait_for_key()
        return

    done_count = 0
    open_count = 0
    hrs_left = 0.0
    hrs_done = 0.0
    tier_totals = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
    course_load = {}

    for r in records:
        if r["done"]:
            done_count += 1
            hrs_done += r["total_hrs"]
        else:
            open_count += 1
            hrs_left += r["total_hrs"]
            tier_totals[r["level"]] += 1
            subj = r["course"]
            if subj in course_load:
                course_load[subj] += r["total_hrs"]
            else:
                course_load[subj] = r["total_hrs"]

    draw_divider("COMPLETION METRICS")
    print(f"  Tasks Finished    : {done_count} of {len(records)}")
    print(f"  Hours Completed   : {hrs_done:.2f} hrs")
    print(f"  Hours Remaining   : {hrs_left:.2f} hrs")
    print(f"  Overall Progress  : {build_meter(done_count, len(records))}")

    if open_count > 0:
        draw_divider("OPEN TASKS BY TIER")
        for tier in ("HIGH", "MEDIUM", "LOW"):
            cnt = tier_totals[tier]
            print(f"  {tier.ljust(8)} : {str(cnt).rjust(2)} task(s)")

        draw_divider("REMAINING HOURS PER SUBJECT")
        peak_hrs = 0.0
        for val in course_load.values():
            if val > peak_hrs:
                peak_hrs = val

        for subj in sorted(course_load.keys()):
            val = course_load[subj]
            meter = build_meter(val, peak_hrs, slots=18, fill_char="#", empty_char=" ")
            print(f"  {trim_label(subj, 14).ljust(14)} : {val:6.2f} hrs  {meter}")

        heaviest = ""
        max_val = -1.0
        for subj, val in course_load.items():
            if val > max_val:
                max_val = val
                heaviest = subj
        print(f"\n  Heaviest Subject  : {heaviest} ({max_val:.2f} hrs remaining)")
    else:
        print("\n  100% of logged tasks are completed!")

    wait_for_key()


# ------------------------------------------------------------------------------
# MAIN CONTROLLER LOOP
# ------------------------------------------------------------------------------
def start_planner():
    records = fetch_records()

    while True:
        done_num = 0
        for r in records:
            if r["done"]:
                done_num += 1
        open_num = len(records) - done_num

        space_screen()
        draw_banner(
            "STUDYFLOW // ACADEMIC PLANNER",
            f"Active: {open_num}  |  Completed: {done_num}  |  Total: {len(records)}"
        )
        print("\n  Select an operation:")
        print("    1. Add New Study Task")
        print("    2. View Full Task List")
        print("    3. Generate Prioritized Schedule")
        print("    4. Mark Task as Done")
        print("    5. View Progress & Analytics")
        print("    6. Save & Quit")
        print("-" * SCREEN_COLS)

        cmd = input("  Enter option [1-6]: ").strip()

        if cmd == "1":
            screen_create_task(records)
        elif cmd == "2":
            screen_list_all(records)
        elif cmd == "3":
            screen_priority_schedule(records)
        elif cmd == "4":
            screen_complete_task(records)
        elif cmd == "5":
            screen_analytics(records)
        elif cmd == "6":
            if ask_confirm("  Exit StudyFlow now? (y/n): "):
                write_records(records)
                space_screen()
                draw_banner("SESSION CLOSED", "All records saved to tasks.txt")
                break
        else:
            print("\n  ** Invalid selection. Choose a number between 1 and 6.")
            input("  Press ENTER to continue...")


if __name__ == "__main__":
    start_planner()
