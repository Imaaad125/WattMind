# R4 — monthly energy-charge error, PARTIAL

Recalculation from the original UCI minute records found **zero complete calendar months** in the January–November 2010 forecast test period. A valid hour requires 60 distinct minute readings. An available reference hour is insufficient for a forecast when an input lag is missing. No missing readings were imputed. Across 7,058 matched hours, 10/11 monthly equivalents meet 10%, mean absolute percentage error 5.68155%, maximum 11.64131%. See monthly.csv for coverage, reference and forecast DA for every month. Both rows per month represent the same observations independently recovered from saved and original inputs.

August had 623/744 valid reference hours but only 455 paired hours across 20 days. The forecast underestimated energy by 23.1490 kWh (207.4499 vs 230.5989 kWh). Underprediction occurred in 235 hours, overprediction in 220. Applying the same progressive schedule gives 845.48 vs 956.88 DA, an underestimate of 111.39 DA. The progressive blocks amplify the relative energy discrepancy. The missing hours preclude extrapolation to the full August bill.

**Source and scope.** UCI *Individual Household Electric Power Consumption*, DOI 10.24432/C58K54. French household observations [M]; calculated Algerian energy charges [E]. Hourly energy is the sum of 60 valid kW readings × 1000/60 Wh. The script checked 32,783 saved observations and their six lag columns. Maximum absolute difference 9.10e-13 Wh. Running the saved forecast on historical features reconstructed from earlier hours reproduced all archived forecasts within 4.55e-13 Wh. No model fitting, thresholds or test-bill calibration. Raw ground truth is required only for evaluation and as historical input once observed.

**Tariff provenance.** The project audit cites CREG's *Tarifs BT/BP*, p. 4, domestic 54 M effective 2016-01-01. Quarterly tier limits are 125, 250 and 1,000 kWh, at 1.7787, 4.1789, 4.8120 and 5.4796 DA/kWh. Each monthly equivalent equals one third of the quarterly charge on three times observed monthly energy. Excludes taxes and fixed charges. This is a counterfactual 2016 tariff applied to partial 2010 consumption. No actual Algerian invoice was available. The official PDF could not be independently retrieved from this environment; current applicability remains unverified. [CREG schedule](https://creg.gov.dz/wp-content/uploads/2021/11/Tarif-BT-BP-FR.pdf) · [Archived tariff transcription](https://github.com/Imaaad125/WattMind/blob/6bab0123f33952413c00f534c5339c32ee68b304/03_Simulation/EXP007/Consolidation/tariff_audit_final.json)

**Reproduction** (repository root, Python with NumPy, pandas, matplotlib; gh CLI). Raw data are referenced, not redistributed.
```sh
D=03_Simulation/EXP007/R4_Validation
T=$(mktemp -d)
gh api -H 'Accept: application/vnd.github.raw+json' repos/muneeb-rashid-cyan/Household-power-consumption/git/blobs/ae8864521e68b784443e4e9f55c7505812ee6c36 > "$T/uci.zip"
echo "9f84b46ade8a2d8e1286ec4b2b6c2987a45a755c59f263be3b3b3d10dfbda3ff  $T/uci.zip" | sha256sum -c -
for f in uci_predictions.csv uci_hourly.csv; do
  gh api -H 'Accept: application/vnd.github.raw+json' "repos/Imaaad125/WattMind/contents/jalon3/models/EXP002/$f?ref=6bab0123f33952413c00f534c5339c32ee68b304" > "$T/$f"
done
MPLBACKEND=Agg python "$D/evaluate.py" "$T/uci_predictions.csv" "$T/uci_hourly.csv" "$T/uci.zip"
```

**Remaining evidence.** A complete billing-period meter series with causally available forecast inputs and a documented applicable tariff is required for full-period validation. Comparable billing statements are required for a claim about actual invoiced amounts. Recalibrating against August would use the evaluation cohort for model selection.
