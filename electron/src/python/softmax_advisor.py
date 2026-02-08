"""
SoftMax SKG - Advisory System for Core-4
Provides confidence-weighted recommendations without veto power
"""

import math
from typing import Dict, List, Tuple
from dataclasses import dataclass


@dataclass
class MindVerdict:
    mind: str  # locke, hume, kant, spinoza
    verdict: str  # approve, reject, defer
    confidence: float  # 0.0-1.0
    rationale: str


class SoftMaxAdvisor:
    """
    Advisory-only system. Never overrides Core-4.
    Provides confidence gradients and tension detection.
    """
    
    CONFIDENCE_CAP = 0.75  # Max under tension
    
    def __init__(self):
        self.weights_history = []
        self.tension_threshold = 0.3
    
    def advise(self, verdicts: List[MindVerdict]) -> Dict:
        """
        Process Core-4 verdicts, return advisory weights.
        """
        if not verdicts:
            return {"error": "No verdicts provided"}
        
        # Extract confidences
        confidences = {v.mind: v.confidence for v in verdicts}
        
        # Calculate tension (disagreement)
        max_conf = max(confidences.values())
        min_conf = min(confidences.values())
        tension = max_conf - min_conf
        
        # SoftMax weights
        softmax_weights = self._softmax(list(confidences.values()))
        weights = dict(zip(confidences.keys(), softmax_weights))
        
        # Detect outliers
        mean_weight = sum(softmax_weights) / len(softmax_weights)
        outliers = [
            v.mind for v in verdicts 
            if abs(weights[v.mind] - mean_weight) > 0.15
        ]
        
        # Confidence cap under tension
        raw_confidence = max(confidences.values())
        final_confidence = min(raw_confidence, self.CONFIDENCE_CAP) if tension > self.tension_threshold else raw_confidence
        
        # Recommendation (advisory only)
        winner = max(verdicts, key=lambda v: v.confidence)
        
        return {
            "advisory_only": True,
            "softmax_weights": weights,
            "tension": round(tension, 3),
            "tension_detected": tension > self.tension_threshold,
            "outliers": outliers,
            "recommended_mind": winner.mind,
            "recommended_confidence": round(final_confidence, 3),
            "confidence_capped": final_confidence < raw_confidence,
            "recommendation": winner.verdict,
            "rationale": f"{winner.mind} shows highest confidence ({winner.confidence:.2f})",
            "warning": "High tension - consider deferring" if tension > 0.5 else None
        }
    
    def _softmax(self, values: List[float]) -> List[float]:
        """Numerically stable softmax"""
        if not values:
            return []
        max_val = max(values)
        exps = [math.exp(v - max_val) for v in values]
        total = sum(exps) or 1.0
        return [e / total for e in exps]
    
    def track_accuracy(self, advisory: Dict, actual_outcome: bool):
        """
        Track whether advisory was accurate (for learning, not mutation).
        Immutable record only.
        """
        record = {
            "advisory": advisory,
            "outcome": actual_outcome,
            "accurate": (
                advisory["recommended_confidence"] > 0.5 and actual_outcome
            ) or (
                advisory["recommended_confidence"] <= 0.5 and not actual_outcome
            )
        }
        self.weights_history.append(record)
        return record
