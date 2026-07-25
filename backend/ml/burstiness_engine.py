import spacy
import numpy as np

# Lazy load to avoid slowing down startup if not needed
_nlp = None

def get_nlp():
    global _nlp
    if _nlp is None:
        try:
            _nlp = spacy.load("en_core_web_sm")
            
            if "entity_ruler" not in _nlp.pipe_names:
                ruler = _nlp.add_pipe("entity_ruler", before="ner")
                patterns = [
                    {"label": "SUSPICIOUS_CURRENCY", "pattern": [{"TEXT": {"REGEX": "(?i)^(\\$|usd|₹|inr|rs\\.?)$"}}]},
                    {"label": "SUSPICIOUS_URL", "pattern": [{"TEXT": {"REGEX": "(?i)^(http://|https://|www\\.|bit\\.ly)"}}]},
                    {"label": "URGENCY_VERB", "pattern": [{"LOWER": "immediate"}]},
                    {"label": "URGENCY_VERB", "pattern": [{"LOWER": "urgent"}]},
                    {"label": "URGENCY_VERB", "pattern": [{"LOWER": "verify"}]},
                    {"label": "URGENCY_VERB", "pattern": [{"LOWER": "act"}, {"LOWER": "now"}]},
                    {"label": "URGENCY_VERB", "pattern": [{"LOWER": "suspended"}]},
                    {"label": "URGENCY_VERB", "pattern": [{"LOWER": "kindly"}]},
                    {"label": "URGENCY_VERB", "pattern": [{"LOWER": "stranded"}]}
                ]
                ruler.add_patterns(patterns)
                
        except OSError:
            raise RuntimeError("spaCy model 'en_core_web_sm' not found. Run 'python -m spacy download en_core_web_sm'.")
    return _nlp

def compute_burstiness(text: str) -> dict:
    nlp = get_nlp()
    doc = nlp(text)
    
    sentence_lengths = []
    for sent in doc.sents:
        # Count words (ignoring punctuation/spaces for better accuracy)
        word_count = sum(1 for token in sent if not token.is_punct and not token.is_space)
        if word_count > 0:
            sentence_lengths.append(word_count)
            
    if len(sentence_lengths) < 2:
        return {
            "burstiness": 0.0,
            "sentence_count": len(sentence_lengths),
            "sentence_lengths": sentence_lengths
        }
        
    lengths = np.array(sentence_lengths)
    mean = np.mean(lengths)
    std = np.std(lengths)
    
    # Goh & Barabási formula for burstiness
    if std + mean == 0:
        burstiness = 0.0
    else:
        burstiness = (std - mean) / (std + mean)
        
    # Standard formula is defined for time series. For sentence lengths it's essentially CV mapped to [-1, 1]
    
    return {
        "burstiness": float(burstiness),
        "sentence_count": len(sentence_lengths),
        "sentence_lengths": [int(l) for l in lengths]
    }

def compute_ttr(text: str) -> float:
    tokens = text.lower().split()
    total_tokens = len(tokens)
    if total_tokens == 0:
        return 0.0
    unique_tokens = len(set(tokens))
    return float(unique_tokens) / total_tokens

def compute_lexical_density(text: str) -> float:
    nlp = get_nlp()
    doc = nlp(text)
    
    lexical_count = 0
    total_words = 0
    
    for token in doc:
        if not token.is_punct and not token.is_space:
            total_words += 1
            if token.pos_ in ["NOUN", "VERB", "ADJ", "ADV"]:
                lexical_count += 1
                
    if total_words == 0:
        return 0.0
        
    return float(lexical_count) / total_words
