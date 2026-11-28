# ShopWise Nasiko Agent

This folder packages ShopWise's advisor as an A2A agent that Nasiko can deploy. The service exposes `/.well-known/agent-card.json` and JSON-RPC `message/send` at `/jsonrpc`; model calls use the OpenAI-compatible router configured in `OPENAI_BASE_URL`.

## Deploy

From the project root, after installing and connecting the Nasiko CLI and configuring a provider/model in your workspace:

```powershell
Set `SHOPWISE_MODEL` in the deployed agent environment to the model/configuration name used by your Nasiko workspace, then from this folder:

```powershell
nasiko validate
nasiko upload .
```

After upload, attach the desired LLM config in the Nasiko dashboard or with `nasiko llm-config attach shopwise-shopping-advisor <config-name>`.

## Local run

The deployment image is self-contained and uses the small dependency list in this folder. For local development, set `OPENAI_BASE_URL` and `OPENAI_API_KEY`, install `requirements.txt`, then run `uvicorn main:app --app-dir src --reload` from this folder.

The dashboard app and web UI are separate from this deployable A2A service. The agent currently exposes the conversational shopping advisor skill; the other specialized agents remain callable through ShopWise's REST API and are not advertised as A2A skills.
