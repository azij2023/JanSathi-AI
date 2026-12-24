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

## Step 19.7F.1 · Citizen case file

The server chooses citizen mode. Default competition requires a validated authorized pack. With none, only personal preparation is available. Public uses a pinned local release without runtime search. The public branch does not query fictional or competition indexes for comparisons. Demo remains opt-in and temporary. The challenge brief confers no policy authorization.

The existing public SQLite namespace contains an additional service_scope in context. Only an explicit historical public knowledge mode can identify an unmarked public record. Other ambiguous legacy rows stay stored and hidden under normal retention. Do not relabel them by inference. New records require matching service scope and knowledge mode. Consent, owner, expiry and revision still apply. A cross-mode temporary turn starts empty. A saved case must be resumed in its own mode. A changed catalog invalidates previous choices and triggers reassessment. A missing or altered release withholds the card while retaining self-reports.

The citizen context endpoint exposes mode and version. The browser clears active chat on focus, page restoration or a five-second check after a change. Report print and speech controls recheck authorization. Already exported files, OS printing and previously seen text cannot be revoked.

## Step 19.7F.2 · Contextual follow-ups

The nullable .4 release is public only. Self-reported validity lives in the existing owner-scoped context JSON. Missing legacy fields default to an empty map. Switching student requires a new case or explicitly continuing the existing one. Save before starting a separate case to retain the original. No competition knowledge or demo policy changed. [Evidence](step19-7f2/README.md)

## Replaying the known citizen audit

Follow the [isolated regression procedure](pre19-8-audit/README.md). Use public mode on loopback with a disposable database. Keep the organizer and demo boundaries intact. A saved case must still belong to the current owner and scope. Recheck the catalog on resume. A paused case exposes only the clarification in the active report. The original facts remain available for explicit continuation. Interface language remains independently selected.

## Step 19.8 · Reliability and generalization

Keep local-only processing enabled. The [Step 19.8 checks](step19-8/README.md#reproduction) require disposable state. Public mode cannot supply competition evidence.
