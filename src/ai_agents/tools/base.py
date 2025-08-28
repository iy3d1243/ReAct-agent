"""BaseTool is an abstract base class for all tools that can be used by agents.

It defines the interface that all tools must implement, including methods for initialization,
execution, and metadata retrieval.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Union


class BaseTool(ABC):
    """Abstract base class for all tools that can be used by agents."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the tool with optional configuration.

        Args:
            config (dict, optional): Tool-specific configuration
        """
        self.config = config or {}

    @property
    @abstractmethod
    def name(self) -> str:
        """Returns the unique name of the tool."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Returns a description of what the tool does."""
        pass

    @abstractmethod
    def run(self, input_data: Union[str, Dict[str, Any]]) -> Dict[str, Any]:
        """
        Execute the tool's functionality.

        Args:
            input_data: Tool-specific input parameters (string or dict)

        Returns:
            dict: Tool execution results
        """
        pass

    def run_langchain_style(self, input_data: Union[str, Dict[str, Any]]) -> str:
        """
        Execute the tool with LangChain-compatible input/output handling.
        
        This method provides a standardized interface for LangChain integration,
        handling both string and dict inputs, and converting outputs to strings.
        
        Args:
            input_data: Tool input (string or dict)
            
        Returns:
            str: Tool result as a string, suitable for LangChain
        """
        try:
            # Handle both string and dict inputs
            if isinstance(input_data, str):
                # If it's a string, try to parse as JSON first, fallback to string
                try:
                    import json
                    parsed_input = json.loads(input_data)
                except (json.JSONDecodeError, ValueError):
                    # If not valid JSON, treat as string input
                    parsed_input = input_data
            else:
                parsed_input = input_data
            
            # Run the tool with parsed input
            result = self.run(parsed_input)
            
            # Convert result to string format
            if isinstance(result, dict):
                if "error" in result:
                    return f"Error: {result['error']}"
                # Convert dict to readable string
                return self._format_dict_result(result)
            else:
                return str(result)
                
        except Exception as e:
            return f"Error running {self.name}: {str(e)}"
    
    def _format_dict_result(self, result: Dict[str, Any]) -> str:
        """
        Format dictionary results into readable strings.
        
        Args:
            result: Dictionary result from tool execution
            
        Returns:
            str: Formatted string representation
        """
        try:
            # Handle common result patterns
            if "content" in result:
                return str(result["content"])
            elif "result" in result:
                return str(result["result"])
            elif "data" in result:
                return str(result["data"])
            elif "output" in result:
                return str(result["output"])
            elif "formatted_output" in result:
                return str(result["formatted_output"])
            else:
                # Generic formatting
                return str(result)
        except Exception:
            return str(result)
