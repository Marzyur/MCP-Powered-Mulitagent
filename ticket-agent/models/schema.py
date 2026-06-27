from pydantic import BaseModel
from typing import Dict,Any

class Ticket(BaseModel):
    id:int
    title:str
    status:str

class ToolCall(BaseModel):
    tool:str
    arguments:Dict[str,Any]

class FinalAnswer(BaseModel):
    final_answer:str
