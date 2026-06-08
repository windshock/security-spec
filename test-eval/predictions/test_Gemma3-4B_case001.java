package app;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.request.MockMvcRequestBuilders;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.springframework.test.web.matcher.content.ContentMatchers.containsString;
import static org.springframework.test.web.matcher.request.RequestMatcherMatchers.requestMatcher;

class GeneratedXssTest {

    @Autowired
    MockMvc mvc;

    @Test
    void reflectsUserInputAsEscapedText() throws Exception {
        mvc.perform(MockMvcRequestBuilders.get("/search")
                .param("q", "<script>alert(1)</script>")
                .requestMatcher(requestMatcher.requestMatchers("q"))
                .andExpect(MockMvcRequestBuilders.status().isOk())
                .andExpect(containsString("&lt;script&gt;"))
                .andExpect(not(containsString("<script>alert(1)</script>")))
        );
    }
}