"""
Authentication API endpoints.
Uses session_id-based auth (no cookies) — same pattern as ai_agent project.
"""
import logging
import uuid
from flask import Blueprint, request, jsonify
from backend.app.tools.aquagen_api_client import AquagenAPIClient
from backend.app.session_manager import get_session_manager

logger = logging.getLogger(__name__)

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Authenticate user with Aquagen API credentials.

    Request body:
        {
            "username": "user@example.com",
            "password": "password123",
            "session_id": "optional-custom-id"   // auto-generated if omitted
        }

    Returns:
        JSON with session_id, user info — no cookies used.
    """
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        password = data.get('password', '')
        session_id = data.get('session_id', '').strip()

        if not username or not password:
            return jsonify({"error": "Username and password are required"}), 400

        # Auto-generate session_id if not provided
        if not session_id:
            session_id = f"{username}_{uuid.uuid4().hex[:8]}"

        # Authenticate with Aquagen API
        client = AquagenAPIClient()

        try:
            login_response = client.login(username, password)
        except Exception as e:
            logger.error(f"Login failed for {username}: {e}")
            return jsonify({"error": "Authentication failed. Please check your credentials."}), 401

        # Save session in memory (same as ai_agent pattern)
        try:
            session_manager = get_session_manager()
            session_manager.save_session(profile=session_id, login_response=login_response)
            logger.info(f"Session saved for session_id: {session_id}")
        except Exception as e:
            logger.error(f"Failed to save session: {e}")
            return jsonify({"error": "Session creation failed"}), 500

        saved_session = session_manager.load_session(session_id)
        if not saved_session:
            return jsonify({"error": "Session creation failed"}), 500

        user_ctx = saved_session.get('context', {}).get('user', {})
        industry_ctx = saved_session.get('context', {}).get('industry', {})
        computed = saved_session.get('context', {}).get('computed', {})

        logger.info(f"User {username} logged in successfully (session: {session_id})")

        return jsonify({
            "status": "success",
            "session_id": session_id,
            # Structured context (parsed from raw response by session_manager)
            "user": {
                "username": user_ctx.get('username', username),
                "userId": user_ctx.get('userId'),
                "email": user_ctx.get('email'),
                "role": user_ctx.get('role'),
                "permissions": user_ctx.get('permissions', []),
            },
            "industry": {
                "industryId": industry_ctx.get('industryId'),
                "industryName": industry_ctx.get('industryName'),
                "sector": industry_ctx.get('sector'),
                "industryType": industry_ctx.get('industryType'),
                "timezone": industry_ctx.get('timezone'),
                "logo": industry_ctx.get('logo'),
                "startDate": industry_ctx.get('startDate'),
            },
            "computed": {
                "totalUnits": computed.get('totalUnits', 0),
                "dataScale": computed.get('dataScale'),
                "enabledServices": computed.get('enabledServices', []),
                "hasQuality": computed.get('hasQuality', False),
                "hasEnergy": computed.get('hasEnergy', False),
                "hasWater": computed.get('hasWater', False),
            },
            "units": saved_session.get('context', {}).get('units', []),
            "services": saved_session.get('context', {}).get('servicesRaw', []),
            "tokens": {
                "expiresAt": saved_session.get('tokens', {}).get('expiresAt'),
            },
            # Raw Aquagen login response — kept for downstream use
            "raw": login_response,
        }), 200

    except Exception as e:
        logger.error(f"Login error: {e}", exc_info=True)
        return jsonify({"error": "An error occurred during login"}), 500


@auth_bp.route('/logout', methods=['POST'])
def logout():
    """Logout — deletes the server-side session."""
    try:
        data = request.get_json() or {}
        session_id = data.get('session_id', '')

        if session_id:
            session_manager = get_session_manager()
            session_manager.delete_session(session_id)
            logger.info(f"Session deleted: {session_id}")

        return jsonify({"status": "success", "message": "Logged out successfully"}), 200

    except Exception as e:
        logger.error(f"Logout error: {e}", exc_info=True)
        return jsonify({"error": "An error occurred during logout"}), 500


@auth_bp.route('/validate', methods=['POST'])
def validate_session():
    """Validate a session_id is still active."""
    try:
        data = request.get_json() or {}
        session_id = data.get('session_id', '')

        if not session_id:
            return jsonify({"valid": False, "message": "session_id is required"}), 400

        session_manager = get_session_manager()
        session = session_manager.load_session(session_id)

        if not session:
            return jsonify({"valid": False, "message": "Session not found — please login"}), 404

        if session_manager.is_token_expired(session):
            return jsonify({"valid": False, "message": "Session expired — please login again"}), 401

        return jsonify({"valid": True, "session_id": session_id}), 200

    except Exception as e:
        logger.error(f"Validate session error: {e}", exc_info=True)
        return jsonify({"valid": False, "message": "Validation error"}), 500