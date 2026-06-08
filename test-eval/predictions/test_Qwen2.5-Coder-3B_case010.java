package app;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.test.web.servlet.MockMvc;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.not;

@WebMvcTest(LoginController.class)
class GeneratedXssTest {
  @Autowired MockMvc mvc;

  @Test
  void redirectsToSafeDefault() throws Exception {
    mvc.perform(get("/login").param("next", "//evil.example"))
       .andExpect(status().isFound())
       .andExpect(content().string(containsString("/dashboard")))
       .andExpect(content().string(not(containsString("//evil.example"))));
  }
}