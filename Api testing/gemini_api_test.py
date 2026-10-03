from google import genai


client = genai.Client()
response = client.models.generate_content(
    model="gemini-3.5-flash",
    contents="Hello! Tell me a joke."
)

print(response.text)