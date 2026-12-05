# model-bake

Empty on purpose. To bake the classifier into the Docker image, copy the trained
folder here so it ends up as `model-bake/distilbert-phish/`:

```powershell
New-Item -ItemType Directory model-bake\distilbert-phish -Force
Copy-Item models\distilbert-phish\config.json, models\distilbert-phish\model.safetensors, `
  models\distilbert-phish\tokenizer.json, models\distilbert-phish\tokenizer_config.json `
  model-bake\distilbert-phish\
docker build -t desksentinel:cpu .
```

That's about 270 MB, so only do it for an image you keep locally. Everything in this
folder except this README is gitignored, and weights should never be committed.