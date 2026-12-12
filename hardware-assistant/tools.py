"""Read-only hardware inspection tools for Linux."""

from __future__ import annotations

import platform
import subprocess
from typing import Any


def _run_read_only(command: list[str]) -> str:
    """Run a fixed, read-only system command without invoking a shell."""
    current_os = platform.system()
    if current_os != "Linux":
        return f"Error: This tool only works on Linux. (Current OS: {current_os})."

    try:
        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except FileNotFoundError:
        return f"Error: Required command '{command[0]}' was not found on this system."
    except subprocess.TimeoutExpired:
        return f"Error: Command '{command[0]}' timed out after 30 seconds."
    except OSError as exc:
        return f"Error: Could not run '{command[0]}': {exc}"

    output = result.stdout.strip()
    error = result.stderr.strip()
    if result.returncode != 0:
        details = error or output or f"Command exited with status {result.returncode}."
        return f"Error running {' '.join(command)} (exit {result.returncode}): {details}"
    if error:
        output = f"{output}\n\nWarnings:\n{error}" if output else f"Warnings:\n{error}"
    return output or "Command completed successfully with no output."


def get_cpu_info() -> str:
    """Return CPU details from lscpu."""
    return _run_read_only(["lscpu"])


def get_memory_info() -> str:
    """Return memory usage and DIMM details."""
    return "\n\n".join(
        (
            "=== Memory usage (free -b) ===\n" + _run_read_only(["free", "-b"]),
            "=== Installed memory (dmidecode -t memory) ===\n"
            + _run_read_only(["dmidecode", "-t", "memory"]),
        )
    )


def get_storage_info() -> str:
    """Return block device details and NVMe inventory."""
    return "\n\n".join(
        (
            "=== Block devices (lsblk) ===\n"
            + _run_read_only(["lsblk", "-o", "NAME,SIZE,TYPE,TRAN"]),
            "=== NVMe devices (nvme list) ===\n" + _run_read_only(["nvme", "list"]),
        )
    )


def get_pci_devices() -> str:
    """Return PCI device inventory from lspci."""
    return _run_read_only(["lspci"])


# OpenAI-compatible function tool definitions. A dict keeps names associated
# with their schemas; pass list(TOOLS_SCHEMA.values()) to the API.
TOOLS_SCHEMA: dict[str, dict[str, Any]] = {
    "get_cpu_info": {
        "type": "function",
        "function": {
            "name": "get_cpu_info",
            "description": "Read CPU specifications using lscpu.",
            "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
        },
    },
    "get_memory_info": {
        "type": "function",
        "function": {
            "name": "get_memory_info",
            "description": "Read RAM usage with free -b and installed memory details with dmidecode -t memory.",
            "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
        },
    },
    "get_storage_info": {
        "type": "function",
        "function": {
            "name": "get_storage_info",
            "description": "Read block device and NVMe details using lsblk and nvme list.",
            "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
        },
    },
    "get_pci_devices": {
        "type": "function",
        "function": {
            "name": "get_pci_devices",
            "description": "Read the PCI hardware inventory using lspci.",
            "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
        },
    },
}

TOOL_FUNCTIONS = {
    "get_cpu_info": get_cpu_info,
    "get_memory_info": get_memory_info,
    "get_storage_info": get_storage_info,
    "get_pci_devices": get_pci_devices,
}
