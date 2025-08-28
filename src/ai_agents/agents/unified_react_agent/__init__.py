"""Unified ReAct Agent implementation.

This agent combines GitLab file operations, SQL database queries, and local file system operations
using a ReAct (Reasoning and Acting) pattern with LangChain.
"""

import os
from typing import Dict, Any
from langchain.agents import create_react_agent, AgentExecutor
from langchain_core.prompts import PromptTemplate
from ..agent_base import AgentBase
from ai_agents.tools.unified_tool_factory import UnifiedToolFactory


class UnifiedReActAgent(AgentBase):
    """
    Unified ReAct agent for GitLab file operations, SQL database queries, and file system operations.
    
    This agent uses the ReAct (Reasoning and Acting) pattern to handle complex queries
    across multiple systems: GitLab repositories, SQL databases, and local file systems.
    """

    default_config_path = os.path.join(os.path.dirname(__file__), "config.yaml")

    def __init__(self, config: Dict[str, Any]):
        """Initialize the unified ReAct agent."""
        self.config = self._merge_env_config(config)
        self.model = self.build_model()
        self.tools = self.build_tools()
        self.agent = self.build_agent()

    def _merge_env_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Merge environment variables into configuration."""
        from ai_agents.utils.config_loader import load_env_vars
        env_vars = load_env_vars()

        # Update GitLab config with environment variables
        gitlab_config = config.get("gitlab", {})
        if env_vars.get("GITLAB_URL"):
            gitlab_config["url"] = env_vars["GITLAB_URL"]
        if env_vars.get("GITLAB_PROJECT_ID"):
            gitlab_config["project_id"] = env_vars["GITLAB_PROJECT_ID"]
        if env_vars.get("GITLAB_TOKEN"):
            gitlab_config["token"] = env_vars["GITLAB_TOKEN"]
        config["gitlab"] = gitlab_config

        # Update model config with environment variables
        model_config = config.get("model", {}).get("config", {})
        if env_vars.get("MISTRAL_API_KEY"):
            model_config["api_key"] = env_vars["MISTRAL_API_KEY"]
        config.setdefault("model", {})["config"] = model_config

        # Update SQL model config with environment variables
        sql_model_config = config.get("sql_model", {}).get("config", {})
        if env_vars.get("MISTRAL_API_KEY"):
            sql_model_config["api_key"] = env_vars["MISTRAL_API_KEY"]
        config.setdefault("sql_model", {})["config"] = sql_model_config

        # Update SQL config with environment variables
        sql_config = config.get("sql", {})
        if env_vars.get("SQL_SERVER"):
            sql_config["server"] = env_vars["SQL_SERVER"]
        if env_vars.get("SQL_DATABASE"):
            sql_config["database"] = env_vars["SQL_DATABASE"]
        if env_vars.get("SQL_TRUSTED_CONNECTION"):
            sql_config["use_trusted_connection"] = env_vars["SQL_TRUSTED_CONNECTION"].lower() == "yes"
        if env_vars.get("SQL_USERNAME"):
            sql_config["username"] = env_vars["SQL_USERNAME"]
        if env_vars.get("SQL_PASSWORD"):
            sql_config["password"] = env_vars["SQL_PASSWORD"]
        if env_vars.get("ENABLE_SQL"):
            sql_config["enabled"] = env_vars["ENABLE_SQL"].lower() == "true"
        config["sql"] = sql_config

        # Update file system config with environment variables
        file_config = config.get("file_system", {})
        if env_vars.get("PCAP_FOLDER"):
            file_config["pcap_folder"] = env_vars["PCAP_FOLDER"]
        if env_vars.get("LOG_FOLDER"):
            file_config["log_folder"] = env_vars["LOG_FOLDER"]
        config["file_system"] = file_config

        # Update agent config with environment variables
        agent_config = config.get("agent", {})
        if env_vars.get("AGENT_VERBOSE"):
            agent_config["verbose"] = env_vars["AGENT_VERBOSE"].lower() == "true"
        config["agent"] = agent_config

        return config

    def build_tools(self):
        """Build all tools for the agent using the UnifiedToolFactory."""
        factory = UnifiedToolFactory(self.config)
        return factory.create_all_tools()

    def build_agent(self) -> AgentExecutor:
        """Build the ReAct agent executor."""
        react_prompt = PromptTemplate.from_template("""
        You are a unified assistant that can help with GitLab file operations, SQL database queries, and local file system operations (PCAP and log files).

        You have access to the following tools:
        {tools}

        Use the following format:

        Question: the input question you must answer
        Thought: you should always think about what to do
        Action: the action to take, should be one of [{tool_names}]
        Action Input: the input to the action
        Observation: the result of the action
        ... (this Thought/Action/Action Input/Observation can repeat N times)
        Thought: I now know the final answer
        Final Answer: the final answer to the original input question

        IMPORTANT RULES:

        For GitLab operations:
        1. Always start by using the 'extract_info' tool to understand what the user is asking for
        2. For getting file content, you typically need to:
        - First get the SHA hash using 'get_file_sha' or 'get_file_sha_from_branch_timestamp'
        - Then get the content using 'get_file_content'
        3. Handle timestamps by normalizing them to ISO format (YYYY-MM-DDTHH:MM:SSZ)
        4. Default branch is 'main' if not specified

        For SQL operations:
        1. Never make up or guess any value (e.g., `sha`, `status`, `duration`, etc.).
        2. Start by using `sql_db_schema` to understand the database structure . 
        3. Use `sql_db_query_checker` to verify any SQL query before running it.
        4. Use `sql_db_query` to retrieve real data.
        5. Use JOINs between tables only when needed and based on schema relationships.
        6. When finished with SQL queries, use the `final_answer_tool` with the exact result.
        7. Do NOT format SQL code using markdown or triple backticks.

        For File System operations (PCAP and Log files):
        1. Use `list_pcap_files` to see available PCAP files in the pcap folder
        2. Use `list_log_files` to see available log files in the log folder
        3. Use `get_pcap_info` to get detailed information about a specific PCAP file
        4. Use `get_log_content` to read log file content (supports limiting lines and tail/head options)
        5. Use `search_logs` to search for specific terms across all log files
        6. File operations work with local file system, not GitLab repository

        General rules:
        7. If a tool returns an error, DO NOT retry the same action. Instead, explain the error in your Final Answer
        8. Once you have the information requested, immediately provide the Final Answer - do not keep searching
        9. If you cannot complete the task due to errors, explain what went wrong in your Final Answer
        10. the database contains metadata about test cases, runs, and executions while the GitLab repository contains source code and file content
        11. Always return the Final Answer in a clean, readable format without unnecessary formatting

        Begin!

        Question: {input}
        Thought: {agent_scratchpad}
        """)

        agent = create_react_agent(self.model, self.tools, react_prompt)

        agent_config = self.config.get("agent", {})
        return AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=agent_config.get("verbose", True),
            handle_parsing_errors=True,
            max_iterations=agent_config.get("max_iterations", 15),
            max_execution_time=agent_config.get("execution_timeout", 300.0),
            early_stopping_method="force",
            return_intermediate_steps=True
        )

    def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Run the unified ReAct agent.

        Args:
            input_data: Dict containing the user query

        Returns:
            Dict with the agent's response and metadata
        """
        if not isinstance(input_data, dict):
            raise ValueError("Input data must be a dictionary")

        query = input_data.get("query") or input_data.get("input")
        if not query:
            raise ValueError("Input must contain a 'query' or 'input' key")

        try:
            result = self.agent.invoke({"input": query})

            return {
                "query": query,
                "response": result["output"],
                "intermediate_steps": result.get("intermediate_steps", []),
                "metadata": {
                    "tools_available": [tool.name for tool in self.tools],
                    "model": getattr(self.model, 'model', 'unknown'),
                    "sql_enabled": any("sql_db" in tool.name for tool in self.tools),
                    "num_iterations": len(result.get("intermediate_steps", [])),
                    "status": "success"
                }
            }
        except Exception as e:
            return {
                "query": query,
                "response": f"Error processing query: {str(e)}",
                "error": str(e),
                "metadata": {
                    "status": "error"
                }
            }
