# btc-wget

[![Nextflow tests](https://github.com/break-through-cancer/btc-wget/actions/workflows/test.yml/badge.svg)](https://github.com/break-through-cancer/btc-wget/actions/workflows/test.yml)

Get files from a single URL or a list of URLs with wget.

A minimal [Nextflow](https://www.nextflow.io) pipeline that accepts a single URL or
reads a list of URLs (one per line), optionally filters them with a regular expression,
and downloads every selected URL with `wget`. It is configured as a [Cirro](https://docs.cirro.bio/pipelines/configuring-pipeline/)
pipeline, so you can bring remote data (e.g. from https://data.ida-salisbury.workers.dev/)
straight into a Cirro dataset without downloading it to a local machine first.

## Parameters

| Parameter      | Default   | Description |
|----------------|-----------|-------------|
| `--url`        | none      | A single URL to download. Provide exactly one of `--url` and `--urls`. |
| `--urls`       | none      | Text file with one URL per line. Can be a local path or a remote location (`https://`, `s3://`, ...), e.g. `https://data.ida-salisbury.workers.dev/urls.txt`. Blank lines and lines starting with `#` are ignored. Provide exactly one of `--url` and `--urls`. |
| `--pattern`    | `''`      | Regular expression (grep-like, matches anywhere in the URL). Only matching URLs are downloaded. Empty keeps all. |
| `--keep_dirs`  | `false`   | Keep the remote directory structure (URL path without host) so files with the same name do not overwrite each other. |
| `--outdir`     | `results` | Output directory. |
| `--wget_tries` | `3`       | Number of `wget` retries per URL. |

## Usage

```bash
# single file
nextflow run break-through-cancer/btc-wget -profile docker \
    --url https://example.com/data.h5ad

# remote URL list, only download .h5ad files
nextflow run break-through-cancer/btc-wget -profile docker \
    --urls https://data.ida-salisbury.workers.dev/urls.txt \
    --pattern '\.h5ad$'

# local URL list
nextflow run break-through-cancer/btc-wget -profile docker --urls my_urls.txt

# small test
nextflow run break-through-cancer/btc-wget -profile test,docker
```

## Cirro

The Cirro configuration is in [`.cirro/`](.cirro):

- `process-form.json` – form shown to the user (single URL or URL list, filter expression, keep directory structure)
- `process-input.json` – maps the form values to the Nextflow params; `outdir` is the dataset location, so the downloaded files become the files of the new dataset
- `process-output.json` – no post-processing commands
- `process-compute.config` – runs processes on AWS Batch

To add it to Cirro, create a custom Nextflow pipeline pointing to this repository
(entrypoint `main.nf`) with the `.cirro` folder as the configuration location.

## Tests

With Nextflow, Java, Python 3 and `wget` installed, run:

```bash
python3 -m unittest discover -s tests -v
```

The tests use a local HTTP server and run automatically in GitHub Actions.
