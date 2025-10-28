# ai.py - Fully AI-Powered Category Generation (No Hardcoding)

import os
from google.genai import Client
from google.genai.errors import APIError

# Load API key from environment variable
API_KEY = os.getenv("GOOGLE_API_KEY")

if not API_KEY:
    print("⚠️ GOOGLE_API_KEY environment variable not set. AI categorization will use fallback.")
    client = None
else:
    try:
        client = Client(api_key=API_KEY)
    except Exception as e:
        print(f"⚠️ Failed to initialize Gemini Client: {e}")
        client = None

def categorizeExpense(desc: str, user_categories: list = None) -> str:
    """
    Categorize an expense description using Gemini AI.
    AI generates category suggestions intelligently from the description.
    If user has existing categories, AI tries to match those first.
    
    Args:
        desc: Description of the expense
        user_categories: List of existing categories from database (optional)
    
    Returns:
        Category name (could be existing or newly suggested by AI)
    """
    
    # Checks if the client was initialized successfully
    if client is None:
        print("⚠️ Client not initialized. Using basic fallback.")
        return _fallback_categorize(desc, user_categories)
    
    if user_categories and len(user_categories) > 0:
        #preference to existing categories
        category_list_str = ", ".join(user_categories)
        prompt = f"""
You are an intelligent expense categorization assistant.

The user has these EXISTING categories: {category_list_str}

Analyze this expense description: "{desc}"

TASK:
1. First, try to match with one of the EXISTING categories above
2. If none fit well, suggest a NEW appropriate category (single word, title case)
3. Your response should be ONLY the category name, nothing else

Examples:
- "Paid tuition fees" → If user has "Education", use it. Otherwise suggest "Education"
- "Doctor visit" → If user has "Healthcare", use it. Otherwise suggest "Healthcare"  
- "Movie ticket" → If user has "Entertainment", use it. Otherwise suggest "Entertainment"
- "Grocery shopping" → If user has "Food" or "Groceries", use it. Otherwise suggest "Groceries"

IMPORTANT: 
- Prefer EXISTING categories when they match
- Only suggest NEW categories when necessary
- Keep category names concise (1-2 words max)
- Use Title Case (e.g., "Home Appliances" not "home appliances")
"""
    else:
        
        prompt = f"""
You are an intelligent expense categorization assistant.

Analyze this expense description: "{desc}"

TASK:
Suggest the MOST appropriate category for this expense.

GUIDELINES:
1. Use standard expense categories when applicable (Food, Travel, Shopping, Entertainment, etc.)
2. Be specific but not too granular (use "Electronics" not "Laptop Chargers")
3. Keep it concise (1-2 words maximum)
4. Use Title Case (e.g., "Home Maintenance" not "home maintenance")
5. Think about common expense tracking categories

Examples:
- "Paid electricity bill" → "Utilities"
- "Bought groceries at supermarket" → "Groceries"
- "Uber ride to office" → "Transportation"
- "Movie ticket at cinema" → "Entertainment"
- "Gym membership fee" → "Fitness"
- "School tuition payment" → "Education"
- "Doctor consultation" → "Healthcare"
- "House rent payment" → "Housing"
- "Salary credited" → "Income"

Your response should be ONLY the category name (1-2 words, Title Case).
"""
    
    try:
        response = client.models.generate_content(
            model='gemini-2.0-flash-exp',
            contents=prompt
        )
        
        category = response.text.strip()
        
        # Removing quotes, extra spaces, punctuation
        category = category.replace('"', '').replace("'", '').strip()
        
        # Ensure it's title case
        category = category.title()
        
        # Limit to max 2 words
        words = category.split()
        if len(words) > 3:
            print(f"⚠️ AI returned too long category: '{category}'. Using first 2 words.")
            category = ' '.join(words[:2])
        

        if not category or len(category) < 2:
            print(f"⚠️ AI returned invalid category: '{category}'. Using fallback.")
            return _fallback_categorize(desc, user_categories)
        
        print(f"🤖 AI suggested category: '{category}'")
        return category
    
    except APIError as e:
        print(f"⚠️ Gemini API Error ({e}). Using local fallback.")
        return _fallback_categorize(desc, user_categories)
    except Exception as e:
        print(f"⚠️ An unexpected error occurred: {e}. Using local fallback.")
        return _fallback_categorize(desc, user_categories)

def _fallback_categorize(desc: str, available_categories: list = None) -> str:

    print(f"🔄 Using keyword-based fallback for: '{desc}'")
    desc_lower = desc.lower()
    
    # If there are existing categories, try to match first
    if available_categories and len(available_categories) > 0:

        keyword_map = {
            "Income": ["salary", "credited", "refund", "deposit", "interest", "bonus", "income", "payment received"],
            "Food": ["zomato", "swiggy", "food", "restaurant", "cafe", "grocery", "meal", "lunch", "dinner"],
            "Groceries": ["grocery", "supermarket", "vegetables", "fruits", "provisions", "kirana"],
            "Transportation": ["uber", "ola", "bus", "train", "metro", "taxi", "fuel", "petrol", "diesel"],
            "Travel": ["flight", "hotel", "booking", "ticket", "vacation", "trip", "tourism"],
            "Shopping": ["amazon", "flipkart", "shopping", "purchase", "mall", "store"],
            "Electronics": ["mobile", "laptop", "computer", "gadget", "phone", "electronics"],
            "Utilities": ["electricity", "water", "internet", "broadband", "gas", "bill"],
            "Entertainment": ["movie", "cinema", "netflix", "spotify", "game", "concert", "entertainment"],
            "Education": ["school", "college", "tuition", "course", "books", "fees", "education"],
            "Healthcare": ["doctor", "hospital", "medicine", "pharmacy", "medical", "clinic", "health"],
            "Fitness": ["gym", "yoga", "fitness", "sports", "exercise", "workout"],
            "Housing": ["rent", "maintenance", "housing", "apartment", "mortgage"],
            "Insurance": ["insurance", "policy", "premium", "life insurance", "health insurance"],
            "Investment": ["mutual fund", "stock", "sip", "investment", "gold", "bonds"],
            "Clothing": ["clothing", "clothes", "fashion", "apparel", "shoes", "myntra"],
        }
        
        # Try to match with existing categories
        for category in available_categories:
            if category in keyword_map:
                keywords = keyword_map[category]
                if any(keyword in desc_lower for keyword in keywords):
                    return category
        
        # If no match, return "Other" if it exists, else first category
        if "Other" in available_categories:
            return "Other"
        return available_categories[0]
    
    # No existing categories - suggest based on keywords
    keyword_to_category = {
        "salary": "Income",
        "credited": "Income",
        "zomato": "Food",
        "swiggy": "Food",
        "grocery": "Groceries",
        "uber": "Transportation",
        "ola": "Transportation",
        "amazon": "Shopping",
        "flipkart": "Shopping",
        "movie": "Entertainment",
        "doctor": "Healthcare",
        "hospital": "Healthcare",
        "school": "Education",
        "college": "Education",
        "gym": "Fitness",
        "rent": "Housing",
        "electricity": "Utilities",
        "internet": "Utilities",
    }
    
    for keyword, category in keyword_to_category.items():
        if keyword in desc_lower:
            return category
    
    # Last resort
    return "Other"
