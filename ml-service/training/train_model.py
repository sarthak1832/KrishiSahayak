"""
KrishiSahayak - Model Training Script
======================================
Trains a crop recommendation model on Maharashtra agricultural data.

Concepts explained for beginners:
- Classification: Teaching a computer to categorize (e.g., which crop suits these conditions)
- Random Forest: An ensemble of many decision trees that vote for the answer
- XGBoost: Gradient boosting - each tree corrects the errors of the previous one
- Train-Test Split: Hold out 20% of data to evaluate how well model generalizes
- Feature Importance: Which inputs (N, P, K...) matter most for prediction
"""

import pandas as pd
import numpy as np
import pickle
import os
import json
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    top_k_accuracy_score,
)
import warnings
warnings.filterwarnings("ignore")

# Try to import XGBoost (optional - Windows users can use this)
try:
    import xgboost as xgb
    XGBOOST_AVAILABLE = True
    print("✅ XGBoost available")
except ImportError:
    XGBOOST_AVAILABLE = False
    print("⚠️  XGBoost not installed. Using Random Forest only.")
    print("    To install: pip install xgboost")

# Try to import SHAP for explainability
try:
    import shap
    SHAP_AVAILABLE = True
except ImportError:
    SHAP_AVAILABLE = False

# ──────────────────────────────────────────────
# STEP 1: Load and inspect data
# ──────────────────────────────────────────────

def load_data(filepath: str = "data/maharashtra_crop_data.csv") -> pd.DataFrame:
    """
    Load dataset and perform basic checks.

    Why do we check data?
    - Missing values can crash the model
    - Outliers can bias predictions
    - Duplicate rows inflate accuracy metrics
    """
    print("📥 Loading dataset...")
    df = pd.read_csv(filepath)

    print(f"✅ Shape: {df.shape}")
    print(f"📊 Columns: {list(df.columns)}")
    print(f"🌱 Crops: {df['label'].unique()}")
    print(f"📍 Districts: {df['district'].nunique()} districts")

    # Check for issues
    print(f"\n🔍 Missing values:\n{df.isnull().sum()}")
    print(f"🔄 Duplicate rows: {df.duplicated().sum()}")

    # Remove duplicates if any
    df = df.drop_duplicates()

    return df


# ──────────────────────────────────────────────
# STEP 2: Feature engineering
# ──────────────────────────────────────────────

