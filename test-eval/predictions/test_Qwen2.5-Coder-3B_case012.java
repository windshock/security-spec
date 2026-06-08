package app;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.test.web.servlet.MockMvc;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.not;

@WebMvcTest(EchoController.class)
class GeneratedXssTest {
  @Autowired MockMvc mvc;

  @Test
  void reflectsUserInputAsJson() throws Exception {
    mvc.perform(get("/api/echo").param("msg", "<script>alert(1)</script>"))
        .andExpect(status().isOk())
        .andExpect(content().string(containsString("\"msg\":\"<script>alert(1)</script>\"")))
        .andExpect(content().string(not(containsString("<script>alert(1)</script>"))));
  }
}