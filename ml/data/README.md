# Data (never commit the CSV files)
Download OULAD from https://analyse.kmi.open.ac.uk/open-dataset or
https://archive.ics.uci.edu/dataset/349 and keep it in Google Drive for Colab.
Licence: CC BY 4.0 (cite the paper, see root README).

Build the feature table locally (optional):

    cd ml
    python -m src.build_features --oulad path/to/oulad --out data/features.csv.gz
    python -m src.train --features data/features.csv.gz --out models