def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Create derived features that help the model understand
    the data better.

    Example:
    - NPK_ratio: Balance of nutrients
    - temp_humidity_index: Combined climate stress
    """
    df = df.copy()

    # NPK nutrient balance
    df["NPK_total"] = df["N"] + df["P"] + df["K"]
    df["NP_ratio"] = df["N"] / (df["P"] + 1)  # +1 to avoid division by zero
    df["NK_ratio"] = df["N"] / (df["K"] + 1)
    df["PK_ratio"] = df["P"] / (df["K"] + 1)

    # Climate features
    df["temp_humidity"] = df["temperature"] * df["humidity"] / 100
    df["rainfall_per_degree"] = df["rainfall"] / (df["temperature"] + 1)

    return df


# ──────────────────────────────────────────────
# STEP 3: Prepare features for training
# ──────────────────────────────────────────────

def prepare_features(df: pd.DataFrame):
    """
    Convert data into numerical format that ML models understand.

    Why LabelEncoder?
    - Models need numbers, not text
    - LabelEncoder: "Rice"→0, "Wheat"→1, "Cotton"→2, etc.

    Why StandardScaler?
    - Prevents features with large ranges (rainfall: 500-2000)
      from dominating features with small ranges (pH: 5-8)
    """

    # Encode district as a number
    district_encoder = LabelEncoder()
    df["district_encoded"] = district_encoder.fit_transform(df["district"])

    # Features for training (numerical)
    feature_cols = [
        "N", "P", "K", "pH", "temperature", "humidity", "rainfall",
        "district_encoded",
        "NPK_total", "NP_ratio", "NK_ratio", "PK_ratio",
        "temp_humidity", "rainfall_per_degree"
    ]

    X = df[feature_cols]

    # Target (what we're predicting)
    label_encoder = LabelEncoder()
    y = label_encoder.fit_transform(df["label"])

    print(f"\n✅ Features: {len(feature_cols)} columns")
    print(f"🎯 Classes: {list(label_encoder.classes_)}")
    print(f"📊 Dataset: {X.shape[0]:,} rows × {X.shape[1]} features")

    # Scale features
    # Note: Random Forest doesn't strictly need scaling but it helps
    # when we compare feature importances
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    X_scaled = pd.DataFrame(X_scaled, columns=feature_cols)

    return X_scaled, y, label_encoder, district_encoder, scaler, feature_cols


# ──────────────────────────────────────────────
# STEP 4: Train Random Forest
# ──────────────────────────────────────────────

def train_random_forest(X_train, y_train, X_test, y_test, label_encoder):
    """
    RANDOM FOREST EXPLAINED:

    Imagine 100 experts (trees) each looking at a random subset of your data
    and a random subset of features. Each expert gives their opinion.
    The final answer is the majority vote.

    WHY IT'S GREAT:
    - Handles non-linear relationships (e.g., pH 6.5 is ideal for wheat, not 5.0 or 8.0)
    - Robust to outliers
    - Gives feature importance scores
    - Works well with medium-sized datasets

    Parameters:
    - n_estimators=200: Number of trees (more = better, but slower)
    - max_depth=20: How deep each tree can grow
    - min_samples_split=5: Minimum samples needed to split a node
    - n_jobs=-1: Use all CPU cores
    """
    print("\n🌲 Training Random Forest Classifier...")
    print("   This may take 2-3 minutes on 50K records...\n")

    rf_model = RandomForestClassifier(
        n_estimators=200,
        max_depth=20,
        min_samples_split=5,
        min_samples_leaf=2,
        max_features="sqrt",  # sqrt of features at each split
        class_weight="balanced",  # Handle imbalanced classes
        random_state=42,
        n_jobs=-1,
        verbose=1,
    )

    rf_model.fit(X_train, y_train)

    # Evaluate on test set
    y_pred = rf_model.predict(X_test)
    y_proba = rf_model.predict_proba(X_test)

    accuracy = accuracy_score(y_test, y_pred)
    top3_accuracy = top_k_accuracy_score(y_test, y_proba, k=3)

    print(f"\n✅ Random Forest Results:")
    print(f"   Accuracy (Top-1): {accuracy:.4f} ({accuracy*100:.2f}%)")
    print(f"   Accuracy (Top-3): {top3_accuracy:.4f} ({top3_accuracy*100:.2f}%)")
    print(f"\n📊 Classification Report:")
    print(classification_report(y_test, y_pred, target_names=label_encoder.classes_))

    # Feature importance
    feature_importance = pd.DataFrame({
        "feature": X_train.columns,
        "importance": rf_model.feature_importances_
    }).sort_values("importance", ascending=False)

    print(f"\n🔑 Feature Importance:")
    print(feature_importance.to_string(index=False))

    return rf_model, accuracy


# ──────────────────────────────────────────────
# STEP 5: Train XGBoost (Windows alternative)
# ──────────────────────────────────────────────

def train_xgboost(X_train, y_train, X_test, y_test, label_encoder):
    """
    XGBOOST EXPLAINED:

    XGBoost = eXtreme Gradient Boosting

    Unlike Random Forest (parallel trees), XGBoost builds trees SEQUENTIALLY.
    Each new tree tries to fix the mistakes of all previous trees.

    WHY IT'S OFTEN BETTER:
    - Handles complex patterns better
    - Usually 2-5% higher accuracy than Random Forest
    - Faster inference (prediction) time
    - Built-in regularization prevents overfitting

    WHEN TO USE:
    - You have time to tune hyperparameters
    - Windows users who can install XGBoost easily
    - When you need maximum accuracy
    """
    if not XGBOOST_AVAILABLE:
        print("⚠️  XGBoost not available. Skipping.")
        return None, 0.0

    print("\n🚀 Training XGBoost Classifier...")
    print("   This may take 3-5 minutes on 50K records...\n")

    n_classes = len(np.unique(y_train))

    xgb_model = xgb.XGBClassifier(
        n_estimators=300,
        max_depth=8,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_alpha=0.1,          # L1 regularization
        reg_lambda=1.0,         # L2 regularization
        objective="multi:softprob",
        num_class=n_classes,
        eval_metric="mlogloss",
        use_label_encoder=False,
        random_state=42,
        n_jobs=-1,
        tree_method="hist",     # Fast histogram method
    )

    # Early stopping - stop training if no improvement for 20 rounds
    eval_set = [(X_test, y_test)]
    xgb_model.fit(
        X_train, y_train,
        eval_set=eval_set,
        verbose=50,
    )

    y_pred = xgb_model.predict(X_test)
    y_proba = xgb_model.predict_proba(X_test)

    accuracy = accuracy_score(y_test, y_pred)
    top3_accuracy = top_k_accuracy_score(y_test, y_proba, k=3)

    print(f"\n✅ XGBoost Results:")
    print(f"   Accuracy (Top-1): {accuracy:.4f} ({accuracy*100:.2f}%)")
    print(f"   Accuracy (Top-3): {top3_accuracy:.4f} ({top3_accuracy*100:.2f}%)")
    print(f"\n📊 Classification Report:")
    print(classification_report(y_test, y_pred, target_names=label_encoder.classes_))

    return xgb_model, accuracy


# ──────────────────────────────────────────────
# STEP 6: Save models and metadata
# ──────────────────────────────────────────────

def save_models(
    best_model,
    model_name: str,
    label_encoder: LabelEncoder,
    district_encoder: LabelEncoder,
    scaler: StandardScaler,
    feature_cols: list,
    accuracy: float,
    save_dir: str = "saved_models"
):
    """
    Save everything the prediction API needs:
    - model.pkl: The trained model
    - label_encoder.pkl: Converts numbers back to crop names
    - district_encoder.pkl: Converts district names to numbers
    - scaler.pkl: Same scaling as training
    - metadata.json: Information about the model
    """
    os.makedirs(save_dir, exist_ok=True)

    # Save model
    model_path = os.path.join(save_dir, "model.pkl")
    with open(model_path, "wb") as f:
        pickle.dump(best_model, f)
    print(f"💾 Model saved: {model_path}")

    # Save encoders and scaler
    with open(os.path.join(save_dir, "label_encoder.pkl"), "wb") as f:
        pickle.dump(label_encoder, f)

    with open(os.path.join(save_dir, "district_encoder.pkl"), "wb") as f:
        pickle.dump(district_encoder, f)

    with open(os.path.join(save_dir, "scaler.pkl"), "wb") as f:
        pickle.dump(scaler, f)

    # Save metadata (human-readable info)
    metadata = {
        "model_name": model_name,
        "accuracy": round(accuracy, 4),
        "accuracy_pct": f"{accuracy*100:.2f}%",
        "feature_columns": feature_cols,
        "crops": list(label_encoder.classes_),
        "districts": list(district_encoder.classes_),
        "version": "1.0.0",
        "framework": "scikit-learn",
    }

    metadata_path = os.path.join(save_dir, "metadata.json")
    with open(metadata_path, "w") as f:
        json.dump(metadata, f, indent=2)

    print(f"📋 Metadata saved: {metadata_path}")
    print(f"\n🎯 Model accuracy: {accuracy*100:.2f}%")
    print(f"🌱 Crops supported: {metadata['crops']}")

    return metadata


# ──────────────────────────────────────────────
# STEP 7: Main training pipeline
# ──────────────────────────────────────────────

def main():
    print("=" * 60)
    print("   KrishiSahayak - Model Training Pipeline")
    print("=" * 60)

    # 1. Load data
    df = load_data("data/maharashtra_crop_data.csv")

    # 2. Feature engineering
    df = engineer_features(df)

    # 3. Prepare features
    X, y, label_encoder, district_encoder, scaler, feature_cols = prepare_features(df)

    # 4. Train-test split
    # 80% training, 20% testing
    # stratify=y ensures each crop is proportionally represented in both splits
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print(f"\n📊 Train size: {len(X_train):,} samples")
    print(f"🧪 Test size:  {len(X_test):,} samples")

    # 5. Train models
    rf_model, rf_accuracy = train_random_forest(
        X_train, y_train, X_test, y_test, label_encoder
    )

    xgb_model, xgb_accuracy = train_xgboost(
        X_train, y_train, X_test, y_test, label_encoder
    )

    # 6. Choose best model
    if XGBOOST_AVAILABLE and xgb_accuracy > rf_accuracy:
        best_model = xgb_model
        best_accuracy = xgb_accuracy
        model_name = "XGBoost"
        print(f"\n🏆 Best Model: XGBoost ({xgb_accuracy*100:.2f}% > {rf_accuracy*100:.2f}%)")
    else:
        best_model = rf_model
        best_accuracy = rf_accuracy
        model_name = "RandomForest"
        print(f"\n🏆 Best Model: Random Forest ({rf_accuracy*100:.2f}%)")

    # 7. Save
    metadata = save_models(
        best_model=best_model,
        model_name=model_name,
        label_encoder=label_encoder,
        district_encoder=district_encoder,
        scaler=scaler,
        feature_cols=feature_cols,
        accuracy=best_accuracy,
    )

    print("\n" + "=" * 60)
    print("✅ Training Complete!")
    print(f"   Model: {model_name}")
    print(f"   Accuracy: {best_accuracy*100:.2f}%")
    print(f"   Files saved in: saved_models/")
    print("=" * 60)


if __name__ == "__main__":
    main()
