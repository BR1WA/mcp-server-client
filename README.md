# Tool-calling assistant with Spring AI

A Java 21 demo of a chat assistant that looks up company records through the Model Context Protocol (MCP). Two Spring Boot applications communicate over HTTP with server-sent events (SSE). You can run the tools and the full integration test locally without an API key, Docker or an IDE.

**[MCP server](mcp-server/src/main/java/net/zouitni/mcpserver/ServerApplication.java)** · **[Tool definitions](mcp-server/src/main/java/net/zouitni/mcpserver/tools/StockExchangeService.java)** · **[Chat client](mcp-clit/src/main/java/net/zouitni/mcpclit/agents/AIAgent.java)** · **[Integration test](smoke.py)**

## Verify the demo

Use JDK 21 and Maven 3.9. The first build downloads dependencies from Maven Central. Python 3.10+ is only needed for the smoke test, which uses the standard library.

```sh
git clone https://github.com/BR1WA/mcp-server-client.git
cd mcp-server-client
mvn clean package
python smoke.py
```

The test starts both Java applications on temporary loopback ports. It discovers and invokes all three tools over MCP. It then starts the chat client with a local model stub that requests a company lookup. The test checks that the result reaches the model, a follow-up retains context and a second session has separate history. It stops the processes when finished.

Expected results among the Spring logs:

```text
PASS: MCP discovery and all three remote calls
PASS: local model stub, MCP callback, memory and separate sessions
```

The stub uses scripted responses. This checks the integration without measuring a live model’s reasoning or tool selection.

## Try a tool directly

After building, run the server in one terminal from the repository root.

```sh
java -jar mcp-server/target/mcp-server-1.0-SNAPSHOT.jar
```

Once the server starts on port 8877, run the client in a second terminal.

```sh
java -jar mcp-clit/target/mcp-clit-1.0-SNAPSHOT.jar
```

Open [the tool list](http://127.0.0.1:8086/tools) or use PowerShell to look up OCP.

```powershell
$base = 'http://127.0.0.1:8086'
Invoke-RestMethod "$base/tools"
$result = Invoke-RestMethod "$base/tools/getCompanyByName" -Method Post -ContentType 'application/json' -Body '{"companyName":"OCP"}'
$result.content.text
```

The [HTTP client](mcp-clit/src/main/java/net/zouitni/mcpclit/controllers/ToolController.java) forwards calls to the MCP server. Both applications bind to localhost. Use Ctrl+C in each terminal to stop them.

| Tool | JSON input | Behaviour |
| --- | --- | --- |
| `getAllCompanies` | `{}` | Lists Maroc Telecom and OCP. |
| `getCompanyByName` | `{"companyName":"OCP"}` | Exact, case-sensitive lookup. Unknown names raise an error. |
| `getStockByCompany` | `{"companyName":"OCP"}` | Generates a random price for any supplied name. |

All company records are sample data. Prices are simulated, so a price cannot establish that a company exists.

## Optional chat with a live model

Keep the server running and stop the default client. Set `OPENAI_API_KEY` in the client environment using your secret manager. Optionally set `OPENAI_MODEL` to a model that supports tool calling. The default is `gpt-4o-mini`. This mode sends prompts and tool results to OpenAI and can incur API charges.

```sh
java -jar mcp-clit/target/mcp-clit-1.0-SNAPSHOT.jar --spring.profiles.active=chat
```

In PowerShell, reuse the session cookie to ask a follow-up question.

```powershell
$chat = 'http://127.0.0.1:8086/chat'
Invoke-RestMethod $chat -Method Post -ContentType 'text/plain' -Body 'What does Maroc Telecom do?' -SessionVariable conversation
Invoke-RestMethod $chat -Method Post -ContentType 'text/plain' -Body 'How many employees does it have?' -WebSession $conversation
```

The sample record lists 10,600 employees. The [chat endpoint](mcp-clit/src/main/java/net/zouitni/mcpclit/controllers/AIRestController.java) uses the HTTP session ID to separate conversations. Spring AI keeps a window of messages in memory. Restarting the client clears that history.

This is a local demo with no authentication. Keep the ports private and use sample queries.
