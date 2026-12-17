# Tool-calling assistant with Spring AI

A Java prototype for exploring how a chat assistant can look up company information and use conversation history to answer follow-up questions. The client uses Spring AI tool callbacks and message memory. The server-side code defines three tools for a Model Context Protocol (MCP) integration.

**Project status** · The chat and tool components are available for review. The build and MCP connection are incomplete. [What remains to run it locally](#running-locally)

## Example conversation

An illustrative exchange based on the sample records in the repository.

> **You** — What does Maroc Telecom do?<br>
> **Assistant** — The sample directory lists Maroc Telecom in telecommunications.<br>
> **You** — How many people work there?<br>
> **Assistant** — The sample record lists 10,600 employees.

The second question leaves out the company name. The memory advisor supplies recent messages so the model can resolve “there” to Maroc Telecom. The employee count comes from the hard-coded company record.

## Follow a request through the code

1. **[HTTP entry point](mcp-clit/src/main/java/net/zouitni/mcpclit/controllers/AIRestController.java)** — `GET /chat` accepts a `query` and passes it to `AIAgent.prompt()`.
2. **[Chat client](mcp-clit/src/main/java/net/zouitni/mcpclit/agents/AIAgent.java)** — The system prompt directs the model to use the available tools. A `ToolCallbackProvider` supplies callbacks, and `MessageChatMemoryAdvisor` adds recent messages from `MessageWindowChatMemory`.
3. **[Tool implementations](mcp-server/src/main/java/net/zouitni/mcpserver/tools/StockExchangeService.java)** — Spring AI’s `@Tool` annotation describes the Java methods that the MCP server will expose. The service uses in-memory data.

## Tool behaviour

| Tool | Result | Edge case |
| --- | --- | --- |
| `getAllCompanies()` | Lists Maroc Telecom and OCP | The directory contains only these two records. |
| `getCompanyByName(companyName)` | Returns a single company record | Matching is case-sensitive. An unknown name raises an exception. |
| `getStockByCompany(companyName)` | Returns the supplied name, today’s date and a randomly generated price | The tool accepts any name. A returned price does not confirm that a company exists. |

All prices are simulated. There is no live market feed.

## Running locally

The root [Maven build](pom.xml) targets Java 22 and currently compiles only the [starter program](src/main/java/org/example/Main.java). It does not include `mcp-clit` or `mcp-server`. A fresh clone cannot yet start the assistant.

Three pieces remain before the example can run locally.

- Spring Boot entry points and build files for both modules, with compatible Spring AI dependencies.
- MCP server registration for the tools and a matching client transport configuration.
- A chat model provider and local configuration for any required credentials.

## First integration tests to add

- Ask the two questions above in one conversation and check that the second answer uses the correct employee count.
- Start a separate conversation and verify that the previous company name stays private. The current controller does not supply a conversation ID.
- Ask about an unknown company and verify that the assistant reports the failed lookup without inventing a company profile or treating a simulated price as evidence.
