# Copied from ai_agent backend - Azure Cosmos DB client
"""
Azure Cosmos DB Client for AI Agent System.

Provides persistent storage for:
- Conversation history with proper message type preservation
- Tool execution records with tool_call_id linkage
- Agent state management
- Session data

Enhanced to support proper LangGraph message reconstruction with:
- tool_calls stored on assistant messages
- tool_call_id linkage for ToolMessage reconstruction
- Full conversation history with message type metadata
"""
import logging
import os
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from azure.cosmos import CosmosClient, PartitionKey, exceptions

logging.getLogger("azure.core.pipeline.policies.http_logging_policy").setLevel(
    logging.WARNING)

logger = logging.getLogger(__name__)


class CosmosDB:
    """
    Azure Cosmos DB client for the AI Agent system.

    Containers:
    - conversations: Stores all message types (user, assistant, tool_result)
    - agent_states: Stores agent execution state per session
    - user_sessions: Stores user session data
    - checkpoints: Stores LangGraph checkpoints (managed by CosmosDBCheckpointer)
    """

    def __init__(self):
        self.endpoint = os.getenv("COSMOS_DB_ENDPOINT")
        self.key = os.getenv("COSMOS_DB_KEY")
        self.database_name = os.getenv("COSMOS_DB_DATABASE_NAME", "dev-test")

        if not self.endpoint or not self.key:
            raise ValueError(
                "Cosmos DB credentials are required. Please set COSMOS_DB_ENDPOINT and COSMOS_DB_KEY environment variables.")

        try:
            self.client = CosmosClient(self.endpoint, self.key)
            self.database = self.client.get_database_client(self.database_name)

            self._init_containers()

        except exceptions.CosmosHttpResponseError as e:
            if e.status_code == 401:
                raise ValueError(f"Invalid Cosmos DB credentials: {e.message}")
            elif e.status_code == 404:
                raise ValueError(
                    f"Cosmos DB database '{self.database_name}' not found: {e.message}")
            else:
                raise ConnectionError(
                    f"Cosmos DB connection failed (HTTP {e.status_code}): {e.message}")
        except Exception as e:
            raise ConnectionError(
                f"Failed to connect to Cosmos DB: {type(e).__name__}: {e}")

    def _init_containers(self):
        """Initialize required containers."""
        try:
            containers = [
                ("conversations", "/sessionId"),
                ("agent_states", "/sessionId"),
                ("user_sessions", "/userId"),
                ("checkpoints", "/thread_id"),
            ]

            for container_name, partition_key in containers:
                try:
                    self.database.create_container(
                        id=container_name,
                        partition_key=PartitionKey(path=partition_key)
                    )
                    logger.info(f"Created container: {container_name}")
                except exceptions.CosmosResourceExistsError:
                    logger.debug(f"Container {container_name} already exists")

        except Exception as e:
            logger.error(f"Error initializing containers: {e}")

    def save_message(
        self,
        session_id: str,
        message_type: str,
        content: str,
        agent_name: str = None,
        metadata: Dict = None,
        tool_calls: List[Dict] = None,
        source_host: str = None,
    ) -> bool:
        """
        Save a message to the conversation history.

        Args:
            session_id: Session identifier
            message_type: One of 'user', 'assistant', 'tool_result'
            content: Message content
            agent_name: Optional agent name for assistant messages
            metadata: Optional additional metadata
            tool_calls: Optional list of tool_calls for assistant messages
            source_host: Optional source hostname for production logging

        Returns:
            True if saved successfully
        """
        try:
            container = self.database.get_container_client("conversations")

            unique_id = f"{session_id}-{int(datetime.now().timestamp() * 1000)}-{str(uuid.uuid4())[:8]}"

            message_doc = {
                "id": unique_id,
                "sessionId": session_id,
                "timestamp": datetime.now().isoformat(),
                "messageType": message_type,
                "agentName": agent_name,
                "content": content,
                "metadata": metadata or {},
                "version": "v3",
            }

            if tool_calls:
                message_doc["toolCalls"] = tool_calls

            container.create_item(message_doc)
            logger.debug(
                f"Saved {message_type} message to Cosmos DB: {unique_id}")

            return True

        except exceptions.CosmosHttpResponseError as e:
            logger.error(
                f"Cosmos DB HTTP error saving message: {e.status_code} - {e.message}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error saving message to Cosmos DB: {e}")
            return False

    def get_full_conversation(self, session_id: str, limit: int = 100) -> List[Dict]:
        """
        Get full conversation history including all message types.

        Args:
            session_id: Session identifier
            limit: Maximum number of messages to retrieve

        Returns:
            List of message documents in chronological order
        """
        try:
            container = self.database.get_container_client("conversations")

            query = """
                SELECT * FROM c
                WHERE c.sessionId = @sessionId
                ORDER BY c.timestamp ASC
                OFFSET 0 LIMIT @limit
            """
            items = list(container.query_items(
                query=query,
                parameters=[
                    {"name": "@sessionId", "value": session_id},
                    {"name": "@limit", "value": limit}
                ],
                enable_cross_partition_query=True
            ))

            return items

        except Exception as e:
            logger.error(f"Error getting full conversation: {e}")
            return []

    def delete_conversation(self, session_id: str) -> bool:
        """
        Delete all conversation data for a session.

        Args:
            session_id: Session identifier

        Returns:
            True if deleted successfully
        """
        try:
            container = self.database.get_container_client("conversations")

            query = "SELECT c.id FROM c WHERE c.sessionId = @sessionId"
            items = list(container.query_items(
                query=query,
                parameters=[{"name": "@sessionId", "value": session_id}],
                enable_cross_partition_query=True
            ))

            for item in items:
                container.delete_item(
                    item=item["id"], partition_key=session_id)

            logger.info(
                f"Deleted {len(items)} conversation documents for session {session_id}")
            return True

        except Exception as e:
            logger.error(f"Error deleting conversation: {e}")
            return False


# Singleton instance
cosmos_db = CosmosDB()
