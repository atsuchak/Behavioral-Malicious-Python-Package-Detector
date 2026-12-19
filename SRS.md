# Software Requirements Specification (SRS)
**Project Title:** Behavioral Malicious Python Package Detector  
**Course:** CSE 3812: Artificial Intelligence Laboratory (Fall 26, Section H)  
**Domain:** Cybersecurity | Software Supply Chain Security | Machine Learning  
**Dataset:** QUT-DV25 (Harvard Dataverse DOI: `10.7910/DVN/LBMXJY`, License: CC0 1.0 Public Domain)  
**Stack:** Python 3.10+, Scikit-learn, Pandas, NumPy, Streamlit, Matplotlib, Seaborn, Joblib

---

## 1. Course Directory Summary

| Field | Specification |
|---|---|
| **Project Title** | Behavioral Malicious Python Package Detector |
| **Category** | Cybersecurity \| Software Supply Chain Security \| Machine Learning |
| **Description** | A machine learning system that analyzes runtime and installation behavioral traces of Python packages collected in an isolated sandbox to classify packages as Malicious or Benign. It merges multi-layer system telemetry (file access, system calls, network TCP activity, and dependency patterns), compares four supervised classifiers, and serves an interactive dashboard for model evaluation and behavioral prediction. |
| **Core Techniques** | 1. Random Forest, 2. Logistic Regression, 3. K-Nearest Neighbors (KNN), 4. Gaussian Naive Bayes, 5. StandardScaler Feature Scaling, 6. Stratified 70/15/15 Train-Validation-Test Split. |

| **Advanced Components** | Multi-layer trace merging across 5 behavioral CSV datasets, feature selection (top ~36 behavioral features), Validation-based security threshold tuning (maximizing malicious Recall), 4-layer behavioral risk breakdown (File, Syscall, Network/TCP, Directory/Install), and a Streamlit web app supporting held-out sample testing, manual simulation, and batch CSV prediction. |
---

## 2. Problem Statement & Project Scope

- **Core Problem:** Third-party Python packages (PyPI) can contain hidden malicious code that reads sensitive directories (such as `/root` or `/etc`), spawns unauthorized processes, or exfiltrates data over unexpected network ports.
- **In-Scope:** Binary classification (`0` = Benign, `1` = Malicious) using real public behavioral data, comparative evaluation of 4 classifiers, and an interactive Streamlit web UI.
- **Out-of-Scope (Strict Boundary):** The system does **not** generate fake/synthetic datasets and does **not** execute or scan raw `.py`, `.zip`, `.tar.gz`, or `.exe` files. Live sandboxing is outside the scope of this project.

---

## 3. Dataset & Preprocessing Specification

**Source:** QUT-DV25 Processed Datasets stored in `Dataset/`. Every CSV contains **14,271 packages** (rows), keyed by `Package_Name`, with binary target `Level` (`1` = Malicious, `0` = Benign).

| File in `Dataset/` | Numeric Features | Key Behavioral Signals | Usage |
|---|---|---|---|
| `QUT-DV25_Filetop_Traces.csv` | 4 | `Total_Reads`, `Total_Writes`, read/write data transfer | Merge numeric cols |
| `QUT-DV25_Install_Traces.csv` | 3 | `Total_Dependency_Count`, direct/indirect counts | Merge numeric cols |
| `QUT-DV25_Opensnoop_Traces.csv` | 12 | `Total_Paths`, `Total_Error`, `Total_ File_Descriptor`, dir access | Merge numeric cols |
| `QUT-DV25_SysCall_Traces.csv` | 22 | File, Memory, Network, Process, IO, Time, IPC, Security ops | Merge numeric cols |
| `QUT-DV25_TCP_Traces.csv` | 7 | `Remote_IP_Address_Access`, `Remote_Port_Access`, entries | Merge numeric cols |
| `QUT-DV25_Pattern_Traces.csv` | 0 (10 text) | Sequential syscall patterns (`Pattern_1` to `Pattern_10`) | Optional / drop |

