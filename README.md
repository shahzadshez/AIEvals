# AI Evals

A small Python project for experimenting with evaluation of tool-using agents. The current example is a customer-support refund agent built with LangChain and LangGraph. Its behavior can be evaluated with DeepEval's `TaskCompletionMetric` against a small set of example conversations.

> **Project status:** This is an experimental prototype. The refund records are hard-coded sample data, and issuing a refund ticket currently returns a message rather than creating a ticket in an external system. The project is not connected to a real store or payment provider.

## What it demonstrates

- A LangChain agent that can call Python tools to look up purchase records, check purchase dates, calculate refund amounts, and issue a sample refund ticket.
- Structured agent responses containing an answer and a flag indicating whether the conversation should continue.
- A DeepEval dataset containing sample inputs, expected outcomes, and expected tool calls.
- A task-completion evaluation that records agent traces and metric results.

## Project layout

```text
.
├── Agent/
│   ├── agent.py       # Agent construction and interactive conversation function
│   ├── tools.py       # Purchase lookup and refund tools
│   ├── data.py        # In-memory sample purchase records
│   ├── models.py      # Gemini chat model setup
│   ├── objects.py     # Structured response and tool input schemas
│   └── prompts.py     # Agent instructions
├── src/agent_eval/
│   ├── dataset.py             # DeepEval evaluation examples
│   ├── model.py               # Gemini model used by the evaluator
│   └── task_completions.py    # Runs agent and task-completion evaluations
├── pyproject.toml
└── uv.lock
```

## Requirements

- Python 3.13 or newer
- [`uv`](https://docs.astral.sh/uv/) for installing the locked project dependencies
- A Google Gemini API key for the agent and evaluation model

## Setup

From the repository root, install the dependencies:

```bash
uv sync
```

Create a `.env` file in the repository root and provide your Gemini API key:

```dotenv
GEMINI_API_KEY=your_api_key_here
```

The agent model can be selected with `GEMINI_MODEL`. It defaults to `gemini-3.5-flash-lite`:

```dotenv
GEMINI_MODEL=gemini-3.5-flash-lite
```

Keep `.env` private; it is excluded from Git. Do not commit API keys.

## Run the agent interactively

`run_coversation()` (spelling as defined in the source) starts a terminal conversation. The source's `__main__` block currently leaves that function call commented out, so invoke it explicitly from the `Agent` directory:

```powershell
Set-Location Agent
uv run python -c "from agent import run_coversation; run_coversation()"
```

The agent keeps conversation state in memory for the duration of the process. It prints tool calls and the agent's structured answer. Its sample tools use the records in `Agent/data.py`; they do not contact an external database or issue an actual refund.

## Run the evaluation

From the repository root:

```bash
uv run python -m src.agent_eval.task_completions
```

The evaluation iterates through the examples in `src/agent_eval/dataset.py`, invokes the refund agent, and scores task completion using DeepEval and the configured Gemini evaluator. It also configures DeepEval to write results to an `eval_results/` directory relative to the working directory. Evaluation requires a valid API key and makes model API calls, which may incur usage charges.

The dataset currently contains two active examples. They are illustrative and may need to be updated as the agent's policy, sample data, or expected tool behavior changes. The result file under `src/agent_eval/eval_results/` is a recorded run, not a guarantee of future model output.

## Current limitations

- Purchase records are in-memory examples, not a persistent or authoritative store.
- Refund eligibility and ticket issuance are an educational demonstration, not production financial operations.
- The instructions mention defect verification, receipts, and other checks, but the sample data and tools do not implement every real-world verification workflow.
- The evaluator uses an LLM metric, so scores and explanations can vary between runs.
- The package script declared in `pyproject.toml` is only a placeholder at present; use the commands above to run the agent or evaluation.

## Development notes

- Dependency versions are managed in `pyproject.toml` and pinned in `uv.lock`.
- Add or edit evaluation cases in `src/agent_eval/dataset.py`.
- Agent behavior is primarily defined in `Agent/prompts.py`; the available actions are implemented in `Agent/tools.py`.
- Logs are written to `agents.log` in the current working directory.
