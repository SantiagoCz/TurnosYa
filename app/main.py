from fastapi import FastAPI, HTTPException
app = FastAPI()

@app.get("/")
def inicio():
    return {"message": "Hola Mundo!"}


