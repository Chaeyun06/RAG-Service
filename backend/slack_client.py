"""
Slack API Client for fetching channel messages and history.
"""

import os
import re
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError


class SlackClient:
    """Slack API client for retrieving channel messages."""
    
    def __init__(self):
        """Initialize Slack client with bot token from environment."""
        self.token = os.getenv("SLACK_BOT_TOKEN")
        if not self.token:
            raise ValueError("SLACK_BOT_TOKEN environment variable is required!")
        
        self.client = WebClient(token=self.token)
        print(f"✅ Slack client initialized")
    
    @staticmethod
    def extract_channel_id_from_url(url: str) -> Optional[str]:
        """
        Extract channel ID from Slack URL.
        
        Supports formats:
        - https://workspace.slack.com/archives/C05V81NRNBC
        - https://workspace.slack.com/archives/C05V81NRNBC/p1764897134100659
        - slack://channel?team=T123&id=C05V81NRNBC
        
        Args:
            url: Slack channel URL
            
        Returns:
            Channel ID (e.g., "C05V81NRNBC") or None if not found
        """
        # Pattern 1: /archives/CHANNEL_ID
        match = re.search(r'/archives/([A-Z0-9]+)', url)
        if match:
            return match.group(1)
        
        # Pattern 2: slack://channel?...id=CHANNEL_ID
        match = re.search(r'[?&]id=([A-Z0-9]+)', url)
        if match:
            return match.group(1)
        
        return None
    
    @staticmethod
    def extract_thread_ts_from_url(url: str) -> Optional[str]:
        """
        Extract thread timestamp from Slack URL.
        
        Args:
            url: Slack URL (e.g., https://workspace.slack.com/archives/C05V81NRNBC/p1764897134100659)
            
        Returns:
            Thread timestamp (e.g., "1764897134.100659") or None if not found
        """
        # Pattern: /p{timestamp} where timestamp needs decimal point inserted
        match = re.search(r'/p(\d{10})(\d{6})', url)
        if match:
            # Convert p1764897134100659 -> 1764897134.100659
            return f"{match.group(1)}.{match.group(2)}"
        
        return None
    
    def get_channel_id(self, channel_name: str) -> Optional[str]:
        """
        Get channel ID from channel name.
        
        Args:
            channel_name: Channel name (with or without #)
        
        Returns:
            Channel ID or None if not found
        """
        # Remove # if present
        channel_name = channel_name.lstrip('#')
        
        try:
            # Get list of public channels
            result = self.client.conversations_list(
                types="public_channel,private_channel",
                limit=1000
            )
            
            channels = result.get("channels", [])
            for channel in channels:
                if channel["name"] == channel_name:
                    print(f"✅ Found channel: {channel_name} (ID: {channel['id']})")
                    return channel["id"]
            
            print(f"❌ Channel not found: {channel_name}")
            return None
            
        except SlackApiError as e:
            print(f"❌ Error fetching channel ID: {e.response['error']}")
            return None
    
    def get_channel_messages(
        self,
        channel_id: str,
        days: int = 30,
        limit: int = 1000
    ) -> List[Dict]:
        """
        Get messages from a channel within specified days.
        
        Args:
            channel_id: Slack channel ID
            days: Number of days to look back
            limit: Maximum number of messages to retrieve
        
        Returns:
            List of message dictionaries
        """
        try:
            # Calculate oldest timestamp
            oldest_date = datetime.now() - timedelta(days=days)
            oldest_timestamp = oldest_date.timestamp()
            
            messages = []
            cursor = None
            
            print(f"📥 Fetching messages from channel {channel_id} (last {days} days)...")
            
            while len(messages) < limit:
                # Fetch messages with pagination
                result = self.client.conversations_history(
                    channel=channel_id,
                    oldest=str(oldest_timestamp),
                    limit=min(200, limit - len(messages)),  # Slack max is 200 per request
                    cursor=cursor
                )
                
                batch_messages = result.get("messages", [])
                if not batch_messages:
                    break
                
                messages.extend(batch_messages)
                
                # Check if there are more messages
                cursor = result.get("response_metadata", {}).get("next_cursor")
                if not cursor:
                    break
            
            print(f"✅ Retrieved {len(messages)} messages")
            return messages
            
        except SlackApiError as e:
            error_msg = e.response['error']
            if error_msg == 'not_in_channel':
                print(f"❌ Bot is not in the channel. Please add the bot to channel {channel_id}")
                raise ValueError(
                    f"Bot is not a member of this channel. "
                    f"Please add the bot to the channel in Slack: /invite @BotName"
                )
            else:
                print(f"❌ Error fetching messages: {error_msg}")
            return []
    
    def get_thread_messages(
        self,
        channel_id: str,
        thread_ts: str
    ) -> List[Dict]:
        """
        Get all messages from a specific thread.
        
        Args:
            channel_id: Slack channel ID
            thread_ts: Thread timestamp (e.g., "1764897134.100659")
        
        Returns:
            List of message dictionaries (includes parent message)
        """
        try:
            print(f"📥 Fetching thread messages (ts: {thread_ts})...")
            
            result = self.client.conversations_replies(
                channel=channel_id,
                ts=thread_ts
            )
            
            messages = result.get("messages", [])
            print(f"✅ Retrieved {len(messages)} messages from thread")
            return messages
            
        except SlackApiError as e:
            print(f"❌ Error fetching thread: {e.response['error']}")
            return []
    
    def get_user_info(self, user_id: str) -> Optional[Dict]:
        """
        Get user information by user ID.
        
        Args:
            user_id: Slack user ID
        
        Returns:
            User info dictionary or None
        """
        try:
            result = self.client.users_info(user=user_id)
            return result.get("user")
        except SlackApiError as e:
            print(f"❌ Error fetching user info: {e.response['error']}")
            return None
    
    def format_message_for_embedding(
        self,
        message: Dict,
        channel_name: str,
        channel_id: str,
        workspace_url: str = None,
        include_user_info: bool = True
    ) -> Dict:
        """
        Format Slack message for embedding.
        
        Args:
            message: Raw Slack message object
            channel_name: Channel name for context
            channel_id: Channel ID for URL generation
            workspace_url: Workspace URL (e.g., "https://krafton.slack.com")
            include_user_info: Whether to fetch and include user info
        
        Returns:
            Formatted message dictionary with text and metadata
        """
        # Extract basic info
        text = message.get("text", "")
        user_id = message.get("user", "Unknown")
        timestamp = message.get("ts", "")
        
        # Convert timestamp to readable date
        try:
            msg_datetime = datetime.fromtimestamp(float(timestamp))
            date_str = msg_datetime.strftime("%Y-%m-%d %H:%M:%S")
        except:
            date_str = "Unknown date"
        
        # Get user info if requested
        user_name = user_id
        if include_user_info and user_id != "Unknown":
            user_info = self.get_user_info(user_id)
            if user_info:
                user_name = user_info.get("real_name") or user_info.get("name", user_id)
        
        # Check for thread replies
        thread_ts = message.get("thread_ts")
        is_thread_reply = thread_ts and thread_ts != timestamp
        
        # Format the message text for embedding
        formatted_text = f"[Slack #{channel_name}]\n"
        formatted_text += f"From: {user_name}\n"
        formatted_text += f"Date: {date_str}\n"
        if is_thread_reply:
            formatted_text += f"(Thread Reply)\n"
        formatted_text += f"\n{text}"
        
        # Handle attachments
        attachments = message.get("attachments", [])
        if attachments:
            formatted_text += "\n\nAttachments:\n"
            for att in attachments:
                if "title" in att:
                    formatted_text += f"- {att['title']}\n"
                if "text" in att:
                    formatted_text += f"  {att['text']}\n"
        
        # Generate Slack message URL
        message_url = None
        if workspace_url and channel_id and timestamp:
            # Convert timestamp to p-format: 1764897134.100659 -> p1764897134100659
            ts_for_url = timestamp.replace(".", "")
            message_url = f"{workspace_url}/archives/{channel_id}/p{ts_for_url}"
        
        # For grouping: use channel URL (without specific message timestamp)
        channel_url = f"{workspace_url}/archives/{channel_id}" if workspace_url and channel_id else f"slack://#{channel_name}"
        
        return {
            "text": formatted_text,
            "metadata": {
                "source": channel_url,  # 채널 URL (그룹화용)
                "message_url": message_url,  # 개별 메시지 URL
                "channel": channel_name,
                "channel_id": channel_id,
                "user": user_name,
                "user_id": user_id,
                "timestamp": timestamp,
                "date": date_str,
                "is_thread": is_thread_reply,
                "type": "slack"
            }
        }
    
    def fetch_channel_content(
        self,
        channel_name_or_url: str,
        days: int = 30,
        limit: int = 1000
    ) -> List[Dict]:
        """
        Fetch and format messages from a channel or specific thread.
        
        Args:
            channel_name_or_url: Channel name (with or without #) OR Slack URL
                                If URL contains thread timestamp, fetches only that thread
            days: Number of days to look back (ignored for thread URLs)
            limit: Maximum number of messages (ignored for thread URLs)
        
        Returns:
            List of formatted message dictionaries
        """
        channel_id = None
        channel_name = None
        workspace_url = None
        thread_ts = None
        is_thread = False
        
        # Check if it's a URL
        if channel_name_or_url.startswith('http') or 'slack.com' in channel_name_or_url:
            # Extract workspace URL (e.g., https://krafton.slack.com)
            import re
            url_match = re.match(r'(https?://[^/]+\.slack\.com)', channel_name_or_url)
            if url_match:
                workspace_url = url_match.group(1)
                print(f"✅ Extracted workspace URL: {workspace_url}")
            
            # Extract channel ID from URL
            channel_id = self.extract_channel_id_from_url(channel_name_or_url)
            if not channel_id:
                raise ValueError(f"Could not extract channel ID from URL: {channel_name_or_url}")
            
            # Check if it's a thread URL
            thread_ts = self.extract_thread_ts_from_url(channel_name_or_url)
            if thread_ts:
                is_thread = True
                print(f"🧵 Detected thread URL (ts: {thread_ts})")
            
            print(f"✅ Extracted channel ID from URL: {channel_id}")
            
            # Get channel info to get the channel name
            try:
                result = self.client.conversations_info(channel=channel_id)
                channel_name = result.get("channel", {}).get("name", channel_id)
                print(f"✅ Channel name: #{channel_name}")
            except SlackApiError as e:
                print(f"⚠️ Could not get channel info: {e.response['error']}")
                channel_name = channel_id
        else:
            # It's a channel name
            channel_name = channel_name_or_url.lstrip('#')
            # Get channel ID
            channel_id = self.get_channel_id(channel_name)
            if not channel_id:
                raise ValueError(f"Channel '{channel_name}' not found or bot doesn't have access")
        
        # Get messages (thread or channel)
        if is_thread:
            print(f"📥 Fetching thread messages only...")
            messages = self.get_thread_messages(channel_id, thread_ts)
            if not messages:
                raise ValueError(f"No messages found in thread")
        else:
            print(f"📥 Fetching channel messages...")
            messages = self.get_channel_messages(channel_id, days, limit)
            if not messages:
                raise ValueError(f"No messages found in channel '#{channel_name}'")
        
        # Format messages
        formatted_messages = []
        for msg in messages:
            # Skip bot messages and system messages
            if msg.get("subtype") in ["bot_message", "channel_join", "channel_leave"]:
                continue
            
            # Skip messages without text
            if not msg.get("text"):
                continue
            
            formatted = self.format_message_for_embedding(
                msg, 
                channel_name,
                channel_id,
                workspace_url
            )
            formatted_messages.append(formatted)
        
        if is_thread:
            print(f"✅ Formatted {len(formatted_messages)} messages from thread in #{channel_name}")
        else:
            print(f"✅ Formatted {len(formatted_messages)} messages from #{channel_name}")
        
        return formatted_messages


# Test function
if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    
    client = SlackClient()
    
    # Test: List channels
    try:
        result = client.client.conversations_list(types="public_channel", limit=10)
        channels = result.get("channels", [])
        print("\n📋 Available channels:")
        for ch in channels[:10]:
            print(f"  - #{ch['name']} (ID: {ch['id']})")
    except Exception as e:
        print(f"Error: {e}")

