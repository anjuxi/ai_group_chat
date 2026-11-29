# AI Group Chat

[简体中文](readme_CN.md)

A terminal-based group-chat experiment with five AI personas and one human participant. All five AI personas use **GLM-4.5-Flash**; their backgrounds, thinking habits, and talkativeness are configured separately.

The chat room is called **无人区** (“No Man’s Land”). There is no moderator and no assigned topic. The human participant sends the first message, can interject at any time, and can leave the rest of the conversation to the AI members.

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Requests](https://img.shields.io/badge/Requests-2.x-6B7280)](https://requests.readthedocs.io/)
[![Model](https://img.shields.io/badge/Model-GLM--4.5--Flash-8B5CF6)](https://open.bigmodel.cn/)
[![Output](https://img.shields.io/badge/Output-JSON%20%2B%20HTML-4F8A8B)](chat_logs/)

> This is a local, WeChat-style simulation, not a WeChat integration. Its purpose is to observe model behavior; it does not assume that putting models in a group will automatically produce emergent intelligence.

## Project Overview

The project keeps all AI members on the same model so that differences in their replies can be compared against their persona settings rather than different model providers.

Main behaviors:

- The human participant always speaks first.
- Five AI members are selected at random using individual talkativeness weights.
- An AI member may reply, send a short burst of messages, or stay silent.
- The human participant can type and press Enter at any time to join the conversation.
- Before a visible AI reply, the model performs a private preparation pass. That preparation is not written to the chat history.
- Message cleaning removes name prefixes, thinking tags, accidental silence markers, and obvious repetition.
- Conversations use simulated timestamps and are saved as both JSON and a self-contained HTML page.

```mermaid
flowchart LR
    A[Human sends the first message] --> B[Shared chat history]
    B --> C{Next event}
    C -->|Human input| D[Insert the human message]
    C -->|AI turn| E[Select a member by weight]
    E --> F[Private preparation]
    F --> G[Reply or stay silent]
    D --> B
    G --> B
    B --> H{Limit reached, chat quiet, or Ctrl+C?}
    H -->|No| C
    H -->|Yes| I[Save JSON and HTML]
```

## Dependencies

- **Python 3.9 or later**
- **Requests 2.x**
- A **Zhipu AI API key** with access to `glm-4.5-flash`
- A terminal that supports standard input; the project is developed and tested in Windows PowerShell

There is no web framework, database, or front-end build step. The generated HTML file is static and opens directly in a browser.

## Project Structure

```text
AI_GC/
├─ ai_group_chat.py          # Entry point, personas, chat loop, and exporters
├─ .gitignore                # Local artifacts, environment files, and generated logs
├─ readme.md                 # English documentation — primary document
├─ readme_CN.md              # Chinese documentation
└─ chat_logs/
   ├─ 群聊_YYYYMMDD_HHMMSS.json
   └─ 群聊_YYYYMMDD_HHMMSS.html
```

New log files are created after each run. Existing conversations are not overwritten.

## Usage

### 1. Install the dependency

```powershell
python -m pip install requests
```

### 2. Configure access

The program reads the Zhipu AI key from the `ZHIPUAI_API_KEY` environment variable. No real key is stored in the source code.

For the current PowerShell window:

```powershell
$env:ZHIPUAI_API_KEY = "your_zhipu_api_key"
```

For macOS or Linux:

```bash
export ZHIPUAI_API_KEY="your_zhipu_api_key"
```

Set the variable in the same terminal before starting the program. The script exits with a configuration message if it is missing.

### 3. Start the group chat

```powershell
python ai_group_chat.py
```

The default display name for the human participant is `博士`. Type the first message and press Enter. After that, type another message whenever you want to interject; no input is required while the AI members are talking.

To change the maximum number of recorded messages:

```powershell
python ai_group_chat.py 60
```

The default limit is **40 messages**, including human messages. The conversation also ends after **8 consecutive silent or failed AI turns**. Press **Ctrl+C** to stop early without losing the messages already generated.

### 4. Review the conversation

Each run writes two files under `chat_logs/`:

- `群聊_YYYYMMDD_HHMMSS.json`: structured messages, model labels, timestamps, and silence counts.
- `群聊_YYYYMMDD_HHMMSS.html`: a static chat-style page that can be opened directly or shared after review.

### Common settings

| Setting | Purpose |
| --- | --- |
| `V_群名` | Chat-room name |
| `V_用户名字` | Human display name |
| `V_默认发言条数` | Default message limit |
| `V_连续沉默上限` | Consecutive silent or failed turns before stopping |
| `V_群成员` | AI personas, speaking habits, colors, and weights |
| `V_起始时间` | Starting value for simulated chat timestamps |
| `V_输出目录` | Directory for JSON and HTML logs |

Chat logs may contain personal text. Review them before publishing or sharing.

## Contributing

Contributions that improve conversational quality, input handling, record export, or reliability are welcome.

1. Fork the repository and create a focused branch.
2. Keep the current single-file structure unless a change clearly benefits from a split.
3. Follow the existing style: Chinese identifiers, statement-ending semicolons, concise comments, and plain terminal output.
4. Test the first human message, later interjections, AI silence, Ctrl+C saving, and both output formats.
5. Do not commit API keys, generated chat logs, `__pycache__`, or other local artifacts.
6. In your pull request, describe the behavior changed and list the commands or scenarios you tested.

Bug reports should include the Python version, terminal, reproduction steps, and any sanitized error output.

## Contact the Author

**谙弆悕博士（Ailan Anjuxi）**

- GitHub: [github.com/anjuxi](https://github.com/anjuxi)
- 📫 Email: [anjuxi.ME@outlook.com](mailto:anjuxi.ME@outlook.com)
- 📞 SIP: `sip:anjuxi@sip.linphone.org`

> © 2026 谙弆悕博士（Ailan Anjuxi），All rights reserved.
