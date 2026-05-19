# core/groq_client.py
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from tenacity import retry, stop_after_attempt, wait_exponential
from loguru import logger

load_dotenv()

class TextProcessor:
    def __init__(self):
        self.processor = ChatGroq(
            api_key=os.getenv("GROQ_API_KEY"),
            model="llama-3.3-70b-versatile",
            temperature=0
        )
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def process(self, system_instruction, user_input, structured_output=False):
        """Process text with the language model"""
        try:
            if structured_output:
                response = self.processor.invoke(
                    [
                        ("system", system_instruction),
                        ("user", f"{user_input}\n\nReturn ONLY valid JSON, no other text.")
                    ]
                )
            else:
                response = self.processor.invoke(
                    [("system", system_instruction), ("user", user_input)]
                )
            
            logger.debug(f"Processed request: {system_instruction[:50]}...")
            return response.content
        except Exception as e:
            logger.error(f"Processing failed: {e}")
            return None