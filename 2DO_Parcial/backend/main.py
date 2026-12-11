from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from API import router as api_router
from bd import BaseDatos

app = FastAPI(title="Examen 2DO Parcial API")

# Habilitar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    try:
        BaseDatos.conectar()
    except Exception as e:
        print(f"Advertencia al iniciar conexión BD: {e}")

@app.on_event("shutdown")
def shutdown_event():
    BaseDatos.cerrar_conexion()

# Incluir rutas
app.include_router(api_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)

