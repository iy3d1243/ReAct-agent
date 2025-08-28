"""UnifiedToolFactory for creating and configuring tools for AI agents.

This factory creates tools from the ToolRegistry and configures them with
the appropriate configuration for the agent.
"""

from typing import Dict, Any, List, Optional
from langchain_core.tools import Tool
from .tool_registry import ToolRegistry


class UnifiedToolFactory:
    """Factory for creating unified tools for AI agents."""

    def __init__(self, config: Dict[str, Any]):
        """Initialize the factory with agent configuration.
        
        Args:
            config: Agent configuration dictionary
        """
        self.config = config

    def create_gitlab_tools(self) -> List[Tool]:
        """Create GitLab-related tools."""
        tools = []
        
        try:
            # Get tool classes from registry
            sha_tool_cls = ToolRegistry.get_tool("get_file_sha")
            content_tool_cls = ToolRegistry.get_tool("get_file_content")
            timestamp_tool_cls = ToolRegistry.get_tool("get_file_sha_from_branch_timestamp")
            info_tool_cls = ToolRegistry.get_tool("extract_info")
            
            # Create tool instances with configuration
            sha_tool = sha_tool_cls({"gitlab": self.config.get("gitlab", {})})
            content_tool = content_tool_cls({"gitlab": self.config.get("gitlab", {})})
            timestamp_tool = timestamp_tool_cls({"gitlab": self.config.get("gitlab", {})})
            info_tool = info_tool_cls({})
            
            # Create LangChain Tool wrappers - now much simpler!
            tools.extend([
                Tool(
                    name="get_file_sha",
                    description="Get SHA hash of a file at a specific commit reference. Input should be JSON with 'commit_ref' and 'file_path' keys.",
                    func=sha_tool.run_langchain_style
                ),
                Tool(
                    name="get_file_sha_from_branch_timestamp",
                    description="Get SHA hash of a file from latest commit on branch before a specific timestamp. Input should be JSON with 'branch', 'timestamp', and 'file_path' keys.",
                    func=timestamp_tool.run_langchain_style
                ),
                Tool(
                    name="get_file_content",
                    description="Get file content using SHA hash. Input should be JSON with 'file_sha' key.",
                    func=content_tool.run_langchain_style
                ),
                Tool(
                    name="extract_info",
                    description="Extract structured information (file paths, branches, timestamps, etc.) from user query. Input should be the user query string.",
                    func=info_tool.run_langchain_style
                )
            ])
            
        except KeyError as e:
            print(f"Warning: Could not create GitLab tools: {e}")
        
        return tools

    def create_file_tools(self) -> List[Tool]:
        """Create file system tools."""
        tools = []
        
        try:
            pcap_list_tool_cls = ToolRegistry.get_tool("list_pcap_files")
            log_list_tool_cls = ToolRegistry.get_tool("list_log_files")
            pcap_info_tool_cls = ToolRegistry.get_tool("get_pcap_info")
            log_content_tool_cls = ToolRegistry.get_tool("get_log_content")
            log_search_tool_cls = ToolRegistry.get_tool("search_logs")
            
            # Create tool instances with configuration
            file_config = {
                "pcap_folder": self.config.get("file_system", {}).get("pcap_folder", "pcap"),
                "log_folder": self.config.get("file_system", {}).get("log_folder", "logs")
            }
            
            pcap_list_tool = pcap_list_tool_cls({"file_system": file_config})
            log_list_tool = log_list_tool_cls({"file_system": file_config})
            pcap_info_tool = pcap_info_tool_cls({"file_system": file_config})
            log_content_tool = log_content_tool_cls({"file_system": file_config})
            log_search_tool = log_search_tool_cls({"file_system": file_config})
            
            # Create LangChain Tool wrappers - now much simpler!
            tools.extend([
                Tool(
                    name="list_pcap_files",
                    description="List PCAP files in the configured folder. Input should be a file pattern (e.g., '*.pcap', '*.pcapng').",
                    func=pcap_list_tool.run_langchain_style
                ),
                Tool(
                    name="list_log_files",
                    description="List log files in the configured folder. Input should be a file pattern (e.g., '*.log', '*.txt').",
                    func=log_list_tool.run_langchain_style
                ),
                Tool(
                    name="get_pcap_info",
                    description="Get detailed information about a specific PCAP file. Input should be the filename.",
                    func=pcap_info_tool.run_langchain_style
                ),
                Tool(
                    name="get_log_content",
                    description="Get content from a log file. Input should be JSON with 'filename' and optional 'max_lines', 'tail' keys, or just the filename.",
                    func=log_content_tool.run_langchain_style
                ),
                Tool(
                    name="search_logs",
                    description="Search for a term across all log files. Input should be JSON with 'search_term' and optional 'max_results' keys, or just the search term.",
                    func=log_search_tool.run_langchain_style
                )
            ])
            
        except KeyError as e:
            print(f"Warning: Could not create file tools: {e}")
        
        return tools

    def create_sql_tools(self) -> List[Tool]:
        """Create SQL database tools."""
        tools = []
        
        # Check if SQL is enabled
        sql_config = self.config.get("sql", {})
        if not sql_config.get("enabled", False):
            return tools
        
        try:
            from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
            from langchain_community.utilities import SQLDatabase
            import urllib.parse
            
            # Build database connection
            connection_string = self._build_connection_string(sql_config)
            params = urllib.parse.quote_plus(connection_string)
            
            db = SQLDatabase.from_uri(
                f"mssql+pyodbc:///?odbc_connect={params}",
                include_tables=sql_config.get("tables", ["execution", "testcase", "run"])
            )
            
            # Get SQL model
            sql_model = self._build_sql_model()
            
            # Create SQL toolkit
            sql_toolkit = SQLDatabaseToolkit(db=db, llm=sql_model)
            sql_tools = sql_toolkit.get_tools()
            
            # Create wrapped SQL tools - simplified wrapping
            for tool in sql_tools:
                if tool.name in ["sql_db_schema", "sql_db_query", "sql_db_query_checker"]:
                    # Create a simple wrapper that handles quoted inputs
                    def create_sql_wrapper(original_tool):
                        def wrapper(input_str: str) -> str:
                            try:
                                # Clean quoted inputs
                                cleaned_input = input_str.strip()
                                if (cleaned_input.startswith('"') and cleaned_input.endswith('"')) or \
                                   (cleaned_input.startswith("'") and cleaned_input.endswith("'")):
                                    cleaned_input = cleaned_input[1:-1]
                                return original_tool._run(cleaned_input)
                            except Exception as e:
                                return f"Error executing {original_tool.name}: {str(e)}"
                        return wrapper
                    
                    wrapped_tool = Tool(
                        name=tool.name,
                        description=tool.description,
                        func=create_sql_wrapper(tool)
                    )
                    tools.append(wrapped_tool)
                else:
                    tools.append(tool)
                    
        except Exception as e:
            print(f"Warning: Could not create SQL tools: {e}")
        
        return tools

    def create_utility_tools(self) -> List[Tool]:
        """Create utility tools."""
        tools = []
        
        try:
            final_answer_tool_cls = ToolRegistry.get_tool("final_answer_tool")
            final_answer_tool = final_answer_tool_cls({})
            
            tools.append(Tool(
                name="final_answer_tool",
                func=final_answer_tool.run_langchain_style,
                description="Use this tool to provide the final answer to the user and stop.",
                return_direct=True
            ))
            
        except KeyError as e:
            print(f"Warning: Could not create utility tools: {e}")
        
        return tools

    def _build_connection_string(self, sql_config: Dict[str, Any]) -> str:
        """Build SQL Server connection string from configuration."""
        server = sql_config.get("server", "localhost")
        database = sql_config.get("database", "STAGE")
        use_trusted = sql_config.get("use_trusted_connection", True)
        
        if use_trusted:
            return (
                f"DRIVER={{ODBC Driver 17 for SQL Server}};"
                f"SERVER={server};"
                f"DATABASE={database};"
                f"Trusted_Connection=yes;"
            )
        else:
            username = sql_config.get("username", "")
            password = sql_config.get("password", "")
            return (
                f"DRIVER={{ODBC Driver 17 for SQL Server}};"
                f"SERVER={server};"
                f"DATABASE={database};"
                f"UID={username};"
                f"PWD={password};"
            )

    def _build_sql_model(self):
        """Build a separate model for SQL operations."""
        sql_model_cfg = self.config.get("sql_model", {})
        if not sql_model_cfg:
            return None  # Will use main model as fallback
        
        try:
            from ai_agents.model.loader import ModelLoader
            from ai_agents.utils.config_loader import load_env_vars
            
            config_dict = dict(sql_model_cfg.get("config", {}))
            if "api_key" not in config_dict:
                env_vars = load_env_vars()
                if env_vars.get("MISTRAL_API_KEY"):
                    config_dict["api_key"] = env_vars["MISTRAL_API_KEY"]
            
            return ModelLoader.load_model(
                model_type=sql_model_cfg.get("type", "mistral-chat"),
                model_id=sql_model_cfg.get("model_id", "mistral-large-latest"),
                config=config_dict,
            )
        except Exception as e:
            print(f"Warning: Could not build SQL model: {e}")
            return None

    def create_all_tools(self) -> List[Tool]:
        """Create all available tools."""
        tools = []
        
        # Add GitLab tools
        tools.extend(self.create_gitlab_tools())
        
        # Add File System tools
        tools.extend(self.create_file_tools())
        
        # Add SQL tools if database is available
        tools.extend(self.create_sql_tools())
        
        # Add utility tools
        tools.extend(self.create_utility_tools())
        
        return tools

