import time

from config_loader import load_config
from ping_engine import ping
from status_logic import get_status


config = load_config()

YELLOW_THRESHOLD = config["yellow_threshold_seconds"]
RED_THRESHOLD = config["red_threshold_seconds"]
PING_INTERVAL = config["ping_interval_seconds"]

loss_tracker = {}


while True:
    print("\n==============================")
    print(" DRONE COMMS HEALTH MONITOR")
    print("==============================\n")

    for drone in config["drones"]:
        drone_id = drone["drone_id"]
        print(f"Drone ID: {drone_id}")

        for module in drone["modules"]:
            module_name = module["name"]
            ip = module["ip"]

            key = f"{drone_id}_{module_name}"

            is_alive = ping(ip)

            if is_alive:
                loss_tracker[key] = None
                loss_duration = 0
            else:
                if loss_tracker.get(key) is None:
                    loss_tracker[key] = time.time()

                loss_duration = time.time() - loss_tracker[key]

            status = get_status(
                is_alive=is_alive,
                loss_duration=loss_duration,
                red_threshold=RED_THRESHOLD
            )

            print(
                f"   {module_name:<10} {ip:<15} {status:<6} "
                f"loss={loss_duration:.1f}s"
            )

        print()

    time.sleep(PING_INTERVAL)