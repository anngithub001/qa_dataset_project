"""Check Gemini API daily usage"""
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
    print("Checking Gemini API Usage...")
    print("=" * 60)
    
    # Try to get usage info (if available)
    # Note: The API doesn't directly expose usage, but we can check if we can make requests
    
    print("\n[*] Testing API connection...")
    model = genai.GenerativeModel("gemini-2.5-flash")
    
    # Try a simple test request
    try:
        response = model.generate_content("Say hello")
        print("[✓] API is working - you can make requests")
        print("[✓] Daily limit NOT reached yet")
    except Exception as e:
        error_str = str(e).lower()
        if "quota" in error_str or "429" in str(e) or "limit" in error_str:
            print(f"[!] Possible daily limit issue: {e}")
            print("[!] You may have hit the daily limit (1,500 requests/day)")
        else:
            print(f"[!] API error: {e}")
    
    print("\n" + "=" * 60)
    print("Note: Free tier allows 1,500 requests per day")
    print("Check your Google AI Studio dashboard for exact usage:")
    print("https://aistudio.google.com/app/apikey")
    print("=" * 60)
    
except Exception as e:
    print(f"[✗] Error: {e}")
