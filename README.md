# Claude CLI Chat

A modern command-line interface for conversing with Claude. This project demonstrates current best practices for building applications with the Anthropic API, including streaming, tool use, extended thinking, and async patterns.

## Features

- **Streaming Responses** - Real-time character-by-character output
- **Rich Terminal UI** - Markdown rendering, syntax highlighting, and formatted panels
- **System Prompts** - Customize Claude's behavior and persona
- **Token Usage Tracking** - Monitor input/output tokens for each exchange
- **Conversation Persistence** - Save and load conversations
- **Tool Use** - Working example of function calling with Claude
- **Extended Thinking** - Enable Claude's step-by-step reasoning
- **Async Support** - Modern async/await patterns for integration

## Quick Start

### Prerequisites

- Python 3.10+
- An [Anthropic API key](https://console.anthropic.com/)

### Installation

```bash
# Clone the repository
git clone <repo-url>
cd claude-cli

# Install dependencies
pip install -r requirements.txt

# Configure your API key
echo "ANTHROPIC_API_KEY=your_key_here" > .env
```

### Basic Usage

```bash
# Standard chat with streaming
python main.py

# With a system prompt
python main.py --system "You are a helpful coding assistant. Be concise."

# Tool use mode (weather + calculator)
python main.py --tools

# Extended thinking mode
python main.py --thinking

# Async mode
python main.py --async
```

## Chat Modes

### Standard Mode (default)

Interactive chat with streaming responses rendered as markdown:

```bash
python main.py
```

Features:
- Real-time streaming output
- Markdown formatting
- Token usage display after each response

### Tool Use Mode

Demonstrates Claude's function calling capabilities with two example tools:

```bash
python main.py --tools
```

Available tools:
- `get_weather` - Simulated weather lookup for any location
- `calculate` - Mathematical expression evaluator

Try: *"What's the weather in Tokyo?"* or *"Calculate sqrt(144) * 3"*

### Extended Thinking Mode

Enables Claude to show its reasoning process before responding:

```bash
python main.py --thinking
python main.py --thinking --thinking-budget 20000  # More thinking tokens
```

Ideal for:
- Complex reasoning problems
- Math and logic puzzles
- Multi-step analysis

### Async Mode

Uses Python's async/await for non-blocking API calls:

```bash
python main.py --async
```

Useful as a reference for integrating Claude into async applications.

## Commands

While chatting, you can use these commands:

| Command | Description |
|---------|-------------|
| `exit` | End the conversation |
| `save` | Save conversation to `conversations/` |
| `clear` | Clear conversation history |

## CLI Options

```
python main.py --help

Options:
  -m, --model MODEL          Model to use (default: claude-sonnet-4-20250514)
  -s, --system PROMPT        System prompt for the conversation
  -t, --tools                Enable tool use mode
  -T, --thinking             Enable extended thinking mode
      --thinking-budget N    Token budget for thinking (default: 10000)
  -a, --async                Run in async mode
  -l, --load FILE            Load a saved conversation
      --list                 List saved conversations
```

## Configuration

### Environment Variables

Create a `.env` file:

```bash
# Required
ANTHROPIC_API_KEY=sk-ant-...

# Optional
MODEL=claude-sonnet-4-20250514
SYSTEM_PROMPT="You are a helpful assistant."
```

### Conversation Storage

Conversations are saved as JSON in the `conversations/` directory:

```bash
# List saved conversations
python main.py --list

# Load a previous conversation
python main.py --load conversations/conversation_20250228_143022.json
```

## Examples

### Custom Assistant Persona

```bash
python main.py --system "You are a senior Python developer. Review code thoroughly, suggest improvements, and explain your reasoning. Use markdown for code blocks."
```

### Research Assistant with Thinking

```bash
python main.py --thinking --system "You are a research assistant. Think through problems carefully before answering."
```

### Quick Q&A Mode

```bash
python main.py --system "Be extremely concise. One sentence answers when possible."
```

## Code Structure

```
main.py
├── Tool Definitions      # Example tools for function calling
├── Conversation Mgmt     # Save/load/list conversations
├── Display Helpers       # Rich terminal formatting
├── Chat Modes
│   ├── chat_standard()   # Streaming chat
│   ├── chat_with_tools() # Function calling demo
│   ├── chat_with_thinking()  # Extended thinking
│   └── chat_async()      # Async/await pattern
└── main()                # CLI argument parsing
```

## Extending This Project

### Adding New Tools

Add tool definitions to the `TOOLS` list and implement handlers in `execute_tool()`:

```python
TOOLS.append({
    "name": "search_web",
    "description": "Search the web for information",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search query"}
        },
        "required": ["query"]
    }
})

def execute_tool(name: str, args: dict) -> str:
    if name == "search_web":
        # Call your search API
        return json.dumps({"results": [...]})
```

### Integrating into Web Apps

The async mode demonstrates patterns useful for web frameworks:

```python
from main import chat_async

# In FastAPI/Starlette
@app.websocket("/chat")
async def websocket_chat(websocket):
    # Adapt chat_async for WebSocket streaming
    ...
```

### Adding Multimodal Support

Claude supports image inputs. Extend the message format:

```python
messages.append({
    "role": "user",
    "content": [
        {"type": "text", "text": "What's in this image?"},
        {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": "image/jpeg",
                "data": base64_image_data
            }
        }
    ]
})
```

## Best Practices

1. **Always stream** - Better UX than waiting for complete responses
2. **Handle errors gracefully** - The code removes failed messages from history
3. **Show token usage** - Helps users understand API costs
4. **Use system prompts** - Customize behavior without prompt injection
5. **Save conversations** - Enable users to continue later

## Requirements

- `anthropic>=0.40.0` - Official Anthropic Python SDK
- `python-dotenv>=1.0.0` - Environment variable management
- `rich>=13.0.0` - Rich terminal formatting

## License

MIT License - see [LICENSE](LICENSE) for details.
