import re

BOILERPLATE_PHRASES = [
    "as an ai",
    "as a language model",
    "i hope this email finds you well",
    "please don't hesitate to",
    "i'd be happy to help",
    "delve into",
    "it is important to note",
    "in conclusion",
    "to summarize",
    "first and foremost",
    "on the other hand",
    "a tapestry of",
    "in summary",
    "let's dive in",
    "let's unpack",
    "it's worth noting",
    "additionally,",
    "moreover,",
    "furthermore,",
    "in a nutshell",
    "at the end of the day",
    "the bottom line is",
    "when it comes to",
    "that being said",
    "having said that",
    "it goes without saying",
    "needless to say",
    "for what it's worth",
    "take it with a grain of salt",
    "the fact of the matter is",
    "it's safe to say",
    "one could argue",
    "there's no denying",
    "it bears repeating",
    "with that in mind",
    "as mentioned earlier",
    "as previously stated",
    "as we've seen",
    "it's crucial to",
    "it's vital to",
    "it's essential to",
    "it's imperative to",
    "rest assured"
]

def compute_boilerplate_score(text: str) -> dict:
    """
    Computes a simple phrase-match ratio for known LLM boilerplate.
    Score is 0.0 to 1.0 (capped).
    """
    text_lower = text.lower()
    
    matched = set()
    for phrase in BOILERPLATE_PHRASES:
        if phrase in text_lower:
            matched.add(phrase)
            
    # Each match contributes, say, 0.1 to the score, capped at 1.0
    # or just raw ratio of matched / total, but since total is large (40+),
    # matching even 3 or 4 is highly suspicious.
    # Let's say matching 5 phrases = 1.0 score.
    
    score = min(len(matched) / 5.0, 1.0)
    
    return {
        "score": score,
        "matched_phrases": list(matched)
    }
