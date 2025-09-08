# Prometheus + Grafana ile Python/Flask Uygulaması (Türkçe)

Bu depo; bir Flask web uygulamasını Prometheus ile izlemeyi ve Grafana ile görselleştirmeyi gösteren basit bir örnektir. Docker Compose ile üç servis birlikte gelir:

- app: Flask uygulaması (8000)
- prometheus: Metrikleri toplayan Prometheus (9090)
- grafana: Panolar için Grafana (3000)

## Hızlı Başlangıç

Önkoşullar:
- Docker (ve Compose v2: `docker compose` komutu)
- Linux/macOS veya Windows üzerinde Docker Desktop

Çalıştırma:

```bash
# Servisleri ayağa kaldırın (ilk seferde imajları derler)
docker compose up -d --build

# Logları görmek isterseniz
docker compose logs -f
```

Erişim noktaları:
- Uygulama: http://localhost:8000/
- Metrikler: http://localhost:8000/metrics
- Prometheus UI: http://localhost:9090/
- Grafana UI: http://localhost:3000/ (kullanıcı: admin, parola: admin)

Yük üretmek için (isteğe bağlı):

```bash
# Çeşitli istekler atarak metriklerin hareketlenmesini sağlayın
for i in {1..50}; do curl -s http://localhost:8000/ >/dev/null; sleep 0.1; done
for i in {1..50}; do curl -s http://localhost:8000/work >/dev/null; sleep 0.1; done
```

Durdurma:

```bash
# Konteynerleri durdurup kaldırır
docker compose down

# (İsteğe bağlı) Volume/kayıtları da temizlemek için
docker compose down -v
```

## Nasıl Çalışır?

- `app/app.py` basit bir Flask API’si sağlar ve Prometheus istemcisi ile metrikleri `/metrics` altında yayımlar.
- `prometheus.yml`, Prometheus’un 5 saniyede bir `app:8000` hedefinden metrik çekmesini (scrape) tanımlar.
- `grafana/provisioning` altında Prometheus veri kaynağı ve hazır bir pano otomatik sağlanır.

Mimari akış:
1. Kullanıcı istekleri `app` servisine gelir (`/`, `/work`).
2. Uygulama, istek sayaçlarını, gecikme histogramlarını ve kuyruk/aktif istek göstergelerini günceller.
3. Prometheus belirli aralıklarla `/metrics` endpoint’ini toplar.
4. Grafana, Prometheus’tan aldığı verileri hazır pano ile görselleştirir.

## Dosya/Dizin Yapısı

- `docker-compose.yml`: Üç servisin orkestrasyonu, portlar ve ağ tanımı
- `prometheus.yml`: Prometheus scrape ayarları (job: `python-app`, hedef: `app:8000`)
- `app/`
  - `Dockerfile`: Uygulama imajı
  - `requirements.txt`: Python bağımlılıkları
  - `app.py`: Flask uygulaması ve metrikler
- `grafana/provisioning/`
  - `datasources/datasource.yml`: Prometheus veri kaynağı (`http://prometheus:9090`)
  - `dashboards/dashboards.yml`: Dosyadan pano sağlama
  - `dashboards/python_app_dashboard.json`: Hazır pano (uid: `python-app-demo`)

## Uygulama Endpoint’leri

- `/`:
  - Basit bir "hello" JSON yanıtı.
- `/work`:
  - İş yükü simülasyonu (0.05–0.5 sn gecikme). %10 hata, %90 başarı yanıtı döner.
  - Kuyruk derinliği (`app_queue_depth`) rastgele güncellenir (demo amaçlı).
- `/metrics`:
  - Prometheus’un okuyacağı metrikleri döner (text/metrics formatı).

## Metrikler (Prometheus)

Uygulamada tanımlı başlıca metrikler:

- Sayaçlar (Counter)
  - `app_requests_total{method, endpoint, http_status}`: Toplam HTTP istekleri
  - `app_business_operations_total{result}`: `/work` sonucu (ok/error) sayaçları

- Gösterge (Gauge)
  - `app_inflight_requests`: Anlık işlemdeki istek sayısı
  - `app_queue_depth`: (Demo) Kuyruk derinliği

- Histogram
  - `app_request_latency_seconds{le}`: İstek gecikmesi dağılımı

Örnek PromQL ifadeleri (Grafana panosunda da kullanılır):

```promql
# Duruma göre istek hızı (RPS)
sum by (http_status) (rate(app_requests_total[1m]))

# Gecikme yüzdelikleri
histogram_quantile(0.5, sum(rate(app_request_latency_seconds_bucket[5m])) by (le))
histogram_quantile(0.9, sum(rate(app_request_latency_seconds_bucket[5m])) by (le))
histogram_quantile(0.99, sum(rate(app_request_latency_seconds_bucket[5m])) by (le))

# İş sonuçları
sum by (result) (rate(app_business_operations_total[1m]))
```

## Grafana

- İlk giriş: `admin` / `admin` (ilk girişte parola değiştirmeniz istenebilir).
- Hazır pano: "Python App Metrics" (uid: `python-app-demo`).
- Veri kaynağı: Prometheus (otomatik, varsayılan).

## Gerçek Kuyruk Derinliği ile Kullanım

Demo’da `app_queue_depth` rastgele üretilir. Gerçek sistemde bunu gerçek kuyruğunuzdan (ör. Redis/RQ, Celery, RabbitMQ) okumak istersiniz. Örnek yaklaşım:

- RQ: `len(queue)` değerini `QUEUE_DEPTH.set(...)` ile atayın.
- Celery: Broker’dan bekleyen görev sayısını alıp Gauge’e yazın.

Bu değişikliği `/work` içinde veya arka plan işleyicide ölçüp metriğe yazabilirsiniz.