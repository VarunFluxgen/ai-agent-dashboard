"""
Authentication API endpoints.
Handles user login, logout, and token management with Aquagen API.
"""
import logging
from flask import Blueprint, request, jsonify, session
from app.tools.aquagen_api_client import AquagenAPIClient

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
            "loginType": "DEFAULT"  # Optional
        }

    Returns:
        JSON with authentication tokens and user context
    """
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        login_type = data.get('loginType', 'DEFAULT')

        if not username or not password:
            return jsonify({
                "error": "Username and password are required"
            }), 400

        # Authenticate with Aquagen API
        client = AquagenAPIClient()

        try:
            login_response = client.login(username, password, login_type)
        except Exception as e:
            logger.error(f"Login failed for {username}: {e}")
            return jsonify({
                "error": "Authentication failed. Please check your credentials."
            }), 401

        # Extract tokens
        access_token = login_response.get('token', '').replace('Bearer ', '')
        refresh_token = login_response.get('refreshToken', '').replace('Bearer ', '')

        # Store in Flask session
        session['user'] = {
            'username': username,
            'userId': login_response.get('userId'),
            'industryId': login_response.get('industryId'),
            'industryName': login_response.get('industryName'),
            'accessToken': access_token,
            'refreshToken': refresh_token
        }

        # Also save to Cosmos DB for persistence
        try:
            from app.db.cosmos import cosmos_db
            cosmos_db.database.get_container_client("user_sessions").upsert_item({
                "id": username,
                "userId": username,
                "sessionData": session['user'],
                "loginTimestamp": login_response.get('timestamp')
            })
        except Exception as e:
            logger.warning(f"Failed to persist session to Cosmos: {e}")

        logger.info(f"User {username} logged in successfully")

        return jsonify({
            "status": "success",
            "user": {
                "username": username,
                "userId": login_response.get('userId'),
                "industryName": login_response.get('industryName')
            }
        }), 200

    except Exception as e:
        logger.error(f"Login error: {e}", exc_info=True)
        return jsonify({
            "error": "An error occurred during login"
        }), 500


@auth_bp.route('/logout', methods=['POST'])
def logout():
    """
    Logout user and clear session.

    Returns:
        JSON confirmation
    """
    try:
        username = session.get('user', {}).get('username')
        session.clear()

        if username:
            logger.info(f"User {username} logged out")

        return jsonify({
            "status": "success",
            "message": "Logged out successfully"
        }), 200

    except Exception as e:
        logger.error(f"Logout error: {e}", exc_info=True)
        return jsonify({
            "error": "An error occurred during logout"
        }), 500


@auth_bp.route('/session', methods=['GET'])
def get_session():
    """
    Get current session information.

    Returns:
        JSON with session data or 401 if not authenticated
    """
    try:
        user = session.get('user')

        if not user:
            return jsonify({
                "authenticated": False
            }), 401

        return jsonify({
            "authenticated": True,
            "user": {
                "username": user.get('username'),
                "userId": user.get('userId'),
                "industryName": user.get('industryName')
            }
        }), 200

    except Exception as e:
        logger.error(f"Session check error: {e}", exc_info=True)
        return jsonify({
            "error": "An error occurred checking session"
        }), 500
