# Learn tool calling and MCP by building a weather agent

This small Python app gives an OpenAI-powered LangChain agent five tools. Two are ordinary Python tools that call public HTTP APIs directly. Three live in an MCP server launched as a separate process. Both weather paths call the same Open-Meteo endpoint, making it easy to compare the path rather than the weather service.

```text
                             ┌─ direct tool ── HTTP ──────────> Open-Meteo
You -> LangChain/LangGraph ──┤
         ↕ OpenAI model      └─ MCP client ── stdio ──> local MCP server ── HTTP ──> Open-Meteo
```

The model sees tool names, descriptions, and input schemas. It chooses a tool and arguments; the application runs it, sends the result back to the model, and repeats until it can answer. The model itself does not execute the Python function or connect to the MCP server in this example. `create_agent` uses LangGraph under the hood, which handles this loop; you don't need to build a custom graph to get started.

| Tool | Where it runs | What it does |
|---|---|---|
| `find_city` | Agent process, direct | Calls Open-Meteo geocoding to get coordinates |
| `direct_current_weather` | Agent process, direct | Calls current weather API |
| `mcp_current_weather` | MCP server process | Calls the same current weather API |
| `mcp_daily_forecast` | MCP server process | Calls the forecast API |
| `mcp_air_quality` | MCP server process | Calls the air quality API |

The local MCP connection uses standard input/output (stdio), not a network connection. Both server and direct tools still make internet requests to Open-Meteo. MCP can also connect to a remote server using HTTP; use `--public-docs` below to see that. An MCP server can wrap APIs, call databases, use local code, or do other work; an API does not have to be inside MCP. A server can expose many tools, and an agent can combine tools from several servers and direct functions.

## Setup

Requires Python 3.10+ and internet access. OpenAI API usage is billed according to your account and model; the example weather APIs require no API key for non-commercial use. Check provider terms before using them beyond this demo.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and put your OpenAI API key in `OPENAI_API_KEY`. Set `OPENAI_MODEL` to a tool-capable model available to your account. Never share or commit the key. The `.env` file is ignored by Git.

Discover the five tools without an OpenAI key or model call:

```bash
python agent.py --list-tools
```

Then start the agent:

```bash
python agent.py
```

Try these prompts:

1. `Find Bengaluru, then compare the current weather using both the direct tool and the MCP tool. Show me each result.`
2. `Find Paris and give me the three-day forecast and current air quality.`

The terminal shows a live trace as the request runs: model requests and selected tools, tool arguments and call IDs, direct versus MCP routing, results, errors, and timing. The direct tools and local MCP server also log their HTTP requests and status codes. The server logs go to stderr because stdout carries the MCP protocol; whether they appear in your terminal depends on the MCP client's subprocess handling. Results in the trace are truncated at 1,200 characters. Parallel calls can interleave, so use the tool run IDs to match starts and results. The logs show observable tool requests, not the model's private reasoning. They can contain your inputs and tool results, so treat saved logs accordingly. Results are live and can vary between calls. Look at `direct_tools.py` and `weather_server.py`: the two current-weather functions use the same URL, but the MCP version runs across a process boundary. Look at `agent.py`: `MCPAdapter` discovers MCP tool schemas, converts them to LangChain tools, and combines them with the direct ones. Each CLI question starts a new conversation.

## Try a real public MCP server

```bash
python agent.py --public-docs --list-tools
python agent.py --public-docs
```

Ask: `Search the LangChain docs for how create_agent uses LangGraph, and summarize what you find.` This additionally connects to LangChain's public documentation MCP server at `https://docs.langchain.com/mcp` over Streamable HTTP. It only exposes its known read/search tools to this demo; the server's feedback tool is excluded. The public server's tool names and availability can change. This option adds tools beyond the five local ones and requires network access to the MCP endpoint. As with any external service, queries sent to it are visible to that service.

## Explore the code

- `direct_tools.py`: functions decorated with `@tool`; each function makes its own HTTP request.
- `weather_server.py`: three functions published through MCP; the server makes the HTTP requests.
- `agent.py`: starts the server, discovers tools, builds the agent and prints the tool trace.

Try changing the forecast days or adding another server tool. Restart the agent after changing the server so discovery picks up the new schema. To expose your own API via MCP, write a server tool that calls that API, protect any credentials and connect your agent to the server. Remote services need appropriate authentication and authorization; do not expose this demo server publicly as-is.

## Troubleshooting

- `Set OPENAI_API_KEY`: copy `.env.example` to `.env` and add your key, or export the environment variable.
- Model or authentication error: check that your key is valid and the selected model is available to your account.
- Connection errors: check internet access and the relevant provider's status; API and remote MCP availability can change.
- MCP import error: reinstall the requirements. `langchain.mcp` is currently a beta API, so dependency behavior may change.
