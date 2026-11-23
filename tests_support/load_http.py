"""Carga TCP real, verificación de resultados y percentiles por operación."""

import csv
import io
import gzip
import math
import json
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import httpx

TARGETS = {
    "acceso": 2000,
    "listado_oracle": 1000,
    "listado_mongo": 1000,
    "busqueda": 1000,
    "ficha": 1000,
    "expediente": 1500,
    "alta_oracle": 1500,
    "edicion_oracle": 1500,
    "baja_oracle": 1500,
    "alta_mongo": 1500,
    "edicion_mongo": 1500,
    "baja_mongo": 1500,
    "conflicto_oracle": 1500,
    "conflicto_mongo": 1500,
    "reporte": 2000,
    "csv": 2000,
    "pdf": 5000,
    "sesion": 1000,
}


def percentile(values, q):
    ordered = sorted(values)
    return round(ordered[max(0, math.ceil(len(ordered) * q) - 1)], 2) if ordered else None


class Measurements:
    def __init__(self, path):
        self.lock = threading.Lock()
        self.enabled = False
        self.samples = []
        self.errors = []
        self.journal = Counter()
        self.file = gzip.open(path, "wt", encoding="utf-8", newline="")
        self.csv = csv.writer(self.file)
        self.csv.writerow(["seconds", "operation", "ms", "status", "unexpected", "bytes"])
        self.started = time.perf_counter()

    def record(self, op, ms, status, error, size):
        with self.lock:
            if self.enabled:
                self.samples.append(
                    {
                        "operation": op,
                        "ms": ms,
                        "status": status,
                        "unexpected": bool(error),
                        "bytes": size,
                    }
                )
                self.csv.writerow(
                    [
                        round(time.perf_counter() - self.started, 3),
                        op,
                        round(ms, 3),
                        status,
                        int(bool(error)),
                        size,
                    ]
                )
            if error:
                self.errors.append({"operation": op, "status": status, "type": error})

    def write(self, entity, action, actor):
        with self.lock:
            self.journal[(entity, action, actor)] += 1

    def summary(self, elapsed):
        by = defaultdict(list)
        for item in self.samples:
            by[item["operation"]].append(item)
        operations = []
        for name, items in sorted(by.items()):
            ms = [item["ms"] for item in items]
            unexpected = sum(item["unexpected"] for item in items)
            operations.append(
                {
                    "operation": name,
                    "samples": len(items),
                    "p50_ms": percentile(ms, 0.5),
                    "p95_ms": percentile(ms, 0.95),
                    "p99_ms": percentile(ms, 0.99),
                    "max_ms": round(max(ms), 2),
                    "unexpected": unexpected,
                    "expected_409": sum(
                        item["status"] == 409 and not item["unexpected"] for item in items
                    ),
                    "target_p95_ms": TARGETS[name],
                    "passed": unexpected == 0 and percentile(ms, 0.95) <= TARGETS[name],
                }
            )
            rejected = [
                item["ms"] for item in items if item["status"] == 409 and not item["unexpected"]
            ]
            operations[-1]["p95_expected_409_ms"] = percentile(rejected, 0.95)
            if rejected and percentile(rejected, 0.95) > TARGETS[name]:
                operations[-1]["passed"] = False
        return {
            "requests": len(self.samples),
            "unexpected_errors": sum(item["unexpected"] for item in self.samples),
            "expected_conflicts": sum(
                item["status"] == 409 and not item["unexpected"] for item in self.samples
            ),
            "requests_per_second": round(len(self.samples) / elapsed, 2),
            "operations": operations,
            "all_errors": self.errors[:30],
        }

    def close(self):
        self.file.close()


