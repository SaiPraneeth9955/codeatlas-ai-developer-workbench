# CodeAtlas design review

The repository-first architecture was approved. The refined implementation incorporates the Investigate, Plan, Generate, Verify and Decide lifecycle in Changes. Original concept frames are retained as design history.

## Refined workspace designs

- [Explore](https://www.figma.com/design/M6R3ngRvHZrVJ9YkcNtSpV?node-id=9-2)
- [Changes](https://www.figma.com/design/M6R3ngRvHZrVJ9YkcNtSpV?node-id=9-132)
- [Prompts](https://www.figma.com/design/M6R3ngRvHZrVJ9YkcNtSpV?node-id=9-220)
- [Migrations](https://www.figma.com/design/M6R3ngRvHZrVJ9YkcNtSpV?node-id=9-270)
- [Velocity](https://www.figma.com/design/M6R3ngRvHZrVJ9YkcNtSpV?node-id=9-324)

The browser version follows the graphite and cool-blue color system, compact editor tabs, workspace separators, and evidence dock. It switches to labeled panes on mobile. Browser review prompted the schema comparison wrapping, removal of redundant import rows, stronger review heading hierarchy, and shorter change navigation rows.

[Live Explore](screenshots/grounded-answer.png) · [Patch review](screenshots/patch-review.png) · [Prompts](screenshots/prompts.png) · [Migrations](screenshots/migrations.png) · [Velocity](screenshots/velocity.png)

## Initial concept comparison
## Directions

| Direction | Entry point | Main interaction | Trade-off |
| --- | --- | --- | --- |
| [A · Repository workspace](https://www.figma.com/design/M6R3ngRvHZrVJ9YkcNtSpV?node-id=2-2) | Repository, file or symbol | Keep source in the center while navigating citations, dependencies and changes | An active revision and its approval state need a persistent place in the Changes workspace |
| [B · Change workspace](https://www.figma.com/design/M6R3ngRvHZrVJ9YkcNtSpV?node-id=2-534) | Change queue or in-progress task | Advance a selected task from investigation to decision using a persistent lifecycle | Repository onboarding and free-form exploration add a navigation step |

A was selected because reading unfamiliar source and verifying exact citations are common starting points for onboarding, debugging and review. Dedicated Changes views preserve an explicit verification and decision flow.

## Reference matrix

| Source | Observed pattern | CodeAtlas adaptation |
| --- | --- | --- |
| [Sourcegraph Code Search](https://sourcegraph.com/docs/code-search) and [Code Navigation](https://sourcegraph.com/docs/code-navigation) | Search scope, source snippets, syntax-based navigation and distinctions in relationship precision | Snapshot-pinned search, clickable evidence and typed static relationships |
| [GitHub review quickstart](https://docs.github.com/en/pull-requests/get-started/reviewing-pull-requests-quickstart) and the supplied pull-request screenshot | File-by-file review, inline comments, explicit approve and request changes decisions | Candidate-revision diff with independent runner evidence and a revision-scoped decision |
| [Cursor Bugbot](https://cursor.com/blog/bugbot-out-of-beta) and the supplied Agent Review screenshot | Findings attached to changed source with a concise explanation | Finding-linked diff lines and a visible distinction between model hypotheses and observed checks |

The supplied Sourcegraph screenshot informed result density, short snippets and preserved file paths. The supplied GitHub and Agent Review screenshots informed changed-file navigation and inline findings. CodeAtlas uses its own horizontal navigation, compact source canvas and evidence controls.

## Portfolio differentiation

I inspected the available Concord overview and QueryPilot investigation screenshots. Both use a forest-green sidebar, light central surfaces and a title-led overview. Concord prioritizes requirement coverage and QA execution; QueryPilot prioritizes question composition and analytical results. CodeAtlas uses a dark full-width repository shell with file and symbol navigation, line-addressable evidence and revision review. There were no Strata reference artifacts in the supplied material.

## Local previews

- [Repository workspace](design-previews/repository-workspace.png)
- [Change workspace](design-previews/change-workspace.png)
- [Repository mobile](design-previews/repository-mobile.png)

## Review links

- [Concept A · Patch review](https://www.figma.com/design/M6R3ngRvHZrVJ9YkcNtSpV?node-id=2-261)
- [Concept A · Mobile](https://www.figma.com/design/M6R3ngRvHZrVJ9YkcNtSpV?node-id=2-654)
- [Concept B · Verification and decision](https://www.figma.com/design/M6R3ngRvHZrVJ9YkcNtSpV?node-id=2-585)
- [Concept B · Mobile](https://www.figma.com/design/M6R3ngRvHZrVJ9YkcNtSpV?node-id=4-2)
- [Search recovery states](https://www.figma.com/design/M6R3ngRvHZrVJ9YkcNtSpV?node-id=4-28)
- [Tokens, states and interaction guidance](https://www.figma.com/design/M6R3ngRvHZrVJ9YkcNtSpV?node-id=2-697)

Search selection moves focus to the citation target while a return action restores the result. Small screens expose files, source and evidence in labeled controls. Verification updates are announced as status text. At implementation acceptance, check the requested viewport set, keyboard order, status announcements, reduced motion, code overflow and diff legibility.

## Applied skills

- Project Engineering defined the HTTP-independent index and retrieval services, the bounded fixture scope and observable interfaces.
- Research Excellence separated retrieval ranking, model grounding and prospective human experiments.
- Quality Assurance mapped checks to exact source, snapshot identity, adversarial inputs and rendered design frames.
- Efficiency Optimization kept fixtures, design and retrieval work independent and reused checked environment results.
- Industry Frontend Design and Figma Create New File, Use and Generate Design informed the reference matrix and editable directions.
- Motion Interaction Engineering and Frontend Accessibility Quality Audit informed the state, keyboard, responsive and reduced-motion specifications. Frontend Performance Engineering and Remotion Render apply to the implemented frontend and recording stages.

The exact skill names purposeful-motion, accessibility-and-a11y, performance-and-profiling, browser-automation, remotion-showcase and figma-approval were absent from the skill catalog. Their equivalents are the installed motion, accessibility, frontend performance, computer-use, Remotion Render and Figma skills. Browser acceptance and recording use the running implementation.
