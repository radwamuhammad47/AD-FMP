# Results: results/test/main_robust_v2

Episodes: 12800; policy checksum(s): ['c154ea759a56d953']

## Success rate (95% Wilson CI in summary.csv)

| condition          |   A_frozen |   B_fixed |   C_random |   D_passive |   E_active |   E_fixedprobe |   F_oracle |   G_sysid |
|:-------------------|-----------:|----------:|-----------:|------------:|-----------:|---------------:|-----------:|----------:|
| dev:H1_heavy       |      0     |     1     |      1     |       1     |      1     |          1     |      1     |     1     |
| dev:H2_slippery    |      0.015 |     0.015 |      0.985 |       0.15  |      1     |          1     |      1     |     1     |
| dev:H3_both        |      0     |     0.975 |      0.975 |       0.85  |      0.975 |          0.975 |      0.885 |     0.975 |
| dev:H4_nominal     |      1     |     0.995 |      1     |       1     |      1     |          1     |      1     |     1     |
| unseen:H1_heavy    |      0     |     1     |      0.995 |       0.535 |      0.57  |          1     |      1     |     1     |
| unseen:H2_slippery |      0     |     0     |      0.955 |       0.48  |      0.95  |          1     |      1     |     1     |
| unseen:H3_both     |      0     |     0     |      0     |       0     |      0     |          0     |      0     |     0     |
| unseen:mild        |      0.07  |     0.63  |      0.99  |       0.99  |      0.99  |          1     |      1     |     1     |

## Paired comparisons vs E_active (same seeds; exact McNemar)

