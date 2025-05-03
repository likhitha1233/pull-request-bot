from transformers import AutoTokenizer, AutoModel
import torch

class CodeQualityScorer:
    def __init__(self):
        self.tokenizer = AutoTokenizer.from_pretrained("microsoft/codebert-base")
        self.model = AutoModel.from_pretrained("microsoft/codebert-base")
        self.model.eval()

    def score(self, code_diff: str) -> float:
        inputs = self.tokenizer(code_diff, return_tensors="pt", truncation=True, max_length=512)
        with torch.no_grad():
            outputs = self.model(**inputs)
        cls_embedding = outputs.last_hidden_state[:, 0, :]  # CLS token
        norm = torch.norm(cls_embedding).item()
        score = min(norm / 100, 1.0)  # Normalize
        return round(score * 100, 2)

# Test
if __name__ == "__main__":
    dummy_diff = """
    def foo():
        print("Debug")
        if x == None:
            return True
    """
    scorer = CodeQualityScorer()
    result = scorer.score(dummy_diff)
    print(f"🧠 Code Quality Score (Embedding Norm): {result}/100")
