# EduPath Agent 🎓

> **AI-powered personalised learning journey planner** built on Google ADK 2.0 (Agent Development Kit) — submitted for the Google Hackathon 2026.

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](https://www.python.org)
[![Google ADK](https://img.shields.io/badge/Google%20ADK-2.0-orange.svg)](https://google.github.io/adk-docs/)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-green.svg)](LICENSE)

---

## 🌟 What EduPath Does

EduPath is an intelligent education assistant that:

1. **Assesses** a student's current skill level via diagnostic quiz evaluation.
2. **Plans** a personalised learning journey aligned to curriculum standards.
3. **Curates** real free resources (YouTube playlists, Khan Academy, PDF workbooks).
4. **Safety-checks** every message for PII, prompt injection, and off-domain requests before any LLM call.
5. **Applies a human-in-the-loop review** — a teacher can approve or revise the plan before it is delivered to the student.

---

## 🏗️ Architecture

```
User Input
    │
    ▼
┌─────────────────────────┐
│  Security Checkpoint     │  ◄── PII scrub · Injection detection · Domain guard
│  (Python function node)  │
└────────────┬────────────┘
             │ PASS / SECURITY_EVENT
             ▼
┌─────────────────────────┐
│  EduPath Orchestrator    │  ◄── Gemini 2.5-Flash-Lite LlmAgent
│  (root LlmAgent)         │       delegates via AgentTool ↓
└────────────┬────────────┘
   ┌─────────┼──────────────┐
   ▼         ▼              ▼
Skill     Learning       Resource
Assessor  Planner        Curator
(MCP)     (MCP)          (MCP)
             │
             ▼
┌─────────────────────────┐
│  Teacher Review (HITL)   │  ◄── RequestInput node · APPROVE / REVISE
└────────────┬────────────┘
             │ APPROVE
             ▼
┌─────────────────────────┐
│  Finalize Plan           │  ◄── Formats & delivers final study plan
└─────────────────────────┘
```

**Workflow Engine**: ADK 2.0 `Workflow` graph with dictionary-based conditional routing.

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Agent Framework | Google ADK 2.0 (`google-adk`) |
| Model | Gemini 2.5 Flash Lite (`gemini-2.5-flash-lite`) |
| Tool Protocol | Model Context Protocol (MCP) via `MCPToolset` |
| Orchestration | ADK `Workflow` graph (multi-agent) |
| Security | Python function node (pre-LLM) + regex PII scrub |
| Human-in-the-loop | ADK `RequestInput` at `teacher_review` node |
| Runtime | Vertex AI Agent Engine (`AgentEngineApp`) |
| Package Manager | `uv` |

---

## 📦 Project Layout

```
edupath-agent/
├── app/
│   ├── agent.py              # Workflow graph, all agents & nodes
│   ├── agent_runtime_app.py  # Vertex AI AgentEngineApp wrapper
│   ├── mcp_server.py         # 5 MCP tools (assess, plan, curate …)
│   └── config.py             # Environment-driven configuration
├── tests/
│   ├── integration/
│   │   ├── test_agent.py              # Agent smoke-test (skipped: HITL)
│   │   └── test_agent_runtime_app.py  # App-level test (skipped: GCP auth)
│   └── unit/
│       └── test_dummy.py
├── Makefile                  # install / run / test / playground targets
├── pyproject.toml
└── .env                      # GEMINI_MODEL + optional API keys
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.12+
- [`uv`](https://docs.astral.sh/uv/) package manager

### 1. Install Dependencies

```bash
make install
```

### 2. Configure Environment

```bash
cp .env.example .env   # then fill in GEMINI_MODEL and any API keys
```

Required variables:

| Variable | Description |
|----------|-------------|
| `GEMINI_MODEL` | Model name, e.g. `gemini-2.5-flash-lite` |
| `GOOGLE_API_KEY` | (optional) Gemini API key if not using ADC |

### 3. Launch the Playground

```bash
make playground          # opens http://127.0.0.1:18081
```

### 4. Run Tests

```bash
make test
```

---

## 💬 Example Conversation

```
User  : I'm in Grade 7 and I struggle with fractions. Can you build me a study plan?

EduPath Orchestrator →
  Skill Assessor   : quiz scores → INTERMEDIATE, gaps: [applied fractions, division]
  Learning Planner : 4-week plan, 45 min/day, aligned to CCSS 7.NS.A.2
  Resource Curator : Khan Academy playlist, 3 YouTube videos, 1 PDF workbook

Teacher Review (HITL) →
  Teacher types: APPROVE

EduPath → 📚 Here is your personalised 4-week fractions study plan …
```

---

## 🔒 Safety & Responsible AI

- **PII Scrubbing**: Names, emails, phone numbers stripped before any LLM call.
- **Prompt Injection Guard**: Detects `ignore previous instructions` and similar patterns.
- **Domain Guard**: Off-topic requests (not education-related) return a safe refusal.
- **Audit Log**: Every security event is logged with `logging.INFO` for observability.
- **Human-in-the-loop**: Teacher must explicitly `APPROVE` or `REVISE` before plan delivery.

---

## 📄 License

Apache License 2.0 — see [LICENSE](LICENSE).
