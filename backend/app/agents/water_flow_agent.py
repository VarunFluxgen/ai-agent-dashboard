"""
Water Flow Agent - Water flow monitoring and consumption analysis specialist.
"""
import logging
from langchain_core.tools import tool
from app.agents.base_agent import BaseAgent
from app.tools.modal_executor import execute_code
from app.tools.aquagen_api_client import get_aquagen_client
from app.tools.data_analyzer import detect_anomalies

logger = logging.getLogger(__name__)


class WaterFlowAgent(BaseAgent):
    """Specialized agent for water flow monitoring."""

    def __init__(self):
        super().__init__(agent_name="water_flow", agent_type="water_flow_agent")

    def _setup_tools(self):
        """Setup water flow specific tools."""

        @tool
        def get_flow_data(access_token: str, date1: str, date2: str = None, unit_id: str = None) -> dict:
            """
            Get water flow data for date range.

            Args:
                access_token: JWT access token
                date1: Start date in DD/MM/YYYY format
                date2: End date (optional)
                unit_id: Specific device ID (optional)

            Returns:
                Water flow data
            """
            try:
                client = get_aquagen_client(access_token=access_token)
                return client.get_device_data_v2(
                    date1=date1,
                    date2=date2,
                    category="SOURCE_CATEGORY",
                    unit_id=unit_id,
                    type="CUSTOM" if date2 else "DAY"
                )
            except Exception as e:
                logger.error(f"Flow data error: {e}")
                return {"error": str(e)}

        @tool
        def analyze_consumption(access_token: str, date: str) -> dict:
            """
            Analyze water consumption patterns.

            Args:
                access_token: JWT access token
                date: Date in DD/MM/YYYY format

            Returns:
                Consumption analysis
            """
            try:
                client = get_aquagen_client(access_token=access_token)
                data = client.get_device_data(date=date, category="SOURCE_CATEGORY")
                # Add analytics logic here
                return data
            except Exception as e:
                logger.error(f"Consumption analysis error: {e}")
                return {"error": str(e)}

        return [get_flow_data, analyze_consumption, execute_code]
