"""
Chat API endpoint with SSE streaming.
Routes messages to appropriate specialized agents based on skill_id.
"""
import json
import logging
from flask import Blueprint, request, Response, stream_with_context, session
from app.config.agent_registry import AgentRegistry

logger = logging.getLogger(__name__)

chat_bp = Blueprint('chat', __name__)


def generate_sse_response(agent, message: str, session_id: str, skill_id: str = None):
    """
    Generate Server-Sent Events stream from agent response.

    Args:
        agent: Agent instance to invoke
        message: User message
        session_id: Session identifier
        skill_id: Optional skill identifier for routing

    Yields:
        SSE formatted events
    """
    try:
        # Send start event
        yield f"data: {json.dumps({'type': 'start', 'agent': agent.__class__.__name__})}\n\n"

        # Invoke agent with streaming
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

        # Send completion event
        yield f"data: {json.dumps({'type': 'complete'})}\n\n"

    except Exception as e:
        logger.error(f"Agent streaming error: {e}", exc_info=True)
        yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"


@chat_bp.route('/chat/stream', methods=['POST'])
def chat_stream():
    """
    SSE streaming chat endpoint with agent routing.

    Request body:
        {
            "message": "User message",
            "session_id": "session_identifier",
            "skill_id": "optional_skill_id"
        }

    Returns:
        SSE stream of agent responses
    """
    try:
        # Check authentication
        user = session.get('user')
        if not user:
            return Response(
                json.dumps({"error": "Unauthorized"}),
                status=401,
                mimetype='application/json'
            )

        data = request.get_json()
        message = data.get('message')
        session_id = data.get('session_id', user.get('userId'))
        skill_id = data.get('skill_id')

        if not message:
            return Response(
                json.dumps({"error": "Message is required"}),
                status=400,
                mimetype='application/json'
            )

        # Get appropriate agent based on skill_id
        registry = AgentRegistry()
        agent = registry.get_agent(skill_id) if skill_id else registry.get_default_agent()

        logger.info(f"Routing message to {agent.__class__.__name__} (skill_id={skill_id})")

        # Return SSE stream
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
            status=500,
            mimetype='application/json'
        )


@chat_bp.route('/chat', methods=['POST'])
def chat():
    """
    Non-streaming chat endpoint (for compatibility).

    Request body:
        {
            "message": "User message",
            "session_id": "session_identifier",
            "skill_id": "optional_skill_id"
        }

    Returns:
        JSON with agent response
    """
    try:
        # Check authentication
        user = session.get('user')
        if not user:
            return jsonify({"error": "Unauthorized"}), 401

        data = request.get_json()
        message = data.get('message')
        session_id = data.get('session_id', user.get('userId'))
        skill_id = data.get('skill_id')

        if not message:
            return jsonify({"error": "Message is required"}), 400

        # Get appropriate agent
        registry = AgentRegistry()
        agent = registry.get_agent(skill_id) if skill_id else registry.get_default_agent()

        logger.info(f"Processing message with {agent.__class__.__name__} (skill_id={skill_id})")

        # Invoke agent
        response = agent.invoke(message, session_id)

        return jsonify({
            "response": response.get('content'),
            "agent": agent.__class__.__name__
        }), 200

    except Exception as e:
        logger.error(f"Chat error: {e}", exc_info=True)
        return jsonify({
            "error": "An error occurred processing your message"
        }), 500
