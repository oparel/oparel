# Take the README pictures

`pictures.py` builds a small synthetic estate with Oparel's own builders, serves it with `oparel ui`'s
server and takes the three pictures of the [project README](../../README.md). No external database, no
model and no real metadata is involved.

```bash
python -m pip install -e . 'playwright==1.56.0'
python -m playwright install --with-deps chromium
python tools/readme_demo/pictures.py --output docs/assets
```

Look at the pictures before committing them. The file names stay the same, because the README pages of
published packages show them from this repository.

The **README pictures** GitHub Actions workflow takes them for every pull request that changes this
directory and uploads them as an artifact. It pushes nothing.