### Preprocessing & Split Pipeline
- **Merge & Clean:** Inner join the 5 numeric CSVs on `Package_Name`, verify single `Level` target, strip whitespace in column names (note `Total_ File_Descriptor`), handle missing values (median imputation) and duplicates.
- **Feature Selection:** From 48 merged numeric features, remove zero-variance or highly redundant columns (correlation > 0.95) to retain a clean ~36-feature set. Save final feature names in `artifacts/feature_columns.json`.
- **Data Split (3-Way Stratified):** **70% Train** (~9,989 rows), **15% Validation** (~2,141 rows), **15% Test** (~2,141 rows) with `random_state=42`. Validation is used for hyperparameter tuning and model selection; Test is held out for final evaluation and UI demo samples.
- **Scaling:** Fit `StandardScaler` on **Train only**, then transform Validation and Test. Save scaler to `artifacts/scaler.joblib`.

---

## 4. Machine Learning Models & Evaluation

- **Required Models (4 Supervised Classifiers):**
  1. **Random Forest Classifier** (tree ensemble, feature importance)
  2. **Logistic Regression** (linear baseline, scaled features)
  3. **K-Nearest Neighbors (KNN)** (distance-based, tune `k` on Validation)
  4. **Gaussian Naive Bayes** (probabilistic baseline)
- **Evaluation & Security Threshold Tuning:** Compute Accuracy, Precision, Recall, F1-Score, and Confusion Matrix on Validation and held-out Test sets. Tune the probability decision threshold on the **15% Validation set** to prioritize high Recall (minimizing missed malicious packages / False Negatives), and store the optimal threshold in `artifacts/metrics.json`.
- **Saved Artifacts:** Store trained models (`artifacts/*.joblib`), comparison metrics & tuned threshold (`artifacts/metrics.json`), held-out test samples (`artifacts/test_samples.csv`) plus a ready-to-upload demo file (`artifacts/demo_upload_samples.csv`, 15 unseen test rows without labels for live CSV demo), and evaluation plots.

---

## 5. Streamlit Web Application Specification (`app.py`)

A clean, single-page (1-tab) Streamlit web application focused on **Package Behavior Prediction**:

- **Mode A (Held-out Test Sample):** Dropdown or random button to pick a real unseen package from `test_samples.csv`, show its behavioral stats, predict Malicious/Benign, and compare against true label.
- **Mode B (Manual Behavior Input):** Numeric inputs/sliders for top behavioral features (rest filled with train medians) to test live what-if behavior changes.
- **Mode C (Behavioral CSV Upload):** Upload a merged feature CSV (such as `demo_upload_samples.csv` from the unseen Test set) for batch prediction, confidence scores, and downloadable results CSV.
- **Output & 4-Layer Risk Breakdown:** Final verdict badge, confidence %, individual votes from all 4 models, top suspicious signals, and a **4-Layer Risk Breakdown** (File Access Risk, Syscall Risk, Network/TCP Risk, Directory & Install Risk).

> **Note:** Model comparison metrics (Accuracy, Precision, Recall, F1-Score), confusion matrices, feature importance plots, and result analysis & interpretation for all 4 models are generated in `artifacts/` (`src/evaluate.py`) and documented in `README.md` per the course guidelines.

---

## 6. Technical Stack, Architecture & Course Compliance

- **Language & Libraries:** Python 3.10+, `numpy`, `pandas`, `scikit-learn`, `streamlit`, `matplotlib`, `seaborn`, `joblib`.
- **Target Project Structure:**

```text
Dataset/                  # Raw QUT-DV25 CSV files (6 files)
src/
  preprocess.py           # Merge, clean, feature selection, 70/15/15 split, scaling
  train.py                # Train 4 models, tune on validation, save to artifacts/
  evaluate.py             # Evaluate on test set, save metrics.json & plots
  predict.py              # Shared inference helper for single & batch prediction
artifacts/                # Saved .joblib models, scaler, metrics, test_samples.csv
app.py                    # Streamlit web application
requirements.txt          # Pinned Python dependencies
README.md                 # Problem, methodology, implementation, results
```

- **GitHub & Lab Rules:** Separate branch per team member using `modelname_studentID` format, equal commit history, full documentation in `README.md`, and repo link submitted in the course Excel sheet.
