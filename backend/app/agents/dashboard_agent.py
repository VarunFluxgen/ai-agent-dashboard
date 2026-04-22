"""
Dashboard Agent - General overview and system status specialist.
"""
import logging
from langchain_core.tools import tool
from app.agents.base_agent import BaseAgent
from app.tools.modal_executor import execute_code
from app.tools.aquagen_api_client import get_aquagen_client

logger = logging.getLogger(__name__)


class DashboardAgent(BaseAgent):
    """Specialized agent for dashboard overview and system status."""

    def __init__(self):
        super().__init__(agent_name="dashboard", agent_type="dashboard_agent")

    def _setup_tools(self):
        """Setup dashboard-specific tools."""

        @tool
        def get_dashboard_summary(access_token: str) -> dict:
            """
            Get dashboard summary with device counts, consumption, and alerts.

            Args:
                access_token: JWT access token

            Returns:
                Dashboard summary data
            """
            try:
                client = get_aquagen_client(access_token=access_token)
                return client.get_dashboard_summary()
            except Exception as e:
                logger.error(f"Dashboard summary error: {e}")
                return {"error": str(e)}

        @tool
        def get_device_status(access_token: str, date: str) -> dict:
            """
            Get device status overview for a date.

            Args:
                access_token: JWT access token
                date: Date in DD/MM/YYYY format

            Returns:
                Device status data
            """
            try:
                client = get_aquagen_client(access_token=access_token)
                return client.get_device_data(date=date, type="DAY")
            except Exception as e:
                logger.error(f"Device status error: {e}")
                return {"error": str(e)}

        return [get_dashboard_summary, get_device_status, execute_code]
