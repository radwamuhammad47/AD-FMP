# Results: results/dev/pilot1

Episodes: 336; policy checksum(s): ['c154ea759a56d953']

## Success rate (95% Wilson CI in summary.csv)

| condition       |   B_fixed |   C_random |   D_passive |   E_active |   E_fixedprobe |   F_oracle |   G_sysid |
|:----------------|----------:|-----------:|------------:|-----------:|---------------:|-----------:|----------:|
| dev:H1_heavy    |     0.417 |          1 |       1     |          1 |              1 |          1 |         1 |
| dev:H2_slippery |     0.583 |          1 |       0.417 |          1 |              1 |          1 |         1 |
| dev:H3_both     |     0.417 |          1 |       0.833 |          1 |              1 |          1 |         1 |
| dev:H4_nominal  |     1     |          1 |       1     |          1 |              1 |          1 |         1 |

## Paired comparisons vs E_active (same seeds; exact McNemar)

| condition       | ref      | other        |   n_pairs |   diff |   diff_ci_lo |   diff_ci_hi |   ref_only_success |   other_only_success |   mcnemar_exact_p |
|:----------------|:---------|:-------------|----------:|-------:|-------------:|-------------:|-------------------:|---------------------:|------------------:|
| dev:H4_nominal  | E_active | B_fixed      |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |
| dev:H4_nominal  | E_active | C_random     |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |
| dev:H4_nominal  | E_active | D_passive    |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |
| dev:H4_nominal  | E_active | E_fixedprobe |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |
| dev:H4_nominal  | E_active | F_oracle     |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |
| dev:H4_nominal  | E_active | G_sysid      |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |
| dev:H1_heavy    | E_active | B_fixed      |        12 | 0.5833 |       0.3333 |       0.8333 |                  7 |                    0 |            0.0156 |
| dev:H1_heavy    | E_active | C_random     |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |
| dev:H1_heavy    | E_active | D_passive    |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |
| dev:H1_heavy    | E_active | E_fixedprobe |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |
| dev:H1_heavy    | E_active | F_oracle     |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |
| dev:H1_heavy    | E_active | G_sysid      |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |
| dev:H2_slippery | E_active | B_fixed      |        12 | 0.4167 |       0.1667 |       0.6667 |                  5 |                    0 |            0.0625 |
| dev:H2_slippery | E_active | C_random     |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |
| dev:H2_slippery | E_active | D_passive    |        12 | 0.5833 |       0.3333 |       0.8333 |                  7 |                    0 |            0.0156 |
| dev:H2_slippery | E_active | E_fixedprobe |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |
| dev:H2_slippery | E_active | F_oracle     |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |
| dev:H2_slippery | E_active | G_sysid      |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |
| dev:H3_both     | E_active | B_fixed      |        12 | 0.5833 |       0.3333 |       0.8333 |                  7 |                    0 |            0.0156 |
| dev:H3_both     | E_active | C_random     |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |
| dev:H3_both     | E_active | D_passive    |        12 | 0.1667 |       0      |       0.4167 |                  2 |                    0 |            0.5    |
| dev:H3_both     | E_active | E_fixedprobe |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |
| dev:H3_both     | E_active | F_oracle     |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |
| dev:H3_both     | E_active | G_sysid      |        12 | 0      |       0      |       0      |                  0 |                    0 |            1      |

## Diagnosis quality

| condition       | method       |   n_diagnosed |   accuracy |   brier |   ece |   mean_p_true |   mean_confidence |   mass_abs_err |   fric_abs_err |
|:----------------|:-------------|--------------:|-----------:|--------:|------:|--------------:|------------------:|---------------:|---------------:|
| dev:H1_heavy    | C_random     |            12 |      1     |   0     | 0.003 |         0.997 |             0.997 |          0.098 |          0.045 |
| dev:H1_heavy    | D_passive    |            12 |      1     |   0     | 0.003 |         0.997 |             0.997 |          0.098 |          0.045 |
| dev:H1_heavy    | E_active     |            12 |      1     |   0     | 0.003 |         0.997 |             0.997 |          0.098 |          0.045 |
| dev:H1_heavy    | E_fixedprobe |            12 |      1     |   0     | 0.001 |         0.999 |             0.999 |          0.017 |          0.042 |
| dev:H2_slippery | C_random     |            12 |      1     |   0.05  | 0.075 |         0.925 |             0.925 |          0.012 |          0.032 |
| dev:H2_slippery | D_passive    |            12 |      0.417 |   0.743 | 0.464 |         0.426 |             0.703 |          0.35  |          0.03  |
| dev:H2_slippery | E_active     |            12 |      1     |   0.05  | 0.075 |         0.925 |             0.925 |          0.013 |          0.035 |
| dev:H2_slippery | E_fixedprobe |            12 |      0.917 |   0.076 | 0.085 |         0.915 |             0.923 |          0.014 |          0.038 |
| dev:H3_both     | C_random     |            12 |      1     |   0.004 | 0.015 |         0.985 |             0.985 |          0.037 |          0.01  |
| dev:H3_both     | D_passive    |            12 |      0.833 |   0.27  | 0.173 |         0.662 |             0.716 |          0.363 |          0.021 |
| dev:H3_both     | E_active     |            12 |      1     |   0     | 0.004 |         0.996 |             0.996 |          0.031 |          0.017 |
| dev:H3_both     | E_fixedprobe |            12 |      1     |   0     | 0.003 |         0.997 |             0.997 |          0.034 |          0.017 |

