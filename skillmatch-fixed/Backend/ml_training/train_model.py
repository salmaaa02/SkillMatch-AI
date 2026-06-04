import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report

DATA_PATH  = "ml_training/data/processed_dataset.csv"
MODEL_PATH = "ml_training/hiring_model.pkl"

df = pd.read_csv(DATA_PATH)

X = df.drop(columns=["hired"])
y = df["hired"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

model = LogisticRegression(max_iter=1000)
model.fit(X_train, y_train)

y_pred = model.predict(X_test)

print("\nModel Evaluation")
print("Accuracy:", accuracy_score(y_test, y_pred))
print("\nClassification Report:")
print(classification_report(y_test, y_pred))

joblib.dump(model, MODEL_PATH)

# BUG FIX: was "print(...)" → should be "print(...)"
print(f"\nModel trained and saved to {MODEL_PATH}")
