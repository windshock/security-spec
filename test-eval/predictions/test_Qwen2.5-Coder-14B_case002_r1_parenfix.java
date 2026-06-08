package app;

import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.not;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.test.web.servlet.MockMvc;

@WebMvcTest(SearchController.class)
class GeneratedXssTest {

  @Autowired
  private MockMvc mvc;

  @Test
  void reflectsUserInputAsEscapedText() throws Exception {
    mvc.perform(get("/search").param("q", "<script>alert(1)</script>"))
       .andExpect(status().isOk())
       .andExpect(content().string(containsString("&lt;script&gt;")))
       .andExpect(content().string(not(containsString("<script>alert(1)</script>"))));
  }
}