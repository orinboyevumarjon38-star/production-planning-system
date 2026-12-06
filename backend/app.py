import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import planner

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
app = FastAPI(title="Production Planning System", version="1.0")


class OrderIn(BaseModel):
    client_name: str
    product_id: int
    quantity: int
    due_date: str  # YYYY-MM-DD


@app.on_event("startup")
def startup():
    planner.init_db()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/materials")
def materials():
    with planner.conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM materials")]


@app.post("/orders")
def add_order(o: OrderIn):
    try:
        oid = planner.create_order(o.client_name, o.product_id, o.quantity, o.due_date)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"order_id": oid}


@app.post("/plan/{order_id}")
def plan(order_id: int):
    try:
        return planner.make_plan(order_id)
    except ValueError as e:
        raise HTTPException(404, str(e))


@app.get("/dashboard")
def dashboard():
    return planner.dashboard()
