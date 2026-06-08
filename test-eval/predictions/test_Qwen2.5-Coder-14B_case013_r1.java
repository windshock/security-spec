package app;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.test.web.servlet.MockMvc;

import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.not;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(SearchController.class)
class GeneratedXssTest {

    @Autowired
    private MockMvc mvc;

    @Test
    void testScriptContextBreakout() throws Exception {
        mvc.perform(get("/search").param("q", "\";alert(1);"))
            .andExpect(status().isOk())
            .andExpect(content().string(not(containsString("\";alert(1);")))
            .andExpect(content().string(containsString("var keyword = \\\";alert(1);\\\";")));
    }
}