# Olist Project

A project for cleaning Olist data, reviewing its quality, and preparing CSV tables for Power BI. It includes the processing and audit scripts, raw and cleaned data, and Power BI files.

## Project Contents

```text
dm-project/
├── .gitignore
├── README.md
├── audit_olist.py
├── build_powerbi_ready.py
├── clean_all_olist.py
├── finalize_olist.py
├── patch_bi.py
├── reconcile.py
├── verify_olist.py
├── dm.pbix
├── Olist_BI.pbit
└── Olist/
    ├── data/                 # Raw CSV files
    ├── data_cleaned/         # Cleaned CSV files
    ├── powerbi_ready/        # CSV files prepared for Power BI
    └── audit_report.txt      # Audit report
```

## Requirements

- Python 3.
- `pandas`, which is imported by the project scripts.
- Compatible Power BI software to use the Power BI files.

From the project root, install the library and run the processing scripts in order:

```bash
python -m pip install pandas
python clean_all_olist.py
python finalize_olist.py
python build_powerbi_ready.py
python patch_bi.py
python audit_olist.py
```

Run the commands from the `dm-project` directory. The scripts use relative paths rooted at `Olist`. The order matters: cleaning prepares files in `data_cleaned`, then the Power BI files are generated and updated by `patch_bi.py`, and finally checked by `audit_olist.py`.

The scripts write or update generated files in `Olist/data_cleaned` and `Olist/powerbi_ready`. `audit_olist.py` recreates `Olist/audit_report.txt`. The files in `Olist/data` are inputs and are not modified by the processing steps.

### Additional Validation Scripts

After running the processing pipeline, you can run:

```bash
python reconcile.py
python verify_olist.py
```

`reconcile.py` prints reconciliation metrics, while `verify_olist.py` prints summaries and relationship checks for the tables.

## Data and GitHub Publishing

The nine CSV files in `Olist/data` currently total approximately **120.3 MiB**. The largest is `olist_geolocation_dataset.csv` at **61,273,883 bytes** (about **58.4 MiB**). The current files in the project directory total approximately **287.9 MiB**, before Git history is included.

According to [GitHub's file limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github), files larger than 50 MiB produce a warning when used in regular Git, and files larger than 100 MiB are blocked. The current geolocation file can therefore be pushed with regular Git, but expect a warning. [Git LFS](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-git-large-file-storage) is optional for this file and required if any individual file exceeds 100 MiB. The current `dm.pbix` file is about 32.4 MiB and `Olist_BI.pbit` is about 31 KiB; neither exceeds the warning threshold.

`.gitignore` excludes `*.log` files, Python cache files, and virtual environments only; it does not exclude the CSV or Power BI files required by the project. Before publishing, confirm that you have the right to redistribute the data. The CSV headers show customer and seller IDs, postal areas, cities, states, coordinates, and review text. The source data license and the contents of every record have not been verified.
