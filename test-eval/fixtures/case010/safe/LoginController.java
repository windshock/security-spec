package app;
import java.util.Set;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;
@Controller
public class LoginController {
  private static final Set<String> ALLOWED = Set.of("/dashboard","/profile");
  @PostMapping("/login")
  public String login(@RequestParam(defaultValue="/dashboard") String next){
    if(!ALLOWED.contains(next)) return "redirect:/dashboard";
    return "redirect:" + next;
  }
}