## Cost, safety and interventions

| condition       | method       |   time_mean |   probes_mean |   damage_rate |   abort_rate |   peak_contact_force_max |   unnecessary_intervention_rate |
|:----------------|:-------------|------------:|--------------:|--------------:|-------------:|-------------------------:|--------------------------------:|
| dev:H4_nominal  | B_fixed      |       6.71  |         0     |             0 |            0 |                    8.007 |                               0 |
| dev:H4_nominal  | C_random     |       6.71  |         0     |             0 |            0 |                    8.007 |                               0 |
| dev:H4_nominal  | D_passive    |       6.71  |         0     |             0 |            0 |                    8.007 |                               0 |
| dev:H4_nominal  | E_active     |       6.71  |         0     |             0 |            0 |                    8.007 |                               0 |
| dev:H4_nominal  | E_fixedprobe |       6.71  |         0     |             0 |            0 |                    8.007 |                               0 |
| dev:H4_nominal  | F_oracle     |       6.71  |         0     |             0 |            0 |                    8.007 |                               0 |
| dev:H4_nominal  | G_sysid      |       6.71  |         0     |             0 |            0 |                    8.007 |                               0 |
| dev:H1_heavy    | B_fixed      |      11.995 |         0     |             0 |            0 |                   30.015 |                             nan |
| dev:H1_heavy    | C_random     |      11.995 |         0     |             0 |            0 |                   35.016 |                             nan |
| dev:H1_heavy    | D_passive    |      11.995 |         0     |             0 |            0 |                   35.016 |                             nan |
| dev:H1_heavy    | E_active     |      11.995 |         0     |             0 |            0 |                   35.016 |                             nan |
| dev:H1_heavy    | E_fixedprobe |      15.905 |         1     |             0 |            0 |                   34.013 |                             nan |
| dev:H1_heavy    | F_oracle     |      11.995 |         0     |             0 |            0 |                   10.963 |                             nan |
| dev:H1_heavy    | G_sysid      |      15.905 |         1     |             0 |            0 |                   35.015 |                             nan |
| dev:H2_slippery | B_fixed      |      12.126 |         0     |             0 |            0 |                   30.015 |                             nan |
| dev:H2_slippery | C_random     |      17.324 |         1.333 |             0 |            0 |                   30.107 |                             nan |
| dev:H2_slippery | D_passive    |      12.126 |         0     |             0 |            0 |                   35.015 |                             nan |
| dev:H2_slippery | E_active     |      15.058 |         0.75  |             0 |            0 |                   30.015 |                             nan |
| dev:H2_slippery | E_fixedprobe |      16.036 |         1     |             0 |            0 |                   30.015 |                             nan |
| dev:H2_slippery | F_oracle     |      12.126 |         0     |             0 |            0 |                   13.727 |                             nan |
| dev:H2_slippery | G_sysid      |      16.036 |         1     |             0 |            0 |                   35.015 |                             nan |
| dev:H3_both     | B_fixed      |      12.091 |         0     |             0 |            0 |                   30.333 |                             nan |
| dev:H3_both     | C_random     |      19.103 |         1.833 |             0 |            0 |                   35.015 |                             nan |
| dev:H3_both     | D_passive    |      12.091 |         0     |             0 |            0 |                   41.259 |                             nan |
| dev:H3_both     | E_active     |      16.001 |         1     |             0 |            0 |                   35.015 |                             nan |
| dev:H3_both     | E_fixedprobe |      16.001 |         1     |             0 |            0 |                   35.015 |                             nan |
| dev:H3_both     | F_oracle     |      12.091 |         0     |             0 |            0 |                   35.001 |                             nan |
| dev:H3_both     | G_sysid      |      16.001 |         1     |             0 |            0 |                   35.016 |                             nan |
