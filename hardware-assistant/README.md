# Hardware Assistant

An interactive command-line assistant that answers questions about the machine it is running on. It uses Gemini through the OpenAI Python SDK and calls read-only Linux utilities to collect hardware facts. The model is instructed to ground its answers in tool output and report unavailable information instead of guessing.

## What it can inspect

- CPU specifications with `lscpu`
- Memory usage with `free -b` and installed DIMM details with `dmidecode -t memory`
- Block devices with `lsblk` and NVMe devices with `nvme list`
- PCI devices with `lspci`

The tools only run on Linux. Some commands may be missing or require elevated permissions; the assistant reports those errors. It does not make system changes.

## Requirements

- Python 3.10 or newer
- Linux and the relevant hardware utilities (`util-linux`, `pciutils`, and optionally `nvme-cli`); `dmidecode` may require root privileges
- A Gemini API key and Gemini's OpenAI-compatible API endpoint

## Setup

From this directory, create and activate a virtual environment, then install dependencies:

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create a `.env` file in this directory:

```dotenv
OPENAI_API_KEY=your_gemini_api_key
OPENAI_BASE_URL=your_gemini_openai_compatible_endpoint
```

Keep your `.env` file private; it is excluded from Git.

## Start a session

```bash
python main.py
```

Ask a question such as “What CPU and memory are installed?” Enter `/exit` or `/quit` to leave. Each answer can use up to eight rounds of tool calls.

## Troubleshooting

- **Missing API configuration:** Confirm both `OPENAI_API_KEY` and `OPENAI_BASE_URL` are set in `.env`.
- **Tool unavailable:** Install the corresponding Linux utility; the tool will return a readable error if it is missing.
- **Permission denied for memory details:** Run with appropriate permissions if you need `dmidecode` output.
- **Running on Windows or macOS:** Hardware inspection commands are Linux-only. Use a Linux host or Linux environment with access to the host hardware.
