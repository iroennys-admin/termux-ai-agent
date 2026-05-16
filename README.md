# 🤖 TermuxAI - AI Coding Agent for Termux

<div align="center">

**Multi-Provider AI Agent with Cuba Proxy Support**

[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue)](https://python.org)
[![Termux](https://img.shields.io/badge/Termux-Supported-green)](https://termux.dev)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

## ✨ Features

- 🧠 **Multi-Provider AI Chat** — NVIDIA NIM, OpenRouter, Grok (xAI), Mistral AI
- 🔄 **Easy Model Switching** — Browse and select models from any provider
- 🌐 **Cuba Proxy Support** — Configurable base URLs for restricted regions
- 💬 **Streaming Responses** — Real-time token streaming for fast feedback
- 📝 **Code-Focused** — Optimized system prompts for coding assistance
- 💾 **Session Management** — Save and load chat sessions
- 📤 **Chat Export** — Export conversations to Markdown
- 🎨 **Beautiful Terminal UI** — Colored output with ANSI support
- 📦 **Zero Dependencies** — Pure Python, uses only standard library
- 📱 **Termux Optimized** — Designed for Android/Termux environment

## 📋 Requirements

- **Python 3.8+** (included in Termux)
- **Termux** (Android) or any Linux terminal
- **API Key** for at least one provider

## 🚀 Quick Install (Termux)

### One-line install:

```bash
pkg update && pkg install -y python git && git clone https://github.com/iroennys-admin/termux-ai-agent.git ~/termux-ai-agent && cd ~/termux-ai-agent && bash install.sh
```

### Manual install:

```bash
# 1. Install dependencies
pkg update && pkg install -y python git

# 2. Clone the repository
git clone https://github.com/iroennys-admin/termux-ai-agent.git
cd termux-ai-agent

# 3. Run the installer
bash install.sh

# 4. Start TermuxAI
tai
```

### Without cloning (direct download):

```bash
# Download just the main script
mkdir -p ~/termux-ai
curl -sL https://raw.githubusercontent.com/iroennys-admin/termux-ai-agent/main/termux_ai.py -o ~/termux-ai/termux_ai.py
python3 ~/termux-ai/termux_ai.py
```

## 🎮 Usage

### Starting TermuxAI:

```bash
tai
# or
python3 ~/termux-ai/termux_ai.py
```

### Basic Chat:

Simply type your message and press Enter:

```
[NVI:llama-3.3-70b]> How do I read a file in Python?
```

### Multi-line Input:

Type `%%` to enter multi-line mode, then `%%` again to submit:

```
[NVI:llama-3.3-70b]> %%
... def hello():
...     print("Hello World")
... %%
```

## ⌨️ Commands

### Provider & Model Management

| Command | Description |
|---------|-------------|
| `/provider [name]` | Switch provider (nvidia, openrouter, grok, mistral) |
| `/model [name]` | Select model interactively or by name |
| `/models` | List available models for current provider |
| `/fetchmodels` | Refresh model list from API |
| `/providers` | Show all providers and their status |

### Configuration

| Command | Description |
|---------|-------------|
| `/setkey <provider> <key>` | Set API key for a provider |
| `/setbaseurl <provider> <url>` | Set custom base URL (proxy) |
| `/proxy [on\|off]` | Toggle proxy mode |
| `/stream [on\|off]` | Toggle streaming responses |
| `/system [prompt]` | View or change system prompt |
| `/temp [0.0-2.0]` | Change temperature |

### Sessions

| Command | Description |
|---------|-------------|
| `/save [name]` | Save current session |
| `/load [name]` | Load a saved session |
| `/sessions` | List saved sessions |
| `/clear` | Clear chat history |

### Utilities

| Command | Description |
|---------|-------------|
| `/status` | Show current configuration |
| `/export [file]` | Export chat to Markdown |
| `/copy` | Copy last response to clipboard (Termux) |
| `/help` | Show help |
| `/quit` | Exit TermuxAI |

## 🌐 Cuba Proxy Setup

If you're in Cuba or another region with restricted internet access, you can configure custom base URLs:

### Method 1: Custom Proxy URLs

```bash
# Inside TermuxAI, use /setbaseurl to set a proxy
/setbaseurl openrouter https://your-proxy.workers.dev/api/v1
/setbaseurl nvidia https://your-proxy.workers.dev/nvidia/v1
/setbaseurl grok https://your-proxy.workers.dev/xai/v1
/setbaseurl mistral https://your-proxy.workers.dev/mistral/v1
```

### Method 2: Cloudflare Workers Proxy

Create a Cloudflare Worker that proxies API requests:

```javascript
// Cloudflare Worker: api-proxy
export default {
  async fetch(request) {
    const url = new URL(request.url);
    const path = url.pathname;
    
    let targetUrl;
    if (path.startsWith('/openrouter')) {
      targetUrl = 'https://openrouter.ai/api/v1' + path.replace('/openrouter', '');
    } else if (path.startsWith('/nvidia')) {
      targetUrl = 'https://integrate.api.nvidia.com/v1' + path.replace('/nvidia', '');
    } else if (path.startsWith('/xai')) {
      targetUrl = 'https://api.x.ai/v1' + path.replace('/xai', '');
    } else if (path.startsWith('/mistral')) {
      targetUrl = 'https://api.mistral.ai/v1' + path.replace('/mistral', '');
    } else {
      return new Response('Unknown provider', { status: 400 });
    }
    
    const newRequest = new Request(targetUrl + url.search, {
      method: request.method,
      headers: request.headers,
      body: request.body,
    });
    
    return fetch(newRequest);
  }
}
```

### Method 3: SSH Tunnel

```bash
# On a VPS with unrestricted access
ssh -D 8080 user@your-vps-ip

# In Termux, set environment variables
export https_proxy=socks5://127.0.0.1:8080
tai
```

## 🔑 API Providers

### NVIDIA NIM
- **Base URL**: `https://integrate.api.nvidia.com/v1`
- **Get API Key**: https://build.nvidia.com/
- **Popular Models**: Llama 3.3 70B, Llama 4 Maverick, DeepSeek V4, Qwen3 Coder 480B

### OpenRouter
- **Base URL**: `https://openrouter.ai/api/v1`
- **Get API Key**: https://openrouter.ai/keys
- **Popular Models**: DeepSeek V4 Flash (free!), Claude Sonnet, GPT-5.5 Pro, Gemini Flash
- **Note**: Has free models available (marked with `:free`)

### Grok (xAI)
- **Base URL**: `https://api.x.ai/v1`
- **Get API Key**: https://console.x.ai/
- **Popular Models**: Grok 3, Grok 4.3

### Mistral AI
- **Base URL**: `https://api.mistral.ai/v1`
- **Get API Key**: https://console.mistral.ai/
- **Popular Models**: Codestral, Devstral, Mistral Large, Magistral Medium

## 📁 File Structure

```
~/.termux-ai/
├── config.json          # Configuration and API keys
├── chat_history.json    # Chat history
└── sessions/            # Saved sessions
    ├── coding.json
    └── debug.json

~/termux-ai/
├── termux_ai.py         # Main agent script
├── install.sh           # Installation script
├── uninstall.sh         # Uninstallation script
└── README.md            # This file
```

## 🔧 Advanced Configuration

### Custom System Prompt

```
/system You are an expert Python developer. Always provide type hints and docstrings.
```

### Temperature Control

- **0.0** — Deterministic, precise answers
- **0.7** — Balanced (default)
- **1.5** — Creative, varied responses

```
/temp 0.3
```

### Config File Location

`~/.termux-ai/config.json`

```json
{
  "api_keys": {
    "nvidia": "nvapi-...",
    "openrouter": "sk-or-...",
    "grok": "gsk_...",
    "mistral": "..."
  },
  "current_provider": "openrouter",
  "current_model": "deepseek/deepseek-v4-flash:free",
  "temperature": 0.7,
  "streaming": true,
  "use_proxy": true,
  "system_prompt": "..."
}
```

## 🛡️ Security Notes

- API keys are stored locally in `~/.termux-ai/config.json`
- **Never share your config.json file**
- Rotate your API keys if they've been exposed
- Use `unset HISTFILE` before entering sensitive commands in bash

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

MIT License — See [LICENSE](LICENSE) for details.

---

<div align="center">
Made with ❤️ for the Termux community
</div>
