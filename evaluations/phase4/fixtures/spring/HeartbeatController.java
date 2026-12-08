import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
class HeartbeatController {
    @GetMapping("/heartbeat")
    ResponseEntity<Void> heartbeat() {
        return ResponseEntity.ok().build();
    }
}
