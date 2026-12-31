import requests
from config import API_KEY

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
}
payload = {
    "model": "deepseek-chat",
    "messages": [{"role": "user", "content": "你是谁"}],
}

r = requests.post(
    "https://api.deepseek.com/chat/completions",
    json=payload, headers=headers, timeout=60
)

print("状态码:", r.status_code)
print(r.json()["choices"][0]["message"]["content"])