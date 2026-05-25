"""
Landing Page API endpoint.
Fetches live summary data from the Aquagen landingPage/userData endpoint
and returns a structured payload for the Dashboard's summary banner.
"""
import logging
from datetime import datetime
import requests
from flask import Blueprint, jsonify, request
from backend.app.session_manager import get_session_manager

logger = logging.getLogger(__name__)

landing_page_bp = Blueprint('landing_page', __name__)

AQUAGEN_BASE_URL = "https://prod-aquagen.azurewebsites.net"


def _get_session_from_request():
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


@landing_page_bp.route('/landing-page', methods=['GET'])
def get_landing_page_data():
    """
    Fetch live summary from Aquagen landingPage/userData and return
    structured data for the Dashboard summary banner.

    Query params (all optional):
        date  — DD/MM/YYYY  (defaults to today)
        type  — DATE | MONTH | YEAR  (defaults to DATE)
    """
    try:
        user_session, err = _get_session_from_request()
        if err:
            return err

        access_token = user_session['tokens']['accessToken']

        # Allow caller to override date/type
        today = datetime.now().strftime("%d/%m/%Y")
        date = request.args.get('date', today)
        period_type = request.args.get('type', 'DATE')

        params = {
            "date": date,
            "type": period_type,
            "pastThreeMonthsEnabled": "true",
            "summaryData": "true",
            "alertsEnabled": "true",
            "formatter": "ai",
        }

        resp = requests.get(
            f"{AQUAGEN_BASE_URL}/api/user/landingPage/userData",
            params=params,
            headers={
                "accept": "application/json",
                "Authorization": f"Bearer {access_token}",
            },
            timeout=30,
        )
        resp.raise_for_status()
        raw = resp.json()

        # Pass the raw Aquagen response through — the frontend's structureData()
        # already handles the full nested response format correctly.
        return jsonify(raw), 200

    except requests.HTTPError as e:
        logger.warning(f"Aquagen landing page HTTP error: {e}")
        return jsonify({"error": "Failed to fetch landing page data", "details": str(e)}), 502
    except Exception as e:
        logger.error(f"Landing page error: {e}", exc_info=True)
        return jsonify({"error": "Internal error", "details": str(e)}), 500


def _structure_landing_data(raw: dict, date: str) -> dict:
    """
    Flatten the Aquagen landingPage/userData response into a clean dict
    suitable for the frontend summary banner.
    """
    data = raw.get("data", {})
    summary = data.get("summaryData", {}) or {}
    si_unit = data.get("siUnit", {})
    unit_label = si_unit.get("SOURCE_CATEGORY", "m³")

    # ── Consumption ──────────────────────────────────────────────────────────
    consumption = summary.get("consumption", {}) or {}
    cons_pie = consumption.get("pieChart", {}) or {}
    cons_items = cons_pie.get("items", [])

    # ── Intake / Source ───────────────────────────────────────────────────────
    intake = summary.get("intake", {}) or {}
    intake_pie = intake.get("pieChart", {}) or {}
    intake_items = intake_pie.get("items", [])

    # ── Device Health ─────────────────────────────────────────────────────────
    device_health = summary.get("deviceHealth", {}) or {}

    # ── Groundwater ───────────────────────────────────────────────────────────
    groundwater = summary.get("groundwater", {}) or {}
    gw_units = groundwater.get("units", [])

    # ── Rain ──────────────────────────────────────────────────────────────────
    rain = summary.get("rainWater", {}) or {}

    # ── Alerts ────────────────────────────────────────────────────────────────
    alerts_raw = data.get("alerts", []) or []
    critical_alerts = [a for a in alerts_raw if a.get("alertType") == "OFFLINE" or a.get("severity") == "critical"]
    warning_alerts  = [a for a in alerts_raw if a.get("alertType") == "FLOW" or a.get("severity") == "warning"]

    # ── AI summary text (if API returned one) ────────────────────────────────
    ai_summary = data.get("aiSummary") or data.get("ai_summary") or ""

    return {
        "date": date,
        "unit": unit_label,
        "consumption": {
            "total": consumption.get("total", 0),
            "limit": consumption.get("limit"),
            "limitLabel": consumption.get("limitDisplayValue", ""),
            "proratedThreshold": consumption.get("proratedThreshold"),
            "elapsedHours": consumption.get("elapsedHours"),
            "isCurrentDay": consumption.get("isCurrentDay", False),
            "breakdown": [
                {"label": it["title"], "value": it["value"], "pct": it["percentage"]}
                for it in cons_items
            ],
        },
        "intake": {
            "total": intake.get("total", 0),
            "limit": intake.get("limit"),
            "limitLabel": intake.get("limitDisplayValue", ""),
            "proratedThreshold": intake.get("partialDayThreshold"),
            "elapsedHours": intake.get("elapsedHours"),
            "isCurrentDay": intake.get("isCurrentDay", False),
            "breakdown": [
                {"label": it["title"], "value": it["value"], "pct": it["percentage"]}
                for it in intake_items
            ],
        },
        "deviceHealth": {
            "uptimePercentage": device_health.get("uptimePercentage", 0),
        },
        "groundwater": {
            "avgLevel": groundwater.get("avgLevel"),
            "units": [
                {
                    "name": u.get("unitName"),
                    "level": u.get("level"),
                    "previousLevel": u.get("previousLevel"),
                    "change": u.get("changeInLevel", 0),
                    "status": u.get("status"),
                }
                for u in gw_units
            ],
        },
        "rainfall": {
            "total": rain.get("total", 0),
        },
        "alerts": {
            "total": len(alerts_raw),
            "critical": len(critical_alerts),
            "warnings": len(warning_alerts),
            "recent": alerts_raw[:5],
        },
        "aiSummary": ai_summary,
    }
