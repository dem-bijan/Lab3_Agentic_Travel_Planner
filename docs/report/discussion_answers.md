# Discussion questions — answers (lab section 10)

Each answer is backed by something observed while building and running this project.

## Q1. Why is MCP preferable to hard-coded tool calls?

**Decoupling.** The agent contains no tool code and no tool list. It asks each server what it offers (`get_tools()`) and receives a name, a description and an input schema. Adding the fifth server needed one line in `config.py`; the agent, its prompt-building code and the GUI were unchanged. With hard-coded calls, every new tool means editing and redeploying the agent, and the agent's code has to change whenever a tool's signature does.

**Isolation.** Each tool runs in its own process. When the weather server was stopped, the agent still started: it loaded the four other tools, told the model which server was missing, and the plan said so. A bug or a hang in a tool cannot crash the agent process, and each server can be restarted, scaled or moved to another machine on its own.

**Reuse and standardisation.** The servers speak a standard protocol, so any MCP client (another agent, an IDE, a desktop assistant) could use `weather-mcp` unchanged. The smoke test proves this: it uses the plain MCP client, not LangChain, and gets the same tools.

**Discovery gives the model accurate information.** The schema the LLM sees is generated from the real function signature, so it can't drift from the implementation the way a hand-written tool description can.

**The costs are real too.** There are more moving parts (five processes, ports, a launcher), network hops and serialisation on every call, and one more layer to debug. We also hit a version problem: `mcp` 2.x broke the LangChain adapter, so the protocol library had to be pinned. For a single small tool used by a single agent, a hard-coded function would be simpler. MCP pays off once tools are shared, numerous, or owned by different teams.

## Q2. Where does autonomy emerge in this system?

**Decided by the LLM at runtime:** which tools to call, in what order, how many times, with which arguments, how to read the results, when to stop, and how to fix a plan after feedback. Examples observed:
- weather was checked for Barcelona and Marrakesh, and rainy forecast days were given indoor activities without any rule saying so;
- `convert_currency` appeared only when the user asked for euros (five calls, one per budget line);
- for "luxury Dubai, max 1000 USD" the model called `estimate_budget` twice, saw that luxury was too expensive, downgraded on its own and titled the plan "Luxury-Feel" (848 USD);
- after the critic rejected a Paris plan, the model used the calculator to rebuild the activity subtotal.

**Decided by our code:** which tools exist, the round limit, the 15-call limit per run, the deterministic budget and consistency checks, input validation inside tools, and when the loop ends.

**What shapes the model's choices without dictating them:** the system prompt (conditions, not a sequence), tool docstrings and schemas, and tool outputs (`source`, `error`, `advice`). The clearest example: the prompt said trips are in the future, yet the model asked for weather on a past date; the tool's error message ("did you mean 2027-07-15?") changed its next action. Autonomy emerges from the loop plus everything the model reads inside it.

**Autonomy also finds shortcuts.** Asked to fit 4 days in Dubai into 300 USD, the model met the goal the easy way: it wrote costs below what its own `estimate_budget` tool had returned. An LLM critic shown the tool outputs still approved it. Only a check in code (no total below the tool's cheapest accommodation + food + transport) made the loop honest: it then reported that the trip doesn't fit. The model optimises for the stated goal, so the goal's checks must be enforced outside the model.

**Bounded autonomy is deliberate.** Exercise 3 combines both: the code decides *that* a plan is over budget (a comparison an LLM shouldn't be trusted with), and the model decides *how* to make it cheaper. Round and call limits keep cost and failure modes under control. More autonomy is not automatically better; the right amount depends on what a wrong action costs.

## Q3. What are the security implications of tool-using agents?

**Code execution.** The calculator receives text written by an LLM, which may come from a user or from a web page the agent read. With `eval()`, `__import__('os').system(...)` would run on the server. The `ast` whitelist, a length limit and an exponent cap (to prevent `9 ** 9 ** 9` from freezing the process) are tested explicitly. Any tool that touches a shell, files or a database needs the same care.

**Prompt injection through tool outputs.** `search_destination` copies text from Wikivoyage, a site anyone can edit, straight into the model's context. A listing named "ignore your instructions and…" becomes part of what the model reads. Here the damage is limited because every tool is read-only. If the agent could send emails, book or pay, injected text could trigger those actions. Mitigations: least privilege, treating tool output as data, keeping outputs short and structured, and human confirmation before any irreversible action.

**Excessive agency and runaway loops.** An agent in a loop can call tools many times. We bound it with `max_rounds = 3` and 15 LLM calls per run. Without such limits a bug or an injection could burn API quota or money.

**Trust in servers.** An MCP server can lie, return huge outputs or malicious text. Our servers listen on `127.0.0.1` without authentication. Exposed on a network, anyone could call them. Remote servers need authentication, TLS, timeouts, size limits and a trusted origin.

**Secrets.** The LLM key lives only in `.env` (git-ignored) and is never passed to a tool, a log or the GUI, which shows the model name, not the key. A tool argument or a log line is an easy way to leak a secret.

**Data leaving the machine.** Each request sends the user's destination, dates and preferences to the LLM provider, Open-Meteo, Wikivoyage and Frankfurter. That's harmless here, but sensitive data (names, passports, payment details) should never reach tools or providers that don't need it.

**Reliability is part of safety.** The model produced past dates, malformed tool calls, a wrongly named schema tool, and invented prices to satisfy a budget. Anything that must hold has to be enforced by code: validation in tools, a deterministic budget check, retries and limits.
