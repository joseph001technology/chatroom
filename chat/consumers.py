import json
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import User
from asgiref.sync import sync_to_async

class ChatRoomConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_name = self.scope['url_route']['kwargs']['room_name']
        self.room_group_name = f'chat_{self.room_name}'

        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        await self.accept()

        # Optional: welcome message
        await self.send(text_data=json.dumps({
            "message": f"Welcome to {self.room_name}!",
            "username": "System",
            "profile_picture": ""  # system has no photo
        }))

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        data = json.loads(text_data)
        message = data["message"]
        username = data["username"]

        # Get user and profile picture
        try:
            user = await sync_to_async(User.objects.get)(username=username)
            profile = await sync_to_async(lambda: user.profile)()
            profile_picture = profile.profile_picture.url if profile.profile_picture else ""
        except Exception:
            profile_picture = ""  # fallback if no profile

        # Broadcast to group
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat_message",
                "message": message,
                "username": username,
                "profile_picture": profile_picture,
            }
        )

    async def chat_message(self, event):
        # Send message to WebSocket
        await self.send(text_data=json.dumps({
            "message": event["message"],
            "username": event["username"],
            "profile_picture": event["profile_picture"],
        }))
