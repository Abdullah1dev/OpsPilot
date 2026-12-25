# OpsPilot — AI Operations Platform

An AI-powered operations platform for wholesale and distribution businesses. OpsPilot combines inventory management, product management, role-based access control, AI-powered operational assistance, and supplier intelligence into one platform.

The system uses a supervisor-based AI architecture to route natural-language requests to specialized agents. It also integrates with Google Sheets through an existing Model Context Protocol (MCP) service to retrieve supplier availability and pricing information.

---

## Key Features

### 1. Authentication and Authorization
- User registration and login.
- JWT-based authentication.
- Role-based access control (RBAC).
- Permission-based access to protected operations.
- Supported roles:
  - ADMIN
  - MANAGER
  - SALES
  - WAREHOUSE

### 2. Product Management
- Create and manage products.
- Retrieve products using product information.
- Search products using SKU.
- Permission-controlled product operations.

### 3. Inventory Management
- Retrieve current inventory.
- Track available, reserved, and on-hand quantities.
- Record inventory movements.
- Maintain inventory movement history.
- Support receipt, issue, and adjustment movements.

### 4. AI Operations Assistant

OpsPilot includes a supervisor-based AI architecture that understands user requests and routes them to specialized agents.

**Specialized agents include:**
- **Product Specialist:** Handles product-related queries.
- **Inventory Specialist:** Retrieves inventory information.
- **Movement Specialist:** Answers questions about inventory movement history.
- **Supplier Intelligence Specialist:** Evaluates supplier availability and pricing to recommend sourcing options.

The AI assistant uses existing backend services and permission checks rather than directly modifying business data.

### 5. Supplier Intelligence through MCP

OpsPilot integrates with an existing Google Sheets MCP service to retrieve supplier information.

The integration supports:

- Reading supplier offers from Google Sheets.
- Matching supplier offers using exact product SKUs.
- Checking internal inventory before searching suppliers.
- Calculating inventory shortages.
- Evaluating supplier availability and pricing.
- Recommending suppliers that can fulfill the entire shortage.
- Excluding stale supplier offers.

**Supplier sourcing workflow:**

1. User requests a specific product quantity.
2. AI extracts the product identifier and requested quantity.
3. OpsPilot checks internal inventory.
4. If internal stock is sufficient, supplier lookup is skipped.
5. If there is a shortage, the system retrieves supplier offers through MCP.
6. Supplier offers are validated and evaluated.
7. Eligible supplier recommendations are returned.

**Sourcing rules:**
- Exact SKU is authoritative for supplier matching.
- A supplier must cover the entire shortage; split sourcing is not supported.
- Supplier offers must have been updated within the previous seven days.
- Prices are represented in PKR.
- Recommendations do not automatically create purchase orders or modify inventory.
- Estimated sourcing totals exclude taxes and delivery charges.

### 6. Google OAuth Integration
- Google OAuth 2.0 authorization.
- PKCE-based authorization flow.
- Secure token storage using encryption.
- Refresh-token support.
- OAuth state and nonce validation.
- Read-only Google Sheets access.

---

## Technology Stack

| Component | Technologies |
|---|---|
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database Migrations | Alembic |
| Validation | Pydantic |
| Authentication | JWT, OAuth 2.0 |
| AI Framework | LangChain, LangGraph |
| LLM Integration | ChatOpenAI through OpenRouter |
| AI Output Validation | Pydantic Structured Output |
| MCP Integration | MCP Python SDK |
| External Data Source | Google Sheets |
| Backend Testing | Pytest |
| Frontend | React, TypeScript |
| Frontend Build Tool | Vite |
| Styling | Tailwind CSS |
| UI Components | shadcn/ui |

---

## System Architecture

```text
                  User
                   |
                   v
             React Frontend
                   |
                   v
              FastAPI API
                   |
          Authentication / RBAC
                   |
                   v
             AI Supervisor
                   |
       +-----------+-----------+
       |           |           |
       v           v           v
    Product    Inventory    Movement
   Specialist  Specialist  Specialist
                   |
                   v
          Supplier Intelligence
                   |
                   v
          Supplier Sourcing Logic
                   |
                   v
             MCP Client
                   |
                   v
         Google Sheets MCP Service
                   |
                   v
             Google Sheets

                   |
                   v
             PostgreSQL
```

The supervisor determines which specialist should handle a request. Specialists use the relevant application services and permission checks to retrieve business information.

---

## Project Structure

### Backend

```text
backend/
├── app/
│   ├── core/
│   ├── features/
│   │   ├── auth/
│   │   ├── products/
│   │   ├── inventory/
│   │   ├── ai/
│   │   │   ├── graph/
│   │   │   ├── supervisor/
│   │   │   └── supplier_intelligence_node.py
│   │   ├── supplier_intelligence/
│   │   └── integrations/
│   │       └── google/
│   └── shared/
├── tests/
├── alembic/
├── alembic.ini
└── requirements.txt
```

