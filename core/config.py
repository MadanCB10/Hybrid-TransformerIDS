import os
from dataclasses import dataclass, field

@dataclass
class ModelConfig:
    # Data paths
    _workspace_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    train_path: str = os.path.join(_workspace_dir, "data", "UNSW_NB15_training-set.parquet")
    test_path: str = os.path.join(_workspace_dir, "data", "UNSW_NB15_testing-set.parquet")
    results_dir: str = os.path.join(_workspace_dir, "results")
    
    # Preprocessing & Features
    target_col: str = "label"
    attack_cat_col: str = "attack_cat"
    id_cols: list = field(default_factory=lambda: ["id"])
    num_features: int = 30  # Top features to select
    use_smote: bool = True
    
    # CNN Hyperparameters
    cnn_out_channels: int = 32
    kernel_size: int = 3
    
    # Transformer Hyperparameters
    embed_dim: int = 64  # Output of CNN will be projected to this
    nhead: int = 4
    num_transformer_layers: int = 2
    dim_feedforward: int = 128
    dropout: float = 0.1
    
    # Training Parameters
    batch_size: int = 64
    epochs: int = 15
    learning_rate: float = 0.001
    early_stopping_patience: int = 5
    device: str = "cpu"  # Will default to cpu but can be set to cuda
    
    # XGBoost Hyperparameters
    xgb_n_estimators: int = 100
    xgb_max_depth: int = 6
    xgb_learning_rate: float = 0.1
    xgb_subsample: float = 0.8
    
    def __post_init__(self):
        os.makedirs(self.results_dir, exist_ok=True)
