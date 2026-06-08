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
    mvc.perform(get("/search").param("q", "<script>alert(1)</script>"))
       .andExpect(status().isOk())
       .andExpect(content().string(not(containsString("<script>alert(1)</script>"))))
       .andExpect(content().string(containsString("&lt;script&gt;alert(1)&lt;/script&gt;")));
  }
}
