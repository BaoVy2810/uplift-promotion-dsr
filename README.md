# Uplift-Based Promotion Personalization for E-commerce

**From Prediction to Prescription: Designing an Uplift-Based Promotion Personalization System for E-commerce – A Design Science Approach**

## 1. Project Overview

This project investigates how uplift modeling can support personalized promotion decisions in e-commerce.

Traditional promotion targeting often relies on purchase propensity, identifying customers who are most likely to buy. However, customers with high purchase propensity may purchase even without receiving a promotion.

This research shifts the focus from predicting **who will buy** to estimating **who will buy because of the intervention**.

The project applies Design Science Research (DSR) to design, develop, and evaluate an uplift-based promotion decision support system.

The proposed system aims to support marketing decisions under budget and cost constraints while considering incremental conversions, incremental profit, and customer data protection.

## 2. Research Objectives

- Review and synthesize existing research on uplift modeling, causal inference, and promotion targeting.
- Compare random, propensity-based, uplift-based, and profit-based targeting policies.
- Evaluate uplift models using public randomized controlled trial (RCT) datasets.
- Design and develop an e-commerce promotion decision support artefact.
- Evaluate the artefact with marketing and e-commerce experts.

## 3. Research Questions

**RQ1:** Under the same budget constraints and different cost structures, which targeting policy (random, propensity, uplift, or profit-based uplift) generates the highest incremental conversions and incremental profit?

**RQ2:** How do uplift estimation methods compare in effectiveness and stability across datasets with different characteristics? Which pre-treatment behavioral features are associated with response heterogeneity?

**RQ3:** Is the proposed artefact useful, easy to use, and trustworthy for marketing and e-commerce decision-making according to expert evaluations?

RQ1 and RQ2 use public randomized datasets. Behavioral interpretation is limited to the identifiable pre-treatment features in Hillstrom and X5; Criteo's `f0`–`f11` are anonymous and will not be interpreted with SHAP. RQ3 is a separate Design Science evaluation with 8–15 marketing, e-commerce operations, or analytics experts, focused on the `/admin` campaign workflow and dashboard. The protocol proposes scenario tasks, the System Usability Scale (SUS), usefulness/ease-of-use questions based on TAM, and short interviews. The artefact and expert evaluation have not started. See [`docs/analysis_plan.md`](docs/analysis_plan.md) and [`docs/decisions/D-004-angular-architecture.md`](docs/decisions/D-004-angular-architecture.md).

## 4. Research Methodology

The research follows Design Science Research (DSR), using the Design Science Research Methodology (DSRM).

The evaluation consists of two main layers:

1. **Offline evaluation:** Experimental comparisons using public randomized datasets, with baselines, evaluation metrics, and confidence intervals.
2. **Artefact evaluation:** Expert evaluation of the promotion engine and decision-support dashboard.

## 5. Datasets

