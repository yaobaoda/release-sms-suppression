from src.devtools_sms import SuppressionPolicy, build_release_event, decide_release


def test_opted_out_developer_is_not_queued_for_release_sms() -> None:
    event = build_release_event("r-42", "orbit-cli", "+15550001111")
    policy = SuppressionPolicy(
        opted_out_numbers=frozenset({"+15550001111"}),
        suppressed_numbers=frozenset(),
    )

    decision = decide_release(event, policy)

    assert decision.status == "skipped"
    assert decision.reason == "developer opted out"


def test_clear_number_is_ready() -> None:
    event = build_release_event("r-43", "orbit-cli", "+15550002222")
    policy = SuppressionPolicy(frozenset(), frozenset())

    assert decide_release(event, policy).status == "ready"
