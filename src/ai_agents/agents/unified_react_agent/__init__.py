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
import yaml 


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
        
        with open("C:\\Users\\iyed\\Desktop\\total\\src\\ai_agents\\agents\\unified_react_agent\\config.yaml","r") as f :
            sys_template=yaml.safe_load(f)["system_prompt"]
        
        react_prompt = PromptTemplate.from_template(sys_template)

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
