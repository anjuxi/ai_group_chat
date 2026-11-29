# AI 群聊

[English](readme.md)

一个在终端里运行的群聊实验：五个 AI 角色和一位真实用户共同参与。五个 AI 角色统一使用 **GLM-4.5-Flash**，但各自的身份背景、思考习惯和话痨程度分别配置。

群名是 **「无人区」**。群里没有主持人，也不预设话题。真实用户第一个发言，之后可以随时插话，也可以只看 AI 成员继续聊。

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Requests](https://img.shields.io/badge/Requests-2.x-6B7280)](https://requests.readthedocs.io/)
[![模型](https://img.shields.io/badge/模型-GLM--4.5--Flash-8B5CF6)](https://open.bigmodel.cn/)
[![输出](https://img.shields.io/badge/输出-JSON%20%2B%20HTML-4F8A8B)](chat_logs/)

> 本项目是在本地模拟微信式群聊，不会连接真实微信。它用于观察模型在群聊中的表现，不预设“把模型拉进群就一定会出现智能涌现”的结论。

## 项目介绍

所有 AI 成员使用同一个模型，方便把回复差异与角色设定进行对照，避免混入不同模型能力差异这个变量。

主要行为：

- 真实用户必须第一个发言。
- 系统根据每个 AI 角色的话痨权重随机选择下一位发言者。
- AI 可以回复、连续发几条消息，也可以保持沉默。
- 用户随时输入内容并按回车，即可插入自己的发言。
- AI 输出可见回复前，会先进行一次私下准备；准备过程不会写入群聊记录。
- 消息清理会去掉名字前缀、思考标签、误带的沉默标记和明显重复内容。
- 聊天使用模拟时间戳，结束后同时保存 JSON 原始记录和独立 HTML 网页。

```mermaid
flowchart LR
    A[用户发送第一句] --> B[共同聊天记录]
    B --> C{下一个事件}
    C -->|用户输入| D[插入用户发言]
    C -->|AI 回合| E[按权重选择成员]
    E --> F[私下准备]
    F --> G[发言或沉默]
    D --> B
    G --> B
    B --> H{达到上限、聊天冷场或按下 Ctrl+C？}
    H -->|否| C
    H -->|是| I[保存 JSON 和 HTML]
```

## 依赖说明

- **Python 3.9 或更高版本**
- **Requests 2.x**
- 一个可使用 `glm-4.5-flash` 的**智谱 AI API 密钥**
- 支持标准输入的终端；项目在 Windows PowerShell 中开发和测试

项目不需要 Web 框架、数据库或前端构建工具。生成的 HTML 是纯静态文件，可以直接用浏览器打开。

## 项目结构

```text
AI_GC/
├─ ai_group_chat.py          # 入口、角色配置、聊天循环和记录导出
├─ .gitignore                # 本地产物、环境文件和生成记录的排除规则
├─ readme.md                 # 英文主文档
├─ readme_CN.md              # 中文文档
└─ chat_logs/
   ├─ 群聊_YYYYMMDD_HHMMSS.json
   └─ 群聊_YYYYMMDD_HHMMSS.html
```

每次运行都会生成新的记录文件，不会覆盖已有聊天。

## 使用说明

### 1. 安装依赖

```powershell
python -m pip install requests
```

### 2. 配置接口

程序从环境变量 `ZHIPUAI_API_KEY` 读取智谱 AI 密钥，源码中不保存真实密钥。

在当前 PowerShell 窗口中设置：

```powershell
$env:ZHIPUAI_API_KEY = "你的智谱_API_密钥"
```

macOS 或 Linux：

```bash
export ZHIPUAI_API_KEY="你的智谱_API_密钥"
```

请在运行程序的同一个终端中设置。未配置时，程序会给出提示并退出，不会再要求输入首条发言。

### 3. 启动群聊

```powershell
python ai_group_chat.py
```

真实用户的默认昵称是 `博士`。输入第一句话并按回车，聊天才会开始。之后可以随时输入新发言；不输入时，AI 成员会继续聊天。

需要修改记录消息数上限时：

```powershell
python ai_group_chat.py 60
```

默认最多记录 **40 条消息**，包含用户发言。如果连续出现 **8 次 AI 沉默或调用失败**，聊天也会结束。按 **Ctrl+C** 可以提前结束，并保留已经生成的消息。

### 4. 查看记录

每次运行会在 `chat_logs/` 下生成两个文件：

- `群聊_YYYYMMDD_HHMMSS.json`：包含消息内容、模型标记、时间戳和沉默统计。
- `群聊_YYYYMMDD_HHMMSS.html`：静态聊天页面，可以直接打开，检查内容后也可以分享。

### 常用配置

| 配置项 | 用途 |
| --- | --- |
| `V_群名` | 群聊名称 |
| `V_用户名字` | 真实用户的显示昵称 |
| `V_默认发言条数` | 默认消息数上限 |
| `V_连续沉默上限` | 连续沉默或失败多少次后结束 |
| `V_群成员` | AI 身份、说话习惯、颜色和发言权重 |
| `V_起始时间` | 模拟聊天时间的起点 |
| `V_输出目录` | JSON 和 HTML 的保存目录 |

聊天记录可能包含个人输入，公开或分享前请先检查。

## 贡献指南

欢迎提交有关聊天质量、输入处理、记录导出和运行稳定性的改进。

1. Fork 仓库，并创建一个聚焦单项修改的分支。
2. 除非拆分确实能改善维护，否则保留当前单文件结构。
3. 沿用现有风格：中文标识符、语句末尾分号、简短注释和朴素的终端输出。
4. 测试用户首句、中途插话、AI 沉默、Ctrl+C 保存，以及 JSON、HTML 两种输出。
5. 不要提交 API 密钥、生成的聊天记录、`__pycache__` 或其他本地产物。
6. 在 Pull Request 中说明行为变化，并列出实际测试过的命令或场景。

报告问题时，请附上 Python 版本、终端类型、复现步骤和已经脱敏的错误信息。

## 联系作者

**谙弆悕博士（Ailan Anjuxi）**

- GitHub：[github.com/anjuxi](https://github.com/anjuxi)
- 📫 邮箱：[anjuxi.ME@outlook.com](mailto:anjuxi.ME@outlook.com)
- 📞 SIP 电话：`sip:anjuxi@sip.linphone.org`

> © 2026 谙弆悕博士（Ailan Anjuxi），All rights reserved.
