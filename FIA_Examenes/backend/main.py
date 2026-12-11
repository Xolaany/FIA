from fastapi import FastAPI
from API import router as api_router
from bd import BaseDatos

app = FastAPI(title="ExamenAPI")


@app.on_event("startup")
def startup_event():
    # Inicializa la conexión
    BaseDatos.conectar()

@app.on_event("shutdown")
def shutdown_event():
    # Cierra la conexión
    BaseDatos.cerrar_conexion()

# rutas
app.include_router(api_router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)