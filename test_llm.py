# Step 1: Libraries import karo
from openai import OpenAI
from dotenv import load_dotenv
import os

# Step 2: .env file se API key load karo
load_dotenv()

# Step 3: OpenRouter se connect karo
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)

# Step 4: LLM se pehli baat karo
response = client.chat.completions.create(
    model="openrouter/free",  # FREE model
    messages=[
        {"role": "user", "content": "Hello! Apna naam batao aur ek joke sunao."}
    ]
)

# Step 5: Response print karo
print(response.choices[0].message.content)