| Dataset | Role and current EDA | Source and terms |
|---|---|---|
| Hillstrom | Completed preliminary EDA; 64,000 customers; email experiment | See [`Hillstrom data card`](docs/data-cards/hillstrom.md) |
| X5 RetailHero | Main dataset; 200,039 labeled customers; pre-contact purchase history; RFM EDA completed | [ODS.ai source](https://ods.ai/competitions/x5-retailhero-uplift-modeling/data); the page does not state a dataset license, so the raw files are not redistributed |
| Criteo Uplift v2.1 | Extension for scale/stability; full-data rate, ATE, SMD summaries and 10% exploratory checks completed | [Official Criteo Hugging Face dataset](https://huggingface.co/datasets/criteo/criteo-uplift); dataset card lists CC BY-NC-SA 4.0 |

Public research datasets are stored locally and are not committed to this repository.

Dataset sources, licenses, preprocessing procedures, and limitations are documented in `docs/data-cards/`.

## 6. Technology Stack

### Research and Machine Learning

- Python 3.11
- Pandas, NumPy, SciPy
- Scikit-learn
- scikit-uplift
- CausalML
- EconML
- LightGBM
- SHAP
- DuckDB / Polars
- MLflow
- JupyterLab

SHAP interpretation is not used for Criteo because its features are anonymous. The X5 comparison with age/gender (D-007, Accepted) is an offline sensitivity analysis, not an approved targeting policy.

### Application (Planned)

- Angular – Web application
- Node.js – Business API
- FastAPI – Model serving
- MongoDB – Application database
- Docker Compose – Service orchestration

The application stack will be developed in a later stage. The current research workflow focuses on Python-based offline experimentation.

## 7. Repository Structure

```text
uplift-promotion-dsr/
│
├── README.md
├── CONTRIBUTING.md             # Git workflow and code conventions
├── LICENSE
├── .gitignore
├── .env.example
├── environment.yml             # Python environment configuration
├── environment-lock-osx-arm64.yml # macOS ARM environment snapshot
├── docker-compose.yml          # Planned application orchestration
│
├── data/                       # Research datasets (not committed)
│   ├── raw/
│   ├── interim/
│   └── processed/
│
├── lab/                        # Offline research and experiments
│   ├── notebooks/
│   │   ├── 01_hillstrom_eda.ipynb
│   │   ├── 02_x5_eda.ipynb
│   │   └── 03_criteo_eda.ipynb
│   ├── src/uplift_lab/         # Loaders, features, EDA, metrics, policies
│   ├── configs/
│   ├── tests/
│   └── reports/
│       ├── figures/            # hillstrom_eda/, x5_eda/, criteo_eda/
│       └── tables/             # hillstrom_eda/, x5_eda/, criteo_eda/
│
├── app/                        # Application components (planned)
│   ├── web/                    # Angular frontend
│   ├── api/                    # Node.js business API
│   └── model-service/          # FastAPI model service
│
├── docs/
│   ├── research-log/           # Weekly research progress
│   ├── decisions/              # Research and technical decisions
│   ├── data-cards/             # Dataset cards and EDA reports
│   └── analysis_plan.md        # Pre-analysis plan for RQ1/RQ2 and RQ3 evaluation
│
└── references/
    └── library.bib             # Bibliography exported from Zotero
```

## 8. Environment Setup

### 8.1 Prerequisites

- Git
- Conda (Miniconda or Anaconda)
- Python 3.11
- Node.js and npm (for the application, when implemented)
- Docker and Docker Compose (for later service integration)

### 8.2 Clone the Repository

```bash
git clone https://github.com/BaoVy2810/uplift-promotion-dsr.git

cd uplift-promotion-dsr
```

### 8.3 Create the Python Environment

Create the environment from the primary project configuration:

```bash
conda env create -f environment.yml
```

Activate it:

```bash
conda activate uplift-promotion-dsr
```

The project configuration includes `huggingface-hub`. If this environment already existed before that dependency was added, update it:

```bash
conda env update -n uplift-promotion-dsr -f environment.yml
```

If the Criteo notebook reports `ModuleNotFoundError: huggingface_hub`, install the package in the active environment with `python -m pip install "huggingface-hub>=0.24.0"`, then restart the Jupyter kernel. Check that `sys.executable` in the notebook points to this environment before rerunning the Criteo cell.

### 8.4 Register the Jupyter Kernel

If JupyterLab or IPython kernel support is missing from the environment, install it first:

```bash
conda install -c conda-forge jupyterlab ipykernel
```

```bash
python -m ipykernel install --user \
    --name uplift-promotion-dsr \
    --display-name "Python 3.11 - Uplift Promotion DSR"
```

### 8.5 Launch JupyterLab

```bash
jupyter lab
```

Select the kernel:

`Python 3.11 - Uplift Promotion DSR`

### 8.6 Environment Reproducibility

- `environment.yml` provides the primary environment configuration for setting up the project.
- `environment-lock-osx-arm64.yml` is an OS-specific snapshot for macOS ARM; use `environment.yml` as the primary cross-platform configuration.
- Update the environment configuration whenever important dependencies change.

The primary setup instruction is to use `environment.yml`. The lock file is an additional platform-specific reference; regenerate it after dependency changes before relying on it for a clean environment.

## 9. Running the Research Notebooks

Research notebooks are organized sequentially under `lab/notebooks/`.

| Notebook | Description | Status |
|---|---|---|
| `01_hillstrom_eda.ipynb` | Exploratory data analysis of Hillstrom | Completed |
| `02_x5_eda.ipynb` | Exploratory data analysis of X5 RetailHero | Completed on 200,039 labeled customers; includes RFM and `first_redeem_date` audit |
| `03_criteo_eda.ipynb` | Exploratory data analysis of Criteo | v2.1 verified; full-data rates, outcomes, ATE and SMD; 10% sample for quick balance/heterogeneity checks |
| Modeling scripts | Hillstrom RQ2 and RQ1 (cross-fitted), X5 (locked test set), X5 post-hoc comparisons | Hillstrom and X5 runs completed, including the D-012 post-hoc run |

Before running the notebooks:

1. Set up the Python environment.
2. Review the corresponding dataset documentation in `docs/data-cards/`.
3. For X5, download `retailhero-uplift.zip` from [ODS.ai](https://ods.ai/competitions/x5-retailhero-uplift-modeling/data), then place `clients.csv`, `purchases.csv`, and `uplift_train.csv` in `data/raw/x5/`. The loader checks their row counts and pinned SHA-256 values.
4. For Criteo, `03_criteo_eda.ipynb` fetches `criteo-research-uplift-v2.1.csv.gz` from the official [Criteo Hugging Face dataset](https://huggingface.co/datasets/criteo/criteo-uplift), pins the repository revision, and checks Parquet row/column counts. It requires network access and `huggingface-hub`.

Raw datasets should not be modified directly.

Each EDA notebook calls reusable functions from `lab/src/uplift_lab/` and writes CSV tables and PNG figures under `lab/reports/tables/` and `lab/reports/figures/`. X5 includes baseline-control and ATE by monetary/frequency quartile; its `first_redeem_date` audit found a post-cutoff treatment/control difference, so those fields are excluded from features. Criteo full-data summaries use DuckDB over Parquet; balance and subgroup checks are marked as 10% sample results. Detailed findings are in the [Hillstrom](docs/data-cards/hillstrom_eda_summary.md), [X5](docs/data-cards/x5_eda_summary.md), and [Criteo](docs/data-cards/criteo_eda_summary.md) reports. Do not commit raw datasets, Parquet files, or local source manifests.

Run the matching notebook in JupyterLab after placing its data under `data/raw/`. The equivalent Python entry points are `run_hillstrom_eda()`, `run_x5_eda()`, and `run_criteo_eda()` in `uplift_lab.pipelines`. These EDA entry points do not train uplift models.

The preregistered Hillstrom RQ2 run uses 5-fold cross-fitting over seeds `42, 101, 202, 303, 404` for `men vs control` and the `women vs control` robustness pair:

```bash
conda activate uplift-promotion-dsr
python lab/scripts/train_hillstrom.py
```

The script logs an MLflow run to the local, git-ignored SQLite database `mlflow.db` (artifacts under `mlruns/`) and writes per-seed metrics, a five-seed summary, and decile diagnostics under `lab/reports/tables/hillstrom_modeling/`.

The Hillstrom RQ1 policy evaluation trains conversion models with the same cross-fitting design, averages each customer's out-of-fold scores over five seeds, and compares random, purchase-probability (response baseline), uplift, and profit-driven uplift policies. It evaluates conversion profit and observed gross incremental spend on the registered cost grid. A paired 1,000-replicate bootstrap covers every registered budget at the 18/12 reference point `c=0.05`, `delta=1`; the other cost cells stay point estimates. The script records the git commit and stops unless the worktree is clean:

```bash
conda activate uplift-promotion-dsr
python lab/scripts/train_hillstrom_rq1.py
```

Outputs are `hillstrom_rq1_policy_metrics.csv` and `hillstrom_rq1_paired_bootstrap.csv` in `lab/reports/tables/hillstrom_modeling/`. The decision record documents the bootstrap reference and why spend is reported as gross incremental spend rather than net profit. The analysis plan v2.8 remains locked.

The X5 run is specified in D-011 and uses the fixed 60/20/20 split, two D-007 fairness configurations, validation-only hyperparameter selection, and a locked test set. Its script refuses to run from a dirty worktree. Start the official run from a clean commit containing D-011 and the X5 code:

```bash
conda activate uplift-promotion-dsr
python lab/scripts/train_x5.py
```

The run writes validation choices, test metrics, uplift-decile diagnostics, policy results, subgroup fairness results, and paired bootstrap intervals to `lab/reports/tables/x5_modeling/`; raw data and row-level predictions stay local. The official run was completed on 28/12/2026; see D-011.

D-012 adds two post-hoc X5 comparisons: uplift against random, and profit-driven uplift against uplift. The script refits the learners with the parameters selected in D-011, stops if the policies differ from the official RQ1 table, and also requires a clean worktree:

```bash
conda activate uplift-promotion-dsr
python lab/scripts/compare_x5_policies.py
```

It writes `x5_posthoc_policy_comparisons.csv` to `lab/reports/tables/x5_modeling/`.

## 10. Reproducibility

To support reproducible research:

- Fix and document random seeds for experiments and data splits.
- Record package versions and environment configurations.
- Separate raw, intermediate, and processed datasets.
- Calculate behavioral features using only information available before treatment.
- Record whether every result uses the full dataset or a sampled subset.
- Document research decisions in `docs/decisions/`.
- Record weekly progress in `docs/research-log/`.
- Predefine the analysis procedure before model training.
- Track model experiments using MLflow.

Reusable functions should be implemented in `lab/src/uplift_lab/` rather than duplicated across notebooks.

## 11. Data Privacy and Security

- Public datasets are not committed to GitHub.
- Personal access tokens, passwords, API keys, and `.env` files must not be committed.
- Research datasets are kept separate from the application's MongoDB database.
- The application is designed to minimize collected customer information and support consent management.
- The proposed primary targeting policy excludes sensitive attributes. D-007 (Accepted) defines an offline X5 comparison with and without age/gender to quantify the observed-profit difference. The comparison model is not a deployable targeting policy.

## 12. Git Workflow and Code Conventions

This project follows a structured Git workflow and consistent coding conventions.

For detailed instructions, see [`CONTRIBUTING.md`](CONTRIBUTING.md).

Key principles:

- Keep `main` stable.
- Use descriptive branch names and commit messages.
- Follow Conventional Commits.
- Follow PEP 8 for Python code.
- Use descriptive variable and function names.
- Keep reusable logic in Python modules.
- Document research assumptions and experimental decisions.
- Never commit research datasets, secrets, or temporary files.

## 13. Current Research Status

**Current phase:** Hillstrom and X5 runs are recorded, including the D-012 post-hoc comparisons; Criteo modeling is next.

| Workstream | Current status |
|---|---|
| Research Brief v2 | Maintained in Google Docs/Drive; review and revisions are separate from this repository |
| Literature Matrix | v2 has 17 papers; expanding toward 30 using a documented search/snowballing process |
| Zotero and `library.bib` | Bibliography is being reconciled with the Literature Matrix and dataset citations |
| Repository and Python environment | Shared loaders and EDA pipelines are in place; Hugging Face dependency is included in `environment.yml` |
| Hillstrom EDA | Complete |
| X5 EDA | Complete on 200,039 labeled customers; RFM pattern and temporal audit documented |
| Criteo EDA | v2.1 verified; full-data descriptive summaries and 10% exploratory checks complete |
| Analysis plan | v2.8 locked and tagged before model training |
| Hillstrom RQ2 | Initial cross-fitted `visit` run complete; see D-008 and MLflow |
| Hillstrom RQ1 | Cross-fitted policy comparison; paired bootstrap across the budget grid at `c=0.05`, `delta=1` (D-010); see D-009 and MLflow |
| X5 modeling | Official run completed on 28/12/2026 (D-011); D-012 post-hoc comparisons completed on 31/12/2026 |
| Criteo modeling | Not started; follows X5 |
| RQ3 artefact and expert evaluation | Protocol documented; artefact build and evaluation have not started |
| Web application | Not started |

## 14. Project Documentation

| Directory / File | Description |
|---|---|
| `docs/research-log/` | Weekly research progress |
| `docs/decisions/` | Research and technical decision records |
| `docs/data-cards/` | Dataset documentation and usage restrictions |
| `docs/data-cards/*_eda_summary.md` | Findings, figures, output tables, methods, and limits for each EDA |
| `docs/analysis_plan.md` | Predefined experimental analysis plan |
| `references/library.bib` | Bibliography exported from Zotero |
| `CONTRIBUTING.md` | Git workflow and code conventions |

## 15. License

The original code in this repository is released under the MIT License; see `LICENSE`.
That license does **not** apply to third-party datasets. Criteo's Hugging Face dataset
card identifies its data as CC BY-NC-SA 4.0. The ODS.ai X5 competition page does not
state a dataset license, so its terms remain unclear; do not redistribute its files.
See the individual [Criteo](docs/data-cards/criteo.md) and [X5](docs/data-cards/x5.md)
data cards for source-specific terms and citations.

---

**Author:** Trần Ngọc Bảo Vy - K234111461 - K234112E

**Institution:** University of Economics and Law (UEL)

**Research Area:** E-commerce, Uplift Modeling, Causal Inference, Design Science Research
