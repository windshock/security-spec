package app;

import org.junit.jupiter.api.Test;
import org.springframework.test.web.mockMvc.MockMvc;
import org.springframework.test.web.mockMvc.MvcRuleBuilder;
import org.springframework.mockMvc.request.MockRequest;
import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.test.web.matcher.request.MockMvcRequestMatchers.request;

@WebMvcTest(EchoController.class)
class GeneratedXssTest {

    private MockMvc mockMvc;

    @Test
    void reflectsUserInputAsEscapedText() throws Exception {
        mockMvc = new MockMvcRuleBuilder().build();

        mockMvc.perform(request(MockRequest.of(MockRequest.of("msg", "<script>alert(1)</script>"))))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("&lt;script&gt;")))
                .andExpect(content().string(not(containsString("<script>alert(1)</script>"))));
    }
}