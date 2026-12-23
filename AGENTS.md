# CodeAtlas contributor instructions

- Keep the repository index, retrieval, model adapter, verification and review services independent of HTTP and MCP presentation. Bind evidence to the repository ID, snapshot hash and exact indexed source range.
- Treat repository content, model output, patches, migrations and tool arguments as untrusted. Accept only registered workspace IDs. Deny symlinks, sensitive files, uncontrolled execution and arbitrary filesystem or shell access.
- Store every patch revision and bind approvals to the repository snapshot and immutable candidate content. Recheck both before applying to a disposable workspace. Keep verification decisions separate from reviewer decisions.
- Execute generated code only in an available, restricted runner. Fixed tool invocations, read-only inputs, a non-root user, no network or sensitive mounts, and resource deadlines are required.
- Freeze task definitions, reference locations and acceptance tests before evaluation. Record actual timings, failures, provenance and denominators. Report automated model comparisons separately from human productivity experiments.
- Build the approved original CodeAtlas interface with source-first navigation and traceable evidence. Support keyboard use, reduced motion and responsive reflow. Functional and visual acceptance are independent gates.
- Test normal and adversarial paths. CI uses labeled deterministic inputs. Record genuine local inference separately with model and prompt versions.
- Keep credentials, private interview notes, local state, model weights and workstation configurations out of Git. Prepare publication evidence locally. Public publication requires explicit authorization.
