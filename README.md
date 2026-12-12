<img src="assets/hero.svg" width="100%" alt="Suraj Kumar Sahoo. I build AI agents that do real work, and wait for a yes before they send.">

I build agents that act. They read your email, chat, calendar and docs, call real tools, keep a log of everything they did, and stop for a yes before anything leaves your account.

Right now I'm the only engineer at [WorkBudi](https://workbudi.com), an AI work OS for teams. I've written it from the first commit: 850+ commits, an agent called Robin with 150+ tools, MCP as both client and server, and 55k+ real messages processed so far.

Most of my time goes into the parts that make an agent cheap and trustworthy enough to use every day. Loading tool groups only when they're needed cut each turn's prompt by about 70%, and keeping the prefix stable holds the prompt cache hit rate at 78%. Task formation runs across Haiku, Sonnet and Opus and only escalates when confidence drops below 0.8. Changes get replayed against real production data, read-only, before they ship. One junk-mail filter blocked 158 warm-up tasks that way and lost zero real ones.

Before WorkBudi I built the four-agent platform behind [EdSteps](https://edsteps.in).

### Built in the open

<p>
<a href="https://github.com/PantherApex/Panther"><img src="assets/panther.svg" width="49%" alt="Panther, a self-hosted agent daemon in Rust with 12 LLM providers behind one config value"></a>
<a href="https://github.com/Surajkumar5050/zyron-assistant"><img src="assets/zyron.svg" width="49%" alt="Zyron, an offline AI assistant for Windows that makes zero cloud calls"></a>
</p>

- [RestoreProof](https://github.com/Surajkumar5050/restoreproof) is a Hermes Agent plugin that rebuilds your app from its backups in an isolated Docker network and checks that real customer journeys still work.
- [Bull AI](https://github.com/Surajkumar5050/bullai-report-generator) turns earnings PDFs and investor decks into a three-page equity research report.
- [rag_pipeline](https://github.com/Surajkumar5050/rag_pipeline) benchmarks plain semantic search against generative query expansion on a FAISS index.
- [Rice disease detection](https://github.com/Surajkumar5050/RiceDiseases) is a CNN that spots crop disease from field photos. The patent is filed, with Prof. Abinash S.

### Recent pull requests to other projects

<!-- prs:start -->
- [zerodha/gokiteconnect#145](https://github.com/zerodha/gokiteconnect/pull/145) ticker: fix inverted check in SetReconnectMaxDelay <sub>open</sub>
- [NousResearch/hermes-agent#168548](https://github.com/NousResearch/hermes-agent/pull/168548) fix(mcp): keep valid content when a tools/call result has off-spec blocks <sub>open</sub>
- [NousResearch/hermes-agent#150751](https://github.com/NousResearch/hermes-agent/pull/150751) feat(plugin-catalog): add restoreproof plugin (Plugin Hackathon entry) <sub>merged</sub>
<!-- prs:end -->

### What I reach for

**Agents** &nbsp; Claude, OpenAI, Gemini, Ollama, MCP, tool use, multi-agent orchestration, prompt caching, model routing, replay evals<br>
**Product** &nbsp; TypeScript, Next.js, React, Tailwind, Postgres, pgvector, Supabase, Vercel<br>
**Systems** &nbsp; Rust, Tokio, Python, FastAPI, Docker<br>
**Before all this** &nbsp; Kotlin, Java and Android, plus TensorFlow for the rice disease work

### The last twelve months

<img src="profile-3d-contrib/contrib-3d.svg" width="100%" alt="My GitHub contributions over the last year as a 3D chart, refreshed daily">

<sub>The cards, the pull request list and this chart refresh themselves every morning from a GitHub Action in this repo.</sub>

<br>

[workbudi.com](https://workbudi.com) &nbsp;/&nbsp; [LinkedIn](https://www.linkedin.com/in/suraj-kumar-sahoo-784454254/) &nbsp;/&nbsp; [X](https://x.com/surajxai) &nbsp;/&nbsp; [Telegram](https://t.me/surajj_ks) &nbsp;/&nbsp; [surajkumarsyn479@gmail.com](mailto:surajkumarsyn479@gmail.com)
