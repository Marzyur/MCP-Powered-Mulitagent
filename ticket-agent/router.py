import os
from typing import Union

from groq import Groq
from dotenv import load_dotenv
from models.schema import FinalAnswer, ToolCall
import json
load_dotenv()
SYSTEM_PROMPT ="""
You are a tool router.
Return ONLY valid JSON.

Available tools:

1. create_ticket(title)
2. list_tickets()
3. close_ticket(ticket_id)
4. get_ticket(ticket_id)
5. find_ticket_by_title(title)
When enough information is available,
return a human-readable final_answer.

Example:

{
  "final_answer":
  "Found 1 closed ticket:\nID:3\nTitle: login issue - resolved"
}
If you need a tool return:

{
  "tool":"tool_name",
  "arguments":{}
}

If you already know the answer return:

{
  "final_answer":"..."
}
"""
class ToolRouter:
    def __init__(self):
        self.client = Groq(
            api_key=os.environ.get("GROQ_API_KEY"),
        )

    def route(self, messages: list)-> Union[FinalAnswer, ToolCall]:
        chat_completion = self.client.chat.completions.create(
            messages=[
                {
                    "role": "system",
                    "content":SYSTEM_PROMPT
                }
                
            ]+messages,
            model="llama-3.3-70b-versatile",
            response_format={"type": "json_object"}
        )
        content=chat_completion.choices[0].message.content
        data=json.loads(content)
        if "tool" in data:
            return ToolCall(**data)
        return FinalAnswer(**data)
