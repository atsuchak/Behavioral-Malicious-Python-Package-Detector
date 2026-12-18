# AGENTS.md

Workspace rules and guardrails for **Behavioral Malicious Python Package Detector** (`CSE 3812: Artificial Intelligence Laboratory`).

---

## 1. Project Idea & Scope (from `SRS.md`)

- **Goal:** Classify Python (PyPI) packages as **Benign (`0`)** or **Malicious (`1`)** using runtime and installation behavioral traces from the **QUT-DV25** dataset (`14,271` packages keyed by `Package_Name`, target `Level`).
- **Stack:** Python `3.10+`, `scikit-learn`, `pandas`, `numpy`, `streamlit`, `matplotlib`, `seaborn`, `joblib`.
- **Pipeline:**
  1. Merge the 5 numeric behavioral CSVs (`Filetop`, `Install`, `Opensnoop`, `SysCall`, `TCP`; `Pattern_Traces` is text/optional) on `Package_Name`, strip header whitespace (e.g., `Total_ File_Descriptor`), impute missing values with medians, drop duplicates.
  2. Remove zero-variance and redundant features (`corr > 0.95`) to ~36 features; save column list to `artifacts/feature_columns.json`.
  3. Stratified **70% Train / 15% Validation / 15% Test** split (`random_state=42`). Fit `StandardScaler` on **Train only**; save to `artifacts/scaler.joblib`.
  4. Train and compare **Random Forest**, **Logistic Regression**, **KNN** (tune `k` on Validation), and **Gaussian Naive Bayes**.
  5. Tune probability decision threshold on **Validation** to maximize malicious **Recall** (minimize False Negatives); store metrics and threshold in `artifacts/metrics.json`.
  6. Serve a single-page Streamlit app (`app.py`) with Mode A (held-out test sample), Mode B (manual behavior sliders/inputs), Mode C (batch CSV upload), plus a **4-Layer Behavioral Risk Breakdown** (File Access, Syscall, Network/TCP, Directory & Install).
- **Target Structure:** `dataset/` (`Dataset/` in `SRS.md`), `src/` (`preprocess.py`, `train.py`, `evaluate.py`, `predict.py`), `artifacts/`, `app.py`, `requirements.txt`, `README.md`.
- **Strict Scope Boundaries:**
  - **No** fake or synthetic datasets.
  - **No** live sandboxing, execution, or scanning of raw `.py`, `.zip`, `.tar.gz`, or `.exe` files.

---

## 2. Agent Guardrails

### Terminal & Command Execution
- **Ask permission first:** Always get explicit user confirmation **before** running any terminal/shell command (`run_command`), installing dependencies, running training/evaluation scripts, or starting Streamlit/dev servers.
- **No silent side effects:** State the exact command and why it is needed when asking permission. Never run destructive commands (`rm`, `del`, `Remove-Item`, etc.) without explicit approval.

### Git & Repository Rules
- **Never run state-changing Git commands** without explicit user instruction and permission for that exact action:
  - Do **not** run `git add`, `git commit`, `git push`, `git pull`, `git merge`, `git rebase`, `git reset`, `git checkout --`, `git clean`, or branch creation/switching.
  - Read-only inspection (`git status`, `git diff`, `git log`) also requires permission if run via terminal.
- Follow the course Git workflow (`modelname_studentID` branches, documented `README.md`) when the user explicitly asks to prepare Git changes.

### ML, Data & Code Integrity
- **Prevent data leakage:** Never fit scalers, imputers, feature selectors, or threshold tuning on Validation or Test data—`StandardScaler` and medians fit on **Train only**; tuning uses **Validation only**; **Test** stays strictly held out.
- **No fabricated results:** Only report metrics, file paths, symbol names, and command/test outputs directly observed in tool output or files read.
- **Smallest complete diff (`ponytail`):** Avoid unrequested abstractions, wrappers, boilerplate, or extra dependencies. Reuse shared helpers (e.g., `src/predict.py`). Keep existing comments/docstrings intact unless asked to change them.
- **UI craft (`unslop`):** Keep `app.py` clean and deliberate—quiet chrome, consistent spacing, no emoji clutter, no glowing/gradient slop, and clear hierarchy.

---

## 3. Output Format

Follow this response format unless the user switches modes (e.g., `"stop caveman"` / `"normal mode"`):

1. **Answer first:** Lead with the result, decision, or action taken.
2. **Terse prose (`caveman`):** Drop greetings, filler, hedging, and sign-off fluff. Short, direct sentences.
3. **Verbatim technical details:** Keep code blocks, commands, file paths, numbers, hyperparameters, metrics, and exact error strings verbatim (never paraphrase or truncate errors/paths).
4. **Auto-clarity:** Switch to plain, complete prose whenever presenting security/data-loss warnings, asking permission for terminal/Git commands, or explaining ordered multi-step instructions where brevity could cause ambiguity.
5. **Verification & risk footer (`ponytail`):** End code/implementation replies with 1–2 short lines stating:
   - What was verified vs. skipped/not checked.
   - Any risk, edge case, or next step requiring user action.

---

# Response style

| Rule | Meaning |
|---|---|
| No over-explain | Get to the point. Skip extra background. |
| Simple words | Use easy words. Avoid heavy jargon. |
| Banglish in chat | Chat replies use a Bangla+ English mix. |
| English in the repo | Every file in the repo stays in English. |
| No long paragraphs | Break the answer into short pieces. |
| Points and tables | Use bullets or tables. |
| Proper spacing | Leave space between lines. Do not pack text together. |
| Crisp | Say only what is needed. |
| No em-dashes | Do not use an em-dash. Use a comma or a period. |

Apply this to every response: code, explanation, and discussion.
