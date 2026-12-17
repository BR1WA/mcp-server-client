package net.zouitni.mcpclit.controllers;

import jakarta.servlet.http.HttpSession;
import net.zouitni.mcpclit.agents.AIAgent;
import org.springframework.context.annotation.Profile;
import org.springframework.web.bind.annotation.*;

@RestController
@Profile("chat")
public class AIRestController {
    private final AIAgent agent;

    public AIRestController(AIAgent agent) {
        this.agent = agent;
    }

    @PostMapping(value = "/chat", consumes = "text/plain")
    public String chat(@RequestBody String query, HttpSession session) {
        return agent.prompt(query, session.getId());
    }
}
