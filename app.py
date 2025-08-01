# app.py
# এটি আপনার AI এজেন্টের মূল Streamlit অ্যাপ্লিকেশন। (OpenRouter মাল্টিমোডাল সংস্করণ)

import os
import json
import base64
import re # JSON পার্সিং এর জন্য re মডিউল ইম্পোর্ট করা হয়েছে
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

# আমাদের তৈরি করা টুলগুলো ইম্পোর্ট করা
from agent_tools import search_news, find_image_url

# --- ১. এনভায়রনমেন্ট এবং API কী সেটআপ ---
load_dotenv()
openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
if not openrouter_api_key:
    openrouter_api_key = st.secrets.get("OPENROUTER_API_KEY", None)
if not openrouter_api_key:
    st.error("ERROR: OPENROUTER_API_KEY not found. Please check your .env file.")
    st.stop()

# OpenRouter ক্লায়েন্ট তৈরি করা
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=openrouter_api_key,
)
# মডেলের নাম
MULTIMODAL_MODEL = "google/gemini-flash-1.5" 
# নিউজ ফিডের জন্য একটি নির্ভরযোগ্য মডেল ব্যবহার করা হচ্ছে
TOOL_MODEL = "google/gemini-flash-1.5" 

# --- ২. বহুভাষিক টেক্সট ---
TRANSLATIONS = {
    "bn": {
        "page_title": "আমার মাল্টিমোডাল কো-পাইলট", "sidebar_title": "ন্যাভিগেশন", "chat_option": "🖼️ মাল্টিমোডাল চ্যাট", "news_option": "📰 নিউজ ফিড",
        "welcome_chat": "যেকোনো প্রশ্ন করুন অথবা একটি ছবি আপলোড করে সে সম্পর্কে জানতে চান।", "chat_input_placeholder": "এখানে আপনার প্রশ্ন লিখুন...",
        "image_uploader_label": "একটি ছবি আপলোড করুন (ঐচ্ছিক)", "news_header": "আপনার জন্য পার্সোনালাইজড নিউজ ফিড",
        "news_button": "আমার জন্য নতুন খবর খুঁজুন", "news_spinner": "আপনার জন্য সর্বশেষ খবর ও ছবি খোঁজা হচ্ছে...", "read_more": "বিস্তারিত পড়ুন", "source_link": "মূল উৎস পড়ুন",
        "debug_final_request": "সার্চের ফলাফল পাওয়া গেছে। এখন চূড়ান্ত উত্তর তৈরি করা হচ্ছে...",
    },
    "en": {
        "page_title": "My Multimodal Co-Pilot", "sidebar_title": "Navigation", "chat_option": "🖼️ Multimodal Chat", "news_option": "📰 News Feed",
        "welcome_chat": "Ask anything, or upload an image to inquire about it.", "chat_input_placeholder": "Type your question here...",
        "image_uploader_label": "Upload an image (optional)", "news_header": "Personalized News Feed For You",
        "news_button": "Find Latest News For Me", "news_spinner": "Searching for the latest news and images for you...", "read_more": "Read More", "source_link": "Read Full Article",
        "debug_final_request": "Search results received. Generating final summary...",
    }
}

# --- ৩. Streamlit সেশন স্টেট ---
if 'language' not in st.session_state:
    st.session_state.language = "en"
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'articles' not in st.session_state:
    st.session_state.articles = []

# --- ৪. মূল GUI অ্যাপ্লিকেশন ---
texts = TRANSLATIONS[st.session_state.language]
st.set_page_config(page_title=texts["page_title"], layout="wide")

with st.sidebar:
    st.title(texts["page_title"])
    app_mode = st.radio(texts["sidebar_title"], [texts["chat_option"], texts["news_option"]])
    lang_choice = st.selectbox("Language / ভাষা", options=["English", "বাংলা (Bengali)"], index=0 if st.session_state.language == "en" else 1)
    new_lang = "en" if lang_choice == "English" else "bn"
    if new_lang != st.session_state.language:
        st.session_state.language = new_lang
        st.rerun()