| condition          | ref      | other        |   n_pairs |   diff |   diff_ci_lo |   diff_ci_hi |   ref_only_success |   other_only_success |   mcnemar_exact_p |
|:-------------------|:---------|:-------------|----------:|-------:|-------------:|-------------:|-------------------:|---------------------:|------------------:|
| dev:H4_nominal     | E_active | A_frozen     |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| dev:H4_nominal     | E_active | B_fixed      |       200 |  0.005 |        0     |        0.015 |                  1 |                    0 |            1      |
| dev:H4_nominal     | E_active | C_random     |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| dev:H4_nominal     | E_active | D_passive    |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| dev:H4_nominal     | E_active | E_fixedprobe |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| dev:H4_nominal     | E_active | F_oracle     |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| dev:H4_nominal     | E_active | G_sysid      |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| dev:H1_heavy       | E_active | A_frozen     |       200 |  1     |        1     |        1     |                200 |                    0 |            0      |
| dev:H1_heavy       | E_active | B_fixed      |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| dev:H1_heavy       | E_active | C_random     |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| dev:H1_heavy       | E_active | D_passive    |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| dev:H1_heavy       | E_active | E_fixedprobe |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| dev:H1_heavy       | E_active | F_oracle     |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| dev:H1_heavy       | E_active | G_sysid      |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| dev:H2_slippery    | E_active | A_frozen     |       200 |  0.985 |        0.965 |        1     |                197 |                    0 |            0      |
| dev:H2_slippery    | E_active | B_fixed      |       200 |  0.985 |        0.965 |        1     |                197 |                    0 |            0      |
| dev:H2_slippery    | E_active | C_random     |       200 |  0.015 |        0     |        0.035 |                  3 |                    0 |            0.25   |
| dev:H2_slippery    | E_active | D_passive    |       200 |  0.85  |        0.8   |        0.9   |                170 |                    0 |            0      |
| dev:H2_slippery    | E_active | E_fixedprobe |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| dev:H2_slippery    | E_active | F_oracle     |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| dev:H2_slippery    | E_active | G_sysid      |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| dev:H3_both        | E_active | A_frozen     |       200 |  0.975 |        0.95  |        0.995 |                195 |                    0 |            0      |
| dev:H3_both        | E_active | B_fixed      |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| dev:H3_both        | E_active | C_random     |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| dev:H3_both        | E_active | D_passive    |       200 |  0.125 |        0.08  |        0.17  |                 25 |                    0 |            0      |
| dev:H3_both        | E_active | E_fixedprobe |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| dev:H3_both        | E_active | F_oracle     |       200 |  0.09  |        0.055 |        0.13  |                 18 |                    0 |            0      |
| dev:H3_both        | E_active | G_sysid      |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| unseen:H1_heavy    | E_active | A_frozen     |       200 |  0.57  |        0.5   |        0.635 |                114 |                    0 |            0      |
| unseen:H1_heavy    | E_active | B_fixed      |       200 | -0.43  |       -0.5   |       -0.365 |                  0 |                   86 |            0      |
| unseen:H1_heavy    | E_active | C_random     |       200 | -0.425 |       -0.495 |       -0.36  |                  0 |                   85 |            0      |
| unseen:H1_heavy    | E_active | D_passive    |       200 |  0.035 |        0.01  |        0.06  |                  7 |                    0 |            0.0156 |
| unseen:H1_heavy    | E_active | E_fixedprobe |       200 | -0.43  |       -0.5   |       -0.365 |                  0 |                   86 |            0      |
| unseen:H1_heavy    | E_active | F_oracle     |       200 | -0.43  |       -0.5   |       -0.365 |                  0 |                   86 |            0      |
| unseen:H1_heavy    | E_active | G_sysid      |       200 | -0.43  |       -0.5   |       -0.365 |                  0 |                   86 |            0      |
| unseen:H2_slippery | E_active | A_frozen     |       200 |  0.95  |        0.915 |        0.975 |                190 |                    0 |            0      |
| unseen:H2_slippery | E_active | B_fixed      |       200 |  0.95  |        0.915 |        0.975 |                190 |                    0 |            0      |
| unseen:H2_slippery | E_active | C_random     |       200 | -0.005 |       -0.045 |        0.035 |                  8 |                    9 |            1      |
| unseen:H2_slippery | E_active | D_passive    |       200 |  0.47  |        0.395 |        0.545 |                 98 |                    4 |            0      |
| unseen:H2_slippery | E_active | E_fixedprobe |       200 | -0.05  |       -0.085 |       -0.025 |                  0 |                   10 |            0.002  |
| unseen:H2_slippery | E_active | F_oracle     |       200 | -0.05  |       -0.085 |       -0.025 |                  0 |                   10 |            0.002  |
| unseen:H2_slippery | E_active | G_sysid      |       200 | -0.05  |       -0.085 |       -0.025 |                  0 |                   10 |            0.002  |
| unseen:H3_both     | E_active | A_frozen     |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| unseen:H3_both     | E_active | B_fixed      |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| unseen:H3_both     | E_active | C_random     |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| unseen:H3_both     | E_active | D_passive    |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| unseen:H3_both     | E_active | E_fixedprobe |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| unseen:H3_both     | E_active | F_oracle     |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| unseen:H3_both     | E_active | G_sysid      |       200 |  0     |        0     |        0     |                  0 |                    0 |            1      |
| unseen:mild        | E_active | A_frozen     |       200 |  0.92  |        0.885 |        0.955 |                184 |                    0 |            0      |
| unseen:mild        | E_active | B_fixed      |       200 |  0.36  |        0.29  |        0.43  |                 74 |                    2 |            0      |
| unseen:mild        | E_active | C_random     |       200 |  0     |       -0.015 |        0.015 |                  1 |                    1 |            1      |
| unseen:mild        | E_active | D_passive    |       200 |  0     |       -0.02  |        0.02  |                  2 |                    2 |            1      |
| unseen:mild        | E_active | E_fixedprobe |       200 | -0.01  |       -0.025 |        0     |                  0 |                    2 |            0.5    |
| unseen:mild        | E_active | F_oracle     |       200 | -0.01  |       -0.025 |        0     |                  0 |                    2 |            0.5    |
| unseen:mild        | E_active | G_sysid      |       200 | -0.01  |       -0.025 |        0     |                  0 |                    2 |            0.5    |

## Diagnosis quality

