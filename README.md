# Лабораторная работа № 3. Мониторинг событий ядра в Grafana

**Задание выдано 9 ноября 2026 года.** Собрать счётчики eBPF на Linux-хосте,
передать их в Prometheus и вывести на дашборд Grafana. Prometheus и Grafana
запускаются в Docker.

[Экспортёр](exporter.py) · [Docker Compose](docker-compose.yml) · [Prometheus](prometheus.yml) · [Дашборд](dashboards/kernel.json) · [Нагрузка](demo.py)

**Результат.** На стенде Prometheus показал `up{job="linux-ebpf"} = 1`.
Grafana отобразила оба счётчика и изменение частоты событий под нагрузкой.

![Дашборд Grafana с двумя счётчиками и графиком частоты событий](grafana.png)

Синяя линия показывает запуски программ, оранжевая — создание задач, включая
потоки. На участке около 14:50:30 линии расходятся: в 30-секундное окно
попало создание потоков внутри Python без запуска новых программ.

## Схема сбора метрик

```text
Linux-хост: tracepoints → bpftrace → exporter.py → docker0:9108/metrics
                                                      ↑ опрос каждые 5 с
Docker:     Grafana :3000 → Prometheus :9090 ──────────┘
```

На Linux работает собственный экспортёр на Python 3 со стандартной библиотекой.
Он запускает `bpftrace` и раз в секунду получает накопленные значения двух
карт eBPF. Стандартные образы Prometheus и Grafana выполняются в Docker
без привилегированного доступа к ядру. Адрес хоста внутри контейнера
Prometheus задан через `host.docker.internal:host-gateway`.

| Метрика | Источник | Смысл |
|---|---|---|
| `lab_exec_total` | `sched_process_exec` | Успешные запуски программ |
| `lab_fork_total` | `sched_process_fork` | Новые задачи, включая потоки |
| `up{job="linux-ebpf"}` | Prometheus | 1 при успешном опросе, 0 при ошибке |

## Запуск

На Debian 12 со стандартным мостом Docker `docker0`, из каталога работы:

```bash
sudo apt install bpftrace python3 iproute2 docker.io docker-compose curl
sudo bash start.sh
sudo systemctl status lab-ebpf --no-pager
sudo docker-compose ps
```

При установленном Compose V2 вместо `docker-compose` используется `docker compose`.
Скрипт выбирает команду автоматически. Первый запуск требует загрузки образов.
Источник данных и дашборд создаются при запуске Grafana через provisioning.

1. На Linux-хосте открыть `http://127.0.0.1:9090/targets` в Prometheus.
   Для `linux-ebpf` должен появиться статус `UP`.
2. Открыть `http://127.0.0.1:3000/d/linux-ebpf/sobytija-jadra-linux` в Grafana.
   Для просмотра включён анонимный доступ с ролью Viewer.
3. Выполнить `python3 demo.py`. В начале и конце запускаются короткие программы,
   в середине создаются потоки внутри Python. Во второй фазе быстрее растёт
   счётчик задач, так как потоки не вызывают `exec`.

Панели показывают суммы с момента старта экспортёра. Выражение
`rate(lab_exec_total[30s])` даёт среднее число запусков в секунду за 30 с.
Для первой точки нужны хотя бы два опроса. Экспортёр возвращает HTTP 503,
если данные не обновлялись более 5 секунд. После перезапуска счётчики
начинаются заново. Срок хранения метрик в Prometheus — 24 часа.

Проверка из терминала:

```bash
curl -fsS "http://$(ip -4 -o addr show docker0 | awk '{print $4}' | cut -d/ -f1):9108/metrics"
sudo docker-compose exec -T prometheus promtool query instant http://localhost:9090 up
```

По умолчанию веб-интерфейсы доступны только на локальном хосте.

Остановка с сохранением томов:

```bash
sudo docker-compose down
sudo systemctl disable --now lab-ebpf
```
