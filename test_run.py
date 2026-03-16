import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=api_key)

# 尝试多个可能成功的模型名
test_models = ["models/gemini-2.0-flash", "models/gemini-1.5-flash", "models/gemini-pro"]

for model_name in test_models:
    print(f"Testing {model_name}...")
    try:
        model = genai.GenerativeModel(model_name)
        response = model.generate_content("吐出一个旨在唤醒主动思考的怪异问题。直接输出问题内容。")
        print(f"SUCCESS with {model_name}!")
        print(f"Result: {response.text.strip()}")
        break
    except Exception as e:
        print(f"FAILED with {model_name}: {e}")
