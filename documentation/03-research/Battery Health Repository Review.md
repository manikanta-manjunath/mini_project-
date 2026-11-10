# Battery health repository review

| Repository | Prediction task | Reuse decision |
|---|---|---|
| [MystiFoe battery RUL](https://github.com/MystiFoe/battery-rul-prediction) | Remaining useful life and state of performance from battery operating data. The README describes a dashboard and batch CSV upload. | Use the interface as a design reference. The README displays an MIT badge, but the repository listing has no LICENSE file and GitHub's API identifies no license. No code imported. |
| [Lithium-ion battery SOH](https://github.com/krithicswaroopan/Lithium-ion_battery_SOH_Prediction) | Battery state of charge and state of health from NASA charge/discharge cycles. The README describes LSTM and XGBoost. | The repository includes an MIT license. Its cycling data and models do not supply leaching recovery targets. No code or data imported. |

Our project predicts measured Li, Co, Ni, and Mn leaching recovery from experimental conditions. Battery cycle records cannot supply those labels or establish independent leaching batch IDs. Reported battery health scores are not comparable to our share of held-out recovery predictions within ±10 percentage points.

The reusable ideas are batch CSV upload, input validation, and plots of measured versus predicted outcomes. The current project already supports CSV prediction and exports diagnostic plots. A future interface can build on those existing entry points without adopting either repository's trained models.
