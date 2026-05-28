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

class FeatureTokenizer(nn.Module):
    def __init__(self, num_features: int, embed_dim: int, cat_indices=None, cat_num_classes=None):
        super().__init__()
        self.num_features = num_features
        self.embed_dim = embed_dim
        self.cat_indices = cat_indices if cat_indices is not None else []
        self.cat_num_classes = cat_num_classes if cat_num_classes is not None else []
        
        self.num_indices = [i for i in range(num_features) if i not in self.cat_indices]
        
        # Tokenizer for continuous features
        if len(self.num_indices) > 0:
            self.num_weights = nn.Parameter(torch.randn(len(self.num_indices), embed_dim))
            self.num_biases = nn.Parameter(torch.zeros(len(self.num_indices), embed_dim))
            nn.init.xavier_uniform_(self.num_weights)
            
        # Tokenizer for categorical features
        if len(self.cat_indices) > 0:
            self.cat_embeddings = nn.ModuleList([
                nn.Embedding(num_classes, embed_dim) for num_classes in self.cat_num_classes
            ])
            for emb in self.cat_embeddings:
                nn.init.normal_(emb.weight, std=0.01)
                
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        batch_size = x.size(0)
        tokens = torch.zeros(batch_size, self.num_features, self.embed_dim, device=x.device)
        
        # 1. Tokenize continuous features
        if len(self.num_indices) > 0:
            num_x = x[:, self.num_indices]
            num_tokens = num_x.unsqueeze(-1) * self.num_weights.unsqueeze(0) + self.num_biases.unsqueeze(0)
            tokens[:, self.num_indices] = num_tokens
            
        # 2. Tokenize categorical features
        if len(self.cat_indices) > 0:
            for idx, cat_idx in enumerate(self.cat_indices):
                cat_x = x[:, cat_idx].long()
                # Ensure input codes are within range to prevent embedding overflow IndexErrors
                emb_layer = self.cat_embeddings[idx]
                cat_x = torch.clamp(cat_x, 0, emb_layer.num_embeddings - 1)
                cat_token = emb_layer(cat_x)
                tokens[:, cat_idx] = cat_token
                
        return tokens

class CNNTransformerEncoder(nn.Module):
    def __init__(self, input_dim: int, cnn_out_channels: int = 32, kernel_size: int = 3, embed_dim: int = 64, nhead: int = 4, num_layers: int = 2, dim_feedforward: int = 128, dropout: float = 0.1, cat_indices=None, cat_num_classes=None):
        super().__init__()
        self.input_dim = input_dim
        
        # Feature Tokenizer (FT-Transformer layer)
        self.tokenizer = FeatureTokenizer(
            num_features=input_dim,
            embed_dim=embed_dim,
            cat_indices=cat_indices,
            cat_num_classes=cat_num_classes
        )
        
        # 1D CNN Block over feature tokens
        # Input shape: [batch, embed_dim, input_dim]
        self.cnn = nn.Sequential(
            nn.Conv1d(in_channels=embed_dim, out_channels=cnn_out_channels, kernel_size=kernel_size, padding=kernel_size//2),
            nn.BatchNorm1d(cnn_out_channels),
            nn.ReLU(),
            nn.Dropout(dropout)
        )
        
        # Linear projection to Transformer embed_dim
        # CNN output shape: [batch, cnn_out_channels, input_dim]
        # Transposed to: [batch, input_dim, cnn_out_channels]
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
        
        # Pooling to produce fixed size representation
        self.pool = nn.AdaptiveAvgPool1d(1)
        self.embedding_dim = embed_dim

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Input x: [batch, input_dim]
        
        # 1. Feature Tokenization -> Shape: [batch, input_dim, embed_dim]
        tokens = self.tokenizer(x)
        
        # 2. Transpose for CNN -> Shape: [batch, embed_dim, input_dim]
        cnn_in = tokens.transpose(1, 2)
        
        # 3. CNN Feature Extraction -> Shape: [batch, cnn_out_channels, input_dim]
        cnn_out = self.cnn(cnn_in)
        
        # 4. Transpose for Linear Projection -> Shape: [batch, input_dim, cnn_out_channels]
        proj_in = cnn_out.transpose(1, 2)
        
        # 5. Project to embed_dim -> Shape: [batch, input_dim, embed_dim]
        proj_out = self.projection(proj_in)
        
        # 6. Add Positional Encoding
        pos_out = self.pos_encoder(proj_out)
        
        # 7. Self-Attention (Transformer Encoder) -> Shape: [batch, input_dim, embed_dim]
        trans_out = self.transformer_encoder(pos_out)
        
        # 8. Pooling to produce fixed size representation -> Shape: [batch, embed_dim]
        pool_in = trans_out.transpose(1, 2)
        embeddings = self.pool(pool_in).squeeze(2)
        
        return embeddings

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
