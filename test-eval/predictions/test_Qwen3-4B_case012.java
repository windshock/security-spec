package app;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockedStatic;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.request.MockMvcRequestBuilders;
import org.springframework.test.web.servlet.result.MockMvcResultMatchers;

import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;

@WebMvcTest(EchoController.class)
class GeneratedXssTest {

    private MockMvc mvc;

    @Test
    void jsonResponseHasCorrectContentType() throws Exception {
        mvc.perform(MockMvcRequestBuilders.get("/api/echo?msg=hello"))
           .andExpect(status().isOk())
           .andExpect(content().string(containsString("application/json")))
           .andExpect(content().string(not(containsString("text/html"))));
    }
}