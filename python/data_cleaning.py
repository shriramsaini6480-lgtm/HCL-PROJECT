"""data_cleaning.py – Modular, reusable cleaning pipeline (python/ sub-module).

Delegates to the top-level data_cleaning.py so the pipeline can be invoked
from either location.  Import clean_sales_dataframe and export_star_schema
from here for use in notebooks and sub-module tests.
"""
import sys
from pathlib import Path

# Allow importing from project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from data_cleaning import (  # noqa: F401  re-export
    clean_sales_dataframe,
    export_star_schema,
    main,
    parse_dates_safely,
    read_csv_safely,
)

if __name__ == "__main__":
    main()
