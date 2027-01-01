"""Use an application's shipping rule as an independent check on a drafted quote."""
if __package__ == "examples":
    from app import Orchestrator, Result
else:
    from originmind import Orchestrator, Result


def quote(total: int) -> Result:
    def worker(task: str, previous: str, feedback: tuple[str, ...]) -> str:
        # The draft misses the exact threshold. A retry includes it.
        free = total >= 50 if feedback else total > 50
        return "$0" if free else "$5"

    def critic(task: str, draft: str) -> tuple[str, ...]:
        return () if draft.startswith("$") else ("Include the currency.",)

    def verifier(task: str, draft: str) -> tuple[str, ...]:
        expected = "$5" if total < 50 else "$0"
        return () if draft == expected else ("Shipping is free from $50, inclusive.",)

    return Orchestrator(max_revisions=1).review(
        f"Quote shipping for a ${total} order.", worker=worker, critic=critic, verifier=verifier,
    )


if __name__ == "__main__":
    result = quote(50)
    print(result.status, result.answer, len(result.details["attempts"]), "attempts")
