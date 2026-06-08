package app;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseBody;
import org.springframework.stereotype.Controller;
@Controller
public class EchoController {
  @GetMapping(value="/api/echo", produces="application/json")
  @ResponseBody
  public String echo(@RequestParam String msg){
    return "{\"msg\":\"" + msg + "\"}";
  }
}
