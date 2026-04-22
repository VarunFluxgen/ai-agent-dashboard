"""
Energy Agent - Energy monitoring and efficiency specialist.
"""
import logging
from langchain_core.tools import tool
from app.agents.base_agent import BaseAgent
from app.tools.modal_executor import execute_code
from app.tools.aquagen_api_client import get_aquagen_client

logger = logging.getLogger(__name__)


class EnergyAgent(BaseAgent):
    """Specialized agent for energy monitoring."""

    def __init__(self):
        super().__init__(agent_name="energy", agent_type="energy_agent")

    def _setup_tools(self):
        """Setup energy specific tools."""

        @tool
        def get_energy_data(access_token: str, date1: str, date2: str = None, unit_id: str = None) -> dict:
            """
            Get energy consumption data.

            Args:
                access_token: JWT access token
                date1: Start date in DD/MM/YYYY format
                date2: End date (optional)
                unit_id: Specific device ID (optional)

            Returns:
                Energy data
            """
            try:
                client = get_aquagen_client(access_token=access_token)
                return client.get_device_data_v2(
                    date1=date1,
                    date2=date2,
                    category="ENERGY_CATEGORY",
                    unit_id=unit_id,
                    type="CUSTOM" if date2 else "DAY"
                )
            except Exception as e:
                logger.error(f"Energy data error: {e}")
                return {"error": str(e)}

        @tool
        def analyze_efficiency(access_token: str, date: str) -> dict:
            """
            Analyze energy efficiency.

            Args:
                access_token: JWT access token
                date: Date in DD/MM/YYYY format

            Returns:
                Efficiency analysis
            """
            try:
                client = get_aquagen_client(access_token=access_token)
                return client.get_device_data(date=date, category="ENERGY_CATEGORY")
            except Exception as e:
                logger.error(f"Efficiency analysis error: {e}")
                return {"error": str(e)}

        return [get_energy_data, analyze_efficiency, execute_code]
