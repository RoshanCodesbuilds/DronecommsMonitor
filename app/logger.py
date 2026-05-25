from datetime import datetime
from pathlib import Path


def log_event(drone_id, module_name, status, ip, loss_duration):
    project_root = Path(__file__).resolve().parent.parent
    log_dir = project_root / "logs"
    log_dir.mkdir(exist_ok=True)

    log_file = log_dir / "events.log"

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    line = (
        f"{timestamp} | "
        f"{drone_id} | "
        f"{module_name} | "
        f"{status} | "
        f"{ip} | "
        f"loss={loss_duration:.1f}s\n"
    )

    with open(log_file, "a") as file:
        file.write(line)