import json
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8")
        data = json.loads(raw)
        print(
            f"key={self.headers.get('x-api-key')} sensor={data.get('sensor_id')} "
            f"type={data.get('sensor_type')} val={data.get('value')}{data.get('unit')} "
            f"ts={data.get('measured_at')}",
            flush=True,
        )
        self.send_response(202)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"message_id": str(uuid.uuid4())}).encode("utf-8"))

    def log_message(self, *args):
        return


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", 8000), Handler)
    print("Mock receiver listening on http://localhost:8000", flush=True)
    server.serve_forever()