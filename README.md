# Prompt Templates and Constructors

Each node handler can use a prompt template and/or a prompt constructor for flexible prompt generation:

- Place prompt templates as `.tpl` files in the `src/ai_agents/agents/sales_assistant/prompts/` directory, named after the handler (e.g., `start_node.tpl`).
- Optionally, define a `handler_prompt` function (e.g., `start_node_prompt`) in your handler module. This function receives both the state and the prompt template and can return a custom prompt string.
- The system will use the prompt constructor if present, otherwise it will render the template with the state.

Example prompt template (`prompts/start_node.tpl`):

```text
You are a helpful sales assistant. Answer the following customer query:

Customer: $customer_query
```

Example prompt constructor in `handlers.py`:

```python
def start_node_prompt(state, prompt_template):
    from ai_agents.workflows.core.prompts import render_prompt
    base_prompt = render_prompt(prompt_template, state) if prompt_template else ""
    return f"[SALES PROMPT] {base_prompt}"
```

This allows you to flexibly generate prompts for each step in your workflow.

# Workflow Visualization

You can visualize your workflow YAML files as graphs using the `render_graph.py` script:

```bash
python src/ai_agents/workflows/visualizer/render_graph.py path/to/your_workflow.yaml
```

This will generate a `workflow_graph.png` file in the current directory, showing the nodes and transitions in your workflow.

# Environment Setup

Create a `.env` file in the project root with the following content:

```env
PYTHONPATH=src
OPENAI_API_KEY=your-openai-api-key-here
```

Replace `your-openai-api-key-here` with your actual OpenAI API key.

The `.env` file is required for the agent to access the OpenAI API and for correct module resolution.

# LangGraph Agents

A framework for building modular, extensible AI agents using LangGraph.

## Features

- 🤖 Build modular AI agents with clear interfaces
- 🔧 Extensible tool system
- 💾 Pluggable memory backends
- 📊 Graph-based workflow execution
- 🚀 Easy deployment options

## Quick Start

1. Install dependencies:
```bash
pip install poetry
poetry install
```

2. Set up environment variables:
```bash
cp .env.example .env
# Add your OpenAI API key to .env
```

3. Run an agent:
```bash
python -m ai_agents.execution.cli sales_assistant
```

## Project Structure

- `ai_agents/`: Main package
  - `agents/`: Agent implementations
  - `memory/`: Memory backends
  - `model/`: LLM handling
  - `tools/`: Tool implementations
  - `workflows/`: Graph definitions
  - `execution/`: Running agents
  - `deployment/`: Deployment options

## Adding New Agents

See [How to Add a New Agent](docs/how_to_add_agent.md).

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests: `pytest`
5. Submit a pull request

## License

MIT
