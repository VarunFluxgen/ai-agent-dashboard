"""
Skill Configuration and Metadata.
Defines all 8 specialized skills with their properties.
"""

SKILL_METADATA = {
    "dashboard": {
        "name": "Dashboard Overview",
        "description": "General dashboard overview, system status, and high-level analytics",
        "category": "overview",
        "icon": "dashboard",
        "agent_class": "DashboardAgent",
        "prompt_path": "prompts/dashboard_agent_prompt.md",
        "tools": ["get_dashboard_summary", "get_device_status", "execute_code"]
    },
    "water_flow": {
        "name": "Water Flow Monitoring",
        "description": "Water flow analysis, consumption tracking, and flow meter data",
        "category": "water",
        "icon": "water_drop",
        "agent_class": "WaterFlowAgent",
        "prompt_path": "prompts/water_flow_agent_prompt.md",
        "tools": ["get_flow_data", "analyze_consumption", "detect_anomalies", "execute_code"]
    },
    "water_quality": {
        "name": "Water Quality Analysis",
        "description": "Water quality parameters, pH, TDS, turbidity monitoring",
        "category": "water",
        "icon": "science",
        "agent_class": "WaterQualityAgent",
        "prompt_path": "prompts/water_quality_agent_prompt.md",
        "tools": ["get_quality_data", "analyze_parameters", "check_compliance", "execute_code"]
    },
    "energy": {
        "name": "Energy Monitoring",
        "description": "Energy consumption, power usage, and efficiency analysis",
        "category": "energy",
        "icon": "electrical_services",
        "agent_class": "EnergyAgent",
        "prompt_path": "prompts/energy_agent_prompt.md",
        "tools": ["get_energy_data", "calculate_costs", "analyze_efficiency", "execute_code"]
    },
    "alerts": {
        "name": "Alerts & Notifications",
        "description": "System alerts, threshold violations, and notification analysis",
        "category": "monitoring",
        "icon": "notifications",
        "agent_class": "AlertsAgent",
        "prompt_path": "prompts/alerts_agent_prompt.md",
        "tools": ["get_alerts", "analyze_patterns", "get_offline_devices", "execute_code"]
    },
    "water_balance": {
        "name": "Water Balance",
        "description": "Water balance calculations, input vs output analysis",
        "category": "water",
        "icon": "balance",
        "agent_class": "WaterBalanceAgent",
        "prompt_path": "prompts/water_balance_agent_prompt.md",
        "tools": ["calculate_balance", "get_inflow_outflow", "analyze_losses", "execute_code"]
    },
    "groundwater": {
        "name": "Groundwater Monitoring",
        "description": "Groundwater levels, borewell data, and water table analysis",
        "category": "water",
        "icon": "layers",
        "agent_class": "GroundwaterAgent",
        "prompt_path": "prompts/groundwater_agent_prompt.md",
        "tools": ["get_groundwater_levels", "analyze_trends", "predict_depletion", "execute_code"]
    },
    "stock": {
        "name": "Water Stock Management",
        "description": "Tank levels, storage capacity, and inventory management",
        "category": "water",
        "icon": "inventory",
        "agent_class": "StockAgent",
        "prompt_path": "prompts/stock_agent_prompt.md",
        "tools": ["get_tank_levels", "calculate_capacity", "predict_refill", "execute_code"]
    }
}


def get_skill_by_id(skill_id: str) -> dict:
    """
    Get skill metadata by ID.

    Args:
        skill_id: Skill identifier

    Returns:
        Skill metadata dictionary

    Raises:
        KeyError: If skill_id not found
    """
    return SKILL_METADATA[skill_id]


def get_all_skills() -> list:
    """
    Get all skill metadata.

    Returns:
        List of skill dictionaries
    """
    return [
        {"id": skill_id, **metadata}
        for skill_id, metadata in SKILL_METADATA.items()
    ]


def get_skills_by_category(category: str) -> list:
    """
    Get skills filtered by category.

    Args:
        category: Category name (e.g., 'water', 'energy', 'monitoring')

    Returns:
        List of skill dictionaries
    """
    return [
        {"id": skill_id, **metadata}
        for skill_id, metadata in SKILL_METADATA.items()
        if metadata.get("category") == category
    ]
