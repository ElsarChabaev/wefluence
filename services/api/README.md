# wefluence-api

FastAPI prototype of the wefluence platform workflows (offers, matching,
applications, collaboration lifecycle, escrow, payout, notifications).

```bash
pip install -e ../../packages/engine -e ".[dev]"
uvicorn wefluence_api.main:app --reload   # → http://localhost:8000/docs
pytest
```

Prototype auth: the calling actor is passed as `X-Actor-Id` header.
