"""
Tests for conversation API functionality.
"""
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi.testclient import TestClient

from src.models.conversation import ConversationMessage


class TestConversationAPI:
    """Test conversation API endpoints."""
    
    def test_create_conversation(self, test_client):
        """Test creating a new conversation."""
        data = {
            "user_identifier": "test_user",
            "title": "Test Conversation"
        }
        
        # Mock the database response
        mock_conversation = {
            "id": 1,
            "session_id": "test-session-123",
            "title": "Test Conversation",
            "user_identifier": "test_user",
            "created_at": "2023-01-01T00:00:00Z",
            "updated_at": "2023-01-01T00:00:00Z",
            "messages": []
        }
        
        with patch('src.database.conversation_repository.ConversationRepository.create_conversation') as mock_create:
            mock_create.return_value = mock_conversation
            
            response = test_client.post("/conversations/", json=data)
            
            assert response.status_code == 200
            result = response.json()
            assert result["session_id"] == "test-session-123"
            assert result["title"] == "Test Conversation"
    
    def test_get_user_conversations(self, test_client):
        """Test getting user conversations."""
        with patch('src.database.conversation_repository.ConversationRepository.get_conversations_by_user') as mock_get:
            mock_conversations = [
                {
                    "id": 1,
                    "session_id": "conv1",
                    "title": "Test 1",
                    "user_identifier": "test_user",
                    "created_at": "2023-01-01T00:00:00Z",
                    "updated_at": "2023-01-01T00:00:00Z",
                    "messages": []
                }
            ]
            mock_get.return_value = mock_conversations
            
            response = test_client.get("/conversations/user/test_user")
            
            assert response.status_code == 200
            result = response.json()
            assert isinstance(result, list)
            assert len(result) == 1
            assert result[0]["session_id"] == "conv1"
    
    def test_get_conversation_messages(self, test_client):
        """Test getting conversation with messages."""
        with patch('src.database.conversation_repository.ConversationRepository.get_conversation_with_messages') as mock_get:
            mock_conversation = {
                "id": 1,
                "session_id": "test_conv",
                "title": "Test Conversation",
                "user_identifier": "test_user",
                "created_at": "2023-01-01T00:00:00Z",
                "updated_at": "2023-01-01T00:00:00Z",
                "messages": [
                    {
                        "id": 1,
                        "role": "user",
                        "content": "Hello",
                        "model_name": None,
                        "token_count": None,
                        "timestamp": "2023-01-01T00:00:00Z"
                    }
                ]
            }
            mock_get.return_value = mock_conversation
            
            response = test_client.get("/conversations/test_conv")
            
            assert response.status_code == 200
            result = response.json()
            assert result["session_id"] == "test_conv"
            assert len(result["messages"]) == 1
            assert result["messages"][0]["content"] == "Hello"
    
    def test_create_conversation_missing_data(self, test_client):
        """Test creating conversation with missing required data."""
        # Missing user_identifier
        response = test_client.post("/conversations/", json={"title": "Test"})
        assert response.status_code == 422
    
    def test_get_nonexistent_conversation(self, test_client):
        """Test getting a conversation that doesn't exist."""
        with patch('src.database.conversation_repository.ConversationRepository.get_conversation_with_messages') as mock_get:
            mock_get.return_value = None
            
            response = test_client.get("/conversations/nonexistent")
            assert response.status_code == 404