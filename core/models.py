import torch
import torch.nn as nn
import math

class PositionalEncoding(nn.Module):
    def __init__(self, d_model: int, max_len: int = 100):
        super().__init__()
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model))
        
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        pe = pe.unsqueeze(0)  # Shape: [1, max_len, d_model]
        self.register_buffer('pe', pe)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x shape: [batch_size, seq_len, d_model]
        x = x + self.pe[:, :x.size(1)]
        return x

class CNNTransformerEncoder(nn.Module):
    def __init__(self, input_dim: int, cnn_out_channels: int = 32, kernel_size: int = 3, embed_dim: int = 64, nhead: int = 4, num_layers: int = 2, dim_feedforward: int = 128, dropout: float = 0.1):
        super().__init__()
        self.input_dim = input_dim
        
        # 1D CNN Block
        # Input shape: [batch, 1, input_dim]
        self.cnn = nn.Sequential(
            nn.Conv1d(in_channels=1, out_channels=cnn_out_channels, kernel_size=kernel_size, padding=kernel_size//2),
            nn.BatchNorm1d(cnn_out_channels),
            nn.ReLU(),
            nn.Dropout(dropout)
        )
        
        # Linear projection to Transformer embed_dim
        # CNN output shape: [batch, cnn_out_channels, input_dim]
        # Transposed to: [batch, input_dim, cnn_out_channels]
        # Project each position's cnn channels to embed_dim
        self.projection = nn.Linear(cnn_out_channels, embed_dim)
        
        # Positional Encoding
        self.pos_encoder = PositionalEncoding(embed_dim, max_len=input_dim)
        
        # Transformer Encoder
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=embed_dim,
            nhead=nhead,
            dim_feedforward=dim_feedforward,
            dropout=dropout,
            batch_first=True
        )
        self.transformer_encoder = nn.TransformerEncoder(encoder_layer, num_layers=num_layers)
        
        # Pooling / Flattening to generate Deep Embedding
        # Sequence shape: [batch, input_dim, embed_dim]
        # Global average pool over sequence length: [batch, embed_dim]
        self.pool = nn.AdaptiveAvgPool1d(1)
        
        self.embedding_dim = embed_dim

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Input x: [batch, input_dim]
        x = x.unsqueeze(1)  # [batch, 1, input_dim]
        
        # CNN feature extraction
        x = self.cnn(x)     # [batch, cnn_out_channels, input_dim]
        
        # Transpose for Transformer: seq_len = input_dim, features = cnn_out_channels
        x = x.transpose(1, 2)  # [batch, input_dim, cnn_out_channels]
        
        # Project to embed_dim
        x = self.projection(x) # [batch, input_dim, embed_dim]
        
        # Add positional encoding
        x = self.pos_encoder(x)
        
        # Transformer self-attention
        x = self.transformer_encoder(x) # [batch, input_dim, embed_dim]
        
        # Pooling to produce fixed size representation
        x = x.transpose(1, 2)  # [batch, embed_dim, input_dim]
        x = self.pool(x).squeeze(2)  # [batch, embed_dim]
        
        return x

class CNNTransformerClassifier(nn.Module):
    def __init__(self, encoder: CNNTransformerEncoder, num_classes: int = 2):
        super().__init__()
        self.encoder = encoder
        self.fc = nn.Sequential(
            nn.Linear(encoder.embedding_dim, 32),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(32, num_classes)
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        embeddings = self.encoder(x)
        logits = self.fc(embeddings)
        return logits
