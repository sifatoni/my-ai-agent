# agent_tools.py
# এই ফাইলটিতে আমাদের AI এজেন্টের ব্যবহারযোগ্য টুলগুলো থাকবে।

import os
from tavily import TavilyClient
from duckduckgo_search import DDGS
from dotenv import load_dotenv

# .env ফাইল থেকে API কী লোড করা হচ্ছে
load_dotenv()
tavily_api_key = os.getenv("TAVILY_API_KEY")

def search_news(query: str) -> list[dict]:
    """
    শুধুমাত্র টেক্সট-ভিত্তিক খবর খোঁজার জন্য Tavily API ব্যবহার করে।
    """
    print(f"--- [Tool] Searching news for: '{query}' ---")
    try:
        if not tavily_api_key:
            return [{"error": "Tavily API key not found."}]
        tavily = TavilyClient(api_key=tavily_api_key)
        response = tavily.search(query=query, search_depth="basic", max_results=2)
        results = response.get("results", [])
        if not results:
            return []
        return [{"title": r.get("title"), "href": r.get("url"), "body": r.get("content")} for r in results]
    except Exception as e:
        print(f"An error occurred during Tavily search: {e}")
        return []

def find_image_url(query: str) -> str:
    """
    একটি নির্দিষ্ট বিষয়ের জন্য প্রাসঙ্গিক ছবি খুঁজে বের করার জন্য DuckDuckGo ব্যবহার করে।
    """
    print(f"--- [Tool] Finding image for: '{query}' ---")
    try:
        with DDGS() as ddgs:
            results = ddgs.images(keywords=query, max_results=1, size='Large')
            if results:
                return results[0]['image']
        return "https://placehold.co/600x400/2E3037/FFFFFF?text=Image+Not+Found"
    except Exception as e:
        print(f"An error occurred during image search: {e}")
        return "https://placehold.co/600x400/BF4A4A/FFFFFF?text=Error+Loading+Image"