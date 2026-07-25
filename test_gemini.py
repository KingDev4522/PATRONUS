import asyncio
import os
from google import genai
from google.genai import errors

async def test():
    api_key = os.getenv("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)
    try:
        response = await asyncio.to_thread(
            client.models.generate_content,
            model='gemini-2.5-flash',
            contents='Hello'
        )
        print(response.text)
    except Exception as e:
        print("EXCEPTION RAISED:")
        print(repr(e))
        print("Message:", str(e))

if __name__ == "__main__":
    asyncio.run(test())
