# OpsPilot — AI Operations Platform for Wholesale & Distribution

OpsPilot is an AI-powered operations platform designed for wholesale and distribution businesses. It combines traditional backend business logic with LLM-powered agents to make product information, inventory data, and historical stock movements accessible through natural-language queries.

The platform uses a multi-agent architecture in which a Supervisor interprets user requests and delegates them to specialized AI agents. These agents interact with existing backend services through controlled tools, while PostgreSQL remains the source of truth.

## Project Overview

OpsPilot currently supports three core operational capabilities:

- **Product Intelligence:** Search products and retrieve catalog information.
- **Inventory Intelligence:** Retrieve current stock, available quantities, and reserved quantities.
- **Movement Intelligence:** Retrieve historical stock receipts, issues, adjustments, and transaction details.

A Supervisor coordinates these capabilities and routes user requests to the appropriate specialist.

## Architecture

```text
                     USER
                       |
                       v
             SUPERVISOR / ORCHESTRATOR
                       |
          +------------+------------+
          |            |            |
          v            v            v
      PRODUCT      INVENTORY     MOVEMENT
       AGENT         AGENT        AGENT
          |            |            |
          v            v            v
        TOOLS        TOOLS        TOOLS
          |            |            |
          v            v            v
       ADAPTERS     ADAPTERS     ADAPTERS
          |            |            |
          +------------+------------+
                       |
                       v
              EXISTING SERVICES
                       |
                       v
                  PostgreSQL
```

### Architectural Principles

- The Supervisor is responsible for intent classification and routing.
- Each specialist has a clearly defined responsibility.
- Agents access business functionality through controlled tools.
- Adapters connect AI tools to existing backend services.
- Business rules and permission checks remain in the backend.
- PostgreSQL is the source of truth.
- The LLM does not receive unrestricted database access.

## Core Features

### 1. Backend Foundation

- FastAPI application architecture.
- PostgreSQL database integration.
- SQLAlchemy ORM.
- Alembic database migrations.
- Pydantic schemas and validation.
- Modular product, inventory, and movement functionality.

### 2. Authentication and Authorization

- JWT-based authentication.
- Password hashing.
- Role-based access control (RBAC).
- Reusable authorization and permission checks.
- Permission enforcement at the backend service level.

Supported roles:

- ADMIN
- MANAGER
- SALES
- WAREHOUSE

### 3. Product Agent

Responsible for product catalog queries.

Capabilities:

- Search products by name.
- Filter products by brand.
- Filter products by category.
- Retrieve product information using SKU.
- Retrieve product information using product ID.

Available tools:

- `get_products`
- `get_product_by_sku`
- `get_product_by_id`

### 4. Inventory Agent

Responsible for retrieving current inventory information.

Capabilities:

- Retrieve current stock quantities.
- Retrieve available quantities.
- Retrieve reserved quantities.
- Search inventory using product names or SKUs.
- Handle missing and ambiguous product queries.

Available tool:

- `get_inventory`

### 5. Movement Agent

Responsible for historical inventory movement queries.

Capabilities:

- Retrieve stock receipt history.
- Retrieve stock issue history.
- Retrieve stock adjustment history.
- Retrieve historical transaction details.
- Identify movement records by product or SKU.
- Handle products with no movement history.

Available tool:

- `get_inventory_movements`

### 6. Supervisor / Orchestrator

The Supervisor acts as the central routing component.

It uses an LLM with structured output to classify incoming requests into one of four categories:

| Specialist | Responsibility |
|---|---|
| PRODUCT | Product catalog queries |
| INVENTORY | Current stock queries |
| MOVEMENT | Historical movement queries |
| UNSUPPORTED | Requests outside current capabilities |

The Supervisor prevents product information, current inventory, and historical stock movements from being confused with one another.

### 7. Error Handling

OpsPilot includes failure handling at both the specialist and orchestration levels.

Implemented handling includes:

- Specialist execution failures.
- Supervisor LLM execution failures.
- Safe error responses.
- Error logging.
- Missing product handling.
- Ambiguous product handling.
- Permission-denied handling.
- Unsupported request handling.

Supervisor failures are handled separately from unsupported user requests, preventing technical failures from being misclassified.

## Technology Stack

| Category | Technologies |
|---|---|
| Language | Python 3.11 |
| Backend | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Validation | Pydantic |
| AI Framework | LangChain |
| Agent Orchestration | LangGraph |
| LLM Integration | OpenRouter |
| Testing | Pytest |
| Evaluation | Custom JSON-based evaluation framework |

## Project Structure

The following represents the main implemented backend and evaluation components.

