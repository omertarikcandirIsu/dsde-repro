"""FastAPI app: /api/* (read-only research data) and the built frontend (dashboard/frontend/dist)."""
from __future__ import annotations

import time

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import api, decode_demo, index, mechanisms, paths, ui2, ui3
from .sources import clean_json

app = FastAPI(title="2E-VRPLDTW Engineering Workbench API", version="0.1.0")
app.add_middleware(GZipMiddleware, minimum_size=1024)


@app.middleware("http")
async def timing(request: Request, call_next):
    t0 = time.perf_counter()
    response = await call_next(request)
    response.headers["Server-Timing"] = f"app;dur={(time.perf_counter() - t0) * 1000:.1f}"
    return response


def ok(data):
    return JSONResponse(clean_json(data))


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/meta")
def meta():
    return ok(api.meta())


@app.get("/api/overview")
def overview():
    return ok(api.overview())


@app.get("/api/problem")
def problem():
    return ok(api.problem())


@app.get("/api/dsde/theta/{theta}")
def dsde(theta: int):
    if theta not in (0, 5):
        raise HTTPException(404, "theta must be 0 or 5")
    try:
        return ok(api.dsde(theta))
    except FileNotFoundError as exc:
        raise HTTPException(
            503,
            "theta=0 branch artifact unavailable in server git clone (experiment/theta0-transition)",
        ) from exc


@app.get("/api/proposed")
def proposed():
    return ok(api.proposed())


@app.get("/api/tables/{name}")
def table(name: str):
    if name not in api.D9_TABLES:
        raise HTTPException(404, f"unknown table {name}")
    return ok(api.d9_table(name))


@app.get("/api/solutions/{sid:path}")
def solution(sid: str):
    try:
        return ok(api.solution(sid))
    except KeyError:
        raise HTTPException(404, f"no verified feasible solution {sid}")


@app.get("/api/decode/instances")
def decode_instances():
    return {"instances": list(decode_demo.DEMO_INSTANCES)}


class DecodeIn(BaseModel):
    instance: str = "Ca1-2,3,15"
    x: list[float] = Field(min_length=10, max_length=10)
    theta: float = 5.0


@app.post("/api/decode")
def decode(body: DecodeIn):
    try:
        return ok(decode_demo.decode(body.instance, body.x, body.theta))
    except ValueError as e:
        raise HTTPException(422, str(e))


@app.get("/api/mechanisms/bases")
def mechanism_bases():
    return {"bases": mechanisms.bases(), "source": paths.rel(mechanisms.A1_RECORDS)}


@app.get("/api/mechanisms/{kind}/{rid}")
def mechanism(kind: str, rid: str, customer: int | None = None):
    """Illustrative mechanism example (A1 / A2 / V1 / ES) on a stored A1 base solution."""
    fns = {"a1": mechanisms.a1, "v1": mechanisms.v1, "es": mechanisms.es}
    try:
        if kind == "a2":
            return ok(mechanisms.a2(rid, customer))
        if kind not in fns:
            raise HTTPException(404, f"unknown mechanism {kind}")
        return ok(fns[kind](rid))
    except KeyError as e:
        raise HTTPException(404, f"unknown base or customer: {e}")


UI2_PAGES = {"design": ui2.design, "ablation": ui2.ablation, "performance": ui2.performance, "runs": ui2.runs,
             "pareto": ui2.pareto_index, "convergence": ui2.convergence_keys, "feasibility": ui2.feasibility,
             "efficiency": ui2.efficiency, "operational": ui2.operational, "statistics": ui2.statistics}


@app.get("/api/ui2/run/{run_id:path}")
def ui2_run(run_id: str):
    try:
        return ok(ui2.run_detail(run_id))
    except KeyError:
        raise HTTPException(404, f"unknown run {run_id}")


@app.get("/api/ui2/pareto/{instance}/{seed}")
def ui2_pareto(instance: str, seed: int):
    try:
        return ok(ui2.pareto(instance, seed))
    except KeyError:
        raise HTTPException(404, f"no runs for {instance} seed {seed}")


@app.get("/api/ui2/convergence/{key}")
def ui2_convergence(key: str):
    try:
        return ok(ui2.convergence(key))
    except KeyError:
        raise HTTPException(404, f"no convergence record {key}")


@app.get("/api/ui2/test-pairs")
def ui2_test_pairs(dataset: str, metric: str, breakdown: str, subset: str):
    try:
        return ok(ui2.test_pairs(dataset, metric, breakdown, subset))
    except KeyError:
        raise HTTPException(404, f"no pair values for metric {metric}")


@app.get("/api/ui2/{page}")
def ui2_page(page: str):
    if page not in UI2_PAGES:
        raise HTTPException(404, f"unknown UI-2 block {page}")
    return ok(UI2_PAGES[page]())


UI3_PAGES = {"sim-index": ui3.sim_index, "a1": ui3.a1_examples, "diagnostics": ui3.diagnostics,
             "structure": ui3.structure, "validation": ui3.validation, "outcomes": ui3.outcomes,
             "references": ui3.references}


@app.get("/api/ui3/solution/{sid:path}")
def ui3_solution(sid: str):
    try:
        return ok(ui3.sim_solution(sid))
    except KeyError:
        raise HTTPException(404, f"unknown solution {sid}")


@app.get("/api/ui3/a1/{aid}")
def ui3_a1(aid: str):
    try:
        return ok(ui3.a1_example(aid))
    except KeyError:
        raise HTTPException(404, f"unknown A1 operation {aid}")


@app.get("/api/ui3/{page}")
def ui3_page(page: str):
    if page not in UI3_PAGES:
        raise HTTPException(404, f"unknown UI-3 block {page}")
    return ok(UI3_PAGES[page]())


@app.get("/api/index/status")
def index_status():
    d = index.d2_index()
    return {"d2_key": d["key"], "d2_runs": len(d["runs"]), "built_s": d.get("built_s"), "source": d["source"]}


@app.get("/api/{rest:path}")
def api_404(rest: str):
    raise HTTPException(404, f"unknown endpoint /api/{rest}")


if paths.FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=paths.FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{rest:path}")
    def spa(rest: str):
        root = paths.FRONTEND_DIST.resolve()
        f = (root / rest).resolve()
        if rest and f.is_relative_to(root) and f.is_file():
            return FileResponse(f)
        return FileResponse(paths.FRONTEND_DIST / "index.html", headers={"Cache-Control": "no-cache"})
