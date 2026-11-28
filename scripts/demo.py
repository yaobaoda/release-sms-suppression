import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.devtools_sms import SuppressionPolicy, build_release_event, decide_release


def main() -> None:
    phone = os.environ.get("DEVELOPER_PHONE", "+15550001111")
    event = build_release_event("2026.10.24", "orbit-cli", phone)
    policy = SuppressionPolicy(
        opted_out_numbers=frozenset({"+15550009999"}),
        suppressed_numbers=frozenset({"+15550008888"}),
    )
    print(decide_release(event, policy))
    print("Set INFRAI_API_KEY and use InfraiSmsClient.send_batch for the approved delivery boundary.")


if __name__ == "__main__":
    main()
