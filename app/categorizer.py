import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

# 1. Keyword rules: fast and predictable
KEYWORDS = {
    "Food": "swiggy zomato restaurant lunch dinner breakfast pizza chai coffee grocery",
    "Travel": "uber ola rapido auto bus train metro flight petrol fare cab",
    "Shopping": "amazon flipkart myntra clothes shoes shirt jeans",
    "Bills": "recharge electricity wifi rent bill broadband water",
    "Entertainment": "movie netflix spotify game concert hotstar",
    "Health": "medicine doctor hospital pharmacy gym clinic",
}

# 2. Sample training data for the model. Add your own examples to improve it.
EXAMPLES = {
    "Food": ["biryani from hotel", "evening snacks", "milk and bread", "samosa and tea", "canteen thali"],
    "Travel": ["ride to college", "ticket to delhi", "fuel for bike", "parking charge", "toll on highway"],
    "Shopping": ["new headphones", "bought a backpack", "kurta for festival", "phone cover", "wrist watch"],
    "Bills": ["mobile plan monthly", "hostel fees payment", "gas cylinder", "dth subscription", "maintenance charge"],
    "Entertainment": ["bowling with friends", "cinema tickets", "amusement park entry", "party with friends", "ipl match pass"],
    "Health": ["blood test", "dental checkup", "protein powder", "eye glasses checkup", "vitamin tablets"],
}

texts = [text for items in EXAMPLES.values() for text in items]
labels = [name for name, items in EXAMPLES.items() for _ in items]
model = make_pipeline(TfidfVectorizer(), LogisticRegression(C=10))
model.fit(texts, labels)


def predict_category(description: str) -> str:
    words = set(re.findall(r"[a-z]+", description.lower()))
    for name, keywords in KEYWORDS.items():
        if words & set(keywords.split()):
            return name
    probabilities = model.predict_proba([description])[0]
    best = probabilities.argmax()
    # Not confident enough: don't guess
    return str(model.classes_[best]) if probabilities[best] >= 0.3 else "Other"
