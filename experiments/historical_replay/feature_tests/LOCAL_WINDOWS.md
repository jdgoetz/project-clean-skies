# Run Clean Skies on Windows

Extract the complete **Clean_Skies_Windows_Local_Run.zip** to an ordinary local folder. Open PowerShell in the extracted folder containing Run_Local.cmd. With 64-bit Python 3.12 installed, start the replay with:

```powershell
.\Run_Local.cmd
```

The first run creates a dedicated environment and downloads the pinned Python packages. The prepared training features, evaluation cells, traffic weights, matched observations and frozen baseline are included. Both the fit and evaluation stages run on the local CPU and use the prepared files without contacting the weather archives. The package contains 1,738,307 training segments across 28 observation windows and 363 daily test grids.

The launcher reads the detected CPU count and available physical memory, then sets concurrent model fits and threads per fit. To see its choice before fitting, run `.\Run_Local.cmd --show-config`. To specify four simultaneous fits with three threads each, use:

```powershell
.\Run_Local.cmd --workers 4 --threads 3
```

Each variant uses four grouped cross-validation fits and a final model or the saved baseline. Completed variants are reused on restart. For an independent timing measurement, start in a freshly extracted folder. Elapsed fitting and scoring times appear in the terminal. Keep the PC awake during the run.

After completion, open **feature_tests/RESULTS.md** or **feature_tests/scores.csv**. The reference/ folder contains the results obtained on the chat workspace. The package contains prepared weather samples for the seven implemented feature groups. Adding a new raw weather field would require another data preparation step. Use the repository’s historical replay script index for acquisition, feature definitions and source provenance.

The Windows dependency set was resolved for 64-bit CPython 3.12. The training path was tested against the prepared data in Linux. A timed run on the target desktop is needed to measure its speedup.
