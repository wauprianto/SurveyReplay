# SurveyReplay 1.5.0 · conda build check

The current [conda-forge review #36480](https://github.com/conda-forge/staged-recipes/pull/36480) targets **1.1.1**. This directory tests the newer **1.5.0** Python core independently. The [recipe](recipes/surveyreplay/recipe.yaml) pins the production PyPI source archive and its SHA-256. The [release evidence](../../research-1.5-status.md) records a distinct archive digest for each build. Use the production PyPI checksum for this URL. The R SDK, optional Studio and PDF packages are outside the recipe.

Run from the repository root with Rattler Build 0.82.0, a clean output directory and access to the conda-forge index.

```sh
rattler-build build --recipe docs/expansion/conda-stable-1.5.0/recipes/surveyreplay/recipe.yaml --variant-config docs/expansion/conda-stable-1.5.0/variants.yaml -c conda-forge --output-dir output
rattler-build test --package-file output/noarch/surveyreplay-1.5.0-*.conda -c conda-forge
```

The [read-only Linux workflow](../../../.github/workflows/conda-check.yml) pins the builder checksum, tests a fresh installation, and preserves the artifact for seven days. The local variant selects Python 3.11. The installed CLI must reproduce the synthetic 1,000-record audit, increasing from 45% to 50% with 200 records leaving the eligible population.

The test uses the released source, excluding any changes made after the tag. Keep the original review history. If the existing proposal is merged, follow the feedstock update path. Avoid a second submission for the same package. Verify the actual channel artifact separately before announcing availability.

## Bahasa Indonesia

Pengajuan conda-forge #36480 masih menggunakan versi 1.1.1. Resep di sini menguji rilis Python 1.5.0 secara terpisah. Pemeriksaan mencakup versi, instalasi, dependensi, dan hasil simulasi pada 1.000 baris sintetis. Dua ratus baris keluar dari kelompok yang memenuhi syarat. Paket hasil pengujian ini belum membuktikan ketersediaan 1.5.0 di kanal publik.
