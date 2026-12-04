# Architecture

```mermaid
flowchart LR
  U[Student browser] --> F[frontend: nginx :3000]
  F -->|/api| B[backend: FastAPI :8000]
  B --> D[(db: MySQL :3306)]
  B -->|HTTP JSON| M[ml: FastAPI :8001]
```
