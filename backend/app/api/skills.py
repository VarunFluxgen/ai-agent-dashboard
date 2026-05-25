"""
Skills API endpoint.
Lists available specialized agents and their capabilities.
"""
import logging
from flask import Blueprint, jsonify
from backend.app.config.agent_registry import AgentRegistry
from backend.app.config.skill_config import SKILL_METADATA

logger = logging.getLogger(__name__)

skills_bp = Blueprint('skills', __name__)


@skills_bp.route('/skills', methods=['GET'])
def list_skills():
    """
    List all available skills with metadata.

    Returns:
        JSON array of skill objects with:
        - id: Skill identifier
        - name: Human-readable name
        - description: Skill description
        - category: Skill category
        - icon: UI icon identifier
        - enabled: Whether skill is currently enabled
    """
    try:
        registry = AgentRegistry()

        skills = []
        for skill_id, metadata in SKILL_METADATA.items():
            # Check if agent is available
            try:
                agent = registry.get_agent(skill_id)
                enabled = agent is not None
            except Exception as e:
                logger.warning(f"Agent for skill {skill_id} not available: {e}")
                enabled = False

            skills.append({
                "id": skill_id,
                "name": metadata.get("name"),
                "description": metadata.get("description"),
                "category": metadata.get("category"),
                "icon": metadata.get("icon"),
                "enabled": enabled,
                "tools": metadata.get("tools", [])
            })

        return jsonify({
            "skills": skills,
            "count": len(skills)
        }), 200

    except Exception as e:
        logger.error(f"List skills error: {e}", exc_info=True)
        return jsonify({
            "error": "An error occurred listing skills"
        }), 500


@skills_bp.route('/skills/<skill_id>', methods=['GET'])
def get_skill(skill_id: str):
    """
    Get detailed information about a specific skill.

    Args:
        skill_id: Skill identifier

    Returns:
        JSON with skill details
    """
    try:
        if skill_id not in SKILL_METADATA:
            return jsonify({
                "error": f"Skill {skill_id} not found"
            }), 404

        metadata = SKILL_METADATA[skill_id]

        # Check agent availability
        registry = AgentRegistry()
        try:
            agent = registry.get_agent(skill_id)
            enabled = agent is not None
            agent_class = agent.__class__.__name__ if agent else None
        except Exception as e:
            logger.warning(f"Agent for skill {skill_id} not available: {e}")
            enabled = False
            agent_class = None

        return jsonify({
            "id": skill_id,
            "name": metadata.get("name"),
            "description": metadata.get("description"),
            "category": metadata.get("category"),
            "icon": metadata.get("icon"),
            "enabled": enabled,
            "agent": agent_class,
            "tools": metadata.get("tools", []),
            "prompt_path": metadata.get("prompt_path")
        }), 200

    except Exception as e:
        logger.error(f"Get skill error: {e}", exc_info=True)
        return jsonify({
            "error": "An error occurred retrieving skill"
        }), 500
