import math
import torch
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer
from backend.utils.vram_manager import load_model

def get_distilgpt2_model():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    return AutoModelForCausalLM.from_pretrained("distilgpt2").to(device)

def get_tokenizer():
    return AutoTokenizer.from_pretrained("distilgpt2")

def compute_perplexity(text: str, model, tokenizer, device: str = "cuda") -> dict:
    """
    Computes true autoregressive perplexity using a sliding window for distilgpt2.
    Context size is 1024. Stride is 512.
    Also extracts per-token cross-entropy losses for frontend UI highlighting.
    """
    encodings = tokenizer(text, return_offsets_mapping=True, return_tensors="pt")
    input_ids = encodings.input_ids.to(device)
    offset_mapping = encodings.offset_mapping[0]  # (seq_len, 2) — char start/end per token
    
    seq_len = input_ids.size(1)
    if seq_len == 0:
        return {"perplexity": 0.0, "token_scores": []}
        
    model.eval()
    
    max_length = model.config.n_positions if hasattr(model.config, 'n_positions') else 1024
    stride = 512

    nlls = []
    token_scores = []
    seen_token_indices = set()

    for i in range(0, seq_len, stride):
        begin_loc = max(i + stride - max_length, 0)
        end_loc = min(i + stride, seq_len)
        trg_len = end_loc - i  # May be different from stride on last loop
        input_ids_chunk = input_ids[:, begin_loc:end_loc]
        target_ids = input_ids_chunk.clone()
        target_ids[:, :-trg_len] = -100 # Ignore context tokens for loss calculation

        with torch.no_grad():
            outputs = model(input_ids_chunk, labels=target_ids)
            neg_log_likelihood = outputs.loss * trg_len
            nlls.append(neg_log_likelihood)

            # Restore Token-Level Scores for the UI Highlighting
            logits = outputs.logits
            shift_logits = logits[..., :-1, :].contiguous()
            shift_labels = target_ids[..., 1:].contiguous()
            
            per_token_loss = F.cross_entropy(
                shift_logits.view(-1, shift_logits.size(-1)),
                shift_labels.view(-1),
                reduction='none'
            )
            
            # Map token losses back to characters using offset_mapping
            chunk_len = end_loc - begin_loc
            target_start = chunk_len - trg_len  # Index within chunk where targets begin
            
            for idx in range(per_token_loss.size(0)):
                label_val = shift_labels[0, idx].item()
                if label_val == -100:
                    continue
                    
                # Map back to the original sequence index
                original_idx = begin_loc + target_start + idx + 1  # +1 because shift_labels is offset by 1
                
                if original_idx >= seq_len or original_idx in seen_token_indices:
                    continue
                seen_token_indices.add(original_idx)
                
                token_id = label_val
                char_start, char_end = offset_mapping[original_idx].tolist()
                token_str = tokenizer.decode([token_id])
                
                token_scores.append({
                    "token": token_str,
                    "char_start": int(char_start),
                    "char_end": int(char_end),
                    "log_prob": per_token_loss[idx].item()
                })

    perplexity = torch.exp(torch.stack(nlls).sum() / seq_len).item()
    
    return {
        "perplexity": perplexity,
        "token_scores": token_scores
    }

