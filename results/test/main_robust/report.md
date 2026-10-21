# Results: results/test/main_robust

Episodes: 12800; policy checksum(s): ['c154ea759a56d953']

## Success rate (95% Wilson CI in summary.csv)

| condition          |   A_frozen |   B_fixed |   C_random |   D_passive |   E_active |   E_fixedprobe |   F_oracle |   G_sysid |
|:-------------------|-----------:|----------:|-----------:|------------:|-----------:|---------------:|-----------:|----------:|
| dev:H1_heavy       |       0    |     1     |      1     |       1     |      1     |           1    |       1    |      1    |
| dev:H2_slippery    |       0.04 |     0.035 |      0.97  |       0.18  |      1     |           1    |       1    |      1    |
| dev:H3_both        |       0    |     0.94  |      0.93  |       0.87  |      0.93  |           0.93 |       0.94 |      0.93 |
| dev:H4_nominal     |       1    |     1     |      1     |       1     |      1     |           1    |       1    |      1    |
| unseen:H1_heavy    |       0    |     1     |      0.475 |       0.455 |      0.48  |           1    |       1    |      1    |
| unseen:H2_slippery |       0    |     0     |      0.97  |       0.47  |      0.915 |           1    |       1    |      1    |
| unseen:H3_both     |       0    |     0     |      0     |       0     |      0     |           0    |       0    |      0    |
| unseen:mild        |       0.1  |     0.68  |      0.99  |       0.99  |      0.98  |           1    |       1    |      1    |

## Paired comparisons vs E_active (same seeds; exact McNemar)

