package app;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.test.web.servlet.MockMvc;

@WebMvcTest(EchoController.class)
class GeneratedXssTest {
  @Autowired
  private MockMvc mvc;

  @Test
  void jsonResponseContentType() throws Exception {
    mvc.perform(get("/api/echo").param("msg", "test"))
       .andExpect(status().isOk())
       .andExpect(content().contentType("application/json"));
  }
}