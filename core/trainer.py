import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
from sklearn.model_selection import train_test_split
from core.models import CNNTransformerEncoder, CNNTransformerClassifier
from core.xgb_model import XGBoostClassifierWrapper
import os

class HybridTrainer:
    def __init__(self, config):
        self.config = config
        self.device = torch.device(config.device if torch.cuda.is_available() else "cpu")
        self.encoder = None
        self.nn_classifier = None
        self.xgb_classifier = None
        self.xgb_attack_classifier = None
        self.train_logs = []
        
    def train(self, X: np.ndarray, y: np.ndarray, y_attack_cat: np.ndarray = None, val_split: float = 0.2, status_callback=None, cat_indices=None, cat_num_classes=None):
        self.train_logs = []
        
        def log(msg):
            print(msg)
            self.train_logs.append(msg)
            if status_callback:
                status_callback(msg)
                
        log("Starting hybrid model training pipeline...")
        
        # 1. Split training data for validation/early stopping of PyTorch models
        X_train, X_val, y_train, y_val = train_test_split(
            X, y, test_size=val_split, random_state=42, stratify=y
        )
        
        # Downsample strictly for PyTorch NN training to keep it extremely fast (~2 mins)
        nn_limit = 8000
        if X_train.shape[0] > nn_limit:
            X_train_nn, _, y_train_nn, _ = train_test_split(
                X_train, y_train, train_size=nn_limit, random_state=42, stratify=y_train
            )
        else:
            X_train_nn = X_train
            y_train_nn = y_train
            
        log(f"Splitting train data into training ({X_train.shape[0]}) and validation ({X_val.shape[0]})")
        log(f"Downsampling PyTorch NN training subset to {X_train_nn.shape[0]} samples.")
        
        # Convert to Tensors
        X_train_t = torch.tensor(X_train_nn, dtype=torch.float32)
        y_train_t = torch.tensor(y_train_nn, dtype=torch.long)
        X_val_t = torch.tensor(X_val, dtype=torch.float32)
        y_val_t = torch.tensor(y_val, dtype=torch.long)
        
        train_dataset = TensorDataset(X_train_t, y_train_t)
        train_loader = DataLoader(train_dataset, batch_size=self.config.batch_size, shuffle=True)
        
        # 2. Instantiate CNN-Transformer
        log("Initializing CNN+FT-Transformer Architecture...")
        self.encoder = CNNTransformerEncoder(
            input_dim=X.shape[1],
            cnn_out_channels=self.config.cnn_out_channels,
            kernel_size=self.config.kernel_size,
            embed_dim=self.config.embed_dim,
            nhead=self.config.nhead,
            num_layers=self.config.num_transformer_layers,
            dim_feedforward=self.config.dim_feedforward,
            dropout=self.config.dropout,
            cat_indices=cat_indices,
            cat_num_classes=cat_num_classes
        ).to(self.device)
        
        self.nn_classifier = CNNTransformerClassifier(self.encoder, num_classes=2).to(self.device)
        
        criterion = nn.CrossEntropyLoss()
        optimizer = optim.Adam(self.nn_classifier.parameters(), lr=self.config.learning_rate)
        
        # 3. Train Neural Network (CNN + Transformer)
        log(f"Training CNN+FT-Transformer encoder for {self.config.epochs} epochs...")
        
        best_val_loss = float("inf")
        patience_counter = 0
        best_state = None
        
        for epoch in range(1, self.config.epochs + 1):
            self.nn_classifier.train()
            train_loss = 0.0
            correct = 0
            total = 0
            
            for batch_x, batch_y in train_loader:
                batch_x, batch_y = batch_x.to(self.device), batch_y.to(self.device)
                
                optimizer.zero_grad()
                logits = self.nn_classifier(batch_x)
                loss = criterion(logits, batch_y)
                loss.backward()
                optimizer.step()
                
                train_loss += loss.item() * batch_x.size(0)
                _, preds = torch.max(logits, 1)
                correct += (preds == batch_y).sum().item()
                total += batch_x.size(0)
                
            train_loss /= total
            train_acc = correct / total
            
            # Validation
            self.nn_classifier.eval()
            val_loss = 0.0
            val_correct = 0
            val_total = 0
            
            with torch.no_grad():
                val_x, val_y = X_val_t.to(self.device), y_val_t.to(self.device)
                val_logits = self.nn_classifier(val_x)
                v_loss = criterion(val_logits, val_y)
                val_loss = v_loss.item()
                _, val_preds = torch.max(val_logits, 1)
                val_correct = (val_preds == val_y).sum().item()
                val_total = val_x.size(0)
                
            val_acc = val_correct / val_total
            
            log(f"Epoch {epoch}/{self.config.epochs} | Train Loss: {train_loss:.4f} | Train Acc: {train_acc:.4f} | Val Loss: {val_loss:.4f} | Val Acc: {val_acc:.4f}")
            
            # Early Stopping Check
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                best_state = {
                    'encoder_state': self.encoder.state_dict().copy(),
                    'classifier_state': self.nn_classifier.state_dict().copy()
                }
                patience_counter = 0
            else:
                patience_counter += 1
                # Disabled early stopping break to ensure all epochs are run
                # if patience_counter >= self.config.early_stopping_patience:
                #     log(f"Early stopping triggered at epoch {epoch}. Restoring best model state.")
                #     break
                pass
                    
        # Restore best model state
        if best_state is not None:
            self.encoder.load_state_dict(best_state['encoder_state'])
            self.nn_classifier.load_state_dict(best_state['classifier_state'])
            
        # 4. Extract Deep Embeddings for the full training dataset
        log("Extracting deep feature embeddings using trained CNN+FT-Transformer encoder...")
        self.encoder.eval()
        with torch.no_grad():
            full_x_t = torch.tensor(X, dtype=torch.float32).to(self.device)
            embeddings = self.encoder(full_x_t).cpu().numpy()
            
        log(f"Extracted embeddings shape: {embeddings.shape}")
        
        # 5. Train XGBoost on Deep Embeddings
        self.xgb_classifier = XGBoostClassifierWrapper(
            n_estimators=self.config.xgb_n_estimators,
            max_depth=self.config.xgb_max_depth,
            learning_rate=self.config.xgb_learning_rate,
            subsample=self.config.xgb_subsample,
            random_state=42
        )
        self.xgb_classifier.fit(embeddings, y)
        
        # 6. Train Secondary Multi-class XGBoost for specific attack categories
        if y_attack_cat is not None:
            log("Training secondary multi-class XGBoost classifier for specific attack categories...")
            self.xgb_attack_classifier = XGBoostClassifierWrapper(
                n_estimators=self.config.xgb_n_estimators,
                max_depth=self.config.xgb_max_depth,
                learning_rate=self.config.xgb_learning_rate,
                subsample=self.config.xgb_subsample,
                random_state=42
            )
            # Filter to only attack samples
            attack_mask = (y == 1)
            X_attacks = X[attack_mask]
            y_attacks = y_attack_cat[attack_mask]
            y_attacks_mapped = y_attacks - 1  # Shift down to [0..8] for XGBoost
            
            # Compute class weights to address extreme class imbalance of attack categories (e.g. Analysis, Worms)
            from sklearn.utils.class_weight import compute_sample_weight
            weights = compute_sample_weight(class_weight='balanced', y=y_attacks_mapped)
            
            log("Training secondary multi-class XGBoost classifier with balanced class weights...")
            self.xgb_attack_classifier.model.fit(X_attacks, y_attacks_mapped, sample_weight=weights)
            log("Secondary multi-class XGBoost classifier training complete.")
            
        log("Hybrid model training pipeline completed successfully!")
        
    def predict(self, X: np.ndarray) -> np.ndarray:
        self.encoder.eval()
        with torch.no_grad():
            X_t = torch.tensor(X, dtype=torch.float32).to(self.device)
            embeddings = self.encoder(X_t).cpu().numpy()
        return self.xgb_classifier.predict(embeddings)
        
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        self.encoder.eval()
        with torch.no_grad():
            X_t = torch.tensor(X, dtype=torch.float32).to(self.device)
            embeddings = self.encoder(X_t).cpu().numpy()
        return self.xgb_classifier.predict_proba(embeddings)
        
    def predict_attack_cat(self, X: np.ndarray) -> np.ndarray:
        if self.xgb_attack_classifier is None:
            raise ValueError("Secondary attack category classifier is not trained/loaded.")
        preds = self.xgb_attack_classifier.predict(X)
        return preds + 1  # Shift back up to [1..9]
        
    def predict_attack_cat_proba(self, X: np.ndarray) -> np.ndarray:
        if self.xgb_attack_classifier is None:
            raise ValueError("Secondary attack category classifier is not trained/loaded.")
        return self.xgb_attack_classifier.predict_proba(X)
        
    def save(self, directory: str):
        os.makedirs(directory, exist_ok=True)
        # Save PyTorch encoder weights
        torch.save(self.encoder.state_dict(), os.path.join(directory, "encoder.pt"))
        torch.save(self.nn_classifier.state_dict(), os.path.join(directory, "nn_classifier.pt"))
        # Save XGBoost wrapper
        self.xgb_classifier.save(os.path.join(directory, "xgb_classifier.pkl"))
        if self.xgb_attack_classifier is not None:
            self.xgb_attack_classifier.save(os.path.join(directory, "xgb_attack_classifier.pkl"))
        # Save config params as text
        with open(os.path.join(directory, "training_logs.txt"), "w") as f:
            f.write("\n".join(self.train_logs))
            
    def load(self, directory: str, input_dim: int):
        import json
        metadata_path = os.path.join(directory, "metadata.json")
        cat_indices = None
        cat_num_classes = None
        if os.path.exists(metadata_path):
            try:
                with open(metadata_path, "r") as f:
                    meta = json.load(f)
                    cat_indices = meta.get("cat_indices")
                    cat_num_classes = meta.get("cat_num_classes")
            except Exception as e:
                print(f"Warning: Failed to load tokenizer metadata: {e}")
                
        self.encoder = CNNTransformerEncoder(
            input_dim=input_dim,
            cnn_out_channels=self.config.cnn_out_channels,
            kernel_size=self.config.kernel_size,
            embed_dim=self.config.embed_dim,
            nhead=self.config.nhead,
            num_layers=self.config.num_transformer_layers,
            dim_feedforward=self.config.dim_feedforward,
            dropout=self.config.dropout,
            cat_indices=cat_indices,
            cat_num_classes=cat_num_classes
        ).to(self.device)
        self.encoder.load_state_dict(torch.load(os.path.join(directory, "encoder.pt"), map_location=self.device))
        
        self.nn_classifier = CNNTransformerClassifier(self.encoder, num_classes=2).to(self.device)
        self.nn_classifier.load_state_dict(torch.load(os.path.join(directory, "nn_classifier.pt"), map_location=self.device))
        
        self.xgb_classifier = XGBoostClassifierWrapper.load(os.path.join(directory, "xgb_classifier.pkl"))
        attack_path = os.path.join(directory, "xgb_attack_classifier.pkl")
        if os.path.exists(attack_path):
            self.xgb_attack_classifier = XGBoostClassifierWrapper.load(attack_path)
        else:
            self.xgb_attack_classifier = None
        return self
