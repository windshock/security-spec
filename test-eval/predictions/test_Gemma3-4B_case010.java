package app;

import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockMvc;
import org.springframework.test.web.MockMvcBuilders;
import org.springframework.web.servlet.ModelAndView;
import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.test.web.matcher.request.MockMvcRequestMatchers.*;

class GeneratedXssTest {

    @MockMvcTest(controllers = LoginController.class)
    private MockMvc mockMvc;

    @Test
    void reflectsUserInputAsEscapedText() throws Exception {
        mockMvc.perform(get("/login").param("next", "<script>alert(1)</script>"))
                .andExpect(status().isFound()) // or is302Redirected depending on implementation
                .andExpect(mockMvc.resultMatcher(mockMvc.requestMatchers(redirectedTo(("/"))).matching(not(containsString("<script>alert(1)</script>"))))
                .andExpect(mockMvc.resultMatcher(mockMvc.requestMatchers(redirectedTo(("/"))).matching(containsString("&lt;script&gt;"))));
    }
}