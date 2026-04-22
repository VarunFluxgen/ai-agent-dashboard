"""
Groundwater Agent - Groundwater levels and borewell specialist.
"""
import logging
from langchain_core.tools import tool
from app.agents.base_agent import BaseAgent
from app.tools.modal_executor import execute_code
from app.tools.aquagen_api_client import get_aquagen_client

logger = logging.getLogger(__name__)


class GroundwaterAgent(BaseAgent):
    """Specialized agent for groundwater monitoring."""

    def __init__(self):
        super().__init__(agent_name="groundwater", agent_type="groundwater_agent")

    def _setup_tools(self):
        """Setup groundwater specific tools."""

        @tool
        def get_groundwater_levels(access_token: str, date1: str, date2: str = None, unit_id: str = None) -> dict:
            """
            Get groundwater level data.

            Args:
                access_token: JWT access token
                date1: Start date in DD/MM/YYYY format
                date2: End date (optional)
                unit_id: Specific borewell ID (optional)

            Returns:
                Groundwater level data
            """
            try:
                client = get_aquagen_client(access_token=access_token)
                return client.get_device_data_v2(
                    date1=date1,
                    date2=date2,
                    category="GROUND_WATER_LEVEL",
                    unit_id=unit_id,
                    type="CUSTOM" if date2 else "DAY"
                )
            except Exception as e:
                logger.error(f"Groundwater levels error: {e}")
                return {"error": str(e)}

        @tool
        def analyze_depletion(access_token: str, date: str) -> dict:
            """
            Analyze groundwater depletion trends.

            Args:
                access_token: JWT access token
                date: Date in DD/MM/YYYY format

            Returns:
                Depletion analysis
            """
            try:
                client = get_aquagen_client(access_token=access_token)
                return client.get_device_data(date=date, category="GROUND_WATER_LEVEL")
            except Exception as e:
                logger.error(f"Depletion analysis error: {e}")
                return {"error": str(e)}

        return [get_groundwater_levels, analyze_depletion, execute_code]