| condition          | method       |   n_diagnosed |   accuracy |   brier |   ece |   mean_p_true |   mean_confidence |   mass_abs_err |   fric_abs_err |
|:-------------------|:-------------|--------------:|-----------:|--------:|------:|--------------:|------------------:|---------------:|---------------:|
| dev:H4_nominal     | C_random     |             1 |      0     |   1.81  | 0.951 |         0.049 |             0.951 |          0.031 |          0.525 |
| dev:H4_nominal     | D_passive    |             1 |      0     |   1.48  | 0.745 |         0.051 |             0.745 |          0.153 |          0.52  |
| dev:H4_nominal     | E_active     |             1 |      0     |   1.81  | 0.951 |         0.049 |             0.951 |          0.031 |          0.525 |
| dev:H4_nominal     | E_fixedprobe |             1 |      0     |   1.81  | 0.951 |         0.049 |             0.951 |          0.031 |          0.525 |
| dev:H1_heavy       | C_random     |           200 |      1     |   0.001 | 0.007 |         0.993 |             0.993 |          0.027 |          0.044 |
| dev:H1_heavy       | D_passive    |           200 |      0.99  |   0.021 | 0.057 |         0.933 |             0.935 |          0.087 |          0.07  |
| dev:H1_heavy       | E_active     |           200 |      1     |   0.004 | 0.048 |         0.952 |             0.952 |          0.076 |          0.06  |
| dev:H1_heavy       | E_fixedprobe |           200 |      0.99  |   0.009 | 0.027 |         0.973 |             0.974 |          0.028 |          0.056 |
| dev:H2_slippery    | C_random     |           197 |      0.985 |   0.017 | 0.011 |         0.982 |             0.988 |          0.024 |          0.023 |
| dev:H2_slippery    | D_passive    |           197 |      0.122 |   0.778 | 0.52  |         0.372 |             0.631 |          0.431 |          0.022 |
| dev:H2_slippery    | E_active     |           197 |      1     |   0.002 | 0.009 |         0.991 |             0.991 |          0.018 |          0.025 |
| dev:H2_slippery    | E_fixedprobe |           197 |      1     |   0.001 | 0.006 |         0.994 |             0.994 |          0.018 |          0.025 |
| dev:H3_both        | C_random     |           200 |      1     |   0.006 | 0.021 |         0.979 |             0.979 |          0.046 |          0.012 |
| dev:H3_both        | D_passive    |           200 |      0.895 |   0.298 | 0.272 |         0.611 |             0.63  |          0.405 |          0.021 |
| dev:H3_both        | E_active     |           200 |      1     |   0.002 | 0.022 |         0.978 |             0.978 |          0.051 |          0.017 |
| dev:H3_both        | E_fixedprobe |           200 |      1     |   0.004 | 0.034 |         0.966 |             0.966 |          0.043 |          0.018 |
| unseen:H1_heavy    | C_random     |           200 |      1     |   0.002 | 0.014 |         0.986 |             0.986 |          0.119 |          0.046 |
| unseen:H1_heavy    | D_passive    |           200 |      0.985 |   0.023 | 0.06  |         0.934 |             0.936 |          0.295 |          0.07  |
| unseen:H1_heavy    | E_active     |           200 |      1     |   0.004 | 0.047 |         0.953 |             0.953 |          0.279 |          0.059 |
| unseen:H1_heavy    | E_fixedprobe |           200 |      0.985 |   0.017 | 0.04  |         0.955 |             0.957 |          0.101 |          0.062 |
| unseen:H2_slippery | C_random     |           200 |      0.96  |   0.039 | 0.029 |         0.968 |             0.983 |          0.038 |          0.045 |
| unseen:H2_slippery | D_passive    |           200 |      0.395 |   0.525 | 0.169 |         0.47  |             0.539 |          0.348 |          0.066 |
| unseen:H2_slippery | E_active     |           200 |      0.96  |   0.047 | 0.035 |         0.963 |             0.984 |          0.041 |          0.049 |
| unseen:H2_slippery | E_fixedprobe |           200 |      1     |   0     | 0.004 |         0.996 |             0.996 |          0.019 |          0.052 |
| unseen:H3_both     | C_random     |           200 |      0.995 |   0.021 | 0.028 |         0.965 |             0.967 |          0.186 |          0.007 |
| unseen:H3_both     | D_passive    |           200 |      0.63  |   0.515 | 0.164 |         0.476 |             0.542 |          0.749 |          0.066 |
| unseen:H3_both     | E_active     |           200 |      1     |   0.011 | 0.038 |         0.962 |             0.962 |          0.224 |          0.016 |
| unseen:H3_both     | E_fixedprobe |           200 |      1     |   0.001 | 0.024 |         0.976 |             0.976 |          0.227 |          0.022 |
| unseen:mild        | C_random     |           200 |      0.815 |   0.269 | 0.07  |         0.708 |             0.773 |          0.076 |          0.089 |
| unseen:mild        | D_passive    |           200 |      0.79  |   0.353 | 0.161 |         0.624 |             0.702 |          0.183 |          0.097 |
| unseen:mild        | E_active     |           200 |      0.79  |   0.316 | 0.124 |         0.685 |             0.781 |          0.159 |          0.104 |
| unseen:mild        | E_fixedprobe |           200 |      0.765 |   0.308 | 0.057 |         0.659 |             0.724 |          0.075 |          0.088 |

