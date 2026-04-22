"""
Base Agent Class.
Abstract base for all specialized agents using LangGraph ReAct pattern.
"""
import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Dict, Any, Optional
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import HumanMessage
from app.config.model_factory import ModelFactory

logger = logging.getLogger(__name__)

PROMPTS_DIR = Path(__file__).parent.parent / "prompts"


class BaseAgent(ABC):
    """
    Abstract base class for all specialized agents.

    Each agent:
    - Loads system prompt from prompts/{agent_name}_prompt.md
    - Defines domain-specific tools
    - Uses LangGraph ReAct agent for reasoning
    - Has access to execute_code tool for data analysis
    """

    def __init__(self, agent_name: str, agent_type: str = "chat"):
        """
        Initialize base agent.

        Args:
            agent_name: Name of the agent (e.g., 'dashboard', 'water_flow')
            agent_type: Agent type for model configuration
        """
        self.agent_name = agent_name
        self.agent_type = agent_type

        # Load LLM
        self.llm = ModelFactory.create_llm(agent_type=agent_type)
        logger.info(f"Initialized {self.__class__.__name__} with {agent_type} model")

        # Load system prompt
        self.system_prompt = self._load_system_prompt()

        # Setup tools (must be implemented by subclass)
        self.tools = self._setup_tools()

        # Create ReAct agent
        self.agent_executor = create_react_agent(
            self.llm,
            self.tools,
            state_modifier=self.system_prompt
        )

    def _load_system_prompt(self) -> str:
        """
        Load system prompt from markdown file.

        Returns:
            System prompt string
        """
        prompt_file = PROMPTS_DIR / f"{self.agent_name}_prompt.md"

        try:
            if prompt_file.exists():
                with open(prompt_file, 'r', encoding='utf-8') as f:
                    prompt = f.read()
                logger.info(f"Loaded system prompt for {self.agent_name} from {prompt_file}")
                return prompt
            else:
                logger.warning(f"Prompt file not found: {prompt_file}, using fallback")
                return self._get_fallback_prompt()
        except Exception as e:
            logger.error(f"Error loading system prompt for {self.agent_name}: {e}")
            return self._get_fallback_prompt()

    def _get_fallback_prompt(self) -> str:
        """
        Get fallback prompt if file not found.

        Returns:
            Minimal system prompt
        """
        return f"""You are a specialized {self.agent_name.replace('_', ' ')} agent.
Analyze data, answer questions, and provide insights about your domain.
Use the available tools to fetch and analyze data."""

    @abstractmethod
    def _setup_tools(self) -> List:
        """
        Setup agent-specific tools.

        Must be implemented by each specialized agent.

        Returns:
            List of tool functions
        """
        pass

    def invoke(self, message: str, session_id: str = "default") -> Dict[str, Any]:
        """
        Invoke agent with a message (non-streaming).

        Args:
            message: User message
            session_id: Session identifier

        Returns:
            Dict with agent response
        """
        try:
            messages = [HumanMessage(content=message)]
            config = {"configurable": {"thread_id": session_id}}

            result = self.agent_executor.invoke(
                {"messages": messages},
                config=config
            )

            # Extract final response
            final_message = result["messages"][-1]

            return {
                "content": final_message.content,
                "success": True
            }

        except Exception as e:
            logger.error(f"Agent invocation error: {e}", exc_info=True)
            return {
                "content": f"An error occurred: {str(e)}",
                "success": False
            }

    def stream(self, message: str, session_id: str = "default"):
        """
        Stream agent response with intermediate steps.

        Args:
            message: User message
            session_id: Session identifier

        Yields:
            Dict chunks with type and content
        """
        try:
            messages = [HumanMessage(content=message)]
            config = {"configurable": {"thread_id": session_id}}

            for chunk in self.agent_executor.stream(
                {"messages": messages},
                config=config
            ):
                if "agent" in chunk:
                    # Agent reasoning
                    agent_msg = chunk["agent"]["messages"][0]

                    if hasattr(agent_msg, 'tool_calls') and agent_msg.tool_calls:
                        # Tool invocation
                        for tool_call in agent_msg.tool_calls:
                            yield {
                                "type": "tool",
                                "name": tool_call.get("name"),
                                "args": tool_call.get("args")
                            }
                    else:
                        # Agent thought
                        yield {
                            "type": "thought",
                            "content": agent_msg.content
                        }

                elif "tools" in chunk:
                    # Tool result
                    tool_msg = chunk["tools"]["messages"][0]
                    yield {
                        "type": "tool_result",
                        "result": tool_msg.content
                    }

            # Send final response
            yield {
                "type": "response",
                "content": "Processing complete"
            }

        except Exception as e:
            logger.error(f"Agent streaming error: {e}", exc_info=True)
            yield {
                "type": "error",
                "error": str(e)
            }