```text
OpsPilot/
│
├── backend/
│   │
│   ├── app/
│   │   ├── features/
│   │   │   ├── auth/
│   │   │   ├── products/
│   │   │   ├── inventory/
│   │   │   └── ai/
│   │   │       │
│   │   │       ├── adapters/
│   │   │       │   ├── product.py
│   │   │       │   ├── inventory.py
│   │   │       │   └── movement.py
│   │   │       │
│   │   │       ├── tools/
│   │   │       │   ├── product.py
│   │   │       │   ├── inventory.py
│   │   │       │   └── movement.py
│   │   │       │
│   │   │       ├── product_agent/
│   │   │       ├── inventory_agent/
│   │   │       ├── movement_agent/
│   │   │       ├── supervisor/
│   │   │       ├── graph/
│   │   │       ├── llm/
│   │   │       ├── context.py
│   │   │       ├── schemas.py
│   │   │       └── state.py
│   │   │
│   │   └── shared/
│   │       └── security/
│   │
│   ├── evaluation/
│   │   ├── datasets/
│   │   │   ├── inventory.json
│   │   │   ├── product.json
│   │   │   ├── movement.json
│   │   │   └── supervisor.json
│   │   │
│   │   ├── evaluators/
│   │   │   ├── deterministic.py
│   │   │   ├── answer_quality.py
│   │   │   └── supervisor.py
│   │   │
│   │   └── runner.py
│   │
│   └── tests/
│
└── README.md
```

## AI Evaluation Framework

OpsPilot includes a separate evaluation framework to assess agent behavior and routing accuracy.

The evaluation system uses JSON datasets and evaluators to verify:

- Correct tool selection.
- Correct tool arguments.
- Expected execution outcomes.
- Error handling.
- Answer quality.
- Supervisor routing decisions.

### Current Evaluation Results

All current evaluation cases have passed.

| Component | Test Cases Passed |
|---|---:|
| Inventory Agent | 5/5 |
| Product Agent | 5/5 |
| Movement Agent | 6/6 |
| Supervisor | 10/10 |
| **Total** | **26/26** |

**Current evaluation accuracy: 100%**

This result represents the current evaluation datasets, not a guarantee of correct behavior for every possible query.

### Running Evaluations

Run commands from the backend directory.

```powershell
# Inventory Agent
python -m evaluation.runner inventory

# Product Agent
python -m evaluation.runner product

# Movement Agent
python -m evaluation.runner movement

# Supervisor
python -m evaluation.runner supervisor
```

## Automated Testing

OpsPilot uses Pytest for automated testing.

Current testing covers:

- Specialist execution success and failure.
- Supervisor successful routing.
- Supervisor execution failure.
- Complete graph behavior when Supervisor execution fails.
- Prevention of specialist execution after a Supervisor failure.

Run the test suite:

```powershell
python -m pytest -v
```

Run an individual test file:

```powershell
python -m pytest tests/test_supervisor_node.py -v -s
```

## Environment Configuration

Create a `.env` file in the backend configuration location expected by your application.

Configure the following environment values using your own credentials:

```env
DATABASE_URL=your_postgresql_connection_string

OPENROUTER_API_KEY=your_openrouter_api_key
OPENROUTER_BASE_URL=your_openrouter_base_url
OPENROUTER_MODEL=your_openrouter_model
```

Never commit API keys, database credentials, or other secrets to Git.

## Current Development Status

| Component | Status |
|---|---|
| Backend foundation | Implemented |
| PostgreSQL integration | Implemented |
| Authentication and JWT | Implemented |
| Role-based access control | Implemented |
| Product management | Implemented |
| Inventory management | Implemented |
| Inventory movement history | Implemented |
| Product Agent | Implemented and evaluated |
| Inventory Agent | Implemented and evaluated |
| Movement Agent | Implemented and evaluated |
| Supervisor orchestration | Implemented and evaluated |
| Evaluation framework | Implemented |
| Core failure handling | Implemented and tested |

## Current Scope Limitations

The current AI system focuses on read-oriented operational intelligence.

The following capabilities are not currently part of the implemented AI scope:

- Order management through AI.
- Invoice management through AI.
- Customer management through AI.
- AI-driven stock modifications.
- Autonomous purchasing.
- Sales forecasting.
- Advanced agent memory.
- MCP integration.
- Notifications and dashboards.

These can be considered in future development phases.

## Project Vision

The long-term vision for OpsPilot is to evolve into a reliable AI operations platform that helps wholesale and distribution businesses interact with operational data through intelligent, permission-aware AI agents.

The focus is on combining structured backend systems, controlled AI tool execution, multi-agent orchestration, and practical evaluation to build an application with production-oriented engineering principles.

---

**OpsPilot — AI Operations Platform for Wholesale & Distribution.**
