from django.urls import path

from apps.ai_assistant.views import ConversationCollectionView, GetConversationView, MessageStatusView, SendMessageView


urlpatterns = [
	path("conversations/", ConversationCollectionView.as_view(), name="assistant-conversations"),
	path("conversations/<int:conversation_id>/", GetConversationView.as_view(), name="assistant-conversation-detail"),
	path("conversations/<int:conversation_id>/messages/", SendMessageView.as_view(), name="assistant-conversation-messages"),
	path("conversations/<int:conversation_id>/messages/<int:message_id>/status/", MessageStatusView.as_view(), name="assistant-message-status"),
]