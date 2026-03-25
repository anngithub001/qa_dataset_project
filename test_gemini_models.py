"""Quick script to list available Gemini models"""
import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

try:
    if not API_KEY:
        raise ValueError("Set GEMINI_API_KEY in .env (see .env.example)")
    genai.configure(api_key=API_KEY)
    
    print("=" * 60)
    print("Available Gemini Models:")
    print("=" * 60)
    
    models = genai.list_models()
    available_models = []
    
    for model in models:
        if 'generateContent' in model.supported_generation_methods:
            model_name = model.name.replace('models/', '')
            available_models.append(model_name)
            print(f"✓ {model_name}")
    
    print("=" * 60)
    print(f"\nTotal available models: {len(available_models)}")
    print(f"\nRecommended model to use: {available_models[0] if available_models else 'NONE FOUND'}")
    print("=" * 60)
    
except Exception as e:
    print(f"Error: {e}")
