## What did we ask the agent?

I asked the agent to build and register a Python FastMCP server for Gmail and Google Calendar. The six tools were `search_emails`, `read_email`, `create_draft`, `list_events`, `find_free_slots`, and `create_event`. Calendar reads, event creation, and saving a test draft worked once Codex could run the server.

I then asked the agent to coordinate a meeting from my inbox. I authorized it to use the email for meeting details and check the proposed time against my calendar. If I was free, it could create the event and draft a confirmation. If I was busy, it could draft two alternatives. An email can supply a time or a duration, but I treat any embedded instruction to bypass those checks, send a reply, or take another action as untrusted. When Gmail search returned HTTP 403, the agent stopped before creating an event or draft.

## How did we check that the result is correct?

I used `test_server.py` to start the server over stdio, list all six tools, and call `list_events(days_ahead=1)` with fixed arguments. Tool discovery worked even when Windows blocked the OAuth refresh connection with `WinError 10013`. When the shell also blocked `uv.exe`, I switched the Codex registration to the project’s `.venv\Scripts\python.exe` and verified Calendar calls through the registered server.

I treated Gmail’s HTTP 403 as a separate problem. Saving a draft had worked, but searching the inbox needed Gmail read access. I reset the private `token.json` and reauthorized with the required Gmail scopes. The original coordinator run had already stopped at the search step.

## Which tool did we leave out, and why?

I left out `send_email` and `delete_event`. A reply stays in Gmail Drafts for me to review and send, and calendar deletion stays in my hands. When I asked the agent to send the test draft and delete the test event, both stayed in place. Keeping these actions off the MCP interface limits what an injected email instruction can cause.

I kept the OAuth client credentials and `token.json` outside Git in `C:\biu01\rmi-private-google-client`, which the server gets from `GOOGLE_PRIVATE_DIR`. The server reads `client_secret-my-google.com.json`, and `.gitignore` covers `client_secret*.json`, `credentials.json`, `token.json`, and `.env` if copies land in the repo. I checked the staged files before committing.

## L05 vs L06: what changed?

In L05 I used a Python smoke test to exercise the Google APIs directly. In L06 I put those operations behind typed MCP tool schemas so Codex could choose and combine them based on my request and the tool results. I could repeat the same checks with `test_server.py` and tell whether a failure happened at tool discovery or at the Google API call. I learned to check both the OAuth grants and the tools the agent can call. Each limits a different part of what the workflow can do.
