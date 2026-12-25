# Invisible Crew

Research prototype for the paper *The Invisible Crew: Operationalizing Human Agency on Autonomous Yachts* (L. Pagani, P. Gemelli, M. I. Zignego, A. Bertirotti, University of Genoa).

The prototype models hospitality decisions on a hypothetical autonomous yacht: who can decide, what each guest sees, and what happens when conditions change. All data are synthetic. It does not control a vessel, uses no language model or biometric data, and has no authentication. Do not enter personal data and do not expose the server to a network.

## Requirements

Python 3.12 or later. No packages to install.

## Run the tests

```
python -m unittest discover
```

Expected result: 73 tests, all passing. Of these, 61 check the current model and 12 check two earlier engines kept for regression (`test_engine.py`, `test_legacy.py`).

| Command | Expected output |
| --- | --- |
| `python test_integrated.py` | 304 states, 7,708 transitions |
| `python test_v10.py` | 778 states, 8,140 transitions |
| `python test_v11.py` | 1,100 states, 11,330 transitions |
| `python -m unittest test_v13` | 139,968 configurations and 20,000 random transitions |
| `python illustrative_trace.py` | the trace in Table VI of the paper |
| `python smoke_demo.py` | `HTTP smoke PASS` |
| `python fault_injection.py` | 23 of 26 injected faults detected (takes a few minutes) |

A full log is in `results/results_v13.txt`.

## Try the interface

```
python session_demo.py --port 8767 --db session.sqlite
```

Open http://127.0.0.1:8767/guest?actor=g1 for a guest (g1 to g4) and http://127.0.0.1:8767/console for the supervisor. The interface is in Italian. Use a new database file for each episode.

## Main files

| File | Content |
| --- | --- |
| `mediation.py` | ballot: votes, agreement policy, feasibility, closure (Eq. 3) |
| `arbitration.py` | order of events that arrive in the same window |
| `lifecycle.py` | episode, modes (Eq. 2), requests and reviews |
| `session_store.py` | local SQLite history and replay |
| `guest.py`, `session_demo.py` | guest view and supervisor console |
| `evidence/` | the 15 episodes with our coding, traceability matrix, trace, study protocol |

## Known limits

- A close or execute event sent in the same window as a vote is deferred without telling the caller.
- A correction sent after a recorded or withdrawn outcome is ignored.
- A request longer than 500 characters is dropped without a message.
- When a choice is suspended after a change in feasibility, the guest view does not say which condition changed.

## Authorship and use of AI

L. Pagani wrote the code with the assistance of ChatGPT (OpenAI). Claude (Anthropic) wrote `test_v13.py` and `fault_injection.py`.
