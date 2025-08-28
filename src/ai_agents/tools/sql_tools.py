"""SQL database tools for querying SQL Server databases.

This module provides tools for interacting with SQL databases,
including schema inspection, query execution, and query validation.
"""

import urllib.parse
from typing import Dict, Any, Optional, Union
from .base import BaseTool


class SQLDatabaseError(Exception):
    """Custom exception for SQL database errors"""
    pass


class SQLSchemaTool(BaseTool):
    """Tool for getting database schema information."""

    @property
    def name(self) -> str:
        return "sql_db_schema"

    @property
    def description(self) -> str:
        return "Get database schema information for specified tables. Input should be table name or empty for all tables."

    def run(self, input_data: Union[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Get database schema information.
        
        Args:
            input_data: String (table name) or Dict with optional 'table_name' key
                
        Returns:
            Dict with schema information
        """
        try:
            # Handle both string and dict inputs
            if isinstance(input_data, str):
                table_name = input_data.strip().strip("'\"")
            else:
                table_name = input_data.get('table_name', '')
            
            # Get database connection
            db = self._get_database_connection()
            if not db:
                return {"error": "Database connection not available"}
            
            # Use the database's get_table_info method
            if table_name:
                schema_info = db.get_table_info([table_name])
            else:
                # Get info for all configured tables
                sql_config = self._build_sql_config()
                tables = sql_config.get('tables', ['execution', 'testcase', 'run'])
                schema_info = db.get_table_info(tables)
            
            return {
                "schema": schema_info,
                "table_name": table_name or "all_tables"
            }
            
        except Exception as e:
            return {"error": f"Failed to get schema: {str(e)}"}
    
    def _get_database_connection(self):
        """Get database connection from configuration."""
        try:
            from langchain_community.utilities import SQLDatabase
            
            sql_config = self._build_sql_config()
            connection_string = self._build_connection_string(sql_config)
            tables = sql_config.get('tables', ['execution', 'testcase', 'run'])
            
            if not connection_string:
                return None
            
            params = urllib.parse.quote_plus(connection_string)
            return SQLDatabase.from_uri(
                f"mssql+pyodbc:///?odbc_connect={params}",
                include_tables=tables
            )
        except Exception:
            return None

    def _build_sql_config(self) -> Dict[str, Any]:
        """Build SQL configuration from individual parameters."""
        try:
            from ai_agents.utils.config_loader import load_env_vars
            
            # Start with config from tool initialization
            sql_config = self.config.get('sql', {})
            
            # Override with environment variables
            env_vars = load_env_vars()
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
            
            return sql_config
        except Exception:
            return {}

    def _build_connection_string(self, sql_config: Dict[str, Any]) -> str:
        """Build SQL Server connection string from configuration."""
        server = sql_config.get('server', 'localhost')
        database = sql_config.get('database', 'STAGE')
        use_trusted = sql_config.get('use_trusted_connection', True)
        
        if use_trusted:
            return (
                f"DRIVER={{ODBC Driver 17 for SQL Server}};"
                f"SERVER={server};"
                f"DATABASE={database};"
                f"Trusted_Connection=yes;"
            )
        else:
            username = sql_config.get('username', '')
            password = sql_config.get('password', '')
            return (
                f"DRIVER={{ODBC Driver 17 for SQL Server}};"
                f"SERVER={server};"
                f"DATABASE={database};"
                f"UID={username};"
                f"PWD={password};"
            )


class SQLQueryTool(BaseTool):
    """Tool for executing SQL queries."""

    @property
    def name(self) -> str:
        return "sql_db_query"

    @property
    def description(self) -> str:
        return "Execute SQL queries against the database. Input should be a SQL query string."

    def run(self, input_data: Union[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Execute SQL query.
        
        Args:
            input_data: String (SQL query) or Dict with 'query' key containing SQL query
                
        Returns:
            Dict with query results
        """
        try:
            # Handle both string and dict inputs
            if isinstance(input_data, str):
                query = input_data.strip()
                if (query.startswith('"') and query.endswith('"')) or \
                   (query.startswith("'") and query.endswith("'")):
                    query = query[1:-1]
            else:
                query = input_data.get('query', '')
            
            if not query.strip():
                return {"error": "SQL query cannot be empty"}
            
            # Get database connection
            db = self._get_database_connection()
            if not db:
                return {"error": "Database connection not available"}
            
            # Execute the query
            result = db.run(query)
            
            return {
                "query": query,
                "result": result,
                "status": "success"
            }
            
        except Exception as e:
            return {"error": f"Failed to execute query: {str(e)}"}
    
    def _get_database_connection(self):
        """Get database connection from configuration."""
        try:
            from langchain_community.utilities import SQLDatabase
            
            sql_config = self._build_sql_config()
            connection_string = self._build_connection_string(sql_config)
            tables = sql_config.get('tables', ['execution', 'testcase', 'run'])
            
            if not connection_string:
                return None
            
            params = urllib.parse.quote_plus(connection_string)
            return SQLDatabase.from_uri(
                f"mssql+pyodbc:///?odbc_connect={params}",
                include_tables=tables
            )
        except Exception:
            return None

    def _build_sql_config(self) -> Dict[str, Any]:
        """Build SQL configuration from individual parameters."""
        try:
            from ai_agents.utils.config_loader import load_env_vars
            
            # Start with config from tool initialization
            sql_config = self.config.get('sql', {})
            
            # Override with environment variables
            env_vars = load_env_vars()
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
            
            return sql_config
        except Exception:
            return {}

    def _build_connection_string(self, sql_config: Dict[str, Any]) -> str:
        """Build SQL Server connection string from configuration."""
        server = sql_config.get('server', 'localhost')
        database = sql_config.get('database', 'STAGE')
        use_trusted = sql_config.get('use_trusted_connection', True)
        
        if use_trusted:
            return (
                f"DRIVER={{ODBC Driver 17 for SQL Server}};"
                f"SERVER={server};"
                f"DATABASE={database};"
                f"Trusted_Connection=yes;"
            )
        else:
            username = sql_config.get('username', '')
            password = sql_config.get('password', '')
            return (
                f"DRIVER={{ODBC Driver 17 for SQL Server}};"
                f"SERVER={server};"
                f"DATABASE={database};"
                f"UID={username};"
                f"PWD={password};"
            )


class SQLCheckerTool(BaseTool):
    """Tool for validating SQL queries before execution."""

    @property
    def name(self) -> str:
        return "sql_db_query_checker"

    @property
    def description(self) -> str:
        return "Validate SQL queries before execution. Input should be a SQL query string."

    def run(self, input_data: Union[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Validate SQL query.
        
        Args:
            input_data: String (SQL query) or Dict with 'query' key containing SQL query
                
        Returns:
            Dict with validation results
        """
        try:
            # Handle both string and dict inputs
            if isinstance(input_data, str):
                query = input_data.strip()
                if (query.startswith('"') and query.endswith('"')) or \
                   (query.startswith("'") and query.endswith("'")):
                    query = query[1:-1]
            else:
                query = input_data.get('query', '')
            
            if not query.strip():
                return {"error": "SQL query cannot be empty"}
            
            # Get database connection
            db = self._get_database_connection()
            if not db:
                return {"error": "Database connection not available"}
            
            # Basic validation - check if query is safe
            query_lower = query.lower().strip()
            
            # Check for dangerous operations
            dangerous_keywords = ['drop', 'delete', 'truncate', 'alter', 'create', 'insert', 'update']
            for keyword in dangerous_keywords:
                if query_lower.startswith(keyword):
                    return {
                        "query": query,
                        "valid": False,
                        "error": f"Query contains potentially dangerous operation: {keyword.upper()}"
                    }
            
            # Check if it's a SELECT query
            if not query_lower.startswith('select'):
                return {
                    "query": query,
                    "valid": False,
                    "error": "Only SELECT queries are allowed"
                }
            
            # Try to validate syntax by preparing the query
            try:
                # This is a basic check - in production you might want more sophisticated validation
                db.run(f"SET NOEXEC ON; {query}; SET NOEXEC OFF;")
                return {
                    "query": query,
                    "valid": True,
                    "message": "Query syntax is valid"
                }
            except Exception as e:
                return {
                    "query": query,
                    "valid": False,
                    "error": f"Query syntax error: {str(e)}"
                }
            
        except Exception as e:
            return {"error": f"Failed to validate query: {str(e)}"}
    
    def _get_database_connection(self):
        """Get database connection from configuration."""
        try:
            from langchain_community.utilities import SQLDatabase
            
            sql_config = self._build_sql_config()
            connection_string = self._build_connection_string(sql_config)
            tables = sql_config.get('tables', ['execution', 'testcase', 'run'])
            
            if not connection_string:
                return None
            
            params = urllib.parse.quote_plus(connection_string)
            return SQLDatabase.from_uri(
                f"mssql+pyodbc:///?odbc_connect={params}",
                include_tables=tables
            )
        except Exception:
            return None

    def _build_sql_config(self) -> Dict[str, Any]:
        """Build SQL configuration from individual parameters."""
        try:
            from ai_agents.utils.config_loader import load_env_vars
            
            # Start with config from tool initialization
            sql_config = self.config.get('sql', {})
            
            # Override with environment variables
            env_vars = load_env_vars()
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
            
            return sql_config
        except Exception:
            return {}

    def _build_connection_string(self, sql_config: Dict[str, Any]) -> str:
        """Build SQL Server connection string from configuration."""
        server = sql_config.get('server', 'localhost')
        database = sql_config.get('database', 'STAGE')
        use_trusted = sql_config.get('use_trusted_connection', True)
        
        if use_trusted:
            return (
                f"DRIVER={{ODBC Driver 17 for SQL Server}};"
                f"SERVER={server};"
                f"DATABASE={database};"
                f"Trusted_Connection=yes;"
            )
        else:
            username = sql_config.get('username', '')
            password = sql_config.get('password', '')
            return (
                f"DRIVER={{ODBC Driver 17 for SQL Server}};"
                f"SERVER={server};"
                f"DATABASE={database};"
                f"UID={username};"
                f"PWD={password};"
            )
