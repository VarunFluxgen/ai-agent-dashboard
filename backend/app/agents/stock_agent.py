"""
Stock Agent - Water stock and tank management specialist.
"""
import logging
from langchain_core.tools import tool
from app.agents.base_agent import BaseAgent
from app.tools.modal_executor import execute_code
from app.tools.aquagen_api_client import get_aquagen_client

logger = logging.getLogger(__name__)


class StockAgent(BaseAgent):
    """Specialized agent for water stock management."""

    def __init__(self):
        super().__init__(agent_name="stock", agent_type="stock_agent")

    def _setup_tools(self):
        """Setup stock specific tools."""

        @tool
        def get_tank_levels(access_token: str, date1: str, date2: str = None, unit_id: str = None) -> dict:
            """
            Get tank level data.

            Args:
                access_token: JWT access token
                date1: Start date in DD/MM/YYYY format
                date2: End date (optional)
                unit_id: Specific tank ID (optional)

            Returns:
                Tank level data
            """
            try:
                client = get_aquagen_client(access_token=access_token)
                return client.get_device_data_v2(
                    date1=date1,
                    date2=date2,
                    category="STOCK_CATEGORY",
                    unit_id=unit_id,
                    type="CUSTOM" if date2 else "DAY"
                )
            except Exception as e:
                logger.error(f"Tank levels error: {e}")
                return {"error": str(e)}

        @tool
        def calculate_capacity(access_token: str, date: str) -> dict:
            """
            Calculate tank capacity and usage.

            Args:
                access_token: JWT access token
                date: Date in DD/MM/YYYY format

            Returns:
                Capacity calculation
            """
            try:
                client = get_aquagen_client(access_token=access_token)
                return client.get_device_data(date=date, category="STOCK_CATEGORY")
            except Exception as e:
                logger.error(f"Capacity calculation error: {e}")
                return {"error": str(e)}

        return [get_tank_levels, calculate_capacity, execute_code]
