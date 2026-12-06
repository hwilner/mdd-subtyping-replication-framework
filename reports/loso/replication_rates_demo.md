**Table 4a. Per-finding synthetic LOSO replication rates (machinery demo).** A finding is *train-significant* in a fold when its feature reaches p < 0.05 on the training sites, *direction-consistent* when the held-out Cohen's d has the registry direction, and *replicated* when both hold and the held-out effect is nominally significant. The replication rate is replicated over train-significant folds; mean held-out d is over all folds so it cannot be inflated by conditioning on significance. Source: `reports/loso/replication_rates_demo.csv`. *Synthetic demonstration of the per-finding tabulation machinery with planted ground truth — not an MDD finding. The real-data version of this table is issue #14 and remains blocked on the #2 → #8 → #9 chain.*

| Finding key | Modality | Expected dir. | Train-sig. folds | Direction-consistent | Replicated | Replication rate | Mean held-out d | Planted class |
|---|---|---:|---:|---:|---:|---:|---:|---|
| yan2019_dmn_pcc_hypo | FC | -1 | 6/6 | 6 | 6 | 1.000 | -1.623 | replicable |
| yan2019_dmn_seed_hypo | FC | -1 | 6/6 | 6 | 6 | 1.000 | -1.911 | replicable |
| mulders2015_sgcc_dmn_hyper | FC | +1 | 6/6 | 6 | 6 | 1.000 | 1.731 | replicable |
| kaiser2015_dmn_hypo | FC | -1 | 6/6 | 6 | 6 | 1.000 | -1.637 | replicable |
| kaiser2015_salience_hypo | FC | -1 | 4/6 | 2 | 2 | 0.500 | -0.807 | non-replicable |
| tozzi2020_dlpfc_hypo | FC | -1 | 6/6 | 6 | 6 | 1.000 | -1.883 | replicable |
| li2013_reho_dmn_altered | ReHo | -1 | 6/6 | 2 | 2 | 0.333 | 0.633 | non-replicable |
| liu2013_alff_frontal_altered | ALFF | -1 | 0/6 | 0 | 0 | — | -0.065 | null |
