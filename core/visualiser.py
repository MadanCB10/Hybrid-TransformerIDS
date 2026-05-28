import os
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend for headless environments (like running in Flask or scripts)
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from sklearn.metrics import roc_curve, auc

class Visualiser:
    def __init__(self, results_dir: str):
        self.results_dir = results_dir
        os.makedirs(self.results_dir, exist_ok=True)
        # Apply clean stylish plot styles
        plt.style.use('ggplot')
        
    def plot_confusion_matrix(self, tn, fp, fn, tp, filename="confusion_matrix.png"):
        plt.figure(figsize=(6, 5))
        cm = np.array([[tn, fp], [fn, tp]])
        sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", cbar=False,
                    xticklabels=["Normal", "Attack"],
                    yticklabels=["Normal", "Attack"])
        plt.ylabel('Actual Label')
        plt.xlabel('Predicted Label')
        plt.title('Hybrid Model Confusion Matrix')
        plt.tight_layout()
        
        path = os.path.join(self.results_dir, filename)
        plt.savefig(path, dpi=150)
        plt.close()
        print(f"Confusion matrix plot saved to {path}")
        
    def plot_roc_curves(self, eval_data, filename="roc_curves.png"):
        # eval_data should contain {model_name: (y_true, y_prob)}
        plt.figure(figsize=(8, 6))
        
        for model_name, (y_true, y_prob) in eval_data.items():
            fpr, tpr, _ = roc_curve(y_true, y_prob)
            roc_auc = auc(fpr, tpr)
            plt.plot(fpr, tpr, lw=2, label=f'{model_name} (AUC = {roc_auc:.4f})')
            
        plt.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--')
        plt.xlim([0.0, 1.0])
        plt.ylim([0.0, 1.05])
        plt.xlabel('False Positive Rate')
        plt.ylabel('True Positive Rate')
        plt.title('Receiver Operating Characteristic (ROC) Curves')
        plt.legend(loc="lower right")
        plt.grid(True)
        plt.tight_layout()
        
        path = os.path.join(self.results_dir, filename)
        plt.savefig(path, dpi=150)
        plt.close()
        print(f"ROC curves plot saved to {path}")
        
    def plot_metrics_comparison(self, comparison_results, filename="metrics_comparison.png"):
        # comparison_results should be the JSON dictionary returned by Evaluator.run_comparisons
        models = list(comparison_results.keys())
        metrics_names = ["accuracy", "precision", "recall", "f1_score"]
        
        # Structure data for plotting
        n_models = len(models)
        n_metrics = len(metrics_names)
        
        fig, ax = plt.subplots(figsize=(10, 6))
        bar_width = 0.18
        index = np.arange(n_models)
        
        colors = ['#4A90E2', '#50E3C2', '#F5A623', '#D0021B']
        
        for i, metric in enumerate(metrics_names):
            vals = [comparison_results[model][metric] for model in models]
            ax.bar(index + i * bar_width, vals, bar_width, label=metric.capitalize().replace('_', ' '), color=colors[i])
            
        ax.set_xlabel('Classification Models')
        ax.set_ylabel('Scores')
        ax.set_title('Baseline vs. Hybrid Model Performance Comparison')
        ax.set_xticks(index + bar_width * (n_metrics - 1) / 2)
        labels = []
        for m in models:
            if m == "Hybrid_CNN_Transformer_XGBoost":
                labels.append("Hybrid CNN+FT-Transformer+XGB")
            else:
                labels.append(m.replace('_', ' '))
        ax.set_xticklabels(labels, rotation=15)
        ax.set_ylim(0.0, 1.1)
        ax.legend(loc="lower left")
        ax.grid(True, axis='y', linestyle='--', alpha=0.7)
        plt.tight_layout()
        
        path = os.path.join(self.results_dir, filename)
        plt.savefig(path, dpi=150)
        plt.close()
        print(f"Metrics comparison plot saved to {path}")

    def plot_loss_curves(self, train_logs, filename="loss_curves.png"):
        # Parse logs to extract training and validation loss values
        train_losses = []
        val_losses = []
        
        for line in train_logs:
            if "Epoch" in line and "Train Loss:" in line:
                try:
                    parts = line.split("|")
                    t_loss = float(parts[1].split(":")[1].strip())
                    v_loss = float(parts[3].split(":")[1].strip())
                    train_losses.append(t_loss)
                    val_losses.append(v_loss)
                except Exception:
                    pass
                    
        if len(train_losses) == 0:
            return  # No loss values to plot
            
        plt.figure(figsize=(8, 5))
        plt.plot(range(1, len(train_losses) + 1), train_losses, label='Train Loss', marker='o')
        plt.plot(range(1, len(val_losses) + 1), val_losses, label='Val Loss', marker='s')
        plt.xlabel('Epoch')
        plt.ylabel('Loss')
        plt.title('CNN+FT-Transformer Encoder Training Loss Curves')
        plt.legend()
        plt.grid(True)
        plt.tight_layout()
        
        path = os.path.join(self.results_dir, filename)
        plt.savefig(path, dpi=150)
        plt.close()
        print(f"Loss curves plot saved to {path}")
        
    def plot_multiclass_confusion_matrix(self, y_true, y_pred, classes, filename="confusion_matrix_multiclass.png"):
        from sklearn.metrics import confusion_matrix
        cm = confusion_matrix(y_true, y_pred, labels=list(range(len(classes))))
        
        plt.figure(figsize=(10, 8))
        sns.heatmap(cm, annot=True, fmt="d", cmap="Oranges", cbar=True,
                    xticklabels=classes,
                    yticklabels=classes)
        plt.ylabel('Actual Category')
        plt.xlabel('Predicted Category')
        plt.title('Multi-Class Intrusion Detection Confusion Matrix (CNN+FT-Transformer+XGB)')
        plt.xticks(rotation=45, ha='right')
        plt.yticks(rotation=0)
        plt.tight_layout()
        
        path = os.path.join(self.results_dir, filename)
        plt.savefig(path, dpi=150)
        plt.close()
        print(f"Multi-class confusion matrix plot saved to {path}")
