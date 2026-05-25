"""
Insights API endpoint.
Aggregates data from AquaGen API and provides AI-powered insights.
"""
import logging
from datetime import datetime, timedelta
from flask import Blueprint, jsonify, request
from backend.app.tools.aquagen_api_client import get_aquagen_client
from backend.app.config.agent_registry import AgentRegistry
from backend.app.session_manager import get_session_manager

logger = logging.getLogger(__name__)

insights_bp = Blueprint('insights', __name__)


def _get_session_from_request():
    """
    Extract session from X-Session-ID header or session_id query param.
    Returns (session_dict, error_response) — one will be None.
    """
    session_id = (
        request.headers.get('X-Session-ID') or
        request.args.get('session_id') or
        ''
    )
    if not session_id:
        return None, (jsonify({"error": "Unauthorized — session_id required"}), 401)

    session_manager = get_session_manager()
    session = session_manager.load_session(session_id)
    if not session:
        return None, (jsonify({"error": "Unauthorized — session not found"}), 401)

    if session_manager.is_token_expired(session):
        return None, (jsonify({"error": "Session expired — please login again"}), 401)

    return session, None


@insights_bp.route('/insights', methods=['GET'])
def get_insights():
    """
    Aggregates data from AquaGen API and returns intelligent insights.

    Returns:
        JSON with aggregated insights from multiple data sources:
        - Dashboard summary (device status, consumption)
        - Recent alerts summary
        - Water quality trends
        - Energy efficiency metrics
        - System health indicators
    """
    try:
        # Check authentication via session_id
        user_session, err = _get_session_from_request()
        if err:
            return err

        access_token = user_session['tokens']['accessToken']

        # Initialize AquaGen API client
        client = get_aquagen_client(access_token=access_token)

        # Get date range - last 7 days
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)
        date_today = end_date.strftime("%d/%m/%Y")
        date_start = start_date.strftime("%d/%m/%Y")

        # Aggregate data from multiple sources
        insights_data = {
            "timestamp": end_date.isoformat(),
            "period": {
                "start": date_start,
                "end": date_today,
                "days": 7
            }
        }

        # 1. Dashboard Summary
        try:
            dashboard = client.get_dashboard_summary(jwt=access_token)
            insights_data["dashboard"] = {
                "total_devices": dashboard.get("total_devices", 0),
                "active_devices": dashboard.get("active_devices", 0),
                "offline_devices": dashboard.get("offline_devices", 0),
                "total_consumption": dashboard.get("total_consumption", 0),
                "device_status": dashboard.get("device_status", {})
            }
        except Exception as e:
            logger.warning(f"Could not fetch dashboard summary: {e}")
            insights_data["dashboard"] = None

        # 2. Recent Alerts
        try:
            alerts_response = client.get_alerts_date_range(
                start_date=date_start,
                end_date=date_today,
                alert_type="ALL",
                jwt=access_token
            )

            alerts = alerts_response.get("alerts", []) if alerts_response else []

            # Categorize alerts
            critical_alerts = [a for a in alerts if a.get("severity") == "critical"]
            warning_alerts = [a for a in alerts if a.get("severity") == "warning"]

            insights_data["alerts"] = {
                "total": len(alerts),
                "critical": len(critical_alerts),
                "warnings": len(warning_alerts),
                "recent": alerts[:5] if alerts else []  # Last 5 alerts
            }
        except Exception as e:
            logger.warning(f"Could not fetch alerts: {e}")
            insights_data["alerts"] = {"total": 0, "critical": 0, "warnings": 0, "recent": []}

        # 3. Water Balance (if available)
        try:
            water_balance = client.get_water_balance(date=date_today, jwt=access_token)
            if water_balance:
                insights_data["water_balance"] = {
                    "inflow": water_balance.get("inflow", 0),
                    "outflow": water_balance.get("outflow", 0),
                    "balance": water_balance.get("balance", 0),
                    "efficiency": water_balance.get("efficiency", 0)
                }
        except Exception as e:
            logger.warning(f"Could not fetch water balance: {e}")
            insights_data["water_balance"] = None

        # 4. Device Data Summary (latest)
        try:
            device_data = client.get_device_data_v2(
                date1=date_start,
                date2=date_today,
                category="ALL",
                unit_id="ALL",
                type="SUMMARY"
            )

            if device_data:
                insights_data["device_summary"] = {
                    "flow_rate": device_data.get("avg_flow_rate", 0),
                    "pressure": device_data.get("avg_pressure", 0),
                    "quality_score": device_data.get("quality_score", 0),
                    "energy_consumption": device_data.get("total_energy", 0)
                }
        except Exception as e:
            logger.warning(f"Could not fetch device data: {e}")
            insights_data["device_summary"] = None

        # 5. System Health Score (calculated)
        health_score = calculate_health_score(insights_data)
        insights_data["health_score"] = health_score

        # 6. Key Insights (AI-generated recommendations)
        key_insights = generate_key_insights(insights_data)
        insights_data["key_insights"] = key_insights

        return jsonify({
            "success": True,
            "data": insights_data
        }), 200

    except Exception as e:
        logger.error(f"Get insights error: {e}", exc_info=True)
        return jsonify({
            "error": "An error occurred retrieving insights",
            "details": str(e)
        }), 500


