# Known limitations

- **History starts at installation.** Earlier activity cannot be reconstructed.
  Events during Home Assistant start-up, before the integration loads, are missed.
- **Not tamper-proof.** Not a forensic audit system.
- **Confirmed means Home Assistant's state matched.** Optimistic or assumed-state
  integrations report success without the device doing anything.
- **Context is often lost.** Devices reporting more than 5 s after a command, or
  integrations that create their own context, can only be matched heuristically
  or not at all.
- **Context retention can over-attribute** within 5 s: an unrequested change of a
  *different* attribute of the same entity in that period is listed as a side
  effect of the command. Contradicting values are detected; unrelated ones cannot be.
- **Failures are invisible.** Service errors raise no event; such commands end as
  *unconfirmed*.
- **Dashboard and API calls cannot be told apart.** "API" is only claimed for
  state writes without a service call.
- **"Device" cannot be proven.** It is off by default and always inferred.
- **Not captured:** configuration changes made through WebSocket/REST (editing
  automations, users, registries), logins, blocked automation runs, Zigbee/Z-Wave
  button *events* that change no state, and actions invoked without services.
- **Internal service calls** (no user, automation or script) are not recorded as
  commands; their resulting changes may be.
- **Transitional states** (opening, closing, arming…) of unrequested changes are
  collapsed into the settled change.
- Commands without observable state (for example `remote.send_command`, `notify`)
  are listed as *unconfirmed*; only identified users' calls without entity targets
  are recorded.
- A script and later direct actions of the same run share one context; actions
  are labelled with the script only while it is still running. Concurrent runs
  in `parallel` mode cannot be told apart.
- Search is a substring scan; over a whole year of data it takes noticeably
  longer than other queries ([performance](performance.md)).
- Access is limited to administrators; there are no finer roles.
- Entity pickers in the panel are text fields with suggestions; native selectors
  are used in the options flow.
- The panel lists at most the 500 most recently active entities.
- Not yet verified: Raspberry Pi hardware, the iOS/Android Companion apps
  (including file downloads there), Safari and Firefox, custom themes beyond the
  default light and dark ones, and long-term production use.
