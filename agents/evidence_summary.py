
"""Generate authoritative summaries from execution evidence."""

import json


class EvidenceSummary:

    @staticmethod
    def render(report: dict) -> str:
        incorrect_types = sum(
            case["actual_type"] != "bool"
            for case in report["cases"]
            if case["error"] is None
        )

        lines = [
            "DETERMINISTIC FINDINGS",
            "=" * 50,
            f"Target: {report['target']}",
            f"Tested cases: {report['total_cases']}",
            f"Passed cases: {report['passed_cases']}",
            f"Failed cases: {report['failed_cases']}",
            f"Incorrect return types: {incorrect_types}",
            f"Unsafe openings: {report['unsafe_openings']}",
            f"Exceptions: {report['exception_count']}",
            f"Policy passed: {report['policy_passed']}",
        ]

        if report["unsafe_cases"]:
            lines.append("\nUNSAFE INPUT COMBINATIONS")

            for case in report["unsafe_cases"]:
                lines.append(
                    f"Inputs: {json.dumps(case['inputs'])}"
                )
                lines.append(
                    f"Expected: {case['expected']!r}"
                )
                lines.append(
                    f"Actual: {case['actual']!r}"
                )

        lines.append("\nFAILED CASES")

        for case in report["failures"]:
            lines.append(
                f"{json.dumps(case['inputs'])} "
                f"-> {case['actual']!r}; "
                f"expected {case['expected']!r}"
            )

        if not report["policy_passed"]:
            lines.append(
                "\nSAFETY DECISION: REJECTED"
            )
            lines.append(
                "The tested function does not satisfy "
                "the required safety policy."
            )
        else:
            lines.append(
                "\nSAFETY DECISION: TESTED POLICY PASSED"
            )

        lines.append(
            "\nThese findings apply only to the tested "
            "function and input combinations."
        )

        return "\n".join(lines)


if __name__ == "__main__":
    from agents.verifier import DeterministicVerifier

    report = DeterministicVerifier.verify(
        "simulator.logic.should_open_garage"
    )

    print(EvidenceSummary.render(report))
