class HeartbeatCheck {
    public static void main(String[] args) {
        var response = new HeartbeatController().heartbeat();
        if (response.getStatusCode().value() != 204 || response.getBody() != null) {
            throw new AssertionError("Expected HTTP 204 without a body");
        }
    }
}
