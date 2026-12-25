
"""Reusable validation for local AI agent responses."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ValidationResult:
    valid: bool
    errors: tuple[str, ...]


class ResponseValidator:

    @staticmethod
    def validate(
        output: str,
        performance: dict,
    ) -> ValidationResult:

        errors = []

        if performance.get("generation_done") is not True:
            errors.append(
                "Generation did not finish."
            )

        if performance.get("stop_reason") != "stop":
            errors.append(
                "Generation did not stop normally."
            )

        if performance.get("output_limit_reached") is True:
            errors.append(
                "Output token limit was reached."
            )

        if not isinstance(output, str) or not output.strip():
            errors.append(
                "Response is empty or invalid."
            )

        else:
            if re.search(
                r"</?think\s*>",
                output,
                flags=re.IGNORECASE,
            ):
                errors.append(
                    "Response contains leaked reasoning tags."
                )

            open_fence = None

            for line in output.splitlines():
                match = re.match(
                    r"^\s*(`{3,}|~{3,})(.*)$",
                    line,
                )

                if not match:
                    continue

                fence, remainder = match.groups()

                if open_fence is None:
                    open_fence = fence

                elif (
                    fence[0] == open_fence[0]
                    and len(fence) >= len(open_fence)
                    and not remainder.strip()
                ):
                    open_fence = None

            if open_fence is not None:
                errors.append(
                    "Response contains an unfinished code block."
                )

        return ValidationResult(
            valid=not errors,
            errors=tuple(errors),
        )
