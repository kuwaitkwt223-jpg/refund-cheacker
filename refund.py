"""Chai Corner Café refund eligibility checker.

Implements the refund decision rules from "Cafe refund SOP.pdf".
Can be used interactively (asks 4 questions) or via CLI arguments.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from enum import Enum

REFUND_WINDOW_DAYS = 7
MANAGER_APPROVAL_THRESHOLD = 500.0


class Decision(str, Enum):
    """Possible outcomes for a refund request."""

    APPROVE = "Approve"
    REJECT = "Reject"
    ASK_MANAGER = "Ask manager"


class PaymentMethod(str, Enum):
    """Supported original payment methods. Refunds are returned the same way."""

    CASH = "cash"
    UPI = "upi"

    @classmethod
    def parse(cls, value: str) -> "PaymentMethod":
        try:
            return cls(value.strip().lower())
        except ValueError as exc:
            options = ", ".join(method.value for method in cls)
            raise argparse.ArgumentTypeError(
                f"invalid payment method {value!r}; choose one of: {options}"
            ) from exc


@dataclass(frozen=True)
class RefundRequest:
    """Input data for a refund decision."""

    days_since_purchase: int
    has_bill: bool
    is_opened: bool
    amount: float
    payment_method: PaymentMethod
    manager_approved: bool = False

    def __post_init__(self) -> None:
        if self.days_since_purchase < 0:
            raise ValueError("days_since_purchase cannot be negative")
        if self.amount < 0:
            raise ValueError("amount cannot be negative")


@dataclass(frozen=True)
class RefundResult:
    """Decision and explanation for a refund request."""

    decision: Decision
    reasons: list[str]
    refund_method: PaymentMethod | None = None


def evaluate_refund(request: RefundRequest) -> RefundResult:
    """Evaluate a refund request against the Chai Corner Café SOP.

    Rules:
    1. A refund is allowed only within 7 days of purchase.
    2. The customer must show the bill.
    3. Food or drink that has been opened gets no refund.
    4. Refunds above INR 500 need manager approval.

    Decision:
    - If any of rules 1-3 fails: Reject.
    - If rules 1-3 pass and the amount is above INR 500: Ask manager.
    - Otherwise: Approve.
    """
    reasons: list[str] = []

    # Rules 1-3 are hard requirements.
    if request.days_since_purchase > REFUND_WINDOW_DAYS:
        reasons.append(
            f"Purchase is {request.days_since_purchase} days old; refund is allowed only within {REFUND_WINDOW_DAYS} days."
        )
    if not request.has_bill:
        reasons.append("Customer did not show the bill.")
    if request.is_opened:
        reasons.append("Food or drink has been opened.")

    if reasons:
        return RefundResult(decision=Decision.REJECT, reasons=reasons)

    # Rule 4 applies only when rules 1-3 pass.
    if request.amount > MANAGER_APPROVAL_THRESHOLD:
        if request.manager_approved:
            return RefundResult(
                decision=Decision.APPROVE,
                reasons=[
                    f"Amount is above INR {MANAGER_APPROVAL_THRESHOLD:g} and manager approval was provided."
                ],
                refund_method=request.payment_method,
            )
        return RefundResult(
            decision=Decision.ASK_MANAGER,
            reasons=[
                f"Amount INR {request.amount:g} is above INR {MANAGER_APPROVAL_THRESHOLD:g}; manager approval is required."
            ],
        )

    return RefundResult(
        decision=Decision.APPROVE,
        reasons=["All refund rules passed."],
        refund_method=request.payment_method,
    )


def format_result(result: RefundResult) -> str:
    """Format a decision for CLI output."""
    lines = [f"Decision: {result.decision.value}"]
    for reason in result.reasons:
        lines.append(f"- {reason}")
    if result.decision == Decision.APPROVE and result.refund_method is not None:
        lines.append(
            f"Refund method: {result.refund_method.value.upper()} (same as original payment)."
        )
    return "\n".join(lines)


def prompt_int(prompt: str, *, min_value: int = 0) -> int:
    """Prompt for a whole number, re-asking on invalid input."""
    while True:
        raw = input(prompt).strip()
        try:
            value = int(raw)
        except ValueError:
            print("  Please enter a whole number.")
            continue
        if value < min_value:
            print(f"  Please enter a number >= {min_value}.")
            continue
        return value


def prompt_float(prompt: str, *, min_value: float = 0.0) -> float:
    """Prompt for a number, re-asking on invalid input."""
    while True:
        raw = input(prompt).strip()
        try:
            value = float(raw)
        except ValueError:
            print("  Please enter a number (e.g. 350 or 99.50).")
            continue
        if value < min_value:
            print(f"  Please enter a number >= {min_value:g}.")
            continue
        return value


def prompt_yes_no(prompt: str) -> bool:
    """Prompt for a yes/no answer, re-asking on invalid input."""
    while True:
        raw = input(prompt).strip().lower()
        if raw in {"y", "yes"}:
            return True
        if raw in {"n", "no"}:
            return False
        print("  Please answer yes or no (y/n).")


def prompt_payment(prompt: str = "   Original payment method (cash/upi): ") -> PaymentMethod:
    """Prompt for a payment method, re-asking on invalid input."""
    while True:
        raw = input(prompt).strip()
        try:
            return PaymentMethod.parse(raw)
        except argparse.ArgumentTypeError:
            print("  Please enter 'cash' or 'upi'.")


def run_interactive() -> int:
    """Run the 4-question interactive refund check."""
    print("Chai Corner Cafe - Refund Checker")
    print("Answer the following questions:\n")

    try:
        days = prompt_int("1. Days since purchase: ", min_value=0)
        has_bill = prompt_yes_no("2. Does the customer have the bill? (y/n): ")
        is_opened = prompt_yes_no("3. Was the food/drink opened? (y/n): ")
        amount = prompt_float("4. Refund amount (INR): ", min_value=0.0)

        # Evaluate once to know if we need the payment method (Approve case).
        probe = RefundRequest(
            days_since_purchase=days,
            has_bill=has_bill,
            is_opened=is_opened,
            amount=amount,
            payment_method=PaymentMethod.CASH,
        )
        probe_result = evaluate_refund(probe)

        payment_method = PaymentMethod.CASH
        if probe_result.decision == Decision.APPROVE:
            payment_method = prompt_payment()

        request = RefundRequest(
            days_since_purchase=days,
            has_bill=has_bill,
            is_opened=is_opened,
            amount=amount,
            payment_method=payment_method,
        )
        result = evaluate_refund(request)
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled.")
        return 1

    print()
    print(format_result(result))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Chai Corner Cafe refund eligibility checker (based on Cafe refund SOP.pdf)."
    )
    parser.add_argument("--days", type=int, required=True, help="Days since purchase (0 = today)")
    parser.add_argument("--amount", type=float, required=True, help="Refund amount in INR")
    parser.add_argument(
        "--payment",
        type=PaymentMethod.parse,
        required=True,
        help="Original payment method: cash or upi",
    )
    parser.add_argument("--bill", action="store_true", help="Customer showed the bill")
    parser.add_argument("--opened", action="store_true", help="Food or drink was opened")
    parser.add_argument(
        "--manager-approved",
        action="store_true",
        help="Manager has already approved the refund (for amounts above INR 500)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    raw = sys.argv[1:] if argv is None else argv
    if len(raw) == 0:
        return run_interactive()

    parser = build_parser()
    args = parser.parse_args(raw)

    try:
        request = RefundRequest(
            days_since_purchase=args.days,
            has_bill=args.bill,
            is_opened=args.opened,
            amount=args.amount,
            payment_method=args.payment,
            manager_approved=args.manager_approved,
        )
    except ValueError as exc:
        parser.error(str(exc))
        return 2  # unreachable, but keeps type checkers happy

    result = evaluate_refund(request)
    print(format_result(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())