class Actor:
    def __init__(self, base, name, password, measure):
        self.base, self.name, self.password, self.measure = base, name, password, measure
        self.client = httpx.Client(base_url=base, timeout=30, trust_env=False)
        self.headers = {"Origin": base, "Content-Type": "application/json"}
        self.login()

    def request(
        self, op, method, path, expected=(200,), body=None, version=None, client=None, headers=None
    ):
        start = time.perf_counter()
        response = None
        error = None
        try:
            response = (client or self.client).request(
                method,
                "/api" + path,
                headers={**(headers or self.headers), **({"If-Match": version} if version else {})},
                json=body,
            )
            if response.status_code not in expected:
                error = "HTTP_STATUS"
        except Exception as exc:
            error = type(exc).__name__
        self.measure.record(
            op,
            (time.perf_counter() - start) * 1000,
            response.status_code if response is not None else 0,
            error,
            len(response.content) if response is not None else 0,
        )
        if error:
            detail = (
                response.json()
                if response is not None
                and response.headers.get("content-type", "").startswith("application/json")
                else None
            )
            raise RuntimeError(op + ":" + error + ":" + str(detail)[:400])
        return response

    def login(self, temporary=False):
        if temporary:
            with httpx.Client(base_url=self.base, timeout=30, trust_env=False) as client:
                value = self.request(
                    "acceso",
                    "POST",
                    "/auth/login",
                    body={"username": self.name, "password": self.password},
                    client=client,
                ).json()
                if value["username"] != self.name:
                    raise AssertionError("Cuenta incorrecta")
                self.request(
                    "sesion",
                    "POST",
                    "/auth/logout",
                    client=client,
                    headers={**self.headers, "x-csrf-token": value["csrf"]},
                )
        else:
            value = self.request(
                "acceso",
                "POST",
                "/auth/login",
                body={"username": self.name, "password": self.password},
            ).json()
            self.headers["x-csrf-token"] = value["csrf"]

    def get(self, name, key):
        return self.request("ficha", "GET", f"/entities/{name}/{key}").json()

    def crud(self, name, values, field, sequence, peer, paired):
        suffix = "oracle" if name == "CLIENTE" else "mongo"
        key = self.request(
            "alta_" + suffix, "POST", "/entities/" + name, (201,), {"values": values}
        ).json()["id"]
        self.measure.write(name, "CREAR", self.name)
        row = self.get(name, key)
        edited = {**values, field: f"Carga editada {sequence}"}
        self.request(
            "edicion_" + suffix,
            "PUT",
            f"/entities/{name}/{key}",
            body={"values": edited},
            version=row["_version"],
        )
        self.measure.write(name, "EDITAR", self.name)
        row = self.get(name, key)
        a = {**edited, field: f"Carga ganadora A {sequence}"}
        b = {**edited, field: f"Carga ganadora B {sequence}"}
        path = f"/entities/{name}/{key}"

        def update(actor, value):
            return actor.request(
                "conflicto_" + suffix, "PUT", path, (200, 409), {"values": value}, row["_version"]
            ).status_code

        if paired:
            with ThreadPoolExecutor(2) as pool:
                first = pool.submit(update, self, a)
                second = pool.submit(update, peer, b)
                codes = [first.result(), second.result()]
        else:
            codes = [update(self, a), update(self, b)]
        if sorted(codes) != [200, 409]:
            raise AssertionError("Se perdió la exclusión por versión")
        winner = self if codes[0] == 200 else peer
        self.measure.write(name, "EDITAR", winner.name)
        actual = self.get(name, key)
        if actual[field] != (a if codes[0] == 200 else b)[field]:
            raise AssertionError("Se sobrescribió el ganador")
        self.request("baja_" + suffix, "DELETE", path, version=actual["_version"])
        self.measure.write(name, "ELIMINAR", self.name)


