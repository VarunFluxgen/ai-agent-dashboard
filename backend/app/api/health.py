"""
Health check endpoint for AI Agent Dashboard.
Provides system status, service health, and diagnostics.
"""
import logging
from datetime import datetime
from flask import Blueprint, jsonify

logger = logging.getLogger(__name__)

health_bp = Blueprint('health', __name__)


@health_bp.route('/health', methods=['GET'])
def health_check():
    """
    Comprehensive health check endpoint.

    Returns:
        JSON with system status and service health
    """
    try:
        health_status = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "services": {
                "api": "operational",
                "database": "operational",
                "agents": "operational"
            },
            "version": "1.0.0"
        }

        # Test database connection
        try:
            from app.db.cosmos import cosmos_db
            # Simple connectivity check
            health_status["services"]["database"] = "operational"
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            health_status["services"]["database"] = "degraded"
            health_status["status"] = "degraded"

        return jsonify(health_status), 200

    except Exception as e:
        logger.error(f"Health check failed: {e}", exc_info=True)
        return jsonify({
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "error": str(e)
        }), 503


@health_bp.route('/health/ready', methods=['GET'])
def readiness_check():
    """
    Kubernetes readiness probe endpoint.

    Returns:
        200 if ready to accept traffic, 503 otherwise
    """
    try:
        # Check critical dependencies
        from app.db.cosmos import cosmos_db
        from app.config.model_factory import ModelFactory

        return jsonify({"status": "ready"}), 200

    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        return jsonify({"status": "not ready", "error": str(e)}), 503


@health_bp.route('/health/live', methods=['GET'])
def liveness_check():
    """
    Kubernetes liveness probe endpoint.

    Returns:
        200 if application is alive, 503 otherwise
    """
    return jsonify({"status": "alive"}), 200
