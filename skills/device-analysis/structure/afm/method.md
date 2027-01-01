# AFM: thickness and roughness

## Thickness

1. **Raw image:** a step scan across the film edge (`.ibw`; Z sensor channel).
2. **Tilt plane:** fitted on the glass, on the film, or on both (two parallel planes). The user chooses; record the choice. Use the same choice for the film and the bare substrate: the choice alone can move one step by more than 10 nm, which is more than a thin film.
3. **Leave out the edge strip:** 1 µm before the foot of the edge to 2 µm past its ridge.
4. **Height distribution** of the whole remaining area.
5. **Step height** is the distance between the two peaks. Report the **FWHM** of each peak.
6. Do the same on the bare substrate. **Thickness = film step − substrate step**, means over junctions. How the FWHM and the spread between junctions enter the error is the user's choice; ask.

## Roughness

A scan of the surface alone: remove one plane fitted on that surface, use the whole area, report **Sa** and **Sq**.

## Run

```bash
python3 afm.py --step film/*.ibw --ito bare/*.ibw --rough film-rough.ibw --tilt both \
    --out analysis/structure/<metric> --preset <project preset.yaml>
python3 afm.py --selftest
python3 afm.py --step example/thickness-step-scan.ibw --rough example/roughness-scan.ibw --out /tmp/afm-example
```

It writes `tables/afm-values.csv` (step, FWHM, Sa, Sq per file), prints the thickness when `--ito` is given, and draws `figures/afm-method.pdf`: the chain above on one real scan of each, with all three tilt regions shown.

## The method figure on a slide

Declare it (`figures.yaml`: `- name: afm-method`), lock it with the analysis, link it as `results/<card>/figures/afm-method.pdf`:

```markdown
## From raw to number - AFM

![](../results/<card>/figures/afm-method.pdf)

::: notes
Subtitle: From raw image to values
Caption: Fig. 1. AFM processing: step height for thickness, and roughness. One real scan of each as the example.
:::
```

It holds several measured panels on purpose. That is allowed for a method figure drawn by this skill's script and locked like any data figure; do not compose one by hand in the slide folder.
