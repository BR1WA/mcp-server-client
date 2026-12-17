package net.zouitni.mcpclit.controllers;

import io.modelcontextprotocol.client.McpSyncClient;
import io.modelcontextprotocol.spec.McpSchema.CallToolRequest;
import io.modelcontextprotocol.spec.McpSchema.CallToolResult;
import java.util.List;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/tools")
public class ToolController {
    private final McpSyncClient client;

    public ToolController(List<McpSyncClient> clients) {
        this.client = clients.getFirst();
    }

    @GetMapping
    public List<String> list() {
        return client.listTools().tools().stream().map(tool -> tool.name()).toList();
    }

    @PostMapping("/{name}")
    public CallToolResult call(@PathVariable String name, @RequestBody Map<String, Object> arguments) {
        if (!list().contains(name)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Unknown tool");
        }
        return client.callTool(new CallToolRequest(name, arguments));
    }
}
