import time
import threading
import queue
from collections import deque
from datetime import datetime

import customtkinter as ctk

from config_loader import load_config
from ping_engine import ping


# ==========================================
# LOAD CONFIG
# ==========================================

config = load_config()

PING_INTERVAL = config["ping_interval_seconds"]

PACKET_WINDOW = 20


# ==========================================
# GLOBALS
# ==========================================

status_queue = queue.Queue()

module_history = {}

cell_widgets = {}

blink_state = False


# ==========================================
# GUI SETUP
# ==========================================

ctk.set_appearance_mode("dark")

ctk.set_default_color_theme("blue")

app = ctk.CTk()

app.title("Drone Comms Monitor")

app.geometry("720x240+10+50")

app.minsize(600, 220)

app.attributes("-topmost", True)


# ==========================================
# TABLE CONFIG
# ==========================================

MODULE_COLUMNS = [
    "Radio",
    "Camera",
    "Orin",
    "FCU"
]

headers = [
    "Drone ID"
] + MODULE_COLUMNS + [
    "Overall Pkt Loss"
]


# ==========================================
# MAIN FRAME
# ==========================================

table_frame = ctk.CTkFrame(app)

table_frame.pack(
    fill="both",
    expand=True,
    padx=4,
    pady=4
)


# ==========================================
# CELL CREATOR
# ==========================================

def make_cell(
    parent,
    text="",
    row=0,
    col=0,
    width=120,
    bold=False
):

    label = ctk.CTkLabel(
        parent,
        text=text,
        width=width,
        height=42,
        font=(
            "Segoe UI",
            13,
            "bold" if bold else "normal"
        ),
        fg_color="#0a1016",
        corner_radius=0
    )

    label.grid(
        row=row,
        column=col,
        sticky="nsew",
        padx=1,
        pady=1
    )

    return label


# ==========================================
# STATUS COLOR
# ==========================================

def status_color(loss_percent):

    if loss_percent == 0:
        return "green"

    if loss_percent >= 100:
        return "red"

    return "yellow"


# ==========================================
# CELL TEXT
# ==========================================

def cell_text(loss_percent):

    return f"●  {loss_percent}%"


# ==========================================
# CREATE HEADER
# ==========================================

for col_index, header in enumerate(headers):

    make_cell(
        table_frame,
        text=header,
        row=0,
        col=col_index,
        width=160 if header == "Drone ID" else 120,
        bold=True
    )


# ==========================================
# CREATE DRONE ROWS
# ==========================================

for row_index, drone in enumerate(
    config["drones"],
    start=1
):

    drone_id = drone["drone_id"]

    make_cell(
        table_frame,
        text=drone_id,
        row=row_index,
        col=0,
        width=160,
        bold=True
    )

    module_map = {
        module["name"]: module
        for module in drone["modules"]
    }

    # MODULE CELLS

    for col_index, module_name in enumerate(
        MODULE_COLUMNS,
        start=1
    ):

        key = f"{drone_id}_{module_name}"

        if module_name in module_map:

            cell = make_cell(
                table_frame,
                text="●  --%",
                row=row_index,
                col=col_index
            )

            cell_widgets[key] = {
                "label": cell,
                "drone_id": drone_id,
                "module_name": module_name,
                "ip": module_map[module_name]["ip"],
                "priority": module_map[module_name]["priority"]
            }

            module_history[key] = deque(
                maxlen=PACKET_WINDOW
            )

        else:

            make_cell(
                table_frame,
                text="-",
                row=row_index,
                col=col_index
            )

    # OVERALL CELL

    overall_key = f"{drone_id}_OVERALL"

    overall_cell = make_cell(
        table_frame,
        text="●  --%",
        row=row_index,
        col=len(headers) - 1,
        bold=True
    )

    cell_widgets[overall_key] = {
        "label": overall_cell,
        "drone_id": drone_id,
        "module_name": "OVERALL",
        "ip": None,
        "priority": "normal"
    }


# ==========================================
# FOOTER
# ==========================================

footer = ctk.CTkLabel(
    app,
    text=(
        "● Green = OK     "
        "● Yellow = Packet Loss     "
        "● Red = Ping Loss"
    ),
    font=("Segoe UI", 11),
    anchor="w"
)

footer.pack(
    fill="x",
    padx=8,
    pady=(0, 4)
)


# ==========================================
# LOSS CALCULATOR
# ==========================================

def calculate_loss_percent(history):

    if not history:
        return 100

    failed = history.count(False)

    total = len(history)

    return round((failed / total) * 100)


# ==========================================
# BACKGROUND MONITOR
# ==========================================

def monitor_worker():

    while True:

        drone_results = {}

        for key, data in cell_widgets.items():

            if data["module_name"] == "OVERALL":
                continue

            drone_id = data["drone_id"]

            ip = data["ip"]

            ping_result = ping(ip)

            alive = ping_result["alive"]

            module_history[key].append(alive)

            loss_percent = calculate_loss_percent(
                module_history[key]
            )

            status_queue.put({
                "key": key,
                "loss_percent": loss_percent
            })

            drone_results.setdefault(
                drone_id,
                []
            )

            drone_results[drone_id].append(
                loss_percent
            )

        # OVERALL LOSS

        for drone_id, losses in drone_results.items():

            if losses:

                overall_loss = round(
                    sum(losses) / len(losses)
                )

            else:

                overall_loss = 100

            status_queue.put({
                "key": f"{drone_id}_OVERALL",
                "loss_percent": overall_loss
            })

        time.sleep(PING_INTERVAL)


# ==========================================
# GUI UPDATE LOOP
# ==========================================

def update_gui():

    global blink_state

    blink_state = not blink_state

    pulse_color = (
        "#ff0000"
        if blink_state
        else "#160000"
    )

    while not status_queue.empty():

        data = status_queue.get()

        key = data["key"]

        loss_percent = data["loss_percent"]

        if key not in cell_widgets:
            continue

        color = status_color(loss_percent)

        priority = cell_widgets[key]["priority"]

        label = cell_widgets[key]["label"]

        # ==================================
        # FAST LED CRITICAL BLINK
        # ==================================

        if (
            priority == "critical"
            and color == "red"
        ):

            label.configure(
                text=cell_text(loss_percent),
                text_color="white",
                fg_color=pulse_color
            )

        # ==================================
        # GREEN
        # ==================================

        elif color == "green":

            label.configure(
                text=cell_text(loss_percent),
                text_color="#00ff99",
                fg_color="#08140f"
            )

        # ==================================
        # YELLOW
        # ==================================

        elif color == "yellow":

            label.configure(
                text=cell_text(loss_percent),
                text_color="#ffd24a",
                fg_color="#1f1a08"
            )

        # ==================================
        # NORMAL RED
        # ==================================

        else:

            label.configure(
                text=cell_text(loss_percent),
                text_color="#ff3355",
                fg_color="#18060a"
            )

    # FOOTER

    last_updated = datetime.now().strftime(
        "%H:%M:%S"
    )

    footer.configure(
        text=(
            "● Green = OK     "
            "● Yellow = Packet Loss     "
            "● Red = Ping Loss     "
            f"Updated: {last_updated}"
        )
    )

    # FAST LED BLINK RATE

    app.after(150, update_gui)


# ==========================================
# START THREAD
# ==========================================

worker_thread = threading.Thread(
    target=monitor_worker,
    daemon=True
)

worker_thread.start()


# ==========================================
# START GUI
# ==========================================

update_gui()

app.mainloop()