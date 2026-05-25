import subprocess
import platform
import re


def ping(ip, timeout_ms=1000):

    system = platform.system().lower()

    if system == "windows":
        command = ["ping", "-n", "1", "-w", str(timeout_ms), ip]
    else:
        command = ["ping", "-c", "1", "-W", "1", ip]

    creation_flags = 0

    if system == "windows":
        creation_flags = subprocess.CREATE_NO_WINDOW

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        creationflags=creation_flags
    )

    output = result.stdout

    success = result.returncode == 0

    latency = None

    if success:

        match = re.search(r"time[=<]\s*(\d+)ms", output)

        if match:
            latency = int(match.group(1))

    return {
        "alive": success,
        "latency": latency
    }