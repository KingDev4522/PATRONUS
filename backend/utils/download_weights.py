import os
import urllib.request
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

WEIGHTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'weights')

def download_weights():
    os.makedirs(WEIGHTS_DIR, exist_ok=True)
    
    # We download a standard PyTorch ResNet-50 as a placeholder structure
    # For a real deepfake detector, we would download a fine-tuned model
    # (e.g. from HuggingFace, like GenImage or CNNDetection)
    url = "https://download.pytorch.org/models/resnet50-0676ba61.pth"
    dest_path = os.path.join(WEIGHTS_DIR, 'resnet50_deepfake.pth')
    
    if not os.path.exists(dest_path):
        logger.info(f"Downloading standard ResNet-50 placeholder weights to {dest_path}...")
        try:
            urllib.request.urlretrieve(url, dest_path)
            logger.info("Download complete. See README.md in weights directory for instructions on adding fine-tuned weights.")
        except Exception as e:
            logger.error(f"Failed to download weights: {e}")
    else:
        logger.info(f"Weights already exist at {dest_path}")
        
    # Phase 2: Pre-cache distilgpt2 from HuggingFace
    try:
        from transformers import AutoModelForCausalLM, AutoTokenizer
        logger.info("Pre-caching distilgpt2 from HuggingFace...")
        AutoTokenizer.from_pretrained("distilgpt2")
        AutoModelForCausalLM.from_pretrained("distilgpt2")
        logger.info("distilgpt2 pre-cached successfully.")
    except ImportError:
        logger.warning("transformers library not installed. Skipping distilgpt2 pre-cache.")
    except Exception as e:
        logger.error(f"Failed to pre-cache distilgpt2: {e}")

    # Phase 2: Remind about spaCy
    logger.info("NOTE: For Module 3 (Text), you MUST ensure the spaCy model is installed:")
    logger.info("Run: python -m spacy download en_core_web_sm")

    # Phase 3: Download ResNet-18 placeholder for audio deepfake detection
    # [COMMENTED OUT] to protect the real resnet18_audio_deepfake.pth
    # url_r18 = "https://download.pytorch.org/models/resnet18-f37072fd.pth"
    # dest_r18 = os.path.join(WEIGHTS_DIR, 'resnet18_audio_deepfake.pth')
    # if not os.path.exists(dest_r18):
    #     logger.info(f"Downloading ResNet-18 placeholder weights...")
    #     try:
    #         urllib.request.urlretrieve(url_r18, dest_r18)
    #         logger.info("ResNet-18 downloaded. Replace with fine-tuned ASVspoof weights before demo.")
    #     except Exception as e:
    #         logger.error(f"Failed to download ResNet-18 weights: {e}")
    # else:
    #     logger.info(f"ResNet-18 weights already exist at {dest_r18}")

if __name__ == "__main__":
    download_weights()