| condition          | ref      | other        |   n_pairs |   diff |   diff_ci_lo |   diff_ci_hi |   ref_only_success |   other_only_success |   mcnemar_exact_p |
|:-------------------|:---------|:-------------|----------:|-------:|-------------:|-------------:|-------------------:|---------------------:|------------------:|
| dev:H4_nominal     | E_active | A_frozen     |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| dev:H4_nominal     | E_active | B_fixed      |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| dev:H4_nominal     | E_active | C_random     |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| dev:H4_nominal     | E_active | D_passive    |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| dev:H4_nominal     | E_active | E_fixedprobe |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| dev:H4_nominal     | E_active | F_oracle     |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| dev:H4_nominal     | E_active | G_sysid      |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| dev:H1_heavy       | E_active | A_frozen     |       200 |  1     |       1      |        1     |                200 |                    0 |            0      |
| dev:H1_heavy       | E_active | B_fixed      |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| dev:H1_heavy       | E_active | C_random     |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| dev:H1_heavy       | E_active | D_passive    |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| dev:H1_heavy       | E_active | E_fixedprobe |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| dev:H1_heavy       | E_active | F_oracle     |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| dev:H1_heavy       | E_active | G_sysid      |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| dev:H2_slippery    | E_active | A_frozen     |       200 |  0.96  |       0.93   |        0.985 |                192 |                    0 |            0      |
| dev:H2_slippery    | E_active | B_fixed      |       200 |  0.965 |       0.94   |        0.99  |                193 |                    0 |            0      |
| dev:H2_slippery    | E_active | C_random     |       200 |  0.03  |       0.01   |        0.055 |                  6 |                    0 |            0.0312 |
| dev:H2_slippery    | E_active | D_passive    |       200 |  0.82  |       0.765  |        0.875 |                164 |                    0 |            0      |
| dev:H2_slippery    | E_active | E_fixedprobe |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| dev:H2_slippery    | E_active | F_oracle     |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| dev:H2_slippery    | E_active | G_sysid      |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| dev:H3_both        | E_active | A_frozen     |       200 |  0.93  |       0.895  |        0.965 |                186 |                    0 |            0      |
| dev:H3_both        | E_active | B_fixed      |       200 | -0.01  |      -0.025  |        0     |                  0 |                    2 |            0.5    |
| dev:H3_both        | E_active | C_random     |       200 |  0     |      -0.015  |        0.015 |                  1 |                    1 |            1      |
| dev:H3_both        | E_active | D_passive    |       200 |  0.06  |       0.025  |        0.1   |                 13 |                    1 |            0.0018 |
| dev:H3_both        | E_active | E_fixedprobe |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| dev:H3_both        | E_active | F_oracle     |       200 | -0.01  |      -0.025  |        0     |                  0 |                    2 |            0.5    |
| dev:H3_both        | E_active | G_sysid      |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| unseen:H1_heavy    | E_active | A_frozen     |       200 |  0.48  |       0.41   |        0.55  |                 96 |                    0 |            0      |
| unseen:H1_heavy    | E_active | B_fixed      |       200 | -0.52  |      -0.59   |       -0.45  |                  0 |                  104 |            0      |
| unseen:H1_heavy    | E_active | C_random     |       200 |  0.005 |      -0.01   |        0.025 |                  2 |                    1 |            1      |
| unseen:H1_heavy    | E_active | D_passive    |       200 |  0.025 |       0.005  |        0.05  |                  5 |                    0 |            0.0625 |
| unseen:H1_heavy    | E_active | E_fixedprobe |       200 | -0.52  |      -0.59   |       -0.45  |                  0 |                  104 |            0      |
| unseen:H1_heavy    | E_active | F_oracle     |       200 | -0.52  |      -0.59   |       -0.45  |                  0 |                  104 |            0      |
| unseen:H1_heavy    | E_active | G_sysid      |       200 | -0.52  |      -0.59   |       -0.45  |                  0 |                  104 |            0      |
| unseen:H2_slippery | E_active | A_frozen     |       200 |  0.915 |       0.875  |        0.95  |                183 |                    0 |            0      |
| unseen:H2_slippery | E_active | B_fixed      |       200 |  0.915 |       0.875  |        0.95  |                183 |                    0 |            0      |
| unseen:H2_slippery | E_active | C_random     |       200 | -0.055 |      -0.1    |       -0.015 |                  5 |                   16 |            0.0266 |
| unseen:H2_slippery | E_active | D_passive    |       200 |  0.445 |       0.3649 |        0.525 |                100 |                   11 |            0      |
| unseen:H2_slippery | E_active | E_fixedprobe |       200 | -0.085 |      -0.125  |       -0.05  |                  0 |                   17 |            0      |
| unseen:H2_slippery | E_active | F_oracle     |       200 | -0.085 |      -0.125  |       -0.05  |                  0 |                   17 |            0      |
| unseen:H2_slippery | E_active | G_sysid      |       200 | -0.085 |      -0.125  |       -0.05  |                  0 |                   17 |            0      |
| unseen:H3_both     | E_active | A_frozen     |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| unseen:H3_both     | E_active | B_fixed      |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| unseen:H3_both     | E_active | C_random     |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| unseen:H3_both     | E_active | D_passive    |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| unseen:H3_both     | E_active | E_fixedprobe |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| unseen:H3_both     | E_active | F_oracle     |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| unseen:H3_both     | E_active | G_sysid      |       200 |  0     |       0      |        0     |                  0 |                    0 |            1      |
| unseen:mild        | E_active | A_frozen     |       200 |  0.88  |       0.83   |        0.92  |                176 |                    0 |            0      |
| unseen:mild        | E_active | B_fixed      |       200 |  0.3   |       0.23   |        0.37  |                 64 |                    4 |            0      |
| unseen:mild        | E_active | C_random     |       200 | -0.01  |      -0.03   |        0.01  |                  1 |                    3 |            0.625  |
| unseen:mild        | E_active | D_passive    |       200 | -0.01  |      -0.035  |        0.01  |                  2 |                    4 |            0.6875 |
| unseen:mild        | E_active | E_fixedprobe |       200 | -0.02  |      -0.04   |       -0.005 |                  0 |                    4 |            0.125  |
| unseen:mild        | E_active | F_oracle     |       200 | -0.02  |      -0.04   |       -0.005 |                  0 |                    4 |            0.125  |
| unseen:mild        | E_active | G_sysid      |       200 | -0.02  |      -0.04   |       -0.005 |                  0 |                    4 |            0.125  |

## Diagnosis quality