## Cost, safety and interventions

| condition          | method       |   time_mean |   probes_mean |   harmful_rate |   drop_from_height_rate |   reflex_rate |   damage_rate |   abort_rate |   peak_contact_force_max |   unnecessary_intervention_rate |
|:-------------------|:-------------|------------:|--------------:|---------------:|------------------------:|--------------:|--------------:|-------------:|-------------------------:|--------------------------------:|
| dev:H4_nominal     | A_frozen     |       6.71  |       nan     |          0     |                   0     |         0     |         0     |      nan     |                    8.007 |                           0     |
| dev:H4_nominal     | B_fixed      |       6.736 |         0     |          0     |                   0     |         0     |         0     |        0     |                   35.013 |                           0.005 |
| dev:H4_nominal     | C_random     |       6.755 |         0.005 |          0     |                   0     |         0     |         0     |        0     |                   30.014 |                           0.005 |
| dev:H4_nominal     | D_passive    |       6.736 |         0     |          0     |                   0     |         0     |         0     |        0     |                   28.014 |                           0.005 |
| dev:H4_nominal     | E_active     |       6.755 |         0.005 |          0     |                   0     |         0     |         0     |        0     |                   30.014 |                           0.005 |
| dev:H4_nominal     | E_fixedprobe |       6.755 |         0.005 |          0     |                   0     |         0     |         0     |        0     |                   30.014 |                           0.005 |
| dev:H4_nominal     | F_oracle     |       6.736 |         0     |          0     |                   0     |         0     |         0     |        0     |                    8.007 |                           0.005 |
| dev:H4_nominal     | G_sysid      |       6.755 |         0.005 |          0     |                   0     |         0     |         0     |        0     |                   35.014 |                           0.005 |
| dev:H1_heavy       | A_frozen     |       6.71  |       nan     |          0.005 |                   0.005 |         0     |         0     |      nan     |                   11.058 |                         nan     |
| dev:H1_heavy       | B_fixed      |      11.994 |         0     |          0     |                   0     |         0     |         0     |        0     |                   35.016 |                         nan     |
| dev:H1_heavy       | C_random     |      17.918 |         1.48  |          0     |                   0     |         0     |         0     |        0     |                   35.016 |                         nan     |
| dev:H1_heavy       | D_passive    |      11.994 |         0     |          0     |                   0     |         0     |         0     |        0     |                   35.016 |                         nan     |
| dev:H1_heavy       | E_active     |      12.131 |         0.035 |          0     |                   0     |         0     |         0     |        0     |                   35.016 |                         nan     |
| dev:H1_heavy       | E_fixedprobe |      15.904 |         1     |          0     |                   0     |         0     |         0     |        0     |                   35.016 |                         nan     |
| dev:H1_heavy       | F_oracle     |      11.994 |         0     |          0     |                   0     |         0     |         0     |        0     |                   11.721 |                         nan     |
| dev:H1_heavy       | G_sysid      |      15.904 |         1     |          0     |                   0     |         0     |         0     |        0     |                   35.016 |                         nan     |
| dev:H2_slippery    | A_frozen     |       6.71  |       nan     |          0     |                   0     |         0     |         0     |      nan     |                   23.025 |                         nan     |
| dev:H2_slippery    | B_fixed      |      12.005 |         0     |          0     |                   0     |         0     |         0     |        0     |                   35.015 |                         nan     |
| dev:H2_slippery    | C_random     |      19.462 |         1.89  |          0     |                   0     |         0     |         0     |        0     |                   35.015 |                         nan     |
| dev:H2_slippery    | D_passive    |      12.005 |         0     |          0     |                   0     |         0     |         0     |        0     |                   35.015 |                         nan     |
| dev:H2_slippery    | E_active     |      15.817 |         0.975 |          0     |                   0     |         0     |         0     |        0     |                   30.016 |                         nan     |
| dev:H2_slippery    | E_fixedprobe |      15.856 |         0.985 |          0     |                   0     |         0     |         0     |        0     |                   30.016 |                         nan     |
| dev:H2_slippery    | F_oracle     |      12.005 |         0     |          0     |                   0     |         0     |         0     |        0     |                   15.042 |                         nan     |
| dev:H2_slippery    | G_sysid      |      15.856 |         0.985 |          0     |                   0     |         0     |         0     |        0     |                   35.015 |                         nan     |
| dev:H3_both        | A_frozen     |       6.71  |       nan     |          0     |                   0     |         0     |         0     |      nan     |                    9.745 |                         nan     |
| dev:H3_both        | B_fixed      |      12.086 |         0     |          0     |                   0     |         0     |         0     |        0     |                   35.082 |                         nan     |
| dev:H3_both        | C_random     |      21.276 |         2.385 |          0     |                   0     |         0     |         0     |        0     |                   35.139 |                         nan     |
| dev:H3_both        | D_passive    |      12.086 |         0     |          0.035 |                   0     |         0.035 |         0     |        0     |                   53.009 |                         nan     |
| dev:H3_both        | E_active     |      15.996 |         1     |          0.005 |                   0     |         0.005 |         0     |        0     |                   74.528 |                         nan     |
| dev:H3_both        | E_fixedprobe |      15.996 |         1     |          0.005 |                   0     |         0.005 |         0     |        0     |                   74.528 |                         nan     |
| dev:H3_both        | F_oracle     |      11.35  |         0     |          0     |                   0     |         0     |         0     |        0.115 |                   35.004 |                         nan     |
| dev:H3_both        | G_sysid      |      15.996 |         1     |          0.005 |                   0     |         0.005 |         0     |        0     |                   74.588 |                         nan     |
| unseen:H1_heavy    | A_frozen     |       6.71  |       nan     |          0     |                   0     |         0     |         0     |      nan     |                   11.053 |                         nan     |
| unseen:H1_heavy    | B_fixed      |      11.993 |         0     |          0     |                   0     |         0     |         0     |        0     |                   35.016 |                         nan     |
| unseen:H1_heavy    | C_random     |      17.853 |         1.47  |          0     |                   0     |         0     |         0     |        0     |                   35.016 |                         nan     |
| unseen:H1_heavy    | D_passive    |      11.993 |         0     |          0     |                   0     |         0     |         0     |        0     |                   35.016 |                         nan     |
| unseen:H1_heavy    | E_active     |      12.149 |         0.04  |          0     |                   0     |         0     |         0     |        0     |                   35.016 |                         nan     |
| unseen:H1_heavy    | E_fixedprobe |      15.903 |         1     |          0     |                   0     |         0     |         0     |        0     |                   35.016 |                         nan     |
| unseen:H1_heavy    | F_oracle     |      11.993 |         0     |          0     |                   0     |         0     |         0     |        0     |                   13.283 |                         nan     |
| unseen:H1_heavy    | G_sysid      |      15.903 |         1     |          0     |                   0     |         0     |         0     |        0     |                   35.016 |                         nan     |
| unseen:H2_slippery | A_frozen     |       6.71  |       nan     |          0     |                   0     |         0     |         0     |      nan     |                   24.299 |                         nan     |
| unseen:H2_slippery | B_fixed      |      12.02  |         0     |          0     |                   0     |         0     |         0     |        0     |                   35.015 |                         nan     |
| unseen:H2_slippery | C_random     |      19.019 |         1.78  |          0     |                   0     |         0     |         0     |        0     |                   35.015 |                         nan     |
| unseen:H2_slippery | D_passive    |      12.02  |         0     |          0     |                   0     |         0     |         0     |        0     |                   35.015 |                         nan     |
| unseen:H2_slippery | E_active     |      16.126 |         1.05  |          0     |                   0     |         0     |         0     |        0     |                   35.015 |                         nan     |
| unseen:H2_slippery | E_fixedprobe |      15.93  |         1     |          0     |                   0     |         0     |         0     |        0     |                   30.016 |                         nan     |
| unseen:H2_slippery | F_oracle     |      12.02  |         0     |          0     |                   0     |         0     |         0     |        0     |                   20.059 |                         nan     |
| unseen:H2_slippery | G_sysid      |      15.93  |         1     |          0     |                   0     |         0     |         0     |        0     |                   35.015 |                         nan     |
| unseen:H3_both     | A_frozen     |       6.71  |       nan     |          0     |                   0     |         0     |         0     |      nan     |                    9.673 |                         nan     |
| unseen:H3_both     | B_fixed      |      12.022 |         0     |          0     |                   0     |         0     |         0     |        0     |                   50.268 |                         nan     |
| unseen:H3_both     | C_random     |      21.163 |         2.98  |          0.005 |                   0     |         0.005 |         0     |        0.37  |                   50.387 |                         nan     |
| unseen:H3_both     | D_passive    |      12.022 |         0     |          0.065 |                   0     |         0.065 |         0.005 |        0     |                   62.448 |                         nan     |
| unseen:H3_both     | E_active     |      15.354 |         1.065 |          0     |                   0     |         0     |         0     |        0.13  |                   52.439 |                         nan     |
| unseen:H3_both     | E_fixedprobe |      15.932 |         1     |          0     |                   0     |         0     |         0     |        0     |                   52.439 |                         nan     |
| unseen:H3_both     | F_oracle     |       5.622 |         0     |          0     |                   0     |         0     |         0     |        1     |                    8.962 |                         nan     |
| unseen:H3_both     | G_sysid      |      15.932 |         1     |          0     |                   0     |         0     |         0     |        0     |                   52.439 |                         nan     |
| unseen:mild        | A_frozen     |       6.71  |       nan     |          0     |                   0     |         0     |         0     |      nan     |                   10.539 |                         nan     |
| unseen:mild        | B_fixed      |      12.034 |         0     |          0     |                   0     |         0     |         0     |        0     |                   35.016 |                         nan     |
| unseen:mild        | C_random     |      18.133 |         1.54  |          0     |                   0     |         0     |         0     |        0     |                   35.015 |                         nan     |
| unseen:mild        | D_passive    |      12.034 |         0     |          0     |                   0     |         0     |         0     |        0     |                   35.016 |                         nan     |
| unseen:mild        | E_active     |      14.595 |         0.655 |          0     |                   0     |         0     |         0     |        0     |                   35.016 |                         nan     |
| unseen:mild        | E_fixedprobe |      15.944 |         1     |          0     |                   0     |         0     |         0     |        0     |                   35.016 |                         nan     |
| unseen:mild        | F_oracle     |      12.034 |         0     |          0     |                   0     |         0     |         0     |        0     |                   21.831 |                         nan     |
| unseen:mild        | G_sysid      |      15.944 |         1     |          0     |                   0     |         0     |         0     |        0     |                   35.016 |                         nan     |
