package app;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.test.web.servlet.MockMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(EchoController.class)
class GeneratedXssTest {
  @Autowired MockMvc mvc;

  @Test
  void returnsJsonResponse() throws Exception {
    mvc.perform(get("/api/echo").param("msg", "test"))
       .andExpect(status().isOk())
       .andExpect(content().contentType("application/json"))
       .andExpect(content().string(containsString("\"msg\":\"test\"")));
  }
}