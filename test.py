import requests

url = "http://localhost:8000/analyze"
files = {'file': open('data\Sample2.pdf', 'rb')}
data = {'query': 'Extract the revenue trends and provide an assessment.'}

try:
    response = requests.post(url, files=files, data=data)
    print("Status Code:", response.status_code)
    print("Response JSON:", response.json())
except Exception as e:
    print(f"Error connecting: {e}")
