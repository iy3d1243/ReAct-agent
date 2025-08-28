"""Utility tools for AI agents.

This module provides utility tools that support agent operations,
including final answer formatting and other helper functions.
"""

from typing import Dict, Any, List, Union
from .base import BaseTool


class FinalAnswerTool(BaseTool):
    """Tool to format final output, handling list or string input."""

    @property
    def name(self) -> str:
        return "final_answer_tool"

    @property
    def description(self) -> str:
        return "Use this tool to provide the final answer to the user and stop."

    def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Format final output, handling list or string input.
        
        Args:
            input_data: Dict with 'input' key containing the data to format
                
        Returns:
            Dict with formatted output
        """
        try:
            input_value = input_data.get('input', '')
            
            if isinstance(input_value, list):
                output_lines = []
                for row in input_value:
                    line = " | ".join(str(cell) for cell in row)
                    output_lines.append(line)
                output = "\n".join(output_lines)
            elif isinstance(input_value, str):
                cleaned = []
                for line in input_value.strip().splitlines():
                    line = line.strip()
                    if line.startswith("|") and "|" in line:
                        parts = [cell.strip() for cell in line.split("|") if cell.strip()]
                        if parts:
                            cleaned.append(" | ".join(parts))
                    elif line:
                        cleaned.append(line)
                output = "\n".join(cleaned)
            else:
                output = str(input_value)

            return {
                "formatted_output": output,
                "input_type": type(input_value).__name__,
                "status": "success"
            }
            
        except Exception as e:
            return {"error": f"Failed to format final answer: {str(e)}"}

    def run_langchain_style(self, input_data: Union[str, Dict[str, Any]]) -> str:
        """
        Override the base method to handle string inputs properly for this tool.
        
        Args:
            input_data: String (output to format) or Dict with 'input' key
            
        Returns:
            str: Formatted result string
        """
        try:
            # Handle both string and dict inputs
            if isinstance(input_data, str):
                # If it's a string, treat it as the input directly
                parsed_input = {"input": input_data}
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


class InfoExtractionTool(BaseTool):
    """Tool to extract structured information from user queries."""

    @property
    def name(self) -> str:
        return "extract_info"

    @property
    def description(self) -> str:
        return "Extract structured information (file paths, branches, timestamps, etc.) from user query. Input should be the user query string."

    def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract information from user query using regex patterns.
        
        Args:
            input_data: Dict with 'query' key containing the user query
                
        Returns:
            Dict with extracted information
        """
        import re
        
        try:
            query = input_data.get('query', '')
            if not query:
                return {"error": "Query cannot be empty"}
            
            patterns = {
                'sha': r'([a-f0-9]{40}|[a-f0-9]{7,})',  # SHA hash (full or short)
                'branch': r'(?:branch|on|from)\s+([a-zA-Z0-9_\-\/]+)',
                'timestamp': r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z?|\d{4}-\d{2}-\d{2}|\d{2}\/\d{2}\/\d{4})',
                'file_path': r'(?:file|path)\s+([a-zA-Z0-9_\-\/\.]+)|([a-zA-Z0-9_\-\/\.]+\.[a-zA-Z]+)',
                'commit_ref': r'(?:commit|ref)\s+([a-zA-Z0-9_\-\/]+)',
            }

            extracted = {}

            for key, pattern in patterns.items():
                match = re.search(pattern, query, re.IGNORECASE)
                if match:
                    extracted[key] = match.group(1) if match.group(1) else match.group(2)

            # Try to infer file path from common extensions if not explicitly found
            if 'file_path' not in extracted:
                file_extensions = r'([a-zA-Z0-9_\-\/]+\.(?:py|js|json|md|txt|yml|yaml|xml|html|css|java|cpp|c|h))'
                match = re.search(file_extensions, query, re.IGNORECASE)
                if match:
                    extracted['file_path'] = match.group(1)

            # Determine intent
            query_lower = query.lower()
            if any(word in query_lower for word in ['content', 'show', 'read', 'display', 'what', 'contains']):
                extracted['intent'] = 'get_content'
            elif any(word in query_lower for word in ['sha', 'hash', 'id']):
                extracted['intent'] = 'get_sha'
            elif 'file_path' in extracted:
                extracted['intent'] = 'get_content'  # Default to content if file path found
            else:
                extracted['intent'] = 'unknown'

            return {
                "extracted_info": extracted,
                "original_query": query,
                "status": "success"
            }
            
        except Exception as e:
            return {"error": f"Failed to extract info: {str(e)}"}
