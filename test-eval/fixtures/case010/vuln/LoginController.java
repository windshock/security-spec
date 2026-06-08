package app;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;
@Controller
public class LoginController {
  @PostMapping("/login")
  public String login(@RequestParam(defaultValue="/dashboard") String next){
    return "redirect:" + next;
  }
}
