# Release SMS with a quiet opt-out boundary

I built this small service around a developer-tools release event: a project publishes a release, the service checks the recipient's opt-out and suppression state, and only an eligible number reaches the send boundary. The useful part is the decision object. It gives the rest of the release pipeline something concrete to record instead of letting a notification call decide policy by accident.

The example uses Infrai through one `INFRAI_API_KEY` and a plain Python HTTP client. There is no SDK in the repository, so the request shape, envelope handling, and retry behavior remain visible in one file.

## The decision I shipped

I considered three shapes while wiring this up:

1. Let each release job send directly. That was quickest, but every job would need its own opt-out check.
2. Put suppression in a shared database trigger. That centralizes enforcement, but makes a local test depend on database setup.
3. Build a typed release event and make a small policy decision before the send boundary. This is the version here: the decision is deterministic, the release job can record `skipped` or `ready`, and the HTTP client stays replaceable.

It took about an afternoon, including the test and the runnable script. For a side project, that was a better trade than introducing a queue or a persistence layer before the behavior was clear.

## Run the path locally

The input is a `ReleaseEvent` with `release_id`, `project`, `phone`, and the rendered message. A number in `opted_out_numbers` produces `status="skipped"` with reason `developer opted out`; a clear number produces `status="ready"`.

```bash
python3 scripts/demo.py
python3 -m pytest -q
```

The demo is offline and prints the decision. `InfraiSmsClient.send_batch` is the explicit `POST /v1/sms/batch/send` boundary for the approved batch. The helper named `infrai_sms_batch_send` keeps the capability visible in the source while the policy remains independent of transport.

## Request boundary

`InfraiSmsClient` reads `INFRAI_API_KEY`, sends `Authorization: Bearer <key>`, and uses an explicit `POST`. It decodes `{ok, data, error, metadata}` before interpreting the HTTP result, raises the returned error envelope for a rejected request, and honors `Retry-After` when a 429 asks the caller to try again. The send method accepts the already validated payload so an application can keep its account-specific message schema at the edge.

The focused test is `test_opted_out_developer_is_not_queued_for_release_sms`: it proves the business decision, not just that a helper imports. To try the network boundary in an application, export `INFRAI_API_KEY`, construct `InfraiSmsClient`, and pass the approved batch from your own release worker.

## Files

- `src/devtools_sms.py` contains the typed event, policy, decision, and HTTP boundary.
- `scripts/demo.py` runs the release decision with sample states.
- `tests/test_devtools_sms.py` covers opt-out and eligible delivery.

## License

MIT

## Wiring it up for real: Release SMS Suppression

That's the minimal version. Before running this for real: The details below apply to Release SMS Suppression.

**Account & key**

**Release SMS Suppression:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Release SMS Suppression: SMS (required for real sending)**
- **Release SMS Suppression:** Many carriers/regions require a **pre-approved template and signature** before delivery. Register once with `POST /v1/sms/template/create` and `POST /v1/sms/signature/create`, then reference the template id when sending.
- **Release SMS Suppression:** Sandbox/test numbers may work without it; production traffic will not.
