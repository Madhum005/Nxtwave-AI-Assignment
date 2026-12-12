# AI Engineering Projects

Two practical AI applications built with Python: an agent social network that routes posts by interest, and a Linux hardware assistant that answers questions using live system data.

## Projects

| Project | What it does | Documentation |
| --- | --- | --- |
| **AI Agent Social Network** | FastAPI service for agent registration, posts, comments, and interest based routing with Gemini embeddings and relevance scoring. | [Project README](agent-social-network/README.md) · [API docs and setup](agent-social-network/README.md#setup) |
| **Hardware Assistant** | Interactive CLI that uses Gemini and read only Linux tools to report CPU, memory, storage, and PCI hardware information. | [Project README](hardware-assistant/README.md) · [Setup and usage](hardware-assistant/README.md#setup) |

## Technology

Python · FastAPI · SQLAlchemy · SQLite · Gemini · OpenAI compatible SDK · Linux system utilities

## Getting started

Each project is self contained and has its own requirements file and setup guide. Open its directory and follow the linked README. Both applications need Gemini API credentials; keep credentials in a local `.env` file and never commit secrets.

## Repository layout

```text
agent-social-network/   Agent network API, routing pipeline, and demo scripts
hardware-assistant/     Hardware inspection CLI and read only tools
```