*The structure above highlights the main application areas; individual modules may contain additional files.*

### Frontend

The frontend is maintained separately.

Its primary technologies are React, TypeScript, Vite, Tailwind CSS, and shadcn/ui.

---

## Getting Started

### Prerequisites

Install the following:

- Python 3.11
- PostgreSQL
- Node.js and npm
- Git
- Google Cloud project with OAuth credentials
- Access to the configured Google Sheets MCP service

### 1. Clone the Backend Repository

```bash
git clone https://github.com/Abdullah1dev/OpsPilot.git
cd OpsPilot
```

### 2. Create a Python Virtual Environment

```powershell
python -m venv .venv
```

Activate it:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```powershell
pip install -r backend/requirements.txt
```

### 4. Configure Environment Variables

Create the required `.env` file using the project's configuration settings.

Configure the required values for:

- PostgreSQL database connection.
- JWT authentication.
- OpenRouter API access and model configuration.
- Google OAuth client credentials.
- Encryption key for securely storing OAuth tokens.
- Google Sheets supplier spreadsheet ID.

The supplier spreadsheet ID is configured through:

```env
GOOGLE_SUPPLIER_SPREADSHEET_ID=your_spreadsheet_id
```

Never commit real API keys, OAuth secrets, database passwords, or encryption keys to GitHub.

### 5. Run Database Migrations

From the backend directory:

```powershell
cd backend
alembic upgrade head
```

### 6. Start the Backend

```powershell
uvicorn app.main:app --reload
```

The backend will be available at:

```text
http://127.0.0.1:8000
```

### 7. Access API Documentation

FastAPI Swagger documentation:

```text
http://127.0.0.1:8000/docs
```

---

## Running Tests

From the backend directory, activate the virtual environment and execute:

```powershell
python -m pytest
```

To run tests with detailed output:

```powershell
python -m pytest -v
```

The test suite includes coverage for supplier parsing, validation, sourcing evaluation, workflow behavior, and AI specialist behavior.

---

## API Overview

| Endpoint | Method | Purpose |
|---|---|---|
| `/health` | GET | Health check |
| `/auth/register` | POST | Register a user |
| `/auth/login` | POST | Authenticate a user |
| `/products` | GET | Retrieve products |
| `/inventory` | GET | Retrieve inventory |
| `/inventory/{product_id}/movements` | GET | Retrieve inventory movements |
| `/ai/query` | POST | Submit a natural-language AI query |
| `/supplier-intelligence/recommendations` | POST | Get supplier recommendations |
| `/integrations/google/connect` | GET | Start Google OAuth |
| `/integrations/google/callback` | GET | Handle Google OAuth callback |

Protected endpoints require appropriate authentication and permissions.

---

## AI and MCP Design Principles

OpsPilot follows several important architectural principles:

- Specialized agents handle distinct business responsibilities.
- The supervisor coordinates requests rather than directly implementing business logic.
- Business rules remain in backend services.
- Permission checks are enforced by application services.
- Supplier information is retrieved through an existing MCP integration.
- MCP access is restricted to approved read-only operations.
- AI-generated structured output is validated before business operations.
- Supplier recommendations do not automatically execute purchasing decisions.

---

## Current Development Status

| Component | Status |
|---|---|
| Authentication and RBAC | Implemented |
| Product Management | Implemented |
| Inventory Management | Implemented |
| Inventory Movement Tracking | Implemented |
| AI Supervisor Architecture | Implemented |
| Product Specialist | Implemented |
| Inventory Specialist | Implemented |
| Movement Specialist | Implemented |
| Supplier Intelligence Specialist | Implemented |
| Google OAuth Integration | Implemented |
| Google Sheets MCP Integration | Implemented |
| Supplier Sourcing Workflow | Implemented |
| Frontend AI Integration | Implemented |
| Production Deployment | Planned |
| Final End-to-End Validation | Planned |

---

## Future Improvements

- Production deployment and environment hardening.
- Comprehensive end-to-end testing.
- Improved operational monitoring and logging.
- Production database and infrastructure configuration.
- Additional business workflow improvements.

---

## Project Information

**Project:** OpsPilot — AI Operations Platform

**Domain:** Wholesale and Distribution Operations

**Backend Repository:** [Abdullah1dev/OpsPilot](https://github.com/Abdullah1dev/OpsPilot)

**Frontend Repository:** [Abdullah1dev/OpsPilot-Frontend](https://github.com/Abdullah1dev/OpsPilot-Frontend)

---


*OpsPilot brings AI-powered assistance and operational intelligence to wholesale and distribution management.*