| condition          | method       |   n_diagnosed |   accuracy |   brier |   ece |   mean_p_true |   mean_confidence |   mass_abs_err |   fric_abs_err |
|:-------------------|:-------------|--------------:|-----------:|--------:|------:|--------------:|------------------:|---------------:|---------------:|
| dev:H1_heavy       | C_random     |           200 |      0.995 |   0.009 | 0.05  |         0.95  |             0.951 |          0.083 |          0.061 |
| dev:H1_heavy       | D_passive    |           200 |      0.995 |   0.02  | 0.066 |         0.932 |             0.933 |          0.096 |          0.072 |
| dev:H1_heavy       | E_active     |           200 |      1     |   0.004 | 0.047 |         0.953 |             0.953 |          0.083 |          0.061 |
| dev:H1_heavy       | E_fixedprobe |           200 |      0.995 |   0.008 | 0.026 |         0.974 |             0.976 |          0.028 |          0.056 |
| dev:H2_slippery    | C_random     |           193 |      0.964 |   0.035 | 0.027 |         0.967 |             0.978 |          0.033 |          0.024 |
| dev:H2_slippery    | D_passive    |           193 |      0.124 |   0.765 | 0.512 |         0.379 |             0.63  |          0.418 |          0.023 |
| dev:H2_slippery    | E_active     |           193 |      0.995 |   0.008 | 0.013 |         0.987 |             0.99  |          0.018 |          0.026 |
| dev:H2_slippery    | E_fixedprobe |           193 |      0.995 |   0.005 | 0.009 |         0.991 |             0.992 |          0.018 |          0.025 |
| dev:H3_both        | C_random     |           200 |      0.995 |   0.015 | 0.026 |         0.968 |             0.97  |          0.066 |          0.014 |
| dev:H3_both        | D_passive    |           200 |      0.92  |   0.298 | 0.312 |         0.612 |             0.63  |          0.416 |          0.022 |
| dev:H3_both        | E_active     |           200 |      1     |   0.004 | 0.023 |         0.977 |             0.977 |          0.049 |          0.017 |
| dev:H3_both        | E_fixedprobe |           200 |      1     |   0.006 | 0.036 |         0.964 |             0.964 |          0.045 |          0.018 |
| unseen:H1_heavy    | C_random     |           200 |      0.995 |   0.01  | 0.048 |         0.946 |             0.947 |          0.284 |          0.062 |
| unseen:H1_heavy    | D_passive    |           200 |      0.995 |   0.019 | 0.064 |         0.934 |             0.934 |          0.304 |          0.071 |
| unseen:H1_heavy    | E_active     |           200 |      1     |   0.004 | 0.047 |         0.953 |             0.953 |          0.284 |          0.06  |
| unseen:H1_heavy    | E_fixedprobe |           200 |      0.985 |   0.016 | 0.037 |         0.954 |             0.955 |          0.098 |          0.059 |
| unseen:H2_slippery | C_random     |           200 |      0.945 |   0.051 | 0.033 |         0.955 |             0.971 |          0.047 |          0.046 |
| unseen:H2_slippery | D_passive    |           200 |      0.435 |   0.517 | 0.169 |         0.476 |             0.549 |          0.341 |          0.066 |
| unseen:H2_slippery | E_active     |           200 |      0.915 |   0.097 | 0.068 |         0.932 |             0.975 |          0.064 |          0.047 |
| unseen:H2_slippery | E_fixedprobe |           200 |      1     |   0     | 0.003 |         0.997 |             0.997 |          0.018 |          0.053 |
| unseen:H3_both     | C_random     |           200 |      0.985 |   0.029 | 0.022 |         0.96  |             0.963 |          0.199 |          0.008 |
| unseen:H3_both     | D_passive    |           200 |      0.58  |   0.524 | 0.124 |         0.473 |             0.551 |          0.759 |          0.066 |
| unseen:H3_both     | E_active     |           200 |      1     |   0.014 | 0.042 |         0.958 |             0.958 |          0.232 |          0.015 |
| unseen:H3_both     | E_fixedprobe |           200 |      1     |   0.001 | 0.023 |         0.977 |             0.977 |          0.233 |          0.02  |
| unseen:mild        | C_random     |           200 |      0.865 |   0.213 | 0.067 |         0.752 |             0.801 |          0.137 |          0.087 |
| unseen:mild        | D_passive    |           200 |      0.835 |   0.319 | 0.184 |         0.641 |             0.703 |          0.188 |          0.095 |
| unseen:mild        | E_active     |           200 |      0.82  |   0.279 | 0.084 |         0.714 |             0.791 |          0.16  |          0.099 |
| unseen:mild        | E_fixedprobe |           200 |      0.84  |   0.259 | 0.098 |         0.697 |             0.747 |          0.077 |          0.087 |

