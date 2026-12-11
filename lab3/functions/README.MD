python3 -c '
from http.server import BaseHTTPRequestHandler, HTTPServer
n = 0
class H(BaseHTTPRequestHandler):
    def do_POST(self):
        global n
        n += 1
        body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
        print(f"#{n}: {body}", flush=True)
        self.send_response(202); self.end_headers(); self.wfile.write(b"ok")
    def log_message(self, *a): pass
HTTPServer(("0.0.0.0", 8000), H).serve_forever()
' 
cd ~/cloud_labs/lab3/emulator
docker build -t emulator .
docker run --rm --network host -e INGEST_URL="http://127.0.0.1:8080/ingest" -e API_KEY="test" emulator


2.

curl -i -s -X POST "$INGEST_URL" \
  -H "Content-Type: application/json" \
  -d '{"sensor_id":"temp-01"}'

curl -i -s -X POST "$INGEST_URL" \
  -H "Content-Type: application/json" \
  -H "x-api-key: $API_KEY" \
  -d '{"sensor_id":"temp-01","sensor_type":"temperature"}'

curl -i -s -X POST "$INGEST_URL" \
  -H "Content-Type: application/json" \
  -H "x-api-key: $API_KEY" \
  -d '{
    "sensor_id": "temp-01",
    "sensor_type": "temperature",
    "value": 22.4,
    "unit": "C",
    "location": {"lat": 49.84, "lon": 24.03},
    "measured_at": "2026-12-11T10:30:00Z"
  }'

3.

cd ~/cloud_labs/lab3/functions
zip -r /tmp/funcapp.zip . -x ".venv/*" "__pycache__/*" "*.git/*"
az functionapp deployment source config-zip \
  -g iot-lab3-rg \
  -n iot-nhsxk-func \
  --src /tmp/funcapp.zip

cd ~/cloud_labs/lab3/terraform
INGEST_URL=$(terraform output -raw ingest_url)
API_KEY=$(terraform output -raw api_key)


sleep 3
curl -s "https://iot-nhsxk-func.azurewebsites.net/sensors/temp-01/history"


curl -s -X POST "$INGEST_URL" \
  -H "Content-Type: application/json" \
  -H "x-api-key: $API_KEY" \
  -d '{
    "sensor_id": "temp-01",
    "sensor_type": "temperature",
    "value": 22.5,
    "unit": "C",
    "location": {"lat": 49.84, "lon": 24.03},
    "measured_at": "2026-12-11T11:20:00Z"
  }'

curl -s -X POST "$INGEST_URL" \
  -H "Content-Type: application/json" \
  -H "x-api-key: $API_KEY" \
  -d '{
    "sensor_id": "temp-01",
    "sensor_type": "temperature",
    "value": 95.0,
    "unit": "C",
    "location": {"lat": 49.84, "lon": 24.03},
    "measured_at": "2026-12-11T11:21:00Z"
  }'

curl -s -X POST "$INGEST_URL" \
  -H "Content-Type: application/json" \
  -H "x-api-key: $API_KEY" \
  -d '{
    "sensor_id": "temp-01",
    "sensor_type": "temperature",
    "value": 95.0,
    "unit": "C",
    "location": {"lat": 49.84, "lon": 24.03},
    "measured_at": "2026-12-11T11:21:00Z"
  }'


BASE_URL="https://iot-nhsxk-func.azurewebsites.net"

curl -s "${BASE_URL}/sensors/temp-01/history"

curl -s "${BASE_URL}/sensors/temp-01/history?from=2026-12-11T11:15:00Z&to=2026-12-11T11:25:00Z"

curl -s "${BASE_URL}/sensors/temp-01/history?limit=1"

curl -i -s "${BASE_URL}/sensors/temp-01/history?from=2026-12-11T11:25:00Z&to=2026-12-11T11:15:00Z"

5. 

cd ~/cloud_labs/lab3/terraform
INGEST_URL=$(terraform output -raw ingest_url)
API_KEY=$(terraform output -raw api_key)

curl -i -s -X POST "$INGEST_URL" \
  -H "Content-Type: application/json" \
  -H "x-api-key: $API_KEY" \
  -d '{"sensor_id":"temp-01","sensor_type":"temperature","value":NaN,"unit":"C","location":{"lat":49.84,"lon":24.03},"measured_at":"2026-12-11T11:30:00Z"}'


6.

BASE_URL="https://iot-nhsxk-func.azurewebsites.net"
curl -s "${BASE_URL}/sensors/temp-01/history?source=sql&limit=2"
curl -s "${BASE_URL}/sensors/temp-01/history?source=nosql&limit=2"