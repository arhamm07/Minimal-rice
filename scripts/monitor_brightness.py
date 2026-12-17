"""Read or adjust VCP brightness for one connected external DRM output."""
import json
from pathlib import Path
import re
import subprocess
import sys


def bus_for(output, root=Path("/sys/class/drm")):
    if not re.fullmatch(r"(?:HDMI-A|DP|DVI-[DI])-\d+(?:-\d+)*", output):
        raise ValueError("Unsupported external connector")
    ports = [port for port in root.glob(f"card[0-9]*-{output}")
             if (port / "status").read_text().strip() == "connected"]
    if len(ports) != 1:
        raise ValueError("Reconnect the monitor")
    match = re.fullmatch(r"i2c-(\d+)", (ports[0] / "ddc").resolve().name)
    if not match:
        raise ValueError("No DDC bus for this output")
    return match[1]


def ddc(bus, *command):
    result = subprocess.run(["ddcutil", "--bus", bus, "--terse", *command],
                            capture_output=True, text=True, timeout=6)
    if result.returncode:
        error = (result.stderr + result.stdout).lower()
        if "permission denied" in error or "access denied" in error:
            raise ValueError("Check I²C permissions")
        if "no /dev/i2c" in error:
            raise ValueError("Check i2c-dev access")
        raise ValueError("Check monitor DDC/CI")
    return result.stdout


def brightness(output, percent=None, maximum=None):
    bus = bus_for(output)
    if percent is not None:
        if not 0 <= percent <= 100 or not maximum or not 1 <= maximum <= 65535:
            raise ValueError("Invalid brightness range")
        value = round(percent * maximum / 100)
        # ddcutil verifies writes by default.
        ddc(bus, "setvcp", "10", str(value))
    else:
        reply = ddc(bus, "getvcp", "10")
        match = re.search(r"^VCP\s+10\s+C\s+(\d+)\s+(\d+)", reply, re.M)
        if not match:
            raise ValueError("No DDC brightness response")
        value, maximum = map(int, match.groups())
        if not 0 <= value <= maximum or not 1 <= maximum <= 65535:
            raise ValueError("Invalid monitor response")
    return {"percent": round(value * 100 / maximum), "maximum": maximum}


if __name__ == "__main__":
    try:
        result = brightness(sys.argv[1], *(int(v) for v in sys.argv[2:]))
    except FileNotFoundError as exc:
        result = {"error": "Install ddcutil" if exc.filename == "ddcutil" else "Reconnect the monitor"}
    except subprocess.TimeoutExpired:
        result = {"error": "Monitor timed out"}
    except ValueError as exc:
        result = {"error": str(exc)}
    except OSError:
        result = {"error": "Monitor access failed"}
    print(json.dumps(result))
