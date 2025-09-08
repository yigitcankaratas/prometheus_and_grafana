
from flask import Flask, request, jsonify
import time, random
from prometheus_client import Counter, Gauge, Histogram, generate_latest, CONTENT_TYPE_LATEST
from prometheus_client import CollectorRegistry, multiprocess  # not used but kept for extension

app = Flask(__name__)

# Metrics
REQUEST_COUNT = Counter(
    "app_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "http_status"]
)

REQUEST_LATENCY = Histogram(
    "app_request_latency_seconds",
    "Request latency in seconds",
    ["endpoint"]
)

INFLIGHT = Gauge(
    "app_inflight_requests",
    "Number of in-flight requests"
)

QUEUE_DEPTH = Gauge(
    "app_queue_depth",
    "Simulated work queue depth"
)

BUSINESS_OPS = Counter(
    "app_business_operations_total",
    "Number of 'work' jobs processed",
    ["result"]
)

# Middleware-style timing
@app.before_request
def before_request():
    request.start_time = time.time()
    INFLIGHT.inc()

@app.after_request
def after_request(response):
    try:
        latency = time.time() - getattr(request, "start_time", time.time())
        endpoint = request.path
        REQUEST_LATENCY.labels(endpoint=endpoint).observe(latency)
        REQUEST_COUNT.labels(method=request.method, endpoint=endpoint, http_status=response.status_code).inc()
    finally:
        INFLIGHT.dec()
    return response

@app.route("/")
def hello():
    return jsonify({"message": "Hello from Python + Prometheus demo!"})

@app.route("/work")
def work():
    # Simulate variable work and outcomes
    QUEUE_DEPTH.set(random.randint(0, 25))
    t = random.uniform(0.05, 0.5)
    time.sleep(t)
    if random.random() < 0.1:
        BUSINESS_OPS.labels(result="error").inc()
        return jsonify({"status": "error", "duration": t}), 500
    else:
        BUSINESS_OPS.labels(result="ok").inc()
        return jsonify({"status": "ok", "duration": t})

@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
