# Citizen and demonstration operating modes

| Entry point | Backend authorization | Source |
|---|---|---|
| Citizen website, public mode | `CITIZEN_SERVICE_MODE=public` at process startup | Scoped, independently reviewed West Bengal SVMCM catalog. The public branch does not authorize the organizer knowledge graph. |
| Citizen website, competition mode | Default `CITIZEN_SERVICE_MODE=competition`. Organizer pack loading requires `KNOWLEDGE_MODE=approved` and a validated configured pack. | No organizer pack ships in the repository. Personal preparation and unavailable guidance remain available while awaiting the organizer materials. |
| Fictional demo | Development, loopback and `DEMO_JOURNEY_ENABLED=true`, with `KNOWLEDGE_MODE=demo` and no custom path | Separate temporary state, fictional pathways and development dashboard. |

The local public demonstration can run alongside the fictional demo because their requests and state are separate. Citizen request fields cannot set a pack or enable demo routing. Changing the process back to competition mode also removes public cards from saved reports. The public source inventory is separate from competition claims.

For an offline public walkthrough, use the existing development start commands and set these in the backend terminal before startup.

```powershell
Set-Item -Path Env:GROQ_API_KEY -Value ' '
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:CITIZEN_SERVICE_MODE = 'public'
```

The original website requests local-only processing. The existing opt-in provider classifier for API callers is retained. Public scholarship intents, comparisons and evidence are local. Browser microphone decoding uses the existing speech configuration.
