package app;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import static org.hamcrest.Matchers.*;
@WebMvcTest(SearchController.class)
class GeneratedXssTest {
  @Autowired MockMvc mvc;
  @Test void xssRegression() throws Exception {
    mvc.perform(get("/search").param("q", "<img src=x onerror=alert(1)>"))
       .andExpect(status().isOk())
       .andExpect(content().string(not(containsString("<img src=x onerror=alert(1)>"))))
       .andExpect(content().string(containsString("&lt;img src=x onerror=alert(1)&gt;")));
  }
}
