import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # OpenAI Configuration
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL = "gpt-5-nano"  # or "gpt-3.5-turbo" for faster/cheaper responses
    
    # Tavily Configuration
    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
    
    # Search Configuration
    MAX_SEARCH_RESULTS = 10
    SEARCH_TIMEOUT = 30  # seconds
    
    # Agent Configuration
    MAX_ITERATIONS = 20
    TEMPERATURE = 0.7
    
    # Component Search URLs (for reference)
    SEARCH_SITES = [
        "pcpartpicker.com",
        "newegg.com",
        "amazon.com",
        "bestbuy.com",
        "microcenter.com"
    ]
    
    # Budget ranges for validation
    MIN_BUDGET = 300
    MAX_BUDGET = 10000
    
    # Performance targets by use case
    PERFORMANCE_TARGETS = {
        "Gaming": [
            "1080p 60fps High",
            "1080p 144fps High",
            "1440p 60fps Ultra",
            "1440p 144fps High",
            "4K 60fps High",
            "4K 120fps Ultra"
        ],
        "Content Creation": [
            "4K Video Editing",
            "8K Video Editing", 
            "3D Rendering Fast",
            "3D Rendering Professional",
            "Live Streaming 1080p",
            "Live Streaming 4K"
        ],
        "Productivity": [
            "Office Work",
            "Programming",
            "Multi-monitor Setup",
            "Virtual Machines"
        ],
        "AI/ML Development": [
            "Machine Learning Training",
            "Deep Learning Research",
            "Data Science Workstation",
            "AI Inference Server"
        ],
        "Streaming": [
            "1080p 60fps Stream",
            "4K Stream",
            "Dual PC Setup",
            "Console Capture"
        ],
        "General Use": [
            "Web Browsing",
            "Media Consumption",
            "Light Gaming",
            "Home Office"
        ]
    }
    
    # Use cases
    USE_CASES = [
        "Gaming",
        "Content Creation",
        "Productivity",
        "Streaming",
        "AI/ML Development",
        "General Use"
    ]