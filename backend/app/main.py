from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import journeys, nodes, users, waitlist

app = FastAPI(title="Esenler Kariyer Pusulası API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(journeys.router, prefix="/journeys", tags=["journeys"])
app.include_router(nodes.router, prefix="/nodes", tags=["nodes"])
app.include_router(users.router, prefix="/users", tags=["users"])
app.include_router(waitlist.router, prefix="/waitlist", tags=["waitlist"])


@app.get("/health")
async def health():
    return {"status": "ok"}
