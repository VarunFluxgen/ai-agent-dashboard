"""
Water Quality Agent - Water quality parameters and compliance specialist.
"""
import logging
from langchain_core.tools import tool
from app.agents.base_agent import BaseAgent
from app.tools.modal_executor import execute_code
from app.tools.aquagen_api_client import get_aquagen_client

logger = logging.getLogger(__name__)


class WaterQualityAgent(BaseAgent):
    """Specialized agent for water quality analysis."""

    def __init__(self):
        super().__init__(agent_name="water_quality", agent_type="water_quality_agent")

    def _setup_tools(self):
        """Setup water quality specific tools."""

        @tool
        def get_quality_data(access_token: str, date1: str, date2: str = None, unit_id: str = None) -> dict:
            """
            Get water quality data.

            Args:
                access_token: JWT access token
                date1: Start date in DD/MM/YYYY format
                date2: End date (optional)
                unit_id: Specific device ID (optional)

            Returns:
                Water quality data
            """
            try:
                client = get_aquagen_client(access_token=access_token)
                return client.get_device_data_v2(
                    date1=date1,
                    date2=date2,
                    category="QUALITY_CATEGORY",
                    unit_id=unit_id,
                    type="CUSTOM" if date2 else "DAY"
                )
            except Exception as e:
                logger.error(f"Quality data error: {e}")
                return {"error": str(e)}

        @tool
        def check_compliance(access_token: str, date: str) -> dict:
            """
            Check water quality compliance with standards.

            Args:
                access_token: JWT access token
                date: Date in DD/MM/YYYY format

            Returns:
                Compliance status
            """
            try:
                client = get_aquagen_client(access_token=access_token)
                return client.get_device_data(date=date, category="QUALITY_CATEGORY")
            except Exception as e:
                logger.error(f"Compliance check error: {e}")
                return {"error": str(e)}

        return [get_quality_data, check_compliance, execute_code]
