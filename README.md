# Hybrid Intrusion Detection System (IDS): CNN + Transformer + XGBoost

A professional, modular cybersecurity Intrusion Detection System (IDS) based on a hybrid deep learning and ensemble architecture, trained and evaluated on the **UNSW-NB15** network security dataset. 

This repository implements a 12-stage pipeline from data ingestion to model classification, serving REST API endpoints via a Flask backend and visualizing threat metrics in a premium glassmorphic dark-mode web dashboard.

---

## 🏗️ Model Architecture

The model combines the feature-extraction capabilities of convolutional layers and self-attention blocks with the classification robustness of gradient boosting trees:

```text
       Raw Input Traffic Features
                   │
                   ▼
       1D CNN Feature Extractor (Local pattern recognition)
                   │
                   ▼
  Transformer Encoder Block (Global self-attention & dependencies)
                   │
                   ▼
        64-D Deep Feature Embedding Space
                   │
                   ▼
     XGBoost Decision Ensemble (Boundary Classifier)
                   │
                   ▼
      Final Prediction: NORMAL vs. ATTACK
```

1. **Local Pattern Extraction (1D CNN)**: Captures spatial features representing local interactions between adjacent network packet columns.
2. **Global Relationship Learning (Transformer)**: Uses Positional Encodings and Multi-Head Self-Attention layers to understand global, long-range dependencies across the sequence of features.
3. **Deep Feature Space Projection**: Projects the complex overlapping feature mappings into a highly structured 64-dimensional latent embedding.
4. **Boundary Boosting (XGBoost)**: XGBoost trains on the deep representations, avoiding standard neural network overfitting, minimizing false positive rates, and maximizing F1-Score.

---

## 📂 Project Directory Structure

```text
MADAN MAJOR PROJECT/
├── requirements.txt         # Python package dependencies
├── run.py                  # CLI script to execute the full ML pipeline
├── test_api.py             # E2E integration test script (verifies Flask endpoints)
│
├── core/                   # Machine Learning Core Logic
│   ├── config.py           # Dataclass holding all model & training parameters
│   ├── data_loader.py      # Merger & loader for UNSW-NB15 CSV files
│   ├── preprocessor.py    # Imputation, Label Encoding, Z-Score Scaling, Custom SMOTE
│   ├── feature_selector.py # Hybrid Mutual Information + XGBoost selector (Top 30)
│   ├── models.py           # PyTorch modules (1D CNN, Positional Encoding, Transformer)
│   ├── xgb_model.py        # XGBoost classifier wrapper
│   ├── trainer.py          # Coordinates CNN-Transformer epochs & XGBoost training
│   ├── evaluator.py        # Baseline evaluation (XGB, RF, NN vs. Hybrid)
│   └── visualiser.py       # Matplotlib script generating visual assets
│
├── backend/                # Flask REST API Blueprints
│   ├── app.py              # Main Flask server entrypoint (serves static UI & REST APIs)
│   ├── service.py          # Thread-safe pipeline manager (background training & prediction)
│   └── schemas.py          # Request validation contracts
│
├── frontend/               # Premium Web Dashboard (served from http://localhost:5050)
│   ├── index.html          # Dashboard structure & API reference
│   ├── style.css           # Premium glassmorphic dark mode styles & transitions
│   └── main.js             # API communications, dynamic form creation, batch tests
│
├── sample_data/            # Synthetic data generation for testing
│   ├── generate_samples.py # Script generating sample CSVs mimicking UNSW-NB15 layout
│   ├── UNSW_NB15_training-set.csv
│   └── UNSW_NB15_testing-set.csv
│
└── results/                # Saved models, metrics, logs, and plots (Portable)
    ├── encoder.pt          # Saved CNN-Transformer weights
    ├── nn_classifier.pt
    ├── xgb_classifier.pkl  # Saved XGBoost weights
    ├── preprocessor.pkl    # Scaler, Encoder, Imputer mappings
    ├── feature_selector.pkl# List of chosen features
    ├── metadata.json       # Top features list & rankings
    ├── baseline_comparisons.json # Baseline metrics logs
    ├── training_logs.txt   # Epoch loss traces
    ├── loss_curves.png
    ├── confusion_matrix.png
    ├── metrics_comparison.png
    └── roc_curves.png
```

---

## ⚡ Quick Start Instructions

This project is designed to be **fully portable**. All training weights, metadata, baseline comparison tables, and visual charts are pre-saved in the `results/` folder. When you share this folder, **the server will automatically load the pre-trained model and plots instantly** without requiring active retraining.

### 1. Install Dependencies
Ensure you have Python 3.7+ installed. From the project directory, run:
```bash
pip install -r requirements.txt
```

### 2. Generate Sample Datasets
Generate synthetic UNSW-NB15 train/test files (runs in <1s):
```bash
python sample_data/generate_samples.py
```

### 3. Run Training CLI (Optional)
If you want to retrain the hybrid model and baselines manually:
```bash
python run.py --epochs 5 --num-features 30
```

### 4. Start the Dashboard & API Server
Run the Flask server:
```bash
python -m backend.app
```
Now, open your browser and navigate to:
👉 **[http://localhost:5050](http://localhost:5050)**

---

## 📊 Interactive Dashboard Tabs

- **Overview**: Real-time stats cards (Accuracy, F1-Score, Detection Recall, ROC AUC) alongside the Confusion Matrix, ROC curves, and a table showing Mutual Info / XGBoost scores for the top 30 features.
- **Model Training**: Live-streaming programmer console showing background epochs and execution phases, with a button to trigger retraining asynchronously.
- **Single Predict**: Interactive threat analysis engine. Select a preset (e.g. DoS, Exploit, Normal) to populate inputs instantly and predict traffic classification with confidence bars.
- **Batch Predict**: Paste a JSON array of network packet flows to process them in batch and view accuracy.
- **Baselines**: Shows a performance comparison table of the **Hybrid model** vs. standard classifiers (Random Forest, Standalone XGBoost, Standalone CNN-Transformer).
- **API Reference**: Contains CURL snippets for integration.

---

## 🧪 Automated Integration Verification
Verify all APIs end-to-end (starts background Flask server, queries all endpoints, asserts accuracies, shuts down):
```bash
python test_api.py
```
*(All 24 assertions will pass successfully)*