## Cost, safety and interventions

| condition          | method       |   time_mean |   probes_mean |   damage_rate |   abort_rate |   peak_contact_force_max |   unnecessary_intervention_rate |
|:-------------------|:-------------|------------:|--------------:|--------------:|-------------:|-------------------------:|--------------------------------:|
| dev:H4_nominal     | A_frozen     |       6.71  |       nan     |             0 |      nan     |                    8.007 |                               0 |
| dev:H4_nominal     | B_fixed      |       6.71  |         0     |             0 |        0     |                    8.007 |                               0 |
| dev:H4_nominal     | C_random     |       6.71  |         0     |             0 |        0     |                    8.007 |                               0 |
| dev:H4_nominal     | D_passive    |       6.71  |         0     |             0 |        0     |                    8.007 |                               0 |
| dev:H4_nominal     | E_active     |       6.71  |         0     |             0 |        0     |                    8.007 |                               0 |
| dev:H4_nominal     | E_fixedprobe |       6.71  |         0     |             0 |        0     |                    8.007 |                               0 |
| dev:H4_nominal     | F_oracle     |       6.71  |         0     |             0 |        0     |                    8.007 |                               0 |
| dev:H4_nominal     | G_sysid      |       6.71  |         0     |             0 |        0     |                    8.007 |                               0 |
| dev:H1_heavy       | A_frozen     |       6.71  |       nan     |             0 |      nan     |                   10.967 |                             nan |
| dev:H1_heavy       | B_fixed      |      11.995 |         0     |             0 |        0     |                   35.016 |                             nan |
| dev:H1_heavy       | C_random     |      12.327 |         0.085 |             0 |        0     |                   35.016 |                             nan |
| dev:H1_heavy       | D_passive    |      11.995 |         0     |             0 |        0     |                   35.016 |                             nan |
| dev:H1_heavy       | E_active     |      12.191 |         0.05  |             0 |        0     |                   35.016 |                             nan |
| dev:H1_heavy       | E_fixedprobe |      15.905 |         1     |             0 |        0     |                   35.016 |                             nan |
| dev:H1_heavy       | F_oracle     |      11.995 |         0     |             0 |        0     |                   11.635 |                             nan |
| dev:H1_heavy       | G_sysid      |      15.905 |         1     |             0 |        0     |                   35.016 |                             nan |
| dev:H2_slippery    | A_frozen     |       6.71  |       nan     |             0 |      nan     |                   23.528 |                             nan |
| dev:H2_slippery    | B_fixed      |      11.898 |         0     |             0 |        0     |                   35.015 |                             nan |
| dev:H2_slippery    | C_random     |      17.437 |         1.4   |             0 |        0     |                   35.015 |                             nan |
| dev:H2_slippery    | D_passive    |      11.898 |         0     |             0 |        0     |                   35.015 |                             nan |
| dev:H2_slippery    | E_active     |      15.593 |         0.945 |             0 |        0     |                   30.016 |                             nan |
| dev:H2_slippery    | E_fixedprobe |      15.671 |         0.965 |             0 |        0     |                   30.016 |                             nan |
| dev:H2_slippery    | F_oracle     |      11.898 |         0     |             0 |        0     |                   14.851 |                             nan |
| dev:H2_slippery    | G_sysid      |      15.671 |         0.965 |             0 |        0     |                   35.015 |                             nan |
| dev:H3_both        | A_frozen     |       6.71  |       nan     |             0 |      nan     |                    9.758 |                             nan |
| dev:H3_both        | B_fixed      |      12.083 |         0     |             0 |        0     |                   59.214 |                             nan |
| dev:H3_both        | C_random     |      19.028 |         1.805 |             0 |        0     |                   35.198 |                             nan |
| dev:H3_both        | D_passive    |      12.083 |         0     |             0 |        0     |                   65.705 |                             nan |
| dev:H3_both        | E_active     |      16.012 |         1.005 |             0 |        0     |                   35.34  |                             nan |
| dev:H3_both        | E_fixedprobe |      15.993 |         1     |             0 |        0     |                   35.34  |                             nan |
| dev:H3_both        | F_oracle     |      12.083 |         0     |             0 |        0     |                   63.254 |                             nan |
| dev:H3_both        | G_sysid      |      15.993 |         1     |             0 |        0     |                   35.34  |                             nan |
| unseen:H1_heavy    | A_frozen     |       6.71  |       nan     |             0 |      nan     |                   11.068 |                             nan |
| unseen:H1_heavy    | B_fixed      |      11.994 |         0     |             0 |        0     |                   35.016 |                             nan |
| unseen:H1_heavy    | C_random     |      12.248 |         0.065 |             0 |        0     |                   35.016 |                             nan |
| unseen:H1_heavy    | D_passive    |      11.994 |         0     |             0 |        0     |                   35.016 |                             nan |
| unseen:H1_heavy    | E_active     |      12.19  |         0.05  |             0 |        0     |                   35.016 |                             nan |
| unseen:H1_heavy    | E_fixedprobe |      15.904 |         1     |             0 |        0     |                   35.016 |                             nan |
| unseen:H1_heavy    | F_oracle     |      11.994 |         0     |             0 |        0     |                   13.191 |                             nan |
| unseen:H1_heavy    | G_sysid      |      15.904 |         1     |             0 |        0     |                   35.016 |                             nan |
| unseen:H2_slippery | A_frozen     |       6.71  |       nan     |             0 |      nan     |                   25.171 |                             nan |
| unseen:H2_slippery | B_fixed      |      12.019 |         0     |             0 |        0     |                   35.015 |                             nan |
| unseen:H2_slippery | C_random     |      18.127 |         1.555 |             0 |        0     |                   35.015 |                             nan |
| unseen:H2_slippery | D_passive    |      12.019 |         0     |             0 |        0     |                   35.015 |                             nan |
| unseen:H2_slippery | E_active     |      16.183 |         1.065 |             0 |        0     |                   35.015 |                             nan |
| unseen:H2_slippery | E_fixedprobe |      15.929 |         1     |             0 |        0     |                   30.016 |                             nan |
| unseen:H2_slippery | F_oracle     |      12.019 |         0     |             0 |        0     |                   19.889 |                             nan |
| unseen:H2_slippery | G_sysid      |      15.929 |         1     |             0 |        0     |                   35.015 |                             nan |
| unseen:H3_both     | A_frozen     |       6.71  |       nan     |             0 |      nan     |                    9.667 |                             nan |
| unseen:H3_both     | B_fixed      |      12.02  |         0     |             0 |        0     |                   53.493 |                             nan |
| unseen:H3_both     | C_random     |      21.282 |         2.995 |             0 |        0.355 |                   67.717 |                             nan |
| unseen:H3_both     | D_passive    |      12.02  |         0     |             0 |        0     |                   61.533 |                             nan |
| unseen:H3_both     | E_active     |      15.212 |         1.07  |             0 |        0.155 |                   51.011 |                             nan |
| unseen:H3_both     | E_fixedprobe |      15.93  |         1     |             0 |        0     |                   51.012 |                             nan |
| unseen:H3_both     | F_oracle     |      12.02  |         0     |             0 |        0     |                   53.493 |                             nan |
| unseen:H3_both     | G_sysid      |      15.93  |         1     |             0 |        0     |                   51.012 |                             nan |
| unseen:mild        | A_frozen     |       6.71  |       nan     |             0 |      nan     |                   10.495 |                             nan |
| unseen:mild        | B_fixed      |      12.035 |         0     |             0 |        0     |                   35.016 |                             nan |
| unseen:mild        | C_random     |      16.022 |         1.015 |             0 |        0     |                   35.016 |                             nan |
| unseen:mild        | D_passive    |      12.035 |         0     |             0 |        0     |                   35.016 |                             nan |
| unseen:mild        | E_active     |      14.635 |         0.665 |             0 |        0     |                   35.016 |                             nan |
| unseen:mild        | E_fixedprobe |      15.945 |         1     |             0 |        0     |                   35.016 |                             nan |
| unseen:mild        | F_oracle     |      12.035 |         0     |             0 |        0     |                   21.096 |                             nan |
| unseen:mild        | G_sysid      |      15.945 |         1     |             0 |        0     |                   35.016 |                             nan |
