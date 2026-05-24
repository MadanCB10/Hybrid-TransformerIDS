import xgboost as xgb
import pickle
import numpy as np

class XGBoostClassifierWrapper:
    def __init__(self, n_estimators=100, max_depth=6, learning_rate=0.1, subsample=0.8, random_state=42):
        self.model = xgb.XGBClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            learning_rate=learning_rate,
            subsample=subsample,
            random_state=random_state,
            eval_metric="logloss",
            use_label_encoder=False
        )
        
    def fit(self, X_embeddings: np.ndarray, y: np.ndarray):
        print(f"Training XGBoost classifier on deep embeddings of shape {X_embeddings.shape}...")
        self.model.fit(X_embeddings, y)
        print("XGBoost training complete.")
        return self
        
    def predict(self, X_embeddings: np.ndarray) -> np.ndarray:
        return self.model.predict(X_embeddings)
        
    def predict_proba(self, X_embeddings: np.ndarray) -> np.ndarray:
        return self.model.predict_proba(X_embeddings)
        
    def save(self, path: str):
        with open(path, "wb") as f:
            pickle.dump(self, f)
            
    @staticmethod
    def load(path: str):
        with open(path, "rb") as f:
            return pickle.load(f)
