# dify-plugin-ainestra

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](./LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab.svg)](./pyproject.toml)

Official-schema **Dify Model Provider Plugin** for **[Ainestra Cloud](https://ainestracloud.com/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra)** — enabling Dify Chatflows, Workflows, and Agents to access **Claude (`claude-fable-5`, `claude-opus-4-8`), GPT (`gpt-5.6-sol`, `gpt-5.6-luna`, `gpt-5.6-terra`), DeepSeek (`deepseek-v4-pro`), GLM (`glm-5.2`), and Kimi (`kimi-k3`)** behind one API key.

> **Live Pricing & Coding Agent Handbook**: [https://athrunchen.github.io/ai-api-pricing-and-coding-agent-handbook/](https://athrunchen.github.io/ai-api-pricing-and-coding-agent-handbook/)  
> **MCP & Agent Gateway Field Guide**: [https://athrunchen.github.io/mcp-and-agent-gateway-field-guide/](https://athrunchen.github.io/mcp-and-agent-gateway-field-guide/)  
> **API Documentation**: [docs.ainestracloud.com](https://docs.ainestracloud.com/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra)

---

## Predefined Flagship Models Included

| Model ID | Context Window | Supported Features |
| --- | :---: | --- |
| `claude-fable-5` | 200K | Agent Thought, Tool Call, Multi/Stream Tool Call, Vision, Structured Output |
| `claude-opus-4-8` | 200K | Agent Thought, Tool Call, Multi/Stream Tool Call, Vision, Structured Output |
| `gpt-5.6-sol` | 256K | Agent Thought, Tool Call, Multi/Stream Tool Call, Vision, Structured Output |
| `gpt-5.6-luna` | 256K | Agent Thought, Tool Call, Multi/Stream Tool Call, Vision, Structured Output |
| `gpt-5.6-terra` | 128K | Tool Call, Multi/Stream Tool Call, Vision, Structured Output |
| `deepseek-v4-pro` | 128K | Agent Thought, Tool Call, Multi/Stream Tool Call, Structured Output |
| `glm-5.2` | 128K | Tool Call, Multi/Stream Tool Call, Structured Output |
| `kimi-k3` | 256K | Agent Thought, Tool Call, Multi/Stream Tool Call, Structured Output |

---

## Two Ways to Use Ainestra Cloud in Dify

### Option 1: Install as a Dify Plugin (`.difypkg` / GitHub)

Package with the official Dify Plugin CLI and upload in **Dify → Plugins → Install from Local Package**:

```bash
git clone https://github.com/AthrunChen/dify-plugin-ainestra.git
dify plugin package ./dify-plugin-ainestra
```

### Option 2: Zero-Install Built-In OpenAI-API-Compatible Setup (30 Seconds)

In **Dify → Settings → Model Providers → OpenAI-API-compatible → Add Model**:
- **API Endpoint URL**: `https://api.ainestracloud.com/v1`
- **API Key**: Your key from [Ainestra Cloud](https://ainestracloud.com/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra)
- **Model Name**: Any live model (e.g. `deepseek-v4-pro`, `claude-fable-5`, `gpt-5.6-sol`, `glm-5.2`, `kimi-k3`)

---

## 中文快速接入说明

1. **方式一（Dify 插件包）**：克隆本仓库并使用官方 `dify plugin package` 打包上传，即可一键获得全部 8 款预置旗舰模型与中文凭据表单。
2. **方式二（免装插件 30 秒直连）**：在 Dify「设置 → 模型供应商 → OpenAI-API-compatible」中填入 API Endpoint `https://api.ainestracloud.com/v1` 与您的 Ainestra Cloud API Key 即可使用。
3. **本地离线单测**：
   ```bash
   python3 -m unittest discover -s tests -v
   ```

---

## Related Open-Source Ecosystem

- [comfyui-ainestra-nodes](https://github.com/AthrunChen/comfyui-ainestra-nodes) — ComfyUI multimodal custom nodes
- [n8n-nodes-ainestra](https://github.com/AthrunChen/n8n-nodes-ainestra) — n8n community node & 5 workflow JSON templates
- [ainestra-multimodal-mcp](https://github.com/AthrunChen/ainestra-multimodal-mcp) — Multimodal MCP server (indexed on TensorBlock MCP Index)
- [ai-api-pricing-and-coding-agent-handbook](https://github.com/AthrunChen/ai-api-pricing-and-coding-agent-handbook) — Live AI API pricing & Coding Agent troubleshooting mirror
