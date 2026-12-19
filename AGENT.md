# AGENT.md

## Project overview
This is a small Python project for **Chai Corner Café** that checks whether a customer refund should be approved, rejected, or sent to a manager.

The decision logic is defined by the cafe's refund SOP.

## Source of truth
- `Cafe refund SOP.pdf` — official refund SOP (original document).
- `refund.py` — executable implementation of the SOP rules.

If the SOP and code ever disagree, update the code to match the SOP and note the change.

## Refund SOP (implemented)
**Purpose:** Tell staff when a customer gets a refund.

### Rules
1. A refund is allowed only within **7 days** of purchase.
2. The customer must show the **bill**.
3. Food or drink that has been **opened** gets no refund.
4. Refunds above **₹500** need **manager approval**.

### Decision
- If any of rules 1–3 fails: **Reject**.
- If rules 1–3 pass and the amount is above ₹500: **Ask manager**.
- Otherwise: **Approve**.

Refunds are paid back the same way the customer paid (**cash** or **UPI**).

## Project structure
```text
refund-checker/
├── AGENT.md              # Agent/project instructions
├── Cafe refund SOP.pdf   # Source SOP document
└── refund.py             # Single-file refund decision CLI/module
```

## How to run
Requires Python 3 (no third-party dependencies).

### Interactive mode (default)
Run with no arguments and answer the 4 questions:

```powershell
python refund.py
```

Questions asked:
1. Days since purchase?
2. Does the customer have the bill? (y/n)
3. Was the food/drink opened? (y/n)
4. Refund amount (INR)?

If the decision is **Approve**, it also asks for the original payment method (`cash`/`upi`) so the refund is returned the same way (per SOP).

### CLI mode (for scripted/quick checks)
```powershell
# Approve (within 7 days, bill shown, not opened, <= 500)
python refund.py --days 2 --bill --amount 350 --payment cash

# Reject (opened item)
python refund.py --days 1 --bill --opened --amount 120 --payment upi

# Ask manager (rules 1-3 pass, amount above 500)
python refund.py --days 5 --bill --amount 650 --payment upi

# Approve with manager approval
python refund.py --days 5 --bill --amount 650 --payment upi --manager-approved
```

## Code conventions
- Keep the project simple: **one Python file** (`refund.py`) unless there is a clear need to split.
- Keep SOP constants/rules easy to find (`REFUND_WINDOW_DAYS`, `MANAGER_APPROVAL_THRESHOLD`).
- Preserve the SOP decision order: validate rules 1–3 before the manager-approval check.
- Prefer small, readable functions and explicit data structures over hidden logic.
- When changing behavior, verify against the examples implied by the SOP.
