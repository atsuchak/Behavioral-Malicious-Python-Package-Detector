# Behavioral Malicious Python Package Detector

A machine learning system that classifies Python (PyPI) packages as **Benign (`0`)** or **Malicious (`1`)** using pre-collected runtime and installation sandbox behavioral traces from the **QUT-DV25** dataset.

Built for **CSE 3812: Artificial Intelligence Laboratory** (Fall 26, Section H) by team **2close2sleep**.

---

## Table of Contents

- [Problem Statement & Scope](#problem-statement--scope)
- [Dataset](#dataset)
- [Methodology & Pipeline](#methodology--pipeline)
- [Model Comparison Results](#model-comparison-results)
- [Result Interpretation](#result-interpretation)
- [Streamlit Web Application](#streamlit-web-application)
- [Project Structure](#project-structure)
- [How to Run](#how-to-run)
- [Course Compliance & Git Workflow](#course-compliance--git-workflow)

---

## Problem Statement & Scope

Third-party PyPI packages can hide malicious behavior that reads sensitive directories (such as `/root` or `/etc`), spawns unauthorized processes, or contacts unexpected remote IPs and ports during installation or execution.

**In-Scope**
- Binary classification (`0` = Benign, `1` = Malicious) using real public sandbox behavioral telemetry.
- Comparative evaluation of four supervised classifiers (`Random Forest`, `Logistic Regression`, `KNN`, `Gaussian Naive Bayes`).
- Validation-based probability threshold tuning to prioritize malicious Recall.
- Interactive single-page Streamlit web application supporting held-out test inspection, manual simulation, and batch CSV prediction.

**Out-of-Scope**
- Synthetic or fake datasets.
- Executing, sandboxing, or scanning raw `.py`, `.zip`, `.tar.gz`, or `.exe` files.

---

## Dataset

**Source:** [QUT-DV25](https://dataverse.harvard.edu/file.xhtml?fileId=11542393&version=4.0&toolType=PREVIEW) (Harvard Dataverse DOI: `10.7910/DVN/LBMXJY`, License: CC0 1.0 Public Domain).
Contains **14,271 Python packages**, keyed by `Package_Name`, with binary target `Level` (`1` = Malicious, `0` = Benign).

| File in `dataset/` | Numeric Features | Key Behavioral Signals | Usage |
|---|---:|---|---|
| `QUT-DV25_Filetop_Traces.csv` | 4 | `Total_Reads`, `Total_Writes`, read/write data transfer | Merged |
| `QUT-DV25_Install_Traces.csv` | 3 | `Total_Dependency_Count`, direct/indirect counts | Merged |
| `QUT-DV25_Opensnoop_Traces.csv` | 12 | `Total_Paths`, `Total_Error`, `Total_ File_Descriptor`, dir access | Merged |
| `QUT-DV25_SysCall_Traces.csv` | 22 | File, Memory, Network, Process, IO, Time, IPC, Security ops | Merged |
| `QUT-DV25_TCP_Traces.csv` | 7 | `Remote_IP_Address_Access`, `Remote_Port_Access`, entries | Merged |
| `QUT-DV25_Pattern_Traces.csv` | 0 (10 text) | Sequential syscall patterns (`Pattern_1` to `Pattern_10`) | Dropped |

---

## Methodology & Pipeline

1. **Merge & Clean (`src/preprocess.py`)**
   - Inner-joins the 5 numeric behavioral CSVs on `Package_Name`.
   - Strips and collapses whitespace in column headers (for example, `Total_ File_Descriptor` becomes `Total_File_Descriptor`).
   - Removes duplicate package entries.
2. **Stratified 3-Way Split**
   - **70% Train / 15% Validation / 15% Test** split with `random_state=42`, stratified on `Level`.
3. **Leakage-Free Preprocessing (Train Only)**
   - Missing values are imputed using **Train medians only**.
   - Zero-variance features and redundant features with correlation `> 0.95` are removed using **Train data only**, retaining **42 features** saved to `artifacts/feature_columns.json`.
   - `StandardScaler` is fit on **Train only** and saved to `artifacts/scaler.joblib`.
   - `artifacts/test_samples.csv` stores the unscaled held-out Test split (`2,141` rows) so the UI displays real telemetry counts; `artifacts/demo_upload_samples.csv` stores `15` stratified unlabeled test rows for live CSV demo.
4. **Model Training & Validation Tuning (`src/train.py`)**
   - Trains 4 supervised classifiers:
     - `RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1)`
     - `LogisticRegression(max_iter=1000, random_state=42)`
     - `KNeighborsClassifier` tuned over `k in [3, 5, 7, 9, 11, 15, 21]` on Validation by F1 (tie-breaking on Recall) -> best **`k = 5`**.
     - `GaussianNB()`
   - Tunes decision thresholds on **Validation only** over `0.15` to `0.85` (step `0.05`) to maximize malicious **Recall** while keeping Precision `>= 0.70` (fallback: highest F1).
   - Selects **Random Forest** as the primary model based on Validation tuned F1 and Recall.
5. **Held-Out Test Evaluation (`src/evaluate.py`)**
   - Loads saved models, scaler, feature list, and Validation-tuned thresholds, evaluates once on `artifacts/test_samples.csv`, updates `artifacts/metrics.json`, and saves:
     - `artifacts/model_comparison.png`
     - `artifacts/confusion_matrices.png`
     - `artifacts/feature_importance.png`

---

## Model Comparison Results

All metrics below are from `artifacts/metrics.json`.

### Validation Set (Default `0.50` vs. Recall-Tuned Threshold)

| Model | Default Acc | Default Prec | Default Rec | Default F1 | Tuned Thresh | Tuned Acc | Tuned Prec | Tuned Rec | Tuned F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Random Forest | 0.9907 | 0.9888 | 0.9925 | 0.9907 | 0.25 | 0.9729 | 0.9485 | 1.0000 | 0.9736 |
| KNN (`k=5`) | 0.9570 | 0.9622 | 0.9514 | 0.9567 | 0.15 | 0.9005 | 0.8391 | 0.9906 | 0.9086 |
| Logistic Regression | 0.9421 | 0.9513 | 0.9317 | 0.9414 | 0.15 | 0.9093 | 0.8554 | 0.9850 | 0.9157 |
| Gaussian NB | 0.8318 | 0.7725 | 0.9401 | 0.8481 | 0.20 | 0.8257 | 0.7601 | 0.9514 | 0.8450 |

### Held-Out Test Set (`2,141` Packages: `1,072` Benign, `1,069` Malicious)

| Model | Threshold | Accuracy | Precision | Recall | F1-Score | TN | FP | FN | TP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Random Forest** | **0.25** | **0.9696** | **0.9435** | **0.9991** | **0.9705** | **1008** | **64** | **1** | **1068** |
| KNN (`k=5`) | 0.15 | 0.8921 | 0.8258 | 0.9935 | 0.9019 | 848 | 224 | 7 | 1062 |
| Logistic Regression | 0.15 | 0.8884 | 0.8237 | 0.9878 | 0.8983 | 846 | 226 | 13 | 1056 |
| Gaussian NB | 0.20 | 0.8062 | 0.7429 | 0.9355 | 0.8282 | 726 | 346 | 69 | 1000 |

### Evaluation Plots

Generated by `python src/evaluate.py`:

- **Model Comparison:** `artifacts/model_comparison.png`
- **Confusion Matrices:** `artifacts/confusion_matrices.png`
- **Feature Importance (Random Forest):** `artifacts/feature_importance.png`

---

## Result Interpretation

- **Best overall detector:** **Random Forest** outperforms all other models on every Test metric (`Accuracy = 0.9696`, `Precision = 0.9435`, `Recall = 0.9991`, `F1 = 0.9705`), catching **1,068 out of 1,069** malicious packages with only **1 False Negative**.
- **Security trade-off of threshold tuning:** Lowering thresholds on Validation significantly boosts malicious Recall across models (`Random Forest` from `0.9925` to `1.0000` on Validation, `0.9991` on Test), at the expected cost of more False Positives (`64` benign packages flagged by Random Forest). In supply-chain security, missing a malicious package (FN) is costlier than manually reviewing a flagged benign package (FP).
- **Non-linear vs. linear/probabilistic models:** `Random Forest` and `KNN` outperform `Logistic Regression` and `Gaussian NB`, showing that malicious runtime behavior relies on non-linear feature interactions. `Gaussian NB` scores lowest (`F1 = 0.8282`) because behavioral trace counts are correlated and skewed rather than Gaussian and independent.

---

## Streamlit Web Application

`app.py` serves a minimal dark single-page interface backed by the shared inference helper `src/predict.py` and styled via `style.css`:

- **Test sample:** Pick or randomize any unseen package from `artifacts/test_samples.csv`, inspect its verdict, confidence %, 4-model votes, 4-layer activity breakdown (`File access`, `System calls`, `Network and TCP`, `Directory and install`), top unusual signals vs. typical packages, and compare against its true `Level`.
- **Manual input:** Edit 12 key telemetry counters grouped across the 4 behavioral layers (remaining features auto-filled with Train medians). Clicking **Run prediction** auto-collapses the input cards and renders the report below; cards can be re-opened anytime.
- **Batch CSV:** Upload a merged behavioral feature CSV (or click **Load demo CSV** to scan the 15 unseen packages in `artifacts/demo_upload_samples.csv`), view summary counts, per-model votes, and download results as CSV.
- **Model comparison:** View Held-out Test and Validation metrics (Accuracy, Precision, Recall, F1-Score, TN/FP/FN/TP) loaded from `artifacts/metrics.json` alongside the 3 saved evaluation plots from `artifacts/`.

---

## Project Structure

```text
Behavioral-Malicious-Python-Package-Detector/
├── dataset/                    # Raw QUT-DV25 behavioral trace CSVs (6 files)
├── src/
│   ├── preprocess.py           # Merge, clean, Train-only feature selection, 70/15/15 split, scaling
│   ├── train.py                # Train 4 models, tune KNN k & Validation thresholds, save artifacts
│   ├── evaluate.py             # Evaluate on held-out Test set, update metrics.json & plots
│   └── predict.py              # Shared inference helper for single, batch & 4-layer risk breakdown
├── artifacts/
│   ├── feature_columns.json    # Selected 42 feature names + Train medians
│   ├── metrics.json            # Validation & Test metrics, tuned thresholds, best model
│   ├── scaler.joblib           # StandardScaler fit on Train only
│   ├── *.joblib                # Trained models (random_forest, logistic_regression, knn, gaussian_nb)
│   ├── test_samples.csv        # Unscaled held-out Test split (2,141 rows)
│   ├── demo_upload_samples.csv # 15 unlabeled Test rows for live CSV upload demo
│   ├── model_comparison.png    # Test metrics grouped bar chart
│   ├── confusion_matrices.png  # 2x2 Test confusion matrix grid
│   └── feature_importance.png  # Top 15 Random Forest features
├── app.py                      # Single-page Streamlit web application
├── style.css                   # Custom minimal dark theme styles
├── requirements.txt            # Python dependencies
├── SRS.md                      # Software Requirements Specification
└── README.md                   # Project documentation
```

---

## How to Run

### 1. Clone the repository

```powershell
git clone https://github.com/atsuchak/Behavioral-Malicious-Python-Package-Detector.git
cd Behavioral-Malicious-Python-Package-Detector
```

### 2. Create and activate the virtual environment (`.venv`)

If you do not have `.venv` yet:

```powershell
python -m venv .venv
```

Activate `.venv`:

- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```

Install dependencies (needed on a fresh environment):

```powershell
pip install -r requirements.txt
```

### 3. Run evaluation to generate comparison metrics and plots

```powershell
python src/evaluate.py
```

This evaluates the saved models on `artifacts/test_samples.csv`, updates `artifacts/metrics.json`, and generates `model_comparison.png`, `confusion_matrices.png`, and `feature_importance.png` inside `artifacts/`.

*(Optional: to rebuild the splits and retrain all 4 models from raw `dataset/` CSVs first, run `python src/preprocess.py` followed by `python src/train.py` before `src/evaluate.py`.)*

### 4. Check syntax for `src/predict.py` and `app.py`

```powershell
python -m py_compile src/predict.py app.py
```

*(Optional read-only inference self-check: `python src/predict.py`.)*

### 5. Launch the Streamlit web app

```powershell
streamlit run app.py
```

Open `http://localhost:8501` in your browser. Press `Ctrl + C` in the terminal to stop the server.

---

## Course Compliance & Git Workflow

- **Branch naming:** Separate branch per team member using the `modelname_studentID` format.
- **Documentation & submission:** Maintain equal commit history, keep `README.md` updated with reproducible instructions and results, and submit the repository link in the course Excel sheet.
- **Team:** `2close2sleep`
- **Repository:** [https://github.com/atsuchak/Behavioral-Malicious-Python-Package-Detector](https://github.com/atsuchak/Behavioral-Malicious-Python-Package-Detector)
