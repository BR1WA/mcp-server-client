package net.zouitni.mcpserver;

import net.zouitni.mcpserver.tools.StockExchangeService;
import org.springframework.ai.tool.ToolCallbackProvider;
import org.springframework.ai.tool.method.MethodToolCallbackProvider;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;

@SpringBootApplication
public class ServerApplication {
    public static void main(String[] args) {
        SpringApplication.run(ServerApplication.class, args);
    }

    @Bean
    ToolCallbackProvider companyTools(StockExchangeService service) {
        return MethodToolCallbackProvider.builder().toolObjects(service).build();
    }
}
