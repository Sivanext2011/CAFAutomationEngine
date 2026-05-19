# CAF Automation Engine (Config-Driven)

A fully decoupled, config-driven automation engine. All logic, commands, workflows, and UI forms are defined in YAML config files — **no code changes needed** to add/modify integrations.

## Architecture

```
┌─────────────────────────────────────────────────┐
│  config/ (YAML - edit without code change)      │
│                                                 │
│  commands.yaml     → CLI command definitions    │
│  workflows/*.yaml  → Execution flow/logic       │
│  templates/*.yaml  → Input → CLI payload maps   │
│  validations/*.yaml→ Input validation rules     │
│  ui-schema/*.yaml  → Auto-generate UI forms     │
└────────────────────────┬────────────────────────┘
                         │ reads at runtime
┌────────────────────────▼────────────────────────┐
│  engine/ (Generic - never changes)              │
│                                                 │
│  core/workflow.py      → Workflow runner         │
│  core/executor.py      → CLI command executor   │
│  core/template_engine.py → Payload transformer  │
│  core/validator.py     → Input validator        │
│  api/routes.py         → Single generic API     │
└─────────────────────────────────────────────────┘
```

## How to add a new integration (NO code change)

1. Create `config/workflows/my-new-thing.yaml` (define steps)
2. Create `config/templates/my-new-thing.yaml` (define payload mapping)
3. Create `config/validations/my-new-thing.yaml` (define input rules)
4. Create `config/ui-schema/my-new-thing.yaml` (define form fields)
5. Done. Frontend auto-renders the form, backend executes the workflow.

## How to change a CLI command (NO code change)

Edit `config/commands.yaml` → call `POST /api/admin/reload`

## API

All integrations use the same endpoints:

```
GET  /api/workflows                        → List all workflows
POST /api/workflows/{id}/execute           → Execute a workflow
GET  /api/ui-schemas                       → List UI schemas
GET  /api/ui-schemas/{id}                  → Get form definition
POST /api/setup/initialize                 → One-time cluster setup
POST /api/setup/login                      → Per-user login
POST /api/admin/reload                     → Hot-reload all configs
```

## Quick Start

```bash
docker build -t caf-engine .
docker run -d -p 8000:8000 -v caf-data:/app/data caf-engine
```

## Supported Integrations (all config-driven)

- SDP Integration (realms + peers)
- NRF Servers / OAuth Servers
- NF Profile Configuration
- Subscriber Account Location
- Diameter Integration
- Mediation (EDM Destinations)
- ENM (SNMP Alarm)
- Syslog Egress
