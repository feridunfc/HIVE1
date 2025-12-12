# check_models.py

import requests

import os



# .env dosyasındaki anahtarını buraya yapıştır veya os.getenv kullan

API_KEY = "**"



url = f"https://generativelanguage.googleapis.com/v1beta/models?key={API_KEY}"

response = requests.get(url)



if response.status_code == 200:

    print("✅ ERİŞİLEBİLİR MODELLER:")

    for model in response.json().get('models', []):

        if 'generateContent' in model['supportedGenerationMethods']:

            print(f"- {model['name'].replace('models/', '')}")

else:

    print(f"❌ HATA: {response.status_code} - {response.text}")