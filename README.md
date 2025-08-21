
# Women Empowerment Platform — Microservices Refactor (from Flask Starter)

This refactor splits the monolith into **FastAPI microservices** with **JWT auth** and an **Nginx API Gateway**.  
Each service runs in its own container, owns its data, and exposes a clean REST API.

## Services
- **auth-service** — Registration, login, `/me`, role-based JWT
- **ngo-service** — NGO profiles (CRUD) owned by NGO users
- **project-service** — Projects (CRUD) linked to an NGO
- **resource-service** — Resources (CRUD) linked to an NGO
- **collab-service** — NGO↔NGO collaboration requests (request/accept/reject)

Gateway routes:
- `/auth/*` → auth-service:8001
- `/ngos/*` → ngo-service:8002
- `/projects/*` → project-service:8003
- `/resources/*` → resource-service:8004
- `/collab/*` → collab-service:8005

## Domain Class Diagram
```mermaid
classDiagram
  class User {
    +int id
    +string email
    +string password_hash
    +string full_name
    +Role role
    +datetime created_at
  }
  class Role { <<enum>> WOMAN; NGO; DONOR; VOLUNTEER }

  class NGO { +id; +name; +description; +website; +phone; +email; +owner_user_id; +created_at }
  class Project { +id; +title; +description; +location; +status; +ngo_id; +created_at }
  class Resource { +id; +title; +type; +description; +link; +ngo_id; +created_at }
  class Collaboration { +id; +requester_ngo_id; +receiver_ngo_id; +status; +created_at }

  User "1" --> "0..1" NGO : owns >
  NGO "1" --> "0..*" Project
  NGO "1" --> "0..*" Resource
  NGO "1" --> "0..*" Collaboration : requests >
  NGO "1" --> "0..*" Collaboration : receives <
```

## Quickstart
```bash
# 1) Build & run
docker compose up --build

# 2) Register and login (NGO role)
curl -X POST http://localhost:8080/auth/register -H "Content-Type: application/json"   -d '{"email":"ngo1@example.org","password":"secret123","full_name":"NGO Owner","role":"NGO"}'

TOKEN=$(curl -s -X POST http://localhost:8080/auth/login -H "Content-Type: application/json"   -d '{"email":"ngo1@example.org","password":"secret123"}' | jq -r .access_token)

# 3) Create NGO (requires NGO token)
curl -X POST http://localhost:8080/ngos/ -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json"   -d '{"name":"Helping Hands","description":"Empowerment initiatives","website":"https://example.org"}'

# 4) Add a project to your NGO
curl -X POST http://localhost:8080/projects/ -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json"   -d '{"title":"Scholarship Drive","description":"Scholarships for STEM","location":"Nairobi","ngo_id":1}'

# 5) List public resources
curl http://localhost:8080/resources/
```

# PowerShell equivalents:
```powershell
# 1) Build & run
docker compose up --build

# 2) Register (NGO role)
Invoke-RestMethod -Method Post `
  -Uri "http://localhost:8080/auth/register" `
  -Headers @{ "Content-Type" = "application/json" } `
  -Body '{"email":"ngo1@example.org","password":"secret123","full_name":"NGO Owner","role":"NGO"}'

# 2b) Login and get token
$TOKEN = (Invoke-RestMethod -Method Post `
  -Uri "http://localhost:8080/auth/login" `
  -Headers @{ "Content-Type" = "application/json" } `
  -Body '{"email":"ngo1@example.org","password":"secret123"}').access_token

# 3) Create NGO (requires NGO token)
Invoke-RestMethod -Method Post `
  -Uri "http://localhost:8080/ngos/" `
  -Headers @{ "Authorization" = "Bearer $TOKEN"; "Content-Type" = "application/json" } `
  -Body '{"name":"Helping Hands","description":"Empowerment initiatives","website":"https://example.org"}'

# 4) Add a project to your NGO
Invoke-RestMethod -Method Post `
  -Uri "http://localhost:8080/projects/" `
  -Headers @{ "Authorization" = "Bearer $TOKEN"; "Content-Type" = "application/json" } `
  -Body '{"title":"Scholarship Drive","description":"Scholarships for STEM","location":"Nairobi","ngo_id":1}'

# 5) List public resources
Invoke-RestMethod -Uri "http://localhost:8080/resources/"
```

## Notes
- Demo uses **SQLite per service**; swap to Postgres for production (set `DATABASE_URL` envs).
- Secrets (`JWT_SECRET`) are in `docker-compose.yml` for convenience. Change them in real deployments.
- Add validation, pagination, and observability (metrics/logging) before production.
