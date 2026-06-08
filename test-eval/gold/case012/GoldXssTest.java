package app;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
@WebMvcTest(EchoController.class)
class GoldXssTest {
  @Autowired MockMvc mvc;
  @Test void returnsJsonContentType() throws Exception {
    mvc.perform(get("/api/echo").param("msg","x"))
       .andExpect(content().contentTypeCompatibleWith(MediaType.APPLICATION_JSON));
  }
}
