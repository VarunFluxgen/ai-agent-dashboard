"""
Chat API endpoint with SSE streaming.
Routes messages to appropriate specialized agents based on skill_id.
Uses session_id-based auth (X-Session-ID header) — same pattern as ai_agent.
"""
import json
import logging
from flask import Blueprint, request, Response, stream_with_context, jsonify
from backend.app.config.agent_registry import AgentRegistry
from backend.app.session_manager import get_session_manager

logger = logging.getLogger(__name__)

chat_bp = Blueprint('chat', __name__)


def _get_session_from_request():
    """
    Extract session from X-Session-ID header or request body session_id.
    Returns (session_dict, error_response) — one will be None.
    """
    session_id = (
        request.headers.get('X-Session-ID') or
        request.args.get('session_id') or
        ''
    )
    # Also check JSON body for session_id
    if not session_id:
        try:
            body = request.get_json(silent=True) or {}
            session_id = body.get('session_id', '')
        except Exception:
            pass

    if not session_id:
        return None, (json.dumps({"error": "Unauthorized — session_id required"}), 401)

    session_manager = get_session_manager()
    sess = session_manager.load_session(session_id)
    if not sess:
        return None, (json.dumps({"error": "Unauthorized — session not found"}), 401)

    if session_manager.is_token_expired(sess):
        return None, (json.dumps({"error": "Session expired — please login again"}), 401)

    return sess, None


def generate_sse_response(agent, message: str, session_id: str, skill_id: str = None):
    """Generate Server-Sent Events stream from agent response."""
    try:
        yield f"data: {json.dumps({'type': 'start', 'agent': agent.__class__.__name__})}\n\n"

        for chunk in agent.stream(message, session_id):
            if chunk.get('type') == 'thought':
                yield f"data: {json.dumps({'type': 'thought', 'content': chunk.get('content')})}\n\n"
            elif chunk.get('type') == 'tool':
                yield f"data: {json.dumps({'type': 'tool', 'name': chunk.get('name'), 'args': chunk.get('args')})}\n\n"
            elif chunk.get('type') == 'tool_result':
                yield f"data: {json.dumps({'type': 'tool_result', 'result': chunk.get('result')})}\n\n"
            elif chunk.get('type') == 'response':
                yield f"data: {json.dumps({'type': 'response', 'content': chunk.get('content')})}\n\n"
            elif chunk.get('type') == 'error':
                yield f"data: {json.dumps({'type': 'error', 'error': chunk.get('error')})}\n\n"

        yield f"data: {json.dumps({'type': 'complete'})}\n\n"

    except Exception as e:
        logger.error(f"Agent streaming error: {e}", exc_info=True)
        yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"


@chat_bp.route('/chat/stream', methods=['POST'])
def chat_stream():
    """
    SSE streaming chat endpoint.

    Request body:
        { "message": "...", "session_id": "...", "skill_id": "..." }
    OR header:
        X-Session-ID: <session_id>
    """
    try:
        user_session, err = _get_session_from_request()
        if err:
            error_body, status = err
            return Response(error_body, status=status, mimetype='application/json')

        data = request.get_json()
        message = data.get('message')
        session_id = data.get('session_id', '')
        skill_id = data.get('skill_id')

        if not message:
            return Response(
                json.dumps({"error": "Message is required"}),
                status=400, mimetype='application/json'
            )

        registry = AgentRegistry()
        agent = registry.get_agent(skill_id) if skill_id else registry.get_default_agent()

        logger.info(f"Routing message to {agent.__class__.__name__} (skill_id={skill_id})")

        return Response(
            stream_with_context(generate_sse_response(agent, message, session_id, skill_id)),
            mimetype='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'X-Accel-Buffering': 'no',
                'Connection': 'keep-alive'
            }
        )

    except Exception as e:
        logger.error(f"Chat stream error: {e}", exc_info=True)
        return Response(
            json.dumps({"error": "An error occurred processing your message"}),
            status=500, mimetype='application/json'
        )


@chat_bp.route('/chat', methods=['POST'])
def chat():
    """Non-streaming chat endpoint."""
    try:
        user_session, err = _get_session_from_request()
        if err:
            error_body, status = err
            return Response(error_body, status=status, mimetype='application/json')

        data = request.get_json()
        message = data.get('message')
        session_id = data.get('session_id', '')
        skill_id = data.get('skill_id')

        if not message:
            return jsonify({"error": "Message is required"}), 400

        registry = AgentRegistry()
        agent = registry.get_agent(skill_id) if skill_id else registry.get_default_agent()

        logger.info(f"Processing message with {agent.__class__.__name__} (skill_id={skill_id})")

        response = agent.invoke(message, session_id)

        return jsonify({
            "response": response.get('content'),
            "agent": agent.__class__.__name__
        }), 200

    except Exception as e:
        logger.error(f"Chat error: {e}", exc_info=True)
        return jsonify({"error": "An error occurred processing your message"}), 500