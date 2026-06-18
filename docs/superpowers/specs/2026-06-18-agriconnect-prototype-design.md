# AgriConnect Prototype Design

## Overview
AgriConnect is an end-to-end agriculture ecosystem connecting farmers, buyers (domestic & international), cold storage operators, agriculture experts, logistics providers, financial institutions, and government certification agencies on a single platform.

## Tech Stack
- **Backend:** Python (Flask) + SQLite
- **Frontend:** Jinja2 templates + Bootstrap 5 + vanilla JS
- **Auth:** Session-based with SHA-256 password hashing

## Architecture

```
agriconnect/
├── app.py                 # Main Flask app with all routes & DB init
├── requirements.txt       # flask>=3.0
├── templates/             # Jinja2 HTML templates
│   ├── base.html          # Bootstrap layout with nav
│   ├── index.html         # Landing page with role cards
│   ├── login.html         # Login form with demo credentials
│   ├── register.html      # Multi-role registration
│   ├── profile.html       # Profile update page
│   ├── farmer/
│   │   ├── dashboard.html # Crops, orders, expert advice
│   │   └── add_crop.html  # Crop listing form
│   ├── buyer/
│   │   ├── dashboard.html # Order history + pay button
│   │   └── marketplace.html # Search & buy crops
│   ├── storage/
│   │   └── dashboard.html # Facilities, assign storage
│   ├── expert/
│   │   ├── dashboard.html # Advice history
│   │   └── give_advice.html # New advice form
│   ├── logistics/
│   │   └── dashboard.html # Assign & complete deliveries
│   ├── financial/
│   │   └── dashboard.html # Transaction ledger + summary
│   └── gov/
│       └── dashboard.html # Verify farmers, certify crops
└── static/
    └── style.css          # Custom styling
```

## Database Schema (7 tables)
- **users** — All 8 roles unified (role discriminator column)
- **crops** — Listed by farmers with price/qty/status/certification
- **orders** — Buyer → Farmer purchases with status tracking
- **payments** — Escrow-style payment processing via financial institutions
- **storage_facilities** — Cold/dry storage with capacity tracking
- **storage_assignments** — Link orders to storage
- **expert_advice** — Expert recommendations per farmer/crop
- **logistics_routes** — Transport assignments with status

## Role Capabilities
| Role | Key Actions |
|------|-------------|
| Farmer | List crops, view orders, receive expert advice, get paid |
| Domestic Buyer | Browse marketplace, buy crops, make payments |
| International Buyer | Same as domestic + export-focused UI |
| Cold Storage | Register facilities, assign storage to orders |
| Expert | Give crop management advice to farmers |
| Logistics | Assign deliveries, mark as completed |
| Financial | View payment ledger, process transactions |
| Government | Verify farmer accounts, certify crops |

## Data Flow (Core Loop)
1. Farmer lists crop → stored in `crops` table
2. Buyer browses marketplace → finds crop → creates order
3. Order status updates: `confirmed` → `in_transit` → `delivered` → `completed`
4. Optional: Storage operator assigns cold storage to order
5. Optional: Logistics provider handles transport
6. Buyer pays → `payments` table records transaction → farmer credited
7. Government certifies crops → certification badge on listing

## Seed Data
10 pre-created users (one per role + extras), 4 crop listings, 2 storage facilities, 2 expert advice entries.

## How to Run
```bash
cd agriconnect
python3 -m venv venv
source venv/bin/activate
pip install flask
python app.py
# Open http://localhost:5500
```

## Team Allocation (4 people)
- **Dev 1:** Farmer module + Crop management
- **Dev 2:** Buyer (domestic/international) + Marketplace + Payments
- **Dev 3:** Cold Storage + Logistics
- **Dev 4:** Expert guidance + Financial + Government + Base framework
