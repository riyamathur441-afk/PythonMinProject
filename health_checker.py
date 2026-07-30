"""
System Health Checker (CLI)
A command line utility that runs health checks on the machine and
reports each one with an OK / WARN status, plus an overall score.
Thresholds are stored in a plain text settings file.
"""

import os
import socket
import shutil
import platform

SETTINGS_FILE = "settings.txt"


# ---------- settings handling (plain key=value text file) ----------

def load_settings():
    """Read settings.txt into a dictionary. Create it if missing."""
    settings = {"disk_limit": 80, "memory_limit": 75, "ping_host": "8.8.8.8"}

    if not os.path.exists(SETTINGS_FILE):
        save_settings(settings)
        return settings

    try:
        with open(SETTINGS_FILE) as f:
            for line in f:
                line = line.strip()
                if line == "" or line.startswith("#"):
                    continue
                if "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip()
                if value.isdigit():
                    settings[key] = int(value)
                else:
                    settings[key] = value
    except OSError:
        print("Could not read settings file, using default values.")

    return settings


def save_settings(settings):
    """Write the dictionary back to settings.txt."""
    try:
        with open(SETTINGS_FILE, "w") as f:
            f.write("# System Health Checker settings\n")
            for key in settings:
                f.write(key + " = " + str(settings[key]) + "\n")
        print("Settings saved.")
    except OSError:
        print("Could not save settings.")


# ---------- individual health checks ----------
# Each check returns a tuple: (label, reading, status)

def check_disk(settings):
    if platform.system() == "Windows":
        root = "C:\\"
    else:
        root = "/"

    total, used, free = shutil.disk_usage(root)
    percent = used / total * 100
    reading = "%.1f%% used, %.1f GB free" % (percent, free / (1024 ** 3))

    if percent > settings["disk_limit"]:
        return ("Disk Space", reading, "WARN")
    return ("Disk Space", reading, "OK")


def check_memory(settings):
    # Linux exposes memory through /proc/meminfo; other systems need
    # different methods, so the check reports SKIP there.
    if platform.system() != "Linux":
        return ("Memory", "check not supported on " + platform.system(), "SKIP")

    values = {}
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                parts = line.split()
                values[parts[0].strip(":")] = int(parts[1])
    except OSError:
        return ("Memory", "could not read /proc/meminfo", "SKIP")

    total = values["MemTotal"]
    available = values.get("MemAvailable", values["MemFree"])
    percent = (total - available) / total * 100
    reading = "%.1f%% used of %.0f MB" % (percent, total / 1024)

    if percent > settings["memory_limit"]:
        return ("Memory", reading, "WARN")
    return ("Memory", reading, "OK")


def check_cpu(settings):
    cores = os.cpu_count()
    if cores is None:
        return ("CPU", "core count unavailable", "SKIP")

    # A rough check: warn if the 1-minute load exceeds the core count.
    if hasattr(os, "getloadavg"):
        load = os.getloadavg()[0]
        reading = "%d cores, load %.2f" % (cores, load)
        if load > cores:
            return ("CPU", reading, "WARN")
        return ("CPU", reading, "OK")

    return ("CPU", "%d cores (load average not supported)" % cores, "OK")


def check_network(settings):
    host = settings["ping_host"]
    try:
        conn = socket.create_connection((host, 53), timeout=3)
        conn.close()
        return ("Network", "reached " + host, "OK")
    except OSError:
        return ("Network", "could not reach " + host, "WARN")


# ---------- report building ----------

ALL_CHECKS = [check_disk, check_memory, check_cpu, check_network]


def run_health_check(settings):
    """Run every check and print a status table with a final score."""
    print("\nRunning health checks on", platform.node(), "...")
    print("-" * 58)
    print("%-12s %-32s %s" % ("CHECK", "READING", "STATUS"))
    print("-" * 58)

    passed = 0
    warnings = 0

    for check in ALL_CHECKS:
        label, reading, status = check(settings)
        print("%-12s %-32s %s" % (label, reading, status))
        if status == "OK":
            passed += 1
        elif status == "WARN":
            warnings += 1

    print("-" * 58)
    print("Result: %d passed, %d warning(s)" % (passed, warnings))

    if warnings == 0:
        print("System status: HEALTHY")
    elif warnings == 1:
        print("System status: NEEDS ATTENTION")
    else:
        print("System status: MULTIPLE ISSUES FOUND")


def show_machine_details():
    """Print static information about the machine."""
    details = [
        ("Machine name", platform.node()),
        ("System", platform.system() + " " + platform.release()),
        ("Architecture", platform.machine()),
        ("Processor", platform.processor() or "not reported"),
        ("Python", platform.python_version()),
    ]
    print("\nMACHINE DETAILS")
    print("-" * 40)
    for label, value in details:
        print("%-16s: %s" % (label, value))


def edit_settings(settings):
    """Change one threshold and write it back to the file."""
    print("\nCURRENT SETTINGS")
    print("-" * 40)
    keys = list(settings.keys())
    for i in range(len(keys)):
        print("%d. %-14s = %s" % (i + 1, keys[i], settings[keys[i]]))

    pick = input("Which setting do you want to change (number)? ")

    if not pick.isdigit() or not (1 <= int(pick) <= len(keys)):
        print("That is not a valid option.")
        return

    key = keys[int(pick) - 1]
    new_value = input("New value for " + key + ": ").strip()

    if new_value == "":
        print("Value cannot be empty.")
        return

    if isinstance(settings[key], int):
        if not new_value.isdigit() or not (1 <= int(new_value) <= 100):
            print("Please enter a whole number between 1 and 100.")
            return
        settings[key] = int(new_value)
    else:
        settings[key] = new_value

    save_settings(settings)


# ---------- program entry point ----------

def main():
    settings = load_settings()

    options = """
+--------------------------------------------+
|          SYSTEM HEALTH CHECKER             |
+--------------------------------------------+
| 1 - Run health check                       |
| 2 - Show machine details                   |
| 3 - Edit settings                          |
| 4 - Exit                                   |
+--------------------------------------------+"""

    while True:
        print(options)
        answer = input("Select an option: ").strip()

        if answer == "1":
            run_health_check(settings)
        elif answer == "2":
            show_machine_details()
        elif answer == "3":
            edit_settings(settings)
        elif answer == "4":
            print("Closing System Health Checker.")
            break
        else:
            print("Please enter 1, 2, 3 or 4.")


main()
