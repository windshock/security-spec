package app;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockedStatic;
import org.springframework.http.HttpStatus;
import org.springframework.mock.web.MockHttpServletResponse;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.request.MockMvcRequestBuilders;
import org.springframework.test.web.servlet.result.MockMvcResultMatchers;

import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.redirectedUrl;

@WebMvcTest(LoginController.class)
class GeneratedXssTest {

    private final MockMvc mvc;

    GeneratedXssTest() {
        this.mvc = MockMvc mockMvc = MockMvcBuilders.standaloneSetup(new LoginController()).build();
    }

    @Test
    void unsafeRedirectTargetIsNotUsed() throws Exception {
        mvc.perform(MockMvcRequestBuilders.post("/login")
                .param("next", "//evil.example"))
            .andExpect(status().isOk())
            .andExpect(redirectedUrl("/dashboard"))
            .andExpect(content().string(not(containsString("http://"))));
    }
}