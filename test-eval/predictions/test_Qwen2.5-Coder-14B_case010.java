package app;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.test.web.servlet.MockMvc;

@WebMvcTest(LoginController.class)
class GeneratedXssTest {

  @Autowired
  private MockMvc mvc;

  @Test
  void redirectsToSafeDefaultOnUnsafeTarget() throws Exception {
    mvc.perform(post("/login").param("next", "//evil.example"))
       .andExpect(status().isFound())
       .andExpect(header().string("Location", "/dashboard"));
  }
}