"""
Alerts Agent - Alerts and notifications analysis specialist.
"""
import logging
from langchain_core.tools import tool
from app.agents.base_agent import BaseAgent
from app.tools.modal_executor import execute_code
from app.tools.aquagen_api_client import get_aquagen_client

logger = logging.getLogger(__name__)


class AlertsAgent(BaseAgent):
    """Specialized agent for alerts analysis."""

    def __init__(self):
        super().__init__(agent_name="alerts", agent_type="alerts_agent")

    def _setup_tools(self):
        """Setup alerts specific tools."""

        @tool
        def get_alerts(access_token: str, date: str) -> dict:
            """
            Get alerts for a specific date.

            Args:
                access_token: JWT access token
                date: Date in DD/MM/YYYY format

            Returns:
                Alerts data
            """
            try:
                client = get_aquagen_client(access_token=access_token)
                return client.get_alerts(date=date)
            except Exception as e:
                logger.error(f"Get alerts error: {e}")
                return {"error": str(e)}

        @tool
        def get_alerts_range(access_token: str, start_date: str, end_date: str, alert_type: str = None) -> dict:
            """
            Get alerts for a date range.

            Args:
                access_token: JWT access token
                start_date: Start date in DD/MM/YYYY format
                end_date: End date in DD/MM/YYYY format
                alert_type: Optional filter (offline, general)

            Returns:
                Alerts data
            """
            try:
                client = get_aquagen_client(access_token=access_token)
                return client.get_alerts_date_range(
                    start_date=start_date,
                    end_date=end_date,
                    alert_type=alert_type
                )
            except Exception as e:
                logger.error(f"Get alerts range error: {e}")
                return {"error": str(e)}

        @tool
        def get_offline_devices(access_token: str, date: str) -> dict:
            """
            Get currently offline devices.

            Args:
                access_token: JWT access token
                date: Date in DD/MM/YYYY format

            Returns:
                Offline devices data
            """
            try:
                client = get_aquagen_client(access_token=access_token)
                alerts = client.get_alerts(date=date)
                # Extract offline devices logic
                return alerts.get('offlineAlerts', {})
            except Exception as e:
                logger.error(f"Offline devices error: {e}")
                return {"error": str(e)}

        return [get_alerts, get_alerts_range, get_offline_devices, execute_code]