# --- মাল্টিমোডাল চ্যাট সেকশন ---
if app_mode == texts["chat_option"]:
    st.header(texts["chat_option"])
    st.write(texts["welcome_chat"])

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            if "image" in message:
                st.image(message["image"])
            st.markdown(message["content"])

    uploaded_file = st.file_uploader(texts["image_uploader_label"], type=["png", "jpg", "jpeg", "webp"])
    
    if prompt := st.chat_input(texts["chat_input_placeholder"]):
        user_message = {"role": "user", "content": prompt}
        api_message_content = [{"type": "text", "text": prompt}]

        if uploaded_file is not None:
            st.image(uploaded_file, caption="Uploaded Image", use_container_width=True)
            user_message["image"] = uploaded_file.getvalue()
            base64_image = base64.b64encode(uploaded_file.getvalue()).decode("utf-8")
            api_message_content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
            })
        
        st.session_state.messages.append(user_message)
        api_messages = [{"role": "user", "content": api_message_content}]

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                response = client.chat.completions.create(model=MULTIMODAL_MODEL, messages=api_messages)
                response_text = response.choices[0].message.content
                st.markdown(response_text)
        st.session_state.messages.append({"role": "assistant", "content": response_text})

# --- নিউজ ফিড সেকশন ---
elif app_mode == texts["news_option"]:
    st.header(texts["news_header"])
    
    if st.button(texts["news_button"], use_container_width=True):
        with st.spinner(texts["news_spinner"]):
            tools = [
                {"type": "function", "function": {"name": "search_news", "description": "Get recent news articles about a topic.", "parameters": {"type": "object", "properties": {"query": {"type": "string", "description": "The topic to search for."}}, "required": ["query"]}}},
                {"type": "function", "function": {"name": "find_image_url", "description": "Find a relevant image URL for a topic or title.", "parameters": {"type": "object", "properties": {"query": {"type": "string", "description": "The topic or title to find an image for."}}, "required": ["query"]}}}
            ]
            
            news_prompt = "Based on my interests (UI/UX, Product Management, latest gadgets, ComfyUI, video games), find recent news and a relevant image for each topic. Then, structure the final result as a single JSON object with a key 'articles' which is a list of objects. Each object must have 'title', 'summary', 'link', and 'image_url'."
            if st.session_state.language == "bn":
                news_prompt = "আমার আগ্রহের বিষয়গুলো (UI/UX, প্রোডাক্ট ম্যানেজমেন্ট, নতুন গ্যাজেট, ComfyUI, ভিডিও গেমস) অনুযায়ী, সাম্প্রতিক খবর এবং প্রতিটি বিষয়ের জন্য একটি প্রাসঙ্গিক ছবি খুঁজে বের করো। সবশেষে, চূড়ান্ত ফলাফলটি একটি একক JSON অবজেক্ট হিসেবে সাজাও যার একটি কী থাকবে 'articles' এবং সেটি হবে অবজেক্টের একটি তালিকা। প্রতিটি অবজেক্টে অবশ্যই 'title', 'summary', 'link', এবং 'image_url' থাকবে।"
            
            messages = [{"role": "user", "content": news_prompt}]
            
            response = client.chat.completions.create(model=TOOL_MODEL, messages=messages, tools=tools)
            response_message = response.choices[0].message
            messages.append(response_message)
            
            if response_message.tool_calls:
                available_tools = {"search_news": search_news, "find_image_url": find_image_url}
                for tool_call in response_message.tool_calls:
                    function_name = tool_call.function.name
                    function_to_call = available_tools[function_name]
                    function_args = json.loads(tool_call.function.arguments)
                    function_response = function_to_call(**function_args)
                    messages.append({"tool_call_id": tool_call.id, "role": "tool", "name": function_name, "content": json.dumps(function_response)})
                
                # নতুন ডিবাগিং বার্তা
                st.info(texts["debug_final_request"])
                final_response = client.chat.completions.create(model=TOOL_MODEL, messages=messages)
                response_text = final_response.choices[0].message.content
            else:
                response_text = response_message.content

            try:
                # উন্নত JSON পার্সিং
                json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
                if json_match:
                    json_text = json_match.group(0)
                    data = json.loads(json_text)
                    st.session_state.articles = data.get("articles", [])
                else:
                    st.session_state.articles = []
            except (json.JSONDecodeError, AttributeError):
                st.error("AI একটি সঠিক ফরম্যাটে উত্তর দিতে পারেনি। অনুগ্রহ করে আবার চেষ্টা করুন।")
                st.session_state.articles = []

    if st.session_state.articles:
        cols = st.columns(3)
        for i, article in enumerate(st.session_state.articles):
            col = cols[i % 3]
            with col:
                with st.container(border=True):
                    st.image(article.get("image_url"), use_container_width=True)
                    st.subheader(article.get("title"))
                    with st.expander(texts["read_more"]):
                        st.markdown(article.get("summary", "No summary available."))
                        st.link_button(texts["source_link"], article.get("link", "#"))
