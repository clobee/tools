
```bash
docker build -t video-clipper:latest .;
docker run --rm -v "$PWD:/work" -w /work video-clipper:latest \
  --skip-outro=1 \
  --skip-intro=1 \
  --clips-limit=4 \
  --clips-length=10 \
  --random-filter=1 \
  --output-dir=tmp \
  --input-dir=inputs
```