@insights_bp.route('/insights/ai-analysis', methods=['POST'])
def get_ai_analysis():
    """
    Use AI agent to provide intelligent analysis of insights data.

    Expects JSON body with:
        - query: Question or analysis request
        - context: Optional context data

    Returns:
        AI-generated analysis and recommendations
    """
    try:
        # Check authentication via session_id
        user_session, err = _get_session_from_request()
        if err:
            return err

        data = request.get_json()
        query = data.get('query', 'Provide an analysis of the current system insights')

        # Get the dashboard agent for general insights
        registry = AgentRegistry()
        agent = registry.get_agent('dashboard')

        if not agent:
            return jsonify({"error": "AI agent not available"}), 503

        # Prepare context with access token
        access_token = user_session['tokens']['accessToken']
        enhanced_query = f"{query}\n\nAccess token: {access_token}"

        # Get AI analysis
        response = agent.invoke(enhanced_query)

        return jsonify({
            "success": True,
            "analysis": response.get("output", ""),
            "thoughts": response.get("intermediate_steps", [])
        }), 200

    except Exception as e:
        logger.error(f"AI analysis error: {e}", exc_info=True)
        return jsonify({
            "error": "An error occurred during AI analysis",
            "details": str(e)
        }), 500


def calculate_health_score(insights_data: dict) -> dict:
    """
    Calculate overall system health score based on aggregated data.

    Args:
        insights_data: Aggregated insights data

    Returns:
        Health score dict with score (0-100) and status
    """
    score = 100
    factors = []

    # Factor 1: Device availability (40% weight)
    dashboard = insights_data.get("dashboard")
    if dashboard:
        total = dashboard.get("total_devices", 0)
        offline = dashboard.get("offline_devices", 0)
        if total > 0:
            availability = ((total - offline) / total) * 100
            device_score = (availability / 100) * 40
            score = min(score, 60 + device_score)
            factors.append({
                "name": "Device Availability",
                "score": availability,
                "weight": 40,
                "impact": device_score
            })

    # Factor 2: Alert severity (30% weight)
    alerts = insights_data.get("alerts", {})
    critical = alerts.get("critical", 0)
    warnings = alerts.get("warnings", 0)

    alert_penalty = min(critical * 10 + warnings * 5, 30)
    alert_score = 30 - alert_penalty
    score -= alert_penalty
    factors.append({
        "name": "Alert Status",
        "score": max(0, 100 - (critical * 10 + warnings * 5)),
        "weight": 30,
        "impact": alert_score
    })

    # Factor 3: Water balance efficiency (30% weight)
    water_balance = insights_data.get("water_balance")
    if water_balance:
        efficiency = water_balance.get("efficiency", 0)
        balance_score = (efficiency / 100) * 30
        factors.append({
            "name": "Water Efficiency",
            "score": efficiency,
            "weight": 30,
            "impact": balance_score
        })

    # Determine status
    if score >= 90:
        status = "excellent"
        color = "#4CAF50"
    elif score >= 75:
        status = "good"
        color = "#8BC34A"
    elif score >= 60:
        status = "fair"
        color = "#FF9800"
    elif score >= 40:
        status = "poor"
        color = "#FF5722"
    else:
        status = "critical"
        color = "#F44336"

    return {
        "score": round(score, 1),
        "status": status,
        "color": color,
        "factors": factors,
        "timestamp": datetime.now().isoformat()
    }


def generate_key_insights(insights_data: dict) -> list:
    """
    Generate key insights and recommendations based on data analysis.

    Args:
        insights_data: Aggregated insights data

    Returns:
        List of insight objects with type, message, and priority
    """
    insights = []

    # Insight 1: Device status
    dashboard = insights_data.get("dashboard")
    if dashboard:
        offline = dashboard.get("offline_devices", 0)
        if offline > 0:
            insights.append({
                "type": "warning",
                "category": "devices",
                "title": "Offline Devices Detected",
                "message": f"{offline} device(s) are currently offline. Check connectivity and power status.",
                "priority": "high" if offline > 3 else "medium",
                "icon": "⚠️"
            })
        else:
            insights.append({
                "type": "success",
                "category": "devices",
                "title": "All Devices Online",
                "message": "All monitored devices are operating normally.",
                "priority": "low",
                "icon": "✅"
            })

    # Insight 2: Alerts
    alerts = insights_data.get("alerts", {})
    critical = alerts.get("critical", 0)
    if critical > 0:
        insights.append({
            "type": "critical",
            "category": "alerts",
            "title": "Critical Alerts Require Attention",
            "message": f"{critical} critical alert(s) detected in the past 7 days. Immediate action required.",
            "priority": "critical",
            "icon": "🚨"
        })

    # Insight 3: Water balance
    water_balance = insights_data.get("water_balance")
    if water_balance:
        balance = water_balance.get("balance", 0)
        if balance < -1000:  # Negative balance indicates losses
            insights.append({
                "type": "warning",
                "category": "water",
                "title": "Water Loss Detected",
                "message": f"Negative water balance of {abs(balance):.0f} units. Check for leaks or inefficiencies.",
                "priority": "high",
                "icon": "💧"
            })

    # Insight 4: Consumption trends
    device_summary = insights_data.get("device_summary")
    if device_summary:
        energy = device_summary.get("energy_consumption", 0)
        if energy > 0:
            insights.append({
                "type": "info",
                "category": "energy",
                "title": "Energy Consumption",
                "message": f"Total energy consumption: {energy:.2f} kWh over the past 7 days.",
                "priority": "low",
                "icon": "⚡"
            })

    # Insight 5: Overall health
    health = insights_data.get("health_score", {})
    score = health.get("score", 0)
    status = health.get("status", "unknown")

    if status == "excellent":
        insights.append({
            "type": "success",
            "category": "health",
            "title": "System Health Excellent",
            "message": f"Overall health score: {score}/100. System is performing optimally.",
            "priority": "low",
            "icon": "🎯"
        })
    elif status in ["poor", "critical"]:
        insights.append({
            "type": "critical",
            "category": "health",
            "title": "System Health Degraded",
            "message": f"Overall health score: {score}/100. Multiple issues require immediate attention.",
            "priority": "critical",
            "icon": "⚠️"
        })

    return insights
