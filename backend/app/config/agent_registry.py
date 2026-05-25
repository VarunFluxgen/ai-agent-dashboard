"""
Central Agent Registry.
Manages all 8 specialized agents with skill-based routing.
"""
import logging
from typing import Dict, Optional
from backend.app.config.skill_config import SKILL_METADATA

logger = logging.getLogger(__name__)


class AgentRegistry:
    """
    Singleton registry for all specialized agents.
    Provides skill-based routing and lazy agent initialization.
    """

    _instance = None
    _agents: Dict[str, any] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(AgentRegistry, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        """Initialize agent registry."""
        logger.info("Initializing Agent Registry")
        self._agents = {}

    def get_agent(self, skill_id: str):
        """
        Get agent for a specific skill.

        Args:
            skill_id: Skill identifier (e.g., 'dashboard', 'water_flow')

        Returns:
            Agent instance

        Raises:
            ValueError: If skill_id is unknown
        """
        if skill_id not in SKILL_METADATA:
            raise ValueError(f"Unknown skill_id: {skill_id}")

        # Lazy initialization
        if skill_id not in self._agents:
            self._agents[skill_id] = self._create_agent(skill_id)

        return self._agents[skill_id]

    def _create_agent(self, skill_id: str):
        """
        Create agent instance for a skill.

        Args:
            skill_id: Skill identifier

        Returns:
            Agent instance
        """
        metadata = SKILL_METADATA[skill_id]
        agent_class_name = metadata.get("agent_class")

        # Import agent dynamically
        try:
            if agent_class_name == "DashboardAgent":
                from backend.app.agents.dashboard_agent import DashboardAgent
                return DashboardAgent()
            elif agent_class_name == "WaterFlowAgent":
                from app.agents.water_flow_agent import WaterFlowAgent
                return WaterFlowAgent()
            elif agent_class_name == "WaterQualityAgent":
                from app.agents.water_quality_agent import WaterQualityAgent
                return WaterQualityAgent()
            elif agent_class_name == "EnergyAgent":
                from app.agents.energy_agent import EnergyAgent
                return EnergyAgent()
            elif agent_class_name == "AlertsAgent":
                from app.agents.alerts_agent import AlertsAgent
                return AlertsAgent()
            elif agent_class_name == "WaterBalanceAgent":
                from app.agents.water_balance_agent import WaterBalanceAgent
                return WaterBalanceAgent()
            elif agent_class_name == "GroundwaterAgent":
                from app.agents.groundwater_agent import GroundwaterAgent
                return GroundwaterAgent()
            elif agent_class_name == "StockAgent":
                from app.agents.stock_agent import StockAgent
                return StockAgent()
            else:
                raise ValueError(f"Unknown agent class: {agent_class_name}")

        except Exception as e:
            logger.error(f"Failed to create agent for {skill_id}: {e}", exc_info=True)
            raise

    def get_default_agent(self):
        """
        Get default agent (Dashboard agent).

        Returns:
            Dashboard agent instance
        """
        return self.get_agent("dashboard")

    def list_skills(self) -> list:
        """
        List all available skills.

        Returns:
            List of skill metadata dictionaries
        """
        return [
            {
                "id": skill_id,
                "name": metadata.get("name"),
                "description": metadata.get("description"),
                "category": metadata.get("category")
            }
            for skill_id, metadata in SKILL_METADATA.items()
        ]
