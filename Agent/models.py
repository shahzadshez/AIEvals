import os
from pathlib import Path
from dotenv import load_dotenv

from langchain.chat_models import init_chat_model
load_dotenv()


model = init_chat_model(
    model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
    model_provider="google_genai",
    api_key=os.environ["GEMINI_API_KEY"],
)



if __name__ == "__main__":      
    try:
        response = model.invoke(
        input="What is the capital of India?"
        )

        print(response) 
        print(response.text) 
    except Exception as e:
        print(f"Error: {e}")