"""
Water Balance Agent - Water balance calculations specialist.
"""
import logging
from langchain_core.tools import tool
from app.agents.base_agent import BaseAgent
from app.tools.modal_executor import execute_code
from app.tools.aquagen_api_client import get_aquagen_client

logger = logging.getLogger(__name__)


class WaterBalanceAgent(BaseAgent):
    """Specialized agent for water balance analysis."""

    def __init__(self):
        super().__init__(agent_name="water_balance", agent_type="water_balance_agent")

    def _setup_tools(self):
        """Setup water balance specific tools."""

        @tool
        def get_water_balance(access_token: str, date: str) -> dict:
            """
            Get water balance data for a date.

            Args:
                access_token: JWT access token
                date: Date in DD/MM/YYYY format

            Returns:
                Water balance data
            """
            try:
                client = get_aquagen_client(access_token=access_token)
                return client.get_water_balance(date=date)
            except Exception as e:
                logger.error(f"Water balance error: {e}")
                return {"error": str(e)}

        @tool
        def calculate_balance(access_token: str, date1: str, date2: str = None) -> dict:
            """
            Calculate water balance (inflow vs outflow).

            Args:
                access_token: JWT access token
                date1: Start date in DD/MM/YYYY format
                date2: End date (optional)

            Returns:
                Balance calculation
            """
            try:
                client = get_aquagen_client(access_token=access_token)
                # Get inflow and outflow data
                inflow = client.get_device_data_v2(
                    date1=date1,
                    date2=date2,
                    category="SOURCE_CATEGORY"
                )
                return {"inflow": inflow}
            except Exception as e:
                logger.error(f"Balance calculation error: {e}")
                return {"error": str(e)}

        return [get_water_balance, calculate_balance, execute_code]
