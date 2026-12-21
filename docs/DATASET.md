# Dataset and provenance

**Source:** [UNSW-NB15 Dataset, UNSW Research](https://research.unsw.edu.au/projects/unsw-nb15-dataset). The original research dataset includes normal and synthetic attack activity captured in a controlled environment. This study uses only the supplied training and testing partitions.

| Partition | Flows | Normal | Attack |
|---|---:|---:|---:|
| Official training | 175,341 | 56,000 | 119,341 |
| Official testing | 82,332 | 37,000 | 45,332 |

The loaded partition CSVs have 45 columns (42 predictors, identifier, attack category, and binary target). Label 0 = normal, 1 = attack. The original 49-feature full-source dataset is distinct from these partition files. Refer to the generated data dictionary under `reports/step02/`.

SHA-256 values for the exact files used:
- `UNSW_NB15_training-set.csv`: `bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa`
- `UNSW_NB15_testing-set.csv`: `734fe6642edf758f7c94d7d9149426b49d202fe8e7bf0bef47392489c3c0a559`

UNSW states that academic research use is free and that commercial use requires agreement from the authors. See the source page for usage conditions. This project does not grant redistribution rights to the data. Store raw data locally, cite all five papers required by the dataset authors, and review any derived artifacts before publication.

## Dataset authors' requested references

1. Moustafa, N., & Slay, J. (2015). UNSW-NB15: A comprehensive data set for network intrusion detection systems (UNSW-NB15 network data set). *Military Communications and Information Systems Conference (MilCIS)*. IEEE. https://doi.org/10.1109/MilCIS.2015.7348942
2. Moustafa, N., & Slay, J. (2016). The evaluation of network anomaly detection systems: Statistical analysis of the UNSW-NB15 dataset and the comparison with the KDD99 dataset. *Information Security Journal: A Global Perspective*.
3. Moustafa, N., et al. (2017). Novel geometric area analysis technique for anomaly detection using trapezoidal area estimation on large-scale networks. *IEEE Transactions on Big Data*.
4. Moustafa, N., et al. (2017). Big data analytics for intrusion detection system: Statistical decision-making using finite Dirichlet mixture models. In *Data Analytics and Decision Support for Cybersecurity*, pp. 127–156. Springer.
5. Sarhan, M., Layeghy, S., Moustafa, N., & Portmann, M. NetFlow datasets for machine learning-based network intrusion detection systems. In *Big Data Technologies and Applications*, BDTA 2020 proceedings, p. 117. Springer Nature.

See the official dataset page for the complete recommended bibliography.