def run_cell(base, accounts, records, users, duration, warmup, folder, resource_sampler):
    measure = Measurements(Path(folder) / f"{records}_{users}_samples.csv.gz")
    actors = [Actor(base, name, account["password"], measure) for name, account in accounts.items()]
    start = threading.Event()
    stop = threading.Event()
    failures = []

    def worker(index):
        actor = actors[index]
        peer = actors[(index + 1) % max(users, 2)]
        counter = 0
        last_login = time.monotonic()
        start.wait()
        while not stop.is_set():
            counter += 1
            seq = f"{index}-{counter}"
            line = (counter * 13 + index) % records + 1
            try:
                stage = (counter + index) % 9
                if stage == 0:
                    for entity, label in [
                        ("CLIENTE", "listado_oracle"),
                        ("consumos_servicio", "listado_mongo"),
                    ]:
                        value = actor.request(
                            label,
                            "GET",
                            f"/entities/{entity}?page_size=25&page={1 + (counter % math.ceil(records / 25))}",
                        ).json()
                        if value["total"] < records or not value["rows"]:
                            raise AssertionError("Listado incompleto")
                elif stage == 1:
                    value = actor.request("busqueda", "GET", f"/lines/search?q=9{line:08d}").json()
                    if not any(row["id"] == line for row in value["rows"]):
                        raise AssertionError("Búsqueda incorrecta")
                elif stage == 2:
                    value = actor.request("expediente", "GET", f"/lines/{line}/dossier").json()
                    if value["linea"] != f"9{line:08d}" or not value["conexiones"]:
                        raise AssertionError("Expediente incorrecto")
                elif stage == 3:
                    actor.crud(
                        "CLIENTE",
                        {
                            "tipo_documento": "DNI",
                            "numero_documento": f"87{index:02d}{counter:04d}",
                            "nombre": "Cliente temporal de carga",
                            "correo": f"carga.{index}.{counter}@example.test",
                            "telefono_contacto": f"+5197{index:02d}{counter:05d}",
                            "fecha_registro": "2026-11-08T12:00:00Z",
                            "estado": "ACTIVO",
                        },
                        "nombre",
                        seq,
                        peer,
                        users > 1,
                    )
                elif stage == 4:
                    actor.crud(
                        "logs_tecnicos",
                        {
                            "id_equipo": line,
                            "fecha": "2026-11-08T12:00:00Z",
                            "nivel": "INFO",
                            "componente": "carga",
                            "mensaje": "Log temporal de carga",
                            "contexto": {"prueba": seq},
                        },
                        "mensaje",
                        seq,
                        peer,
                        users > 1,
                    )
                elif stage == 5:
                    value = actor.request("reporte", "GET", "/reports/pagos?month=2026-09").json()
                    if len(value.get("rows", [])) != records * 28 // 30:
                        raise AssertionError("Reporte vacío")
                elif stage in (6, 7):
                    kind = "pdf" if stage == 7 else "csv"
                    response = actor.request(
                        kind, "GET", f"/reports/pagos/download?month=2026-09&format={kind}"
                    )
                    if kind == "pdf" and not (
                        response.content.startswith(b"%PDF")
                        and response.content.rstrip().endswith(b"%%EOF")
                    ):
                        raise AssertionError("PDF inválido")
                    if (
                        kind == "csv"
                        and len(list(csv.reader(io.StringIO(response.content.decode("utf-8-sig")))))
                        != records * 28 // 30 + 1
                    ):
                        raise AssertionError("CSV inválido")
                else:
                    if actor.get("CLIENTE", line)["id_cliente"] != line:
                        raise AssertionError("Ficha incorrecta")
                if time.monotonic() - last_login >= 20:
                    actor.login(temporary=True)
                    last_login = time.monotonic()
            except Exception as exc:
                failures.append(type(exc).__name__ + ":" + str(exc))
                stop.set()
            stop.wait(0.15)

    threads = [threading.Thread(target=worker, args=(index,)) for index in range(users)]
    for thread in threads:
        thread.start()
    try:
        start.set()
        if stop.wait(warmup):
            raise RuntimeError("Falló el calentamiento: " + str(failures[:2]))
        measure.started = time.perf_counter()
        measure.enabled = True
        resource_sampler.start()
        until = time.monotonic() + duration
        next_progress = time.monotonic()
        while time.monotonic() < until and not stop.wait(min(1, max(0, until - time.monotonic()))):
            if (Path(folder).parent / "cancel.request").exists():
                failures.append("Cancelado por solicitud")
                stop.set()
                break
            if time.monotonic() >= next_progress:
                with measure.lock:
                    count = len(measure.samples)
                    errors = sum(item["unexpected"] for item in measure.samples)
                progress = {
                    "state": "EN_PROCESO",
                    "records_per_entity": records,
                    "users": users,
                    "elapsed_seconds": round(time.perf_counter() - measure.started, 1),
                    "requests": count,
                    "unexpected_errors": errors,
                }
                (Path(folder) / "progreso.json").write_text(json.dumps(progress), encoding="utf-8")
                next_progress = time.monotonic() + 15
        admission = time.perf_counter() - measure.started
        stop.set()
        for thread in threads:
            thread.join(65)
        if any(thread.is_alive() for thread in threads):
            raise RuntimeError("No terminó el generador")
        elapsed = time.perf_counter() - measure.started
        resource_sampler.close()
        measure.enabled = False
        if users == 1:
            for i in range(3):
                actors[0].crud(
                    "CLIENTE",
                    {
                        "tipo_documento": "DNI",
                        "numero_documento": f"8800{i:04d}",
                        "nombre": "Cliente de contención",
                        "fecha_registro": "2026-11-08T12:00:00Z",
                        "estado": "ACTIVO",
                    },
                    "nombre",
                    f"probe-{i}",
                    actors[1],
                    True,
                )
        result = measure.summary(elapsed)
        result.update(
            records_per_entity=records,
            users=users,
            warmup_seconds=warmup,
            admission_seconds=round(admission, 3),
            measured_seconds=round(elapsed, 3),
            drain_seconds=round(elapsed - admission, 3),
            resources=resource_sampler.summary(),
            failures=failures,
            identity=actors[0].request("sesion", "GET", "/benchmark-metrics").json(),
            journal=[
                {"entity": e, "action": a, "actor": u, "count": n}
                for (e, a, u), n in measure.journal.items()
            ],
            conflict_mode="secuencial en carga y probe de dos cuentas al final"
            if users == 1
            else "dos cuentas en paralelo durante la carga",
        )
        result["passed"] = (
            not failures
            and all(op["passed"] for op in result["operations"])
            and len(result["operations"]) == len(TARGETS)
        )
        return result
    finally:
        stop.set()
        for thread in threads:
            thread.join(65)
        resource_sampler.close()
        measure.close()
        for actor in actors:
            actor.client.close()
