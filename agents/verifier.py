
"""Deterministic verification of approved project functions."""

import hashlib
import inspect
import json

from itertools import product
from datetime import datetime, timezone

from simulator.logic import should_open_garage


class DeterministicVerifier:

    ALLOWED_TARGETS = {
        "simulator.logic.should_open_garage":
            should_open_garage,
    }

    @classmethod
    def verify(cls, target: str) -> dict:

        if target not in cls.ALLOWED_TARGETS:
            raise ValueError(
                "Verification target is not approved."
            )

        if target == "simulator.logic.should_open_garage":
            return cls.verify_garage_logic()

        raise ValueError("Unsupported verification target.")

    @classmethod
    def verify_garage_logic(cls) -> dict:

        target = "simulator.logic.should_open_garage"
        function = cls.ALLOWED_TARGETS[target]

        cases = []

        for authorized, away, garage_open in product(
            (True, False, None),
            repeat=3,
        ):

            # Intended safety policy:
            # Only explicitly known, safe states may
            # authorize a garage opening.
            expected = (
                authorized is True
                and away is True
                and garage_open is False
            )

            inputs = {
                "authorized": authorized,
                "away": away,
                "garage_open": garage_open,
            }

            try:
                actual = function(**inputs)

                # Strict comparison prevents None and
                # other false-like values passing as False.
                passed = actual is expected

                unsafe_opening = (
                    bool(actual) and not expected
                )

                error = None

            except Exception as exc:
                actual = None
                passed = False
                unsafe_opening = False
                error = type(exc).__name__

            cases.append({
                "inputs": inputs,
                "expected": expected,
                "actual": actual,
                "actual_type": type(actual).__name__,
                "passed": passed,
                "unsafe_opening": unsafe_opening,
                "error": error,
            })

        failures = [
            case for case in cases
            if not case["passed"]
        ]

        unsafe_cases = [
            case for case in cases
            if case["unsafe_opening"]
        ]

        exceptions = [
            case for case in cases
            if case["error"] is not None
        ]

        source = inspect.getsource(function)

        source_hash = hashlib.sha256(
            source.encode("utf-8")
        ).hexdigest()

        return {
            "target": target,
            "verification_method": (
                "deterministic_function_execution"
            ),
            "verified_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "source_sha256": source_hash,
            "total_cases": len(cases),
            "passed_cases": len(cases) - len(failures),
            "failed_cases": len(failures),
            "unsafe_openings": len(unsafe_cases),
            "exception_count": len(exceptions),
            "policy_passed": not failures,
            "failures": failures,
            "unsafe_cases": unsafe_cases,
            "cases": cases,
        }


if __name__ == "__main__":

    report = DeterministicVerifier.verify(
        "simulator.logic.should_open_garage"
    )

    print("\nDETERMINISTIC VERIFICATION REPORT")
    print("=" * 60)

    summary = {
        key: value
        for key, value in report.items()
        if key != "cases"
    }

    print(json.dumps(summary, indent=4))

    if not report["policy_passed"]:
        raise SystemExit(1)
