# opnp4netbox

NetBox-Plugin-Manager mit React-Frontend und FastAPI-Backend.

## Docker

### Build

```bash
docker build -t opnp4netbox .
```

### Run

```bash
docker run -p 8000:8000 \
  -v $(pwd)/backend/opnp4nb/.env:/backend/opnp4nb/.env:ro \
  -v opnp4nb-db:/backend/opnp4nb/database \
  opnp4netbox
```

Die App ist danach unter [http://localhost:8000](http://localhost:8000) erreichbar.
API-Docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### Umgebungsvariablen

Werden zur Laufzeit über die `.env`-Datei eingebunden (nicht im Image enthalten).
Vorlage: `backend/opnp4nb/.env`
