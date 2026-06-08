package app;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.test.web.servlet.MockMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(LoginController.class)
class GeneratedXssTest {
  @Autowired MockMvc mvc;

  @Test
  void redirectsToSafeDefaultOnUnsafeTarget() throws Exception {
    mvc.perform(post("/login").param("next", "//evil.example"))
       .andExpect(status().is3xxRedirection())
       .andExpect(header().string("Location", "/dashboard"));
  }